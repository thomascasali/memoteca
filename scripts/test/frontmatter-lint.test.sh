#!/bin/bash
# scripts/test/frontmatter-lint.test.sh: collaudo di scripts/lib/frontmatter-lint.sh.
# Uso: bash scripts/test/frontmatter-lint.test.sh   (exit 0 se tutto passa)
# Lavora in una cartella temporanea; il repo vero viene solo letto.
set -u
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REAL_REPO="$(cd "$SCRIPT_DIR/../.." && pwd)"
LINT="$REAL_REPO/scripts/lib/frontmatter-lint.sh"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
PASS=0; FAIL=0
expect() {  # expect "etichetta" exit_atteso contenuto_frontmatter
    local d="$WORK/case$((PASS+FAIL))"; mkdir -p "$d/agents"
    printf -- '---\n%b\n---\n\nCorpo.\n' "$3" > "$d/agents/a.md"
    bash "$LINT" --repo "$d" >/dev/null 2>&1; local rc=$?
    if [[ $rc -eq $2 ]]; then PASS=$((PASS+1)); echo "  [PASS] $1"
    else FAIL=$((FAIL+1)); echo "  [FAIL] $1 (atteso exit $2, trovato $rc)"; fi
}
expect "valore semplice"                 0 'name: a\ndescription: Database e query lente.'
expect "due punti senza virgolette"      1 'name: a\ndescription: Database - Firestore: schema, indici.'
expect "due punti tra virgolette doppie" 0 'name: a\ndescription: "Database - Firestore: schema, indici."'
expect "due punti tra virgolette singole" 0 "name: a\ndescription: 'Database - Firestore: schema.'"
expect "orario 10:30 senza spazio"       0 'name: a\ndescription: Parte alle 10:30 ogni giorno.'
expect "valore che finisce con :"        1 'name: a\ndescription: Casi tipici:'
expect "cancelletto dopo spazio"         1 'name: a\ndescription: Vedi #42 per i dettagli.'
expect "blocco multilinea con >"         0 'name: a\ndescription: >\n  Testo: con due punti dentro il blocco.'
expect "tabulazione"                     1 'name: a\n\tdescription: x'
# CRLF
d="$WORK/crlf"; mkdir -p "$d/agents"; printf -- '---\r\nname: a\r\ndescription: x: y\r\n---\r\n' > "$d/agents/a.md"
bash "$LINT" --repo "$d" >/dev/null 2>&1 && { FAIL=$((FAIL+1)); echo "  [FAIL] CRLF con due punti"; } || { PASS=$((PASS+1)); echo "  [PASS] CRLF con due punti"; }
# Il repo vero deve essere pulito
bash "$LINT" --repo "$REAL_REPO" && { PASS=$((PASS+1)); echo "  [PASS] repo reale pulito"; } || { FAIL=$((FAIL+1)); echo "  [FAIL] repo reale con errori"; }
echo "Totale: $PASS passati, $FAIL falliti"
[[ $FAIL -eq 0 ]]
