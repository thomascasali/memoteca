#!/bin/bash
# ============================================================================
# scripts/test/uninstall.test.sh: collaudo di scripts/install.sh --uninstall
# ============================================================================
#
# Uso: bash scripts/test/uninstall.test.sh
# Exit 0 se tutti i controlli passano, 1 altrimenti.
#
# Tutto in una HOME temporanea (CLAUDE_CONFIG_DIR e HOME puntano a una cartella
# in /tmp), rimossa a fine esecuzione. Il vero ~/.claude non viene toccato.
# ============================================================================

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$SCRIPT_DIR/../.." && pwd)"
INSTALL="$REPO/scripts/install.sh"
MANIFEST="$REPO/scripts/lib/install-manifest.txt"

WORK="$(mktemp -d)"
trap 'rm -rf -- "$WORK"' EXIT

PASS=0
FAIL=0
ok()   { PASS=$((PASS+1)); echo "  [PASS] $1"; }
ko()   { FAIL=$((FAIL+1)); echo "  [FAIL] $1"; }
check() { if eval "$2"; then ok "$1"; else ko "$1"; fi; }

new_home() {
    H="$WORK/$1"
    mkdir -p "$H"
    export HOME="$H"
    export CLAUDE_CONFIG_DIR="$H/.claude"
}

list_files() { (cd "$CLAUDE_CONFIG_DIR" && find . -type f | sed 's#^\./##' | LC_ALL=C sort); }

echo "Scenario 1: installa, modifica un file, aggiungi un estraneo, disinstalla --yes"
new_home h1
bash "$INSTALL" --yes >/dev/null 2>&1
check "install: agents/reviewer.md presente" '[ -f "$CLAUDE_CONFIG_DIR/agents/reviewer.md" ]'
echo '{"permissions":{}}' > "$CLAUDE_CONFIG_DIR/settings.json"
echo "# mio" > "$CLAUDE_CONFIG_DIR/CLAUDE.md"
mkdir -p "$CLAUDE_CONFIG_DIR/projects/x" && echo mem > "$CLAUDE_CONFIG_DIR/projects/x/m.md"
echo "# mia modifica" >> "$CLAUDE_CONFIG_DIR/agents/reviewer.md"
echo "# estraneo" > "$CLAUDE_CONFIG_DIR/agents/mio-agente.md"
mkdir -p "$CLAUDE_CONFIG_DIR/skills/mia-skill" && echo "# mia" > "$CLAUDE_CONFIG_DIR/skills/mia-skill/SKILL.md"
# un file di CRLF (clone Windows) deve essere riconosciuto
awk '{ printf "%s\r\n", $0 }' "$CLAUDE_CONFIG_DIR/commands/kb-query.md" > "$WORK/kbq.crlf" && mv -f "$WORK/kbq.crlf" "$CLAUDE_CONFIG_DIR/commands/kb-query.md"
# un file mio dentro una cartella di skill di Memoteca: la cartella deve restare
echo "mio" > "$CLAUDE_CONFIG_DIR/skills/patterns/mio.txt"

OUT="$(bash "$INSTALL" --uninstall --yes 2>&1)"; RC=$?
check "uninstall --yes: exit 0" '[ "$RC" -eq 0 ]'
check "l'output elenca 'modificato da te' per reviewer.md" 'echo "$OUT" | grep -q "agents/reviewer.md.*modificato da te"'
EXPECTED="$(printf '%s\n' CLAUDE.md agents/mio-agente.md agents/reviewer.md projects/x/m.md settings.json skills/mia-skill/SKILL.md skills/patterns/mio.txt | LC_ALL=C sort)"
check "restano solo i file miei e il modificato" '[ "$(list_files)" = "$EXPECTED" ]'
if [ "$(list_files)" != "$EXPECTED" ]; then echo "--- trovati:"; list_files; fi
check "nessuna cartella vuota di Memoteca rimasta (workflows)" '[ ! -d "$CLAUDE_CONFIG_DIR/workflows" ]'
check "la cartella skill con un file mio resta" '[ -d "$CLAUDE_CONFIG_DIR/skills/patterns" ]'

echo "Scenario 2: senza --yes e senza terminale non rimuove niente"
new_home h2
bash "$INSTALL" --yes >/dev/null 2>&1
BEFORE="$(list_files)"
bash "$INSTALL" --uninstall </dev/null >/dev/null 2>&1; RC=$?
check "exit 1 con stdin non interattivo" '[ "$RC" -eq 1 ]'
check "nessun file rimosso" '[ "$(list_files)" = "$BEFORE" ]'

echo "Scenario 3: disinstallazione completa su una home pulita"
new_home h3
bash "$INSTALL" --yes >/dev/null 2>&1
bash "$INSTALL" --uninstall --yes >/dev/null 2>&1
check "non resta nessun file" '[ -z "$(list_files)" ]'
bash "$INSTALL" --uninstall --yes >/dev/null 2>&1; RC=$?
check "rilanciarlo è innocuo (exit 0)" '[ "$RC" -eq 0 ]'

echo "Scenario 4: file di una versione precedente (tag)"
OLD_TAG=""
if git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1; then
    for t in $(git -C "$REPO" tag | sort -r); do
        for p in agents/reviewer.md agents/quick-worker.md agents/security.md commands/kb-query.md commands/kb-ingest.md; do
            if git -C "$REPO" cat-file -e "$t:$p" 2>/dev/null \
               && ! diff -q <(git -C "$REPO" show "$t:$p" | tr -d '\r') <(tr -d '\r' < "$REPO/$p") >/dev/null; then
                OLD_TAG="$t"; OLD_PATH="$p"; break 2
            fi
        done
    done
fi
if [ -n "$OLD_TAG" ]; then
    new_home h4
    bash "$INSTALL" --yes >/dev/null 2>&1
    git -C "$REPO" show "$OLD_TAG:$OLD_PATH" > "$CLAUDE_CONFIG_DIR/$OLD_PATH"
    bash "$INSTALL" --uninstall --yes >/dev/null 2>&1
    check "$OLD_PATH di $OLD_TAG viene riconosciuto e rimosso" '[ ! -e "$CLAUDE_CONFIG_DIR/$OLD_PATH" ]'
else
    echo "  [SKIP] nessun tag con un file diverso da HEAD (clone senza tag?)"
fi

echo "Scenario 5: il manifest copre ciò che install.sh installa da HEAD"
MISSING=""
for f in "$REPO"/agents/*.md "$REPO"/patterns/*.md "$REPO"/workflows/*.md "$REPO"/commands/*.md; do
    rel="${f#$REPO/}"
    grep -qxF -- "$rel" "$MANIFEST" || MISSING="$MISSING $rel"
done
grep -qxF "README-AGENTI.md" "$MANIFEST" || MISSING="$MISSING README-AGENTI.md"
for d in "$REPO"/skills/*/; do
    [ -f "$d/SKILL.md" ] || continue
    (cd "$REPO" && git ls-files "skills/$(basename "$d")") | while read -r f; do
        grep -qxF -- "$f" "$MANIFEST" || echo "$f"
    done > "$WORK/miss.txt"
    [ -s "$WORK/miss.txt" ] && MISSING="$MISSING $(tr '\n' ' ' < "$WORK/miss.txt")"
done
check "nessun file installabile manca dal manifest (rigenera con gen-install-manifest.sh)" '[ -z "$MISSING" ]'
[ -n "$MISSING" ] && echo "  mancano: $MISSING"

echo ""
echo "Totale: $PASS ok, $FAIL falliti"
[ "$FAIL" -eq 0 ]
