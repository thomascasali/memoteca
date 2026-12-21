#!/bin/bash
# ============================================================================
# kb-commit.sh: commit e push sicuri per una KB o una wiki in un repo git
# ============================================================================
#
# Uso:
#   kb-commit.sh <repo_dir> "<messaggio>" <file|dir>...
#
# Fa, in ordine, SOLO sui path indicati. Non usa mai `git add -A` sull'intero
# repo, `git commit -a`, stash o `reset --hard`: sono operazioni che toccano
# tutto l'albero di lavoro e possono travolgere le modifiche non committate di
# un'altra sessione.
#
#   1. Lock (mkdir, atomico) nella cartella .git del repo. Un lock più vecchio
#      di 120 secondi è considerato abbandonato e viene rilevato.
#   2. Scan anti-secret opzionale sui file indicati (KB_COMMIT_SECRET_SCAN).
#   3. git fetch, poi git merge --ff-only. Mai su un file sporco, mai stash.
#   4. Rifiuto se la sessione è cloud (CLAUDE_CODE_REMOTE=true) e il branch è
#      main o master.
#   5. `git add -A -- <path>` e `git commit -- <path>`, ristretti ai path dati.
#      Le cancellazioni dentro una directory data finiscono nello stesso commit.
#   6. Controllo dei commit in uscita (`origin/<branch>..HEAD`): se uno ha un
#      oggetto che non inizia con un prefisso ammesso, il push è bloccato e i
#      commit restano locali.
#   7. git push. Se è rifiutato (qualcuno ha pubblicato prima di te) lo script
#      si ferma: niente ricostruzioni automatiche, il commit resta locale.
#   8. Avviso, senza bloccare, per i file ancora modificati e rimasti fuori.
#
# Exit code:
#   0  ok (committato e pubblicato, oppure nessuna modifica da committare)
#   1  errore d'uso, repo non valido, git add/commit falliti, commit in uscita
#      non riconosciuti
#   2  lock non acquisito
#   3  lo scan anti-secret ha bloccato il commit
#   5  fetch/merge --ff-only rifiutato (file sporco o storia divergente)
#   6  push rifiutato
#   8  sessione cloud su main/master
#
# Variabili d'ambiente (tutte facoltative):
#   KB_COMMIT_ALLOWED_PREFIXES  prefissi ammessi, separati da "|". Default:
#                                kb(|wiki(|docs(|fix(|feat(|chore(|handoff(
#                                Il valore "*" disattiva il controllo.
#   KB_COMMIT_SECRET_SCAN       comando che riceve i file come argomenti ed esce
#                                con 0 se sono puliti (es. "bash scripts/lib/secret-scan.sh").
#   KB_COMMIT_LOCK_WAIT         secondi massimi di attesa del lock (default 130)
#   CLAUDE_CODE_REMOTE          se "true", vedi il punto 4
# ============================================================================

set -uo pipefail

DEFAULT_ALLOWED_PREFIXES='kb(|wiki(|docs(|fix(|feat(|chore(|handoff('
ALLOWED_PREFIXES="${KB_COMMIT_ALLOWED_PREFIXES:-$DEFAULT_ALLOWED_PREFIXES}"
STALE_LOCK_SECONDS=300
MAX_LOCK_WAIT_SECONDS="${KB_COMMIT_LOCK_WAIT:-310}"

log_ok()   { printf '[OK] %s\n' "$*" >&2; }
log_warn() { printf '[WARN] %s\n' "$*" >&2; }
log_fail() { printf '[FAIL] %s\n' "$*" >&2; }

usage() {
    printf 'Uso: kb-commit.sh <repo_dir> "<messaggio>" <file|dir>...\n' >&2
}

# --- 0. Argomenti -----------------------------------------------------------

if [ "$#" -lt 3 ]; then
    usage
    exit 1
fi

REPO_ARG="$1"
MESSAGE="$2"
shift 2

if [ ! -d "$REPO_ARG" ]; then
    log_fail "repo_dir non trovato: $REPO_ARG"
    exit 1
fi
repo_dir="$(cd "$REPO_ARG" && pwd)"

if ! git -C "$repo_dir" rev-parse --git-dir >/dev/null 2>&1; then
    log_fail "non è un repo git: $repo_dir"
    exit 1
fi

