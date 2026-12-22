// Genera directory-edition/: l'edizione ridotta, solo testo, per la directory
// dei plugin di Claude (che rifiuta hook e script).
//
// Uso:
//   node scripts/build-directory-edition.mjs            rigenera directory-edition/
//   node scripts/build-directory-edition.mjs --check    non scrive, esce 1 se qualcosa non torna
//   node scripts/build-directory-edition.mjs --accept <sorgente>...
//       dopo aver riallineato un file adattato, aggiorna il suo sha256 nel manifest
//
// Ingredienti: i file copiati identici dal plugin principale, i file adattati in
// scripts/directory-edition/overrides/ e scripts/directory-edition/manifest.json.
// Nessuna dipendenza esterna.

import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Nome del plugin nell'edizione: i comandi diventano /<nome>:kb-*.
const PLUGIN_NAME = 'memoteca';
// Nome con cui i testi del plugin principale citano comandi e agenti.
const MAIN_NAME = 'memoteca';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT_NAME = 'directory-edition';
const OUT = path.join(ROOT, OUT_NAME);
const BASE = 'scripts/directory-edition';
const MANIFEST = `${BASE}/manifest.json`;

// Cartelle del principale in cui ogni file deve essere incluso o escluso.
const COMPONENT_DIRS = ['agents', 'commands', 'skills', 'patterns', 'workflows', 'templates', 'llm-wiki-template'];
const JUNK = new Set(['.DS_Store', 'Thumbs.db', 'desktop.ini', '__pycache__', '.pytest_cache', 'node_modules']);

const IMAGE_EXT = new Set(['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg']);
const TEXT_EXT = new Set(['.md', '.txt', '.json', '.yaml', '.yml']);
const PLAIN_NAMES = new Set(['LICENSE']);
const FORBIDDEN_NAMES = new Set(['claude.md', 'agents.md']);
const FORBIDDEN_DIRS = new Set(['hooks', 'scripts']);
const MAX_TOTAL = 500 * 1024;
const MAX_FILE = 256 * 1024;

// Nomi che nei testi dell'edizione indicano qualcosa che non c'è.
const FORBIDDEN_MENTIONS = [
  'check.py', 'kb-commit', 'install.sh', 'secret-scan', 'secret-scope', 'session-start',
  'scripts/lib', 'scripts/test', 'chiedi_ok', 'calendario.py', 'image-gen',
  'approvazione-telegram', 'coordinatore-social', 'standards/', 'adapters/', '.githooks',
  'CONTRIBUTING.md', 'README-AGENTI', 'TESTING-GUIDE', 'MEMOTECA_NO_SETUP_NOTICE',
];
// File che descrivono le differenze con l'edizione completa: non sono controllati per le citazioni.
const MENTION_EXEMPT = new Set(['README.md', 'LICENSE', '.claude-plugin/plugin.json']);

const abs = (rel) => path.join(ROOT, rel);
const lf = (s) => s.replace(/\r\n/g, '\n');
const isImage = (rel) => IMAGE_EXT.has(path.extname(rel).toLowerCase());
const isBinary = (rel) => isImage(rel) && !rel.endsWith('.svg');
const sha256 = (rel) => createHash('sha256').update(lf(fs.readFileSync(abs(rel), 'utf8'))).digest('hex');
const readBytes = (rel) => (isBinary(rel) ? fs.readFileSync(abs(rel)) : Buffer.from(lf(fs.readFileSync(abs(rel), 'utf8'))));

function walk(dir, { skip = JUNK } = {}, prefix = '') {
  const full = path.join(dir, prefix);
  if (!fs.existsSync(full)) return [];
  const out = [];
  for (const e of fs.readdirSync(full, { withFileTypes: true })) {
    if (skip.has(e.name)) continue;
    const rel = prefix ? `${prefix}/${e.name}` : e.name;
    if (e.isDirectory()) out.push(...walk(dir, { skip }, rel));
    else out.push(rel);
  }
  return out.sort();
}

function readManifest() {
  return JSON.parse(fs.readFileSync(abs(MANIFEST), 'utf8'));
}

const isExcluded = (rel, excluded) => excluded.some((e) => (e.endsWith('/') ? rel.startsWith(e) : rel === e));

