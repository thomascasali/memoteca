// Test dell'hook scripts/session-start.mjs (standard per contesto).
//
// Ogni scenario gira lo script come SOTTOPROCESSO (mai per import: lo script
// chiama process.exit(0) a fine esecuzione) su cartelle di progetto temporanee.
//
// Esegui con: node --test scripts/test/plugin/session-start.test.mjs
//
// Vive FUORI dalle cartelle del plugin (agents, skills, hooks) di proposito.

import { test, after } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import fs, { mkdtempSync, mkdirSync, writeFileSync, rmSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..', '..');
const SCRIPT = path.join(ROOT, 'scripts', 'session-start.mjs');
const STANDARDS_DIR = path.join(ROOT, 'standards');

const cleanupDirs = [];
after(() => {
  for (const dir of cleanupDirs) {
    try { rmSync(dir, { recursive: true, force: true }); } catch { /* best effort */ }
  }
});

function tempDir(prefix) {
  const dir = mkdtempSync(path.join(tmpdir(), prefix));
  cleanupDirs.push(dir);
  return dir;
}

// Cartella di lavoro NEUTRA di default: senza, lo script guarderebbe il cwd del test
// (il repo stesso) e inietterebbe schede che i test non si aspettano.
const NEUTRAL_CWD = tempDir('memoteca-sstest-neutral-');

function baseEnv(extra = {}) {
  return {
    PATH: process.env.PATH,
    SystemRoot: process.env.SystemRoot, // richiesto da node su Windows
    USERPROFILE: process.env.USERPROFILE,
    ...extra,
  };
}

/** Esegue lo script come sottoprocesso. Deve SEMPRE uscire 0. */
function runScript({ env = {}, stdin = '', cwd = NEUTRAL_CWD }) {
  try {
    const stdout = execFileSync('node', [SCRIPT], {
      input: stdin, cwd, env: baseEnv(env), encoding: 'utf8', timeout: 30_000,
    });
    return { stdout, exitCode: 0 };
  } catch (err) {
    return { stdout: err.stdout ?? '', exitCode: err.status, error: err };
  }
}

/** Crea una cartella di progetto: chiavi = percorsi, valore stringa = file, null (o chiave con "/") = cartella. */
function makeProject(spec) {
  const dir = tempDir('memoteca-sstest-proj-');
  for (const [rel, content] of Object.entries(spec)) {
    const p = path.join(dir, rel);
    if (rel.endsWith('/')) {
      mkdirSync(p, { recursive: true });
    } else {
      mkdirSync(path.dirname(p), { recursive: true });
      writeFileSync(p, content ?? '');
    }
  }
  return dir;
}

/** Esegue l'hook in `projectDir` e restituisce {exitCode, context, raw}. */
function hook(projectDir, env = {}) {
  const r = runScript({ env, stdin: JSON.stringify({ source: 'startup', cwd: projectDir }) });
  let context = '';
  if (r.stdout) {
    const parsed = JSON.parse(r.stdout);
    assert.equal(parsed.hookSpecificOutput.hookEventName, 'SessionStart');
    context = parsed.hookSpecificOutput.additionalContext;
  }
  return { exitCode: r.exitCode, context, raw: r.stdout };
}

const ALL_MARKERS_PROJECT = {
  'docker-compose.yml': '', 'frontend/': null,
  'package.json': '{"dependencies":{"passport-google-oauth20":"2"}}',
};

test('compose -> container temporanei, niente login ne contrasto', () => {
  const { exitCode, context } = hook(makeProject({ 'docker-compose.yml': 'services: {}\n' }));
  assert.equal(exitCode, 0);
  assert.match(context, /^## Standard del progetto/);
  assert.match(context, /Container e volumi temporanei/);
  assert.doesNotMatch(context, /Login con Google|Contrasto/);
});

test('glob: docker-compose.prod.yml e Dockerfile attivano i container', () => {
  assert.match(hook(makeProject({ 'docker-compose.prod.yml': '' })).context, /Container e volumi/);
  assert.match(hook(makeProject({ Dockerfile: 'FROM node\n' })).context, /Container e volumi/);
});

test('nomi di file senza distinzione di maiuscole: dockerfile minuscolo attiva i container', () => {
  assert.match(hook(makeProject({ dockerfile: 'FROM node\n' })).context, /Container e volumi/);
  assert.match(hook(makeProject({ 'Docker-Compose.YML': '' })).context, /Container e volumi/);
});

test('index.html e dir:client da soli non attivano il contrasto UI', () => {
  assert.equal(hook(makeProject({ 'index.html': '', 'client/': null })).raw, '');
});

test('nessun marcatore -> nessun output', () => {
  const r = hook(makeProject({ 'README.md': '# niente\n', 'src/main.c': '' }));
  assert.equal(r.exitCode, 0);
  assert.equal(r.raw, '');
});

test('package.json con react -> contrasto UI; senza framework nessuna scheda', () => {
  const r = hook(makeProject({ 'package.json': '{"dependencies":{"react":"18"}}' }));
  assert.match(r.context, /Contrasto e accessibilità UI/);
  assert.doesNotMatch(r.context, /Container|Login con/);
  assert.equal(hook(makeProject({ 'package.json': '{"name":"x","dependencies":{"left-pad":"1"}}' })).raw, '');
});

test('dipendenza di login social -> scheda login, anche in pubspec.yaml', () => {
  assert.match(hook(makeProject({ 'package.json': '{"dependencies":{"passport-google-oauth20":"2"}}' })).context, /Login con Google e Apple/);
  assert.equal(hook(makeProject({ 'package.json': '{"dependencies":{"passport":"0.7"}}' })).raw, ''); // passport da solo non basta
  assert.match(hook(makeProject({ 'pubspec.yaml': 'dependencies:\n  google_sign_in: ^6\n' })).context, /Login con Google e Apple/);
});

test('marcatori a profondità 2 (a/b/FILE) si vedono, a profondità 3 no', () => {
  assert.match(hook(makeProject({ 'a/b/docker-compose.yml': '' })).context, /Container e volumi/);
  assert.equal(hook(makeProject({ 'a/b/c/docker-compose.yml': '' })).raw, '');
});

test('cartelle pesanti o nascoste non si guardano', () => {
  assert.equal(hook(makeProject({ 'node_modules/x/docker-compose.yml': '', '.git/docker-compose.yml': '' })).raw, '');
});

test('senza cwd nello stdin si usa CLAUDE_PROJECT_DIR', () => {
  const proj = makeProject({ 'docker-compose.yml': '' });
  const { stdout } = runScript({ env: { CLAUDE_PROJECT_DIR: proj }, stdin: '' });
  assert.match(JSON.parse(stdout).hookSpecificOutput.additionalContext, /Container e volumi/);
});

test('cwd inesistente o che e un file -> exit 0, nessun output', () => {
  const proj = makeProject({ 'file.txt': 'x' });
  for (const cwd of [path.join(proj, 'non-esiste'), path.join(proj, 'file.txt')]) {
    const r = runScript({ stdin: JSON.stringify({ cwd }) });
    assert.equal(r.exitCode, 0);
    assert.equal(r.stdout, '');
  }
});

test('stdin con JSON rotto -> exit 0, si usa il cwd del processo (neutro)', () => {
  const r = runScript({ stdin: '{non json' });
  assert.equal(r.exitCode, 0);
  assert.equal(r.stdout, '');
});

test('contains: legge solo i primi 100 KB', () => {
  const pad = ' '.repeat(150 * 1024);
  assert.equal(hook(makeProject({ 'package.json': `{"name":"x"${pad},"dependencies":{"react":"18"}}` })).raw, '');
  assert.match(hook(makeProject({ 'package.json': `{"dependencies":{"react":"18"}${pad}}` })).context, /Contrasto/);
});

test('sottocartella illeggibile (permesso negato): si salta, le altre contano', { skip: process.platform === 'win32' || (process.getuid && process.getuid() === 0) }, () => {
  const proj = makeProject({ 'segreta/x.txt': '', 'srv/docker-compose.yml': '' });
  fs.chmodSync(path.join(proj, 'segreta'), 0o000);
  try {
    const r = hook(proj);
    assert.equal(r.exitCode, 0);
    assert.match(r.context, /Container e volumi/);
  } finally {
    fs.chmodSync(path.join(proj, 'segreta'), 0o755);
  }
});

test('MEMOTECA_STANDARDS_DIR: scheda propria aggiunta, scheda con lo stesso id sostituisce quella del plugin', () => {
  const mine = tempDir('memoteca-sstest-cards-');
  writeFileSync(path.join(mine, 'mia.md'), '---\nid: mia\nquando:\n  - file:Makefile\n---\n- **Regola mia** per i Makefile.\n');
  writeFileSync(path.join(mine, 'container.md'), '---\nid: container-temporanei\nquando:\n  - file:Dockerfile\n---\n- **Versione mia** dei container.\n');
  const proj = makeProject({ Makefile: '', Dockerfile: 'FROM x\n' });
  const { context } = hook(proj, { MEMOTECA_STANDARDS_DIR: mine });
  assert.match(context, /Regola mia/);
  assert.match(context, /Versione mia/);
  assert.doesNotMatch(context, /Container e volumi temporanei\*\*/);
});

test('scheda propria malformata o cartella inesistente -> ignorata, le altre restano', () => {
  const mine = tempDir('memoteca-sstest-cards-');
  writeFileSync(path.join(mine, 'rotta.md'), 'senza frontmatter\n');
  writeFileSync(path.join(mine, 'vuota.md'), '---\nid: vuota\nquando:\n  - file:Makefile\n---\n');
  const proj = makeProject({ 'docker-compose.yml': '' });
  assert.match(hook(proj, { MEMOTECA_STANDARDS_DIR: mine }).context, /Container e volumi/);
  assert.match(hook(proj, { MEMOTECA_STANDARDS_DIR: path.join(mine, 'non-esiste') }).context, /Container e volumi/);
});

test('troppe schede: entrano intere finche c e spazio, le escluse sono nominate, totale <= 8000', () => {
  const mine = tempDir('memoteca-sstest-cards-');
  for (const id of ['zeta-1', 'zeta-2']) {
    writeFileSync(path.join(mine, `${id}.md`), `---\nid: ${id}\nquando:\n  - file:Makefile\n---\n- **${id}** ${'x'.repeat(4500)}\n`);
  }
  const { context } = hook(makeProject({ Makefile: '' }), { MEMOTECA_STANDARDS_DIR: mine });
  assert.ok(context.length <= 8000, `misurati ${context.length}`);
  assert.match(context, /\[standard esclusi per spazio: zeta-2; vedi standards\/\]/);
});

test('output JSON valido e una sola riga, anche con tutti i marcatori', () => {
  const r = hook(makeProject(ALL_MARKERS_PROJECT));
  assert.equal(r.raw.trim().split('\n').length, 1);
  for (const re of [/Container e volumi/, /Contrasto/, /Login con Google/]) assert.match(r.context, re);
});

test('veloce: con tutti i marcatori sotto 400 ms a caldo', () => {
  const proj = makeProject(ALL_MARKERS_PROJECT);
  const run = () => runScript({ stdin: JSON.stringify({ cwd: proj }) });
  run(); // avvio a freddo
  const t0 = process.hrtime.bigint();
  const r = run();
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  assert.equal(r.exitCode, 0);
  assert.ok(ms < 400, `atteso <400ms a caldo, misurato ${ms.toFixed(1)}ms`);
});

function spawnScript({ env, stdinMode, cwd = NEUTRAL_CWD }) {
  return new Promise((resolve) => {
    const child = spawn('node', [SCRIPT], { cwd, env: baseEnv(env), stdio: [stdinMode, 'pipe', 'pipe'] });
    let stdout = '';
    const t0 = Date.now();
    child.stdout.on('data', (c) => { stdout += c; });
    const killer = setTimeout(() => child.kill(), 10_000);
    child.on('close', (code) => {
      clearTimeout(killer);
      resolve({ stdout, code, ms: Date.now() - t0 });
    });
  });
}

test('stdin assente (ignore): si usa CLAUDE_PROJECT_DIR, exit 0', async () => {
  const proj = makeProject({ 'docker-compose.yml': '' });
  const r = await spawnScript({ env: { CLAUDE_PROJECT_DIR: proj }, stdinMode: 'ignore' });
  assert.equal(r.code, 0);
  assert.match(r.stdout, /Container e volumi/);
});

test('stdin aperto e mai chiuso: l hook non resta appeso, exit 0', async () => {
  const proj = makeProject({ 'docker-compose.yml': '' });
  const r = await spawnScript({ env: { CLAUDE_PROJECT_DIR: proj }, stdinMode: 'pipe' });
  assert.equal(r.code, 0);
  assert.match(r.stdout, /Container e volumi/);
  assert.ok(r.ms < 3000, `atteso < 3000ms, misurati ${r.ms}`);
});

test('schede del plugin: id, marcatori e corpo validi, README presente', () => {
  const files = fs.readdirSync(STANDARDS_DIR).filter((n) => n.endsWith('.md') && n !== 'README.md');
  assert.equal(files.length, 3);
  for (const n of files) {
    const text = readFileSync(path.join(STANDARDS_DIR, n), 'utf8').replace(/\r\n/g, '\n'); // checkout CRLF su Windows: il parser le accetta
    assert.match(text, /^---\nid: [a-z0-9-]+\n(titolo: .+\n)?quando:\n(  - .+\n)+---\n- \*\*/, n);
  }
  assert.ok(fs.existsSync(path.join(STANDARDS_DIR, 'README.md')));
});

test('hooks/hooks.json: un solo hook SessionStart che lancia session-start.mjs', () => {
  const cfg = JSON.parse(readFileSync(path.join(ROOT, 'hooks', 'hooks.json'), 'utf8'));
  assert.deepEqual(Object.keys(cfg.hooks), ['SessionStart']);
  const cmd = cfg.hooks.SessionStart[0].hooks[0].command;
  assert.match(cmd, /\$\{CLAUDE_PLUGIN_ROOT\}\/scripts\/session-start\.mjs/);
});