# I path relativi si leggono rispetto a repo_dir, non alla cartella corrente.
PATHSPECS=()
FILES=()
for a in "$@"; do
    case "$a" in
        /*|[A-Za-z]:/*|[A-Za-z]:\\*) resolved="$a" ;;
        *) resolved="$repo_dir/$a" ;;
    esac
    PATHSPECS+=("$resolved")
    if [ -d "$resolved" ]; then
        while IFS= read -r -d '' f; do
            FILES+=("$f")
        done < <(find "$resolved" -type f -not -path '*/.git/*' -print0)
    elif [ -e "$resolved" ]; then
        FILES+=("$resolved")
    fi
done

# --- 1. Lock ----------------------------------------------------------------

git_dir="$(git -C "$repo_dir" rev-parse --absolute-git-dir)"
lockdir="$git_dir/kb-commit.lock"
LOCK_HELD=0
TMP_FILES=()

cleanup() {
    if [ "$LOCK_HELD" = "1" ] && [ -d "$lockdir" ]; then
        rmdir "$lockdir" 2>/dev/null || rm -rf -- "$lockdir" 2>/dev/null || true
    fi
    local f
    for f in "${TMP_FILES[@]:-}"; do
        [ -n "$f" ] && rm -f -- "$f" 2>/dev/null
    done
}
trap cleanup EXIT

new_tmp_file() {
    local f
    f="$(mktemp 2>/dev/null || mktemp -t kb-commit)"
    TMP_FILES+=("$f")
    printf '%s' "$f"
}

lock_age_seconds() {
    local mtime now
    mtime="$(stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null || echo 0)"
    now="$(date +%s)"
    echo $((now - mtime))
}

acquire_lock() {
    local waited=0 age
    while true; do
        if mkdir "$lockdir" 2>/dev/null; then
            LOCK_HELD=1
            return 0
        fi
        if [ -d "$lockdir" ]; then
            age="$(lock_age_seconds "$lockdir")"
            if [ "${age:-0}" -ge "$STALE_LOCK_SECONDS" ]; then
                log_warn "lock abbandonato da più di ${STALE_LOCK_SECONDS}s, lo rilevo"
                rmdir "$lockdir" 2>/dev/null || rm -rf -- "$lockdir" 2>/dev/null || true
                continue
            fi
        fi
        waited=$((waited + 1))
        if [ "$waited" -ge "$MAX_LOCK_WAIT_SECONDS" ]; then
            log_fail "lock occupato da un'altra sessione, abbandono: $lockdir"
            return 1
        fi
        sleep 1
    done
}

if ! acquire_lock; then
    exit 2
fi

# --- 2. Scan anti-secret (facoltativo) --------------------------------------

# Lo scanner richiede bash >= 4. Su macOS "bash" nel PATH può essere la 3.2 di
# sistema: se c'è, usa quella di Homebrew.
SCAN_BASH=bash
if ! bash -c '[ "${BASH_VERSINFO[0]}" -ge 4 ]' 2>/dev/null; then
    for _b in /opt/homebrew/bin/bash /usr/local/bin/bash; do
        if [ -x "$_b" ] && "$_b" -c '[ "${BASH_VERSINFO[0]}" -ge 4 ]' 2>/dev/null; then SCAN_BASH="$_b"; break; fi
    done
fi

if [ -n "${KB_COMMIT_SECRET_SCAN:-}" ] && [ "${#FILES[@]}" -gt 0 ]; then
    read -r -a scan_cmd <<< "$KB_COMMIT_SECRET_SCAN"
    # Se il comando inizia con "bash", usa la bash >= 4 trovata sopra.
    [ "${scan_cmd[0]}" = "bash" ] && scan_cmd[0]="$SCAN_BASH"
    scan_out="$("${scan_cmd[@]}" "${FILES[@]}" 2>&1)"
    scan_rc=$?
    if [ "$scan_rc" -ne 0 ]; then
        log_fail "lo scan anti-secret ha bloccato il commit (exit $scan_rc):"
        printf '%s\n' "$scan_out" >&2
        exit 3
    fi
fi

# --- 3. Allineamento con origin (fetch + ff-only, mai stash) -----------------

branch="$(git -C "$repo_dir" symbolic-ref --short HEAD 2>/dev/null || true)"
if [ -z "$branch" ]; then
    log_fail "impossibile determinare il branch (HEAD staccato?) in $repo_dir"
    exit 1
fi

# Se esiste un remote, un fetch fallito va detto ma non blocca il lavoro locale.
has_origin=0
if git -C "$repo_dir" remote get-url origin >/dev/null 2>&1; then
    has_origin=1
    fetch_err="$(new_tmp_file)"
    if ! git -C "$repo_dir" fetch --quiet origin 2>"$fetch_err"; then
        log_warn "git fetch fallito, proseguo con lo stato locale:"
        cat "$fetch_err" >&2
    fi
fi

# --- 4. Sessioni cloud: mai commit diretti su main/master -------------------

if [ "${CLAUDE_CODE_REMOTE:-}" = "true" ] && { [ "$branch" = "main" ] || [ "$branch" = "master" ]; }; then
    log_fail "sessione cloud su '$branch': niente commit diretti sul branch principale. Scrivi una nota in docs/kb-handoff/ del progetto e consolidala in locale."
    exit 8
fi

if [ "$has_origin" = "1" ] && git -C "$repo_dir" rev-parse --verify -q "origin/$branch" >/dev/null; then
    if ! merge_out="$(git -C "$repo_dir" merge --ff-only "origin/$branch" 2>&1)"; then
        log_fail "impossibile allinearsi a origin/$branch (file sporco in conflitto o storia divergente). Nessuno stash, nessuna scrittura:"
        printf '%s\n' "$merge_out" >&2
        exit 5
    fi
fi

# --- 5. add + commit, ristretti ai path dati --------------------------------

if ! git -C "$repo_dir" add -A -- "${PATHSPECS[@]}" 2>/dev/null; then
    # Un path già rimosso con `git rm` non combacia più con niente: si riprova
    # path per path e si segnala solo quello che non esiste davvero.
    bad=()
    for p in "${PATHSPECS[@]}"; do
        if git -C "$repo_dir" add -A -- "$p" 2>/dev/null; then
            continue
        fi
        if git -C "$repo_dir" diff --cached --quiet -- "$p" 2>/dev/null; then
            bad+=("$p")
        fi
    done
    if [ "${#bad[@]}" -gt 0 ]; then
        log_fail "git add fallito per: ${bad[*]}"
        exit 1
    fi
fi

if git -C "$repo_dir" diff --cached --quiet -- "${PATHSPECS[@]}"; then
    log_ok "nessuna modifica da committare per i path dati"
else
    if ! git -C "$repo_dir" commit -q -m "$MESSAGE" -- "${PATHSPECS[@]}" >/dev/null; then
        log_fail "git commit fallito"
        exit 1
    fi
    log_ok "commit creato: $(git -C "$repo_dir" rev-parse --short HEAD) $MESSAGE"
fi

# --- 6. Commit in uscita: nessuno sconosciuto -------------------------------

if [ "$has_origin" = "0" ]; then
    log_ok "nessun remote origin: commit locale fatto, niente da pubblicare"
    exit 0
fi

if git -C "$repo_dir" rev-parse --verify -q "origin/$branch" >/dev/null; then
    pending="$(git -C "$repo_dir" log "origin/$branch..HEAD" --format=%s)"
else
    pending="$(git -C "$repo_dir" log --format=%s)"
fi

if [ -n "$pending" ]; then
    log_ok "commit in uscita verso origin/$branch:"
    printf '%s\n' "$pending" >&2

    if [ "$ALLOWED_PREFIXES" != "*" ]; then
        IFS='|' read -r -a prefixes <<< "$ALLOWED_PREFIXES"
        bad_found=0
        while IFS= read -r subject; do
            [ -z "$subject" ] && continue
            ok=0
            for p in "${prefixes[@]}"; do
                case "$subject" in
                    "$p"*) ok=1; break ;;
                esac
            done
            if [ "$ok" -ne 1 ]; then
                log_fail "commit non riconosciuto: $subject"
                bad_found=1
            fi
        done <<< "$pending"
        if [ "$bad_found" -eq 1 ]; then
            log_fail "push bloccato (prefissi ammessi: $ALLOWED_PREFIXES). I commit restano locali: controlla con 'git log origin/$branch..HEAD'."
            exit 1
        fi
    fi
fi

# --- 7. Push ----------------------------------------------------------------

push_err="$(new_tmp_file)"
if git -C "$repo_dir" push --quiet origin "HEAD:refs/heads/$branch" 2>"$push_err"; then
    log_ok "push completato su origin/$branch"
else
    log_fail "push rifiutato. Il commit resta locale. Allinea con 'git fetch' e 'git rebase origin/$branch', poi rilancia:"
    cat "$push_err" >&2
    exit 6
fi

# --- 8. File modificati rimasti fuori ---------------------------------------

left="$(git -C "$repo_dir" status --porcelain 2>/dev/null)"
if [ -n "$left" ]; then
    log_warn "file ancora modificati e NON inclusi in questo commit (sono tuoi? altrimenti lasciali):"
    printf '%s\n' "$left" >&2
fi
exit 0
