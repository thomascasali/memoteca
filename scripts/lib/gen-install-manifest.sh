#!/bin/bash
# ============================================================================
# scripts/lib/gen-install-manifest.sh: rigenera scripts/lib/install-manifest.txt,
# l'elenco ESATTO dei file che scripts/install.sh può aver installato in
# ~/.claude (percorsi relativi a ~/.claude), per l'unione di tutti i tag del
# repo e di HEAD. Lo legge scripts/lib/uninstall.sh (install.sh --uninstall).
#
# Da rilanciare a ogni release che aggiunge, rinomina o toglie agenti, skill,
# comandi, pattern o workflow: scripts/test/uninstall.test.sh fallisce se il
# manifest non copre ciò che install.sh installa da HEAD.
#
# Uso: bash scripts/lib/gen-install-manifest.sh   (dalla radice di un clone git)
# ============================================================================
set -eu
REPO_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$REPO_DIR/scripts/lib/install-manifest.txt"
cd "$REPO_DIR"

emit() { # $1 = albero (tag o HEAD)
    local tree="$1" files
    files="$(git ls-tree -r --name-only "$tree")"
    # agents/*.md (primo livello), patterns, workflows, commands
    printf '%s\n' "$files" | grep -E '^(agents|patterns|workflows|commands)/[^/]+\.md$' || true
    # README-AGENTI.md: docs/ dalla 0.5.0, agents/ prima (finiva anche in agents/)
    printf '%s\n' "$files" | grep -E '^docs/README-AGENTI\.md$' | sed 's#^docs/##' || true
    printf '%s\n' "$files" | grep -E '^agents/README-AGENTI\.md$' | sed 's#^agents/##' || true
    # skills: ogni file delle cartelle che hanno SKILL.md
    local d
    for d in $(printf '%s\n' "$files" | grep -E '^skills/[^/]+/SKILL\.md$' | cut -d/ -f2); do
        printf '%s\n' "$files" | grep -E "^skills/$d/" || true
    done
}

{
    for t in $(git tag) HEAD; do emit "$t"; done
} | LC_ALL=C sort -u > "$OUT"
echo "$(wc -l < "$OUT") percorsi in $OUT"