// Controlli sul rapporto tra manifest e plugin principale.
function checkSources(manifest) {
  const errors = [];
  const adaptedSources = new Set(manifest.adapted.map((a) => a.source));
  const copied = new Set(manifest.copy);

  for (const rel of manifest.copy) {
    if (!fs.existsSync(abs(rel))) errors.push(`file da copiare mancante: ${rel}`);
  }
  for (const a of manifest.adapted) {
    if (!fs.existsSync(abs(a.source))) errors.push(`sorgente di un file adattato mancante: ${a.source}`);
    else if (sha256(a.source) !== a.sha256) {
      errors.push(`sorgente cambiata: ${a.source}. Riallinea ${BASE}/overrides/${a.path} e poi lancia --accept ${a.source}`);
    }
    if (!fs.existsSync(abs(`${BASE}/overrides/${a.path}`))) errors.push(`file adattato mancante: ${BASE}/overrides/${a.path}`);
  }
  // Override presenti su disco ma non dichiarati (README.md e PRIVACY.md non derivano da un file del principale).
  const declared = new Set(['README.md', 'PRIVACY.md', ...manifest.adapted.map((a) => a.path)]);
  for (const file of walk(abs(`${BASE}/overrides`))) {
    if (!declared.has(file)) errors.push(`override non dichiarato: ${BASE}/overrides/${file}`);
  }
  // Una cartella nuova nel principale potrebbe essere un nuovo tipo di componente.
  const knownDirs = new Set([...COMPONENT_DIRS, ...manifest.outsideDirs, OUT_NAME]);
  for (const e of fs.readdirSync(ROOT, { withFileTypes: true })) {
    if (e.isDirectory() && !e.name.startsWith('.') && !JUNK.has(e.name) && !knownDirs.has(e.name)) {
      errors.push(`cartella non dichiarata: ${e.name}/ (COMPONENT_DIRS o outsideDirs in ${MANIFEST})`);
    }
  }
  for (const dir of COMPONENT_DIRS) {
    for (const file of walk(abs(dir))) {
      const rel = `${dir}/${file}`;
      if (!copied.has(rel) && !adaptedSources.has(rel) && !isExcluded(rel, manifest.excluded)) {
        errors.push(`né incluso né escluso: ${rel} (aggiungilo in ${MANIFEST})`);
      }
    }
  }
  return errors;
}

function rename(buffer, rel) {
  if (PLUGIN_NAME === MAIN_NAME || isBinary(rel)) return buffer;
  // Il marcatore del blocco di orchestrazione resta invariato.
  const re = new RegExp(`${MAIN_NAME}:(?!orchestrazione:)`, 'g');
  return Buffer.from(buffer.toString('utf8').replace(re, `${PLUGIN_NAME}:`));
}

function pluginJson(files) {
  const main = JSON.parse(fs.readFileSync(abs('.claude-plugin/plugin.json'), 'utf8'));
  const count = countComponents(files);
  const manifest = {
    name: PLUGIN_NAME,
    version: main.version,
    description: `A working method for Claude Code, text only: what sessions teach goes into a wiki, then into a knowledge base shared across projects. ${count.agents} agents, ${count.skills} skills, ${count.commands} commands. Content mostly in Italian.`,
    author: main.author,
    homepage: main.homepage,
    repository: main.repository,
    privacyPolicyUrl: `${main.repository}/blob/main/${OUT_NAME}/PRIVACY.md`,
    supportUrl: `${main.repository}/issues`,
    license: main.license,
    keywords: main.keywords,
  };
  return Buffer.from(`${JSON.stringify(manifest, null, 2)}\n`);
}

function countComponents(files) {
  const keys = [...files.keys()];
  const patterns = files.get('patterns/patterns.md');
  return {
    agents: keys.filter((k) => /^agents\/[^/]+\.md$/.test(k)).length,
    skills: keys.filter((k) => /^skills\/[^/]+\/SKILL\.md$/.test(k)).length,
    commands: keys.filter((k) => /^commands\/[^/]+\.md$/.test(k)).length,
    patterns: patterns ? (patterns.toString('utf8').match(/^## \d+\./gm) || []).length : 0,
  };
}

// Contenuto atteso dell'edizione: percorso relativo -> Buffer.
function expectedFiles(manifest) {
  const files = new Map();
  for (const rel of manifest.copy) files.set(rel, rename(readBytes(rel), rel));
  for (const a of manifest.adapted) files.set(a.path, rename(readBytes(`${BASE}/overrides/${a.path}`), a.path));

  files.set('.claude-plugin/plugin.json', pluginJson(files));
  const values = {
    ...countComponents(files),
    name: PLUGIN_NAME,
    version: JSON.parse(files.get('.claude-plugin/plugin.json')).version,
  };
  const readme = lf(fs.readFileSync(abs(`${BASE}/overrides/README.md`), 'utf8'))
    .replace(/\{\{([A-Z]+)\}\}/g, (m, k) => values[k.toLowerCase()] ?? m);
  files.set('README.md', Buffer.from(readme));
  files.set('PRIVACY.md', rename(readBytes(`${BASE}/overrides/PRIVACY.md`), 'PRIVACY.md'));
  return new Map([...files].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)));
}

