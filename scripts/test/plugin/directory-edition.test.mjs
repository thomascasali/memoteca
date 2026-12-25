// Test di scripts/build-directory-edition.mjs (edizione per la directory dei plugin).
//
// Gli scenari di errore lavorano su una COPIA temporanea del repo: lo script gira
// come sottoprocesso dalla copia, il repo vero non viene mai scritto.
//
// Esegui con: node --test scripts/test/plugin/directory-edition.test.mjs

import { test, after } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { appendFileSync, cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..', '..');
// Un file copiato identico nell'edizione: modificarne la sorgente arriva fino all'output.
const COPIED = 'skills/verifica-prima-di-completare/SKILL.md';

const cleanupDirs = [];
after(() => {
  for (const dir of cleanupDirs) {
    try { rmSync(dir, { recursive: true, force: true }); } catch { /* best effort */ }
  }
});

function repoCopy() {
  const dir = mkdtempSync(path.join(tmpdir(), 'memoteca-diredition-'));
  cleanupDirs.push(dir);
  cpSync(ROOT, dir, { recursive: true, filter: (src) => !['.git', 'node_modules'].includes(path.basename(src)) });
  return dir;
}

function run(root, ...args) {
  const r = spawnSync(process.execPath, [path.join(root, 'scripts', 'build-directory-edition.mjs'), ...args], { encoding: 'utf8' });
  return { code: r.status, out: `${r.stdout}${r.stderr}` };
}

function put(root, rel, content) {
  mkdirSync(path.dirname(path.join(root, rel)), { recursive: true });
  writeFileSync(path.join(root, rel), content);
}

function manifestOf(root) {
  return JSON.parse(readFileSync(path.join(root, 'scripts/directory-edition/manifest.json'), 'utf8'));
}

function saveManifest(root, manifest) {
  writeFileSync(path.join(root, 'scripts/directory-edition/manifest.json'), JSON.stringify(manifest, null, 2));
}

test('il repo è allineato', () => {
  const r = run(ROOT, '--check');
  assert.equal(r.code, 0, r.out);
});

test('versione uguale a quella del plugin principale', () => {
  const read = (rel) => JSON.parse(readFileSync(path.join(ROOT, rel), 'utf8'));
  assert.equal(read('directory-edition/.claude-plugin/plugin.json').version, read('.claude-plugin/plugin.json').version);
});

test('--check non scrive; la generazione ripristina l\'output', () => {
  const root = repoCopy();
  const target = path.join(root, 'directory-edition/commands/kb-query.md');
  appendFileSync(target, 'modifica a mano\n');
  put(root, 'directory-edition/di-troppo.md', 'x\n');

  const r = run(root, '--check');
  assert.equal(r.code, 1);
  assert.match(r.out, /diverso da quello generabile: directory-edition\/commands\/kb-query\.md/);
  assert.match(r.out, /di troppo in directory-edition\/: di-troppo\.md/);
  assert.match(readFileSync(target, 'utf8'), /modifica a mano/);

  assert.equal(run(root).code, 0);
  assert.equal(existsSync(path.join(root, 'directory-edition/di-troppo.md')), false);
  assert.equal(run(root, '--check').code, 0);
});

test('un checkout con CRLF non è una differenza', () => {
  const root = repoCopy();
  for (const rel of ['commands/kb-init.md', 'commands/kb-query.md', 'directory-edition/commands/kb-query.md']) {
    const file = path.join(root, rel);
    writeFileSync(file, readFileSync(file, 'utf8').replace(/\r?\n/g, '\r\n'));
  }
  const r = run(root, '--check');
  assert.equal(r.code, 0, r.out);
});

test('sorgente di un adattato cambiata: errore con il nome, --accept la riallinea', () => {
  const root = repoCopy();
  appendFileSync(path.join(root, 'commands/kb-init.md'), '\nriga nuova\n');
  const r = run(root, '--check');
  assert.equal(r.code, 1);
  assert.match(r.out, /sorgente cambiata: commands\/kb-init\.md/);

  assert.equal(run(root, '--accept', 'commands/kb-init.md').code, 0);
  assert.equal(run(root, '--check').code, 0);
});

for (const rel of ['agents/nuovo.md', 'commands/kb-nuovo.md', 'skills/nuova/SKILL.md', 'skills/testi-umani/altro.py']) {
  test(`componente nuovo non dichiarato: ${rel}`, () => {
    const root = repoCopy();
    put(root, rel, 'x\n');
    const r = run(root, '--check');
    assert.equal(r.code, 1);
    assert.ok(r.out.includes(`né incluso né escluso: ${rel}`), r.out);
  });
}

for (const [rel, message] of [
  ['skills/patterns/tool.py', /estensione vietata/],
  ['skills/patterns/CLAUDE.md', /nome vietato/],
  ['skills/patterns/.nascosto.md', /file nascosto vietato/],
  ['skills/patterns/scripts/a.md', /cartella vietata/],
]) {
  test(`contenuto vietato anche se dichiarato nel manifest: ${rel}`, () => {
    const root = repoCopy();
    put(root, rel, 'x\n');
    const manifest = manifestOf(root);
    manifest.copy.push(rel);
    saveManifest(root, manifest);
    const r = run(root);
    assert.equal(r.code, 1);
    assert.match(r.out, message);
    assert.equal(existsSync(path.join(root, 'directory-edition', rel)), false, 'con errori non si scrive');
  });
}

test('file di troppo nell\'output con estensione vietata', () => {
  const root = repoCopy();
  put(root, 'directory-edition/hooks/run.sh', 'echo\n');
  const r = run(root, '--check');
  assert.equal(r.code, 1);
  assert.match(r.out, /estensione vietata: hooks\/run\.sh/);
});

for (const [name, size, message] of [['file', 260, /file oltre 256 KiB/], ['totale', 200, /peso totale/]]) {
  test(`limite di peso: ${name}`, () => {
    const root = repoCopy();
    appendFileSync(path.join(root, 'patterns/patterns.md'), 'a'.repeat(size * 1024));
    const r = run(root);
    assert.equal(r.code, 1);
    assert.match(r.out, message);
  });
}

for (const mention of [
  'python check.py file.md',
  'usa scripts/lib/secret-scan.sh',
  'vedi la skill image-gen',
  'vedi `docs/fonte-unica.md`',
  'leggi `skills/testi-umani/check.py`',
  '`${CLAUDE_PLUGIN_ROOT}/scripts/x`',
  '`${CLAUDE_SKILL_DIR}/manca.md`',
]) {
  test(`citazione di qualcosa che non c'è: ${mention}`, () => {
    const root = repoCopy();
    appendFileSync(path.join(root, COPIED), `\n${mention}\n`);
    const r = run(root);
    assert.equal(r.code, 1, r.out);
    assert.match(r.out, /verifica-prima-di-completare\/SKILL\.md:\d+ (cita|CLAUDE_)/);
  });
}

for (const [name, rel, content, message] of [
  ['override non dichiarato', 'scripts/directory-edition/overrides/agents/orfano.md', 'x\n', /override non dichiarato: .*overrides\/agents\/orfano\.md/],
  ['cartella di componenti nuova', 'output-styles/x.md', 'x\n', /cartella non dichiarata: output-styles\//],
]) {
  test(name, () => {
    const root = repoCopy();
    put(root, rel, content);
    const r = run(root, '--check');
    assert.equal(r.code, 1);
    assert.match(r.out, message);
  });
}

for (const [mention, message] of [
  ['lancia /memoteca:kb-inesistente', /nome inesistente: memoteca:kb-inesistente/],
  ['delega a `memoteca:nessuno`', /nome inesistente: memoteca:nessuno/],
  ['vedi `references/manca.md`', /rimando a un file mancante: references\/manca\.md/],
]) {
  test(`rimando rotto: ${mention}`, () => {
    const root = repoCopy();
    appendFileSync(path.join(root, COPIED), `\n${mention}\n`);
    const r = run(root);
    assert.equal(r.code, 1, r.out);
    assert.match(r.out, message);
  });
}

test('PLUGIN_NAME cambiato: comandi e agenti rinominati, marcatore invariato', () => {
  const root = repoCopy();
  const script = path.join(root, 'scripts/build-directory-edition.mjs');
  writeFileSync(script, readFileSync(script, 'utf8').replace("const PLUGIN_NAME = 'memoteca';", "const PLUGIN_NAME = 'altro';"));
  const r = run(root);
  assert.equal(r.code, 0, r.out);
  const read = (rel) => readFileSync(path.join(root, 'directory-edition', rel), 'utf8');
  assert.equal(JSON.parse(read('.claude-plugin/plugin.json')).name, 'altro');
  const block = read('templates/orchestrazione-globale.md');
  assert.match(block, /altro:quick-worker/);
  assert.match(block, /<!-- memoteca:orchestrazione:inizio -->/);
  assert.doesNotMatch(block, /memoteca:(?!orchestrazione)/);
});
