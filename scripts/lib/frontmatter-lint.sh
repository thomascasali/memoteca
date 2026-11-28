#!/bin/bash
# ============================================================================
# scripts/lib/frontmatter-lint.sh: controlla il frontmatter YAML di agenti,
# comandi e skill (agents/*.md, commands/*.md, skills/*/SKILL.md).
# ============================================================================
#
# Uso:
#   bash scripts/lib/frontmatter-lint.sh [--repo DIR]            # tutti i file
#   bash scripts/lib/frontmatter-lint.sh [--repo DIR] --staged   # solo in staging
#   bash scripts/lib/frontmatter-lint.sh file1.md file2.md ...
# Exit 0 se è tutto valido, 1 se trova errori (formato file:riga: motivo).
#
# Perché: Claude Code scarta in silenzio un agente il cui frontmatter non è
# YAML valido, e una skill perde la description (non si attiva più da sola).
# L'errore tipico è un valore non tra virgolette che contiene ": ", per esempio
#   description: Database - MySQL, Firestore: schema, indici
# YAML lo legge come una seconda chiave ("mapping values are not allowed here").
# Correzione: description: "Database - MySQL, Firestore: schema, indici"
#
# Solo bash e awk, nessuna dipendenza (niente Python/PyYAML): copre i casi che
# rompono davvero il parsing, non è un validatore YAML completo.
# ============================================================================

set -u

REPO=""
STAGED=false
FILES=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --repo) REPO="$2"; shift 2 ;;
        --staged) STAGED=true; shift ;;
        -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
        *) FILES+=("$1"); shift ;;
    esac
done
[[ -z "$REPO" ]] && REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$REPO" || exit 1

is_target() { [[ "$1" =~ ^(agents|commands)/[^/]+\.md$ || "$1" =~ ^skills/[^/]+/SKILL\.md$ ]]; }

if [[ ${#FILES[@]} -eq 0 ]]; then
    if $STAGED; then
        while IFS= read -r f; do is_target "$f" && FILES+=("$f"); done \
            < <(git diff --cached --name-only --relative --diff-filter=ACMR)
    else
        shopt -s nullglob
        FILES=(agents/*.md commands/*.md skills/*/SKILL.md)
        shopt -u nullglob
    fi
fi
[[ ${#FILES[@]} -eq 0 ]] && exit 0

errors=0
TMP="$(mktemp)"; trap 'rm -f "$TMP"' EXIT
for f in "${FILES[@]}"; do
    if $STAGED; then
        git show ":$f" > "$TMP" 2>/dev/null || continue   # contenuto in staging, non il working tree
        src="$TMP"
    else
        [[ -f "$f" ]] || continue
        src="$f"
    fi
    out="$(awk -v F="$f" '
        { sub(/\r$/, "") }
        NR == 1 { if ($0 != "---") { nofm = 1; exit } ; next }
        /^---[[:space:]]*$/ { closed = 1; exit }
        /^\t/ { print F ":" NR ": tabulazione nel frontmatter (YAML vuole spazi)"; next }
        /^[A-Za-z0-9_-]+:[ \t]/ {
            key = $0; sub(/:.*/, "", key)
            val = $0; sub(/^[A-Za-z0-9_-]+:[ \t]+/, "", val)
            if (val == "" || val ~ /^["\047|>\[{]/) next
            if (val ~ /: / || val ~ /:$/)
                print F ":" NR ": \"" key "\" contiene \": \" senza virgolette, racchiudi il valore tra virgolette doppie"
            else if (val ~ /[ \t]#/)
                print F ":" NR ": \"" key "\" contiene \" #\" senza virgolette (YAML tronca il valore lì: è un commento)"
        }
        END { if (!nofm && !closed && NR > 0) print F ": frontmatter senza --- di chiusura" }
    ' "$src")"
    if [[ -n "$out" ]]; then
        printf '%s\n' "$out" >&2
        errors=$((errors + $(printf '%s\n' "$out" | wc -l)))
    fi
done

if [[ $errors -gt 0 ]]; then
    echo "[frontmatter-lint] $errors errore/i: Claude Code potrebbe scartare il file o leggerne male i valori." >&2
    exit 1
fi
exit 0