function checkNames(paths) {
  const errors = [];
  for (const rel of paths) {
    const parts = rel.split('/');
    const name = parts.at(-1);
    const ext = path.extname(name).toLowerCase();
    if (parts.some((p, i) => p.startsWith('.') && !(i === 0 && p === '.claude-plugin'))) errors.push(`file nascosto vietato: ${rel}`);
    if (parts.slice(0, -1).some((p) => FORBIDDEN_DIRS.has(p))) errors.push(`cartella vietata: ${rel}`);
    if (FORBIDDEN_NAMES.has(name.toLowerCase())) errors.push(`nome vietato: ${rel}`);
    if (!TEXT_EXT.has(ext) && !IMAGE_EXT.has(ext) && !PLAIN_NAMES.has(name)) errors.push(`estensione vietata: ${rel}`);
  }
  return errors;
}

function checkSizes(files) {
  const errors = [];
  let total = 0;
  for (const [rel, data] of files) {
    if (isImage(rel)) continue;
    total += data.length;
    if (data.length >= MAX_FILE) errors.push(`file oltre ${MAX_FILE / 1024} KiB: ${rel}`);
  }
  if (total >= MAX_TOTAL) errors.push(`peso totale dei file non immagine oltre ${MAX_TOTAL / 1024} KiB: ${Math.ceil(total / 1024)} KiB`);
  return errors;
}

const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function checkMentions(files) {
  const errors = [];
  // Percorsi del principale che nell'edizione non esistono: non vanno citati.
  const skip = new Set([...JUNK, '.git', OUT_NAME]);
  const missing = walk(ROOT, { skip }).filter((p) => p.includes('/') && !files.has(p) && !p.endsWith('/.gitkeep'));
  const patterns = [
    ...FORBIDDEN_MENTIONS.map((m) => [m, new RegExp(escapeRe(m))]),
    ...missing.map((m) => [m, new RegExp(`(?<![A-Za-z0-9_-])${escapeRe(m)}(?![A-Za-z0-9_-])`)]),
  ];
  const exists = (rel) => files.has(rel) || [...files.keys()].some((k) => k.startsWith(`${rel}/`));

  for (const [rel, data] of files) {
    if (MENTION_EXEMPT.has(rel) || isBinary(rel)) continue;
    data.toString('utf8').split('\n').forEach((line, i) => {
      const found = patterns.find(([, re]) => re.test(line));
      if (found) errors.push(`${rel}:${i + 1} cita qualcosa che nell'edizione non c'è: ${found[0]}`);
      for (const m of line.matchAll(/\$\{?(CLAUDE_PLUGIN_ROOT|CLAUDE_SKILL_DIR)\}?(\/[A-Za-z0-9_.\/-]*)/g)) {
        const base = m[1] === 'CLAUDE_PLUGIN_ROOT' ? '' : path.posix.dirname(rel);
        const target = path.posix.join(base || '.', `.${m[2]}`).replace(/[./]+$/, '');
        if (target && !exists(target)) errors.push(`${rel}:${i + 1} ${m[1]} verso un percorso mancante: ${target}`);
      }
    });
  }
  return errors;
}

