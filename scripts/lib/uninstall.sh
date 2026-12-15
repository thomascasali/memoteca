#!/bin/bash
# ============================================================================
# scripts/lib/uninstall.sh: rimuove da ~/.claude i file che scripts/install.sh
# ha copiato, lasciando intatto tutto il resto. Si lancia con:
#   bash scripts/install.sh --uninstall [--yes]
#
# Cosa rimuove: solo i percorsi elencati in scripts/lib/install-manifest.txt
# (agents, README-AGENTI.md, patterns, workflows, skills, commands, di tutte le
# versioni), e solo se il file è identico a quello di una versione nota del
# repo: la versione corrente (cmp) oppure, in un clone git, quella di un
# qualunque tag. "Identico" ignora i ritorni a capo CR: un clone Windows copia
# i file con CRLF. Un file che esiste ma è diverso è "modificato da te": lo
# lascio. Un file che non è nel manifest non viene nemmeno guardato.
#
# Cosa non tocca mai: settings.json, CLAUDE.md, memorie, progetti, la wiki e la
# KB dell'utente, i plugin. Cancella per percorso esatto (rm -f --), mai con
# glob, mai rm -rf; le cartelle solo con rmdir, quindi solo se restano vuote.
# ============================================================================
set -u

REPO_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
CLAUDE_HOME="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
MANIFEST="$REPO_DIR/scripts/lib/install-manifest.txt"

ASSUME_YES=0
for arg in "$@"; do
    case "$arg" in
        --yes|-y) ASSUME_YES=1 ;;
    esac
done

if [ ! -f "$MANIFEST" ]; then
    echo "Manca $MANIFEST: non so cosa rimuovere. Non tocco niente."
    exit 1
fi
if [ ! -d "$CLAUDE_HOME" ]; then
    echo "$CLAUDE_HOME non esiste: niente da rimuovere."
    exit 0
fi

TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT

# Blob noti: "<blob> <percorso nel repo>" per HEAD e per ogni tag (solo clone git).
KNOWN="$TMP/known.txt"
: > "$KNOWN"
HAVE_GIT=0
if command -v git >/dev/null 2>&1 && git -C "$REPO_DIR" rev-parse --git-dir >/dev/null 2>&1; then
    HAVE_GIT=1
    for tree in HEAD $(git -C "$REPO_DIR" tag); do
        git -C "$REPO_DIR" ls-tree -r "$tree" 2>/dev/null | awk -F'[ \t]+' '{ print $3 " " substr($0, index($0, "\t") + 1) }' >> "$KNOWN"
    done
    LC_ALL=C sort -u "$KNOWN" -o "$KNOWN"
fi

# Percorsi del repo con cui confrontare un file installato.
sources_for() {
    case "$1" in
        README-AGENTI.md) echo "docs/README-AGENTI.md"; echo "agents/README-AGENTI.md" ;;
        *) echo "$1" ;;
    esac
}

is_known() { # $1 = percorso relativo a CLAUDE_HOME. 0 se identico a una versione nota.
    local rel="$1" f="$CLAUDE_HOME/$1" src h hn
    # versione corrente nel working tree
    while read -r src; do
        [ -f "$REPO_DIR/$src" ] || continue
        cmp -s -- "$f" "$REPO_DIR/$src" && return 0
        cmp -s <(tr -d '\r' < "$f") <(tr -d '\r' < "$REPO_DIR/$src") && return 0
    done < <(sources_for "$rel")
    # versioni precedenti (tag) in un clone git
    if [ "$HAVE_GIT" -eq 1 ]; then
        h="$(git -C "$REPO_DIR" hash-object --stdin < "$f" 2>/dev/null)"
        hn="$(tr -d '\r' < "$f" | git -C "$REPO_DIR" hash-object --stdin 2>/dev/null)"
        while read -r src; do
            grep -qxF -- "$h $src" "$KNOWN" && return 0
            grep -qxF -- "$hn $src" "$KNOWN" && return 0
        done < <(sources_for "$rel")
    fi
    return 1
}

REMOVE=()
KEEP=()
while IFS= read -r rel; do
    [ -n "$rel" ] || continue
    f="$CLAUDE_HOME/$rel"
    [ -f "$f" ] || continue
    if is_known "$rel"; then REMOVE+=("$rel"); else KEEP+=("$rel"); fi
done < "$MANIFEST"

echo "Memoteca: disinstallazione di ciò che install.sh ha copiato"
echo "In: $CLAUDE_HOME"
echo ""
if [ "${#REMOVE[@]}" -eq 0 ] && [ "${#KEEP[@]}" -eq 0 ]; then
    echo "Non trovo file installati da Memoteca. Niente da fare."
    exit 0
fi

n=0
echo "Da rimuovere (identici a una versione di Memoteca): ${#REMOVE[@]}"
for rel in "${REMOVE[@]+"${REMOVE[@]}"}"; do n=$((n+1)); printf '  %3d. rimuovo  %s\n' "$n" "$rel"; done
echo ""
echo "Da lasciare (modificati da te, o non riconosciuti): ${#KEEP[@]}"
for rel in "${KEEP[@]+"${KEEP[@]}"}"; do n=$((n+1)); printf '  %3d. lascio   %s   (modificato da te, lo lascio)\n' "$n" "$rel"; done
echo ""
if [ "$HAVE_GIT" -eq 0 ]; then
    echo "Nota: questo non è un clone git, quindi confronto solo con la versione corrente."
    echo "I file di versioni più vecchie risultano 'modificati' e restano."
    echo ""
fi
echo "Non tocco settings.json, CLAUDE.md, memorie, progetti, wiki e KB."

if [ "${#REMOVE[@]}" -eq 0 ]; then
    echo "Niente da rimuovere."
    exit 0
fi

if [ "$ASSUME_YES" -eq 1 ]; then
    REPLY=y
elif [ -t 0 ]; then
    read -p "Rimuovere i ${#REMOVE[@]} file elencati? (y/N) " -n 1 -r || REPLY=n
    echo
else
    echo "stdin non interattivo: rilancia con --yes per confermare."
    exit 1
fi
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Annullato. Non ho rimosso niente."
    exit 0
fi

DIRS="$TMP/dirs.txt"
: > "$DIRS"
removed=0
for rel in "${REMOVE[@]}"; do
    rm -f -- "$CLAUDE_HOME/$rel" && removed=$((removed+1))
    d="$(dirname "$rel")"
    while [ "$d" != "." ] && [ "$d" != "/" ]; do
        echo "$d" >> "$DIRS"
        d="$(dirname "$d")"
    done
done

# Cartelle: solo rmdir (fallisce se non è vuota), dalle più profonde. Non tocco
# agents, skills e commands, che sono anche di Claude Code.
sort -u "$DIRS" | awk -F/ '{ print NF " " $0 }' | sort -rn | cut -d' ' -f2- | while IFS= read -r d; do
    case "$d" in agents|skills|commands) continue ;; esac
    rmdir -- "$CLAUDE_HOME/$d" 2>/dev/null || true
done

echo ""
echo "Rimossi $removed file. Lasciati ${#KEEP[@]} file tuoi."
echo "Le cartelle restano se contengono altro che non riconosco."
echo ""
echo "Prossimo passo: installa il plugin e prepara wiki e KB:"
echo "  /plugin marketplace add thomascasali/memoteca"
echo "  /plugin install memoteca@memoteca"
echo "  poi riavvia Claude Code e lancia /memoteca:kb-init"
