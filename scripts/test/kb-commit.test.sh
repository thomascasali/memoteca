#!/bin/bash
# ============================================================================
# scripts/test/kb-commit.test.sh: collaudo di
# skills/allineamento-github-wiki-kb/scripts/kb-commit.sh
# ============================================================================
#
# Uso: bash scripts/test/kb-commit.test.sh
# Exit 0 se tutti i controlli passano, 1 altrimenti.
#
# Tutto avviene in una cartella temporanea (un remote bare e due cloni), rimossa
# a fine esecuzione con trap. Il repo vero non viene toccato. Git è isolato
# dalla configurazione dell'utente.
# ============================================================================

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REAL_REPO="$(cd "$SCRIPT_DIR/../.." && pwd)"
KB_COMMIT="$REAL_REPO/skills/allineamento-github-wiki-kb/scripts/kb-commit.sh"

WORK="$(mktemp -d)"
trap 'rm -rf -- "$WORK"' EXIT

export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL="$WORK/gitconfig"
export GIT_TERMINAL_PROMPT=0
export GIT_CEILING_DIRECTORIES="$(dirname "$WORK")"
printf '[user]\n\tname = Test\n\temail = test@example.invalid\n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n' > "$GIT_CONFIG_GLOBAL"
unset KB_COMMIT_ALLOWED_PREFIXES KB_COMMIT_SECRET_SCAN KB_COMMIT_LOCK_WAIT CLAUDE_CODE_REMOTE

PASS=0
FAIL=0
ok()  { PASS=$((PASS+1)); printf '  [PASS] %s\n' "$1"; }
bad() { FAIL=$((FAIL+1)); printf '  [FAIL] %s\n' "$1"; }
check() {   # check "etichetta" atteso reale
    if [[ "$3" == "$2" ]]; then ok "$1"; else bad "$1 (atteso [$2], trovato [$3])"; fi
}

REMOTE="$WORK/remote.git"
A="$WORK/a"
B="$WORK/b"

git init -q --bare "$REMOTE"
git clone -q "$REMOTE" "$A" 2>/dev/null
printf 'base\n' > "$A/base.md"
git -C "$A" add base.md
git -C "$A" commit -q -m "kb(init): base"
git -C "$A" push -q origin HEAD:main 2>/dev/null
git -C "$A" fetch -q origin
git -C "$A" branch -q --set-upstream-to=origin/main main 2>/dev/null
git clone -q "$REMOTE" "$B" 2>/dev/null

remote_count() { git --git-dir="$REMOTE" rev-list --count main; }
remote_has()   { git --git-dir="$REMOTE" ls-tree -r --name-only main | grep -qx "$1" && echo si || echo no; }

echo "== argomenti"
bash "$KB_COMMIT" >/dev/null 2>&1;                          check "senza argomenti: exit 1" 1 $?
bash "$KB_COMMIT" "$WORK/non-esiste" "kb(x): y" f >/dev/null 2>&1; check "repo inesistente: exit 1" 1 $?
mkdir "$WORK/nongit"
bash "$KB_COMMIT" "$WORK/nongit" "kb(x): y" f >/dev/null 2>&1;     check "cartella non git: exit 1" 1 $?

echo "== commit mirato"
printf 'uno\n' > "$A/mio.md"
printf 'altrui\n' > "$A/altrui.md"
out="$(bash "$KB_COMMIT" "$A" "kb(test): mio" mio.md 2>&1)"; rc=$?
check "exit 0" 0 $rc
check "mio.md pubblicato" si "$(remote_has mio.md)"
check "altrui.md NON pubblicato" no "$(remote_has altrui.md)"
check "altrui.md ancora sporco in locale" "?? altrui.md" "$(git -C "$A" status --porcelain)"
case "$out" in *altrui.md*) ok "avviso sul file rimasto fuori" ;; *) bad "avviso sul file rimasto fuori" ;; esac
rm -f -- "$A/altrui.md"

echo "== nessuna modifica"
before="$(remote_count)"
bash "$KB_COMMIT" "$A" "kb(test): niente" mio.md >/dev/null 2>&1; rc=$?
check "exit 0" 0 $rc
check "nessun commit nuovo" "$before" "$(remote_count)"

echo "== cancellazioni dentro una directory"
mkdir "$A/dir"
printf 'x\n' > "$A/dir/x.md"
printf 'y\n' > "$A/dir/y.md"
bash "$KB_COMMIT" "$A" "kb(test): dir" dir >/dev/null 2>&1
rm -f -- "$A/dir/x.md"
bash "$KB_COMMIT" "$A" "kb(test): dir senza x" dir >/dev/null 2>&1; rc=$?
check "exit 0" 0 $rc
check "x.md rimosso dal remote" no "$(remote_has dir/x.md)"
check "y.md ancora nel remote" si "$(remote_has dir/y.md)"

echo "== allineamento con un'altra sessione (ff-only)"
git -C "$B" pull -q --ff-only origin main 2>/dev/null
printf 'da b\n' > "$B/b.md"
git -C "$B" add b.md
git -C "$B" commit -q -m "kb(b): file di b"
git -C "$B" push -q origin HEAD:main 2>/dev/null
printf 'due\n' > "$A/due.md"
bash "$KB_COMMIT" "$A" "kb(test): due" due.md >/dev/null 2>&1; rc=$?
check "exit 0" 0 $rc
check "b.md arrivato in A" si "$([ -f "$A/b.md" ] && echo si || echo no)"
check "due.md pubblicato" si "$(remote_has due.md)"