// Comandi, agenti e skill citati come <nome>:x e rimandi a references/ devono esistere.
function checkReferences(files) {
  const errors = [];
  // "orchestrazione" è il marcatore del blocco per il CLAUDE.md globale.
  const names = new Set(['orchestrazione']);
  for (const [rel, data] of files) {
    const m = rel.match(/^(?:agents|commands)\/([^/]+)\.md$/) || rel.match(/^skills\/([^/]+)\/SKILL\.md$/);
    if (!m) continue;
    names.add(m[1]);
    const declared = data.toString('utf8').match(/^name:\s*"?([A-Za-z0-9-]+)/m);
    if (declared) names.add(declared[1]);
  }
  const qualified = new RegExp(`(?<![A-Za-z0-9_-])${escapeRe(PLUGIN_NAME)}:([a-z][a-z0-9-]*)(?![a-z0-9*-])`, 'g');
  for (const [rel, data] of files) {
    if (isBinary(rel)) continue;
    const base = rel.startsWith('skills/') ? rel.split('/').slice(0, 2).join('/') : path.posix.dirname(rel);
    data.toString('utf8').split('\n').forEach((line, i) => {
      for (const m of line.matchAll(qualified)) {
        if (!names.has(m[1])) errors.push(`${rel}:${i + 1} nome inesistente: ${PLUGIN_NAME}:${m[1]}`);
      }
      for (const m of line.matchAll(/(?<![A-Za-z0-9_./-])references\/[A-Za-z0-9_./-]*[A-Za-z0-9_-]\.[a-z]+/g)) {
        if (!files.has(path.posix.join(base, m[0]))) errors.push(`${rel}:${i + 1} rimando a un file mancante: ${m[0]}`);
      }
    });
  }
  return errors;
}

function compareDisk(files) {
  const errors = [];
  const onDisk = walk(OUT, { skip: new Set() });
  errors.push(...checkNames(onDisk.filter((p) => !files.has(p))));
  for (const [rel, data] of files) {
    const target = path.join(OUT, rel);
    if (!fs.existsSync(target)) { errors.push(`manca in ${OUT_NAME}/: ${rel}`); continue; }
    const current = isBinary(rel) ? fs.readFileSync(target) : Buffer.from(lf(fs.readFileSync(target, 'utf8')));
    if (!current.equals(data)) errors.push(`diverso da quello generabile: ${OUT_NAME}/${rel}`);
  }
  for (const rel of onDisk) {
    if (!files.has(rel)) errors.push(`di troppo in ${OUT_NAME}/: ${rel}`);
  }
  return errors;
}

function fail(errors) {
  for (const e of errors) console.error(`[directory-edition] ${e}`);
  console.error(`[directory-edition] ${errors.length} problema/i.`);
  process.exit(1);
}

function main(args) {
  const manifest = readManifest();

  if (args[0] === '--accept') {
    const sources = args.slice(1);
    const unknown = sources.filter((s) => !manifest.adapted.some((a) => a.source === s));
    if (!sources.length || unknown.length) fail([`--accept vuole sorgenti di file adattati, ricevuto: ${unknown.join(', ') || 'niente'}`]);
    for (const a of manifest.adapted) if (sources.includes(a.source)) a.sha256 = sha256(a.source);
    fs.writeFileSync(abs(MANIFEST), `${JSON.stringify(manifest, null, 2)}\n`);
    console.log(`sha256 aggiornati: ${sources.join(', ')}`);
    return;
  }

  const check = args[0] === '--check';
  if (args.length && !check) fail([`argomento sconosciuto: ${args.join(' ')}`]);

  const sourceErrors = checkSources(manifest);
  // Senza i file di origine non si può calcolare l'atteso.
  if (sourceErrors.some((e) => e.includes('mancante'))) fail(sourceErrors);

  const files = expectedFiles(manifest);
  const errors = [...sourceErrors, ...checkNames(files.keys()), ...checkSizes(files), ...checkMentions(files), ...checkReferences(files)];
  if (check) errors.push(...compareDisk(files));
  if (errors.length) fail(errors);

  if (!check) {
    fs.rmSync(OUT, { recursive: true, force: true });
    for (const [rel, data] of files) {
      fs.mkdirSync(path.dirname(path.join(OUT, rel)), { recursive: true });
      fs.writeFileSync(path.join(OUT, rel), data);
    }
  }
  const count = countComponents(files);
  const bytes = [...files].filter(([rel]) => !isImage(rel)).reduce((n, [, d]) => n + d.length, 0);
  console.log(`${check ? 'allineata' : 'generata'}: ${files.size} file, ${count.agents} agenti, ${count.skills} skill, ${count.commands} comandi, ${count.patterns} pattern, ${(bytes / 1024).toFixed(1)} KiB non immagine`);
}

main(process.argv.slice(2));