echo "== file sporco in conflitto con il fast-forward"
git -C "$B" pull -q --ff-only origin main 2>/dev/null
printf 'da b 2\n' > "$B/conflitto.md"
git -C "$B" add conflitto.md
git -C "$B" commit -q -m "kb(b): conflitto"
git -C "$B" push -q origin HEAD:main 2>/dev/null
printf 'sporco mio\n' > "$A/conflitto.md"
printf 'tre\n' > "$A/tre.md"
before="$(remote_count)"
bash "$KB_COMMIT" "$A" "kb(test): tre" tre.md >/dev/null 2>&1; rc=$?
check "exit 5" 5 $rc
check "remote invariato" "$before" "$(remote_count)"
check "file sporco intatto" "sporco mio" "$(cat "$A/conflitto.md")"
rm -f -- "$A/conflitto.md" "$A/tre.md"
git -C "$A" merge -q --ff-only origin/main

echo "== commit in uscita non riconosciuto"
printf 'strano\n' > "$A/strano.md"
git -C "$A" add strano.md
git -C "$A" commit -q -m "wip senza prefisso"
printf 'quattro\n' > "$A/quattro.md"
before="$(remote_count)"
out="$(bash "$KB_COMMIT" "$A" "kb(test): quattro" quattro.md 2>&1)"; rc=$?
check "exit 1" 1 $rc
check "remote invariato" "$before" "$(remote_count)"
case "$out" in *"wip senza prefisso"*) ok "il commit sconosciuto è nominato" ;; *) bad "il commit sconosciuto è nominato" ;; esac
KB_COMMIT_ALLOWED_PREFIXES='*' bash "$KB_COMMIT" "$A" "kb(test): quattro" quattro.md >/dev/null 2>&1; rc=$?
check "con prefissi '*' passa: exit 0" 0 $rc
check "strano.md pubblicato" si "$(remote_has strano.md)"

echo "== prefissi personalizzati"
printf 'cinque\n' > "$A/cinque.md"
KB_COMMIT_ALLOWED_PREFIXES='memo(' bash "$KB_COMMIT" "$A" "kb(test): cinque" cinque.md >/dev/null 2>&1; rc=$?
check "prefisso non ammesso: exit 1" 1 $rc
git -C "$A" reset -q --soft origin/main
git -C "$A" reset -q
printf 'cinque\n' > "$A/cinque.md"
KB_COMMIT_ALLOWED_PREFIXES='memo(' bash "$KB_COMMIT" "$A" "memo(test): cinque" cinque.md >/dev/null 2>&1; rc=$?
check "prefisso ammesso: exit 0" 0 $rc

echo "== lock"
printf 'sei\n' > "$A/sei.md"
mkdir "$A/.git/kb-commit.lock"
KB_COMMIT_LOCK_WAIT=2 bash "$KB_COMMIT" "$A" "kb(test): sei" sei.md >/dev/null 2>&1; rc=$?
check "lock fresco occupato: exit 2" 2 $rc
touch -d '10 minutes ago' "$A/.git/kb-commit.lock" 2>/dev/null || touch -t 200001010000 "$A/.git/kb-commit.lock"
bash "$KB_COMMIT" "$A" "kb(test): sei" sei.md >/dev/null 2>&1; rc=$?
check "lock abbandonato rilevato: exit 0" 0 $rc
check "lock rilasciato a fine corsa" no "$([ -d "$A/.git/kb-commit.lock" ] && echo si || echo no)"

echo "== scan anti-secret"
cat > "$WORK/scanner.sh" <<'EOF'
#!/bin/bash
grep -l "VIETATO" "$@" >/dev/null 2>&1 && { echo "trovato"; exit 3; }
exit 0
EOF
printf 'VIETATO\n' > "$A/sette.md"
before="$(remote_count)"
KB_COMMIT_SECRET_SCAN="bash $WORK/scanner.sh" bash "$KB_COMMIT" "$A" "kb(test): sette" sette.md >/dev/null 2>&1; rc=$?
check "scanner che blocca: exit 3" 3 $rc
check "remote invariato" "$before" "$(remote_count)"
check "nessun commit locale creato" "" "$(git -C "$A" log origin/main..HEAD --format=%s)"
printf 'pulito\n' > "$A/sette.md"
KB_COMMIT_SECRET_SCAN="bash $WORK/scanner.sh" bash "$KB_COMMIT" "$A" "kb(test): sette" sette.md >/dev/null 2>&1; rc=$?
check "scanner che passa: exit 0" 0 $rc

echo "== sessione cloud"
printf 'otto\n' > "$A/otto.md"
before="$(remote_count)"
CLAUDE_CODE_REMOTE=true bash "$KB_COMMIT" "$A" "kb(test): otto" otto.md >/dev/null 2>&1; rc=$?
check "cloud su main: exit 8" 8 $rc
check "remote invariato" "$before" "$(remote_count)"
check "nessun commit locale" "" "$(git -C "$A" log origin/main..HEAD --format=%s)"

echo
printf 'Risultato: %d ok, %d falliti\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
