#!/usr/bin/env node
// Hook SessionStart di Memoteca: standard per contesto.
//
// Guarda la cartella di lavoro (`cwd` del JSON letto da stdin, altrimenti
// CLAUDE_PROJECT_DIR, altrimenti process.cwd()) fino a profondità 2 e inietta
// come additionalContext SOLO le schede di standards/*.md che hanno almeno un
// marcatore presente. Le regole stanno nel frontmatter di ogni scheda
// (`quando:`), non nel codice. Sintassi dei marcatori: standards/README.md.
//
// Solo controlli di esistenza file (più la lettura dei primi 100 KB di un file
// per i marcatori `contains:`): niente rete, niente git, tetto di 40 readdir
// e 150 ms di scansione. Mai un errore che blocchi l'avvio: se qualcosa va
// storto esce 0 senza output.
//
// In più, controllo leggero della configurazione di Memoteca: se wiki/KB non sono
// impostate (LLM_WIKI_PATH, KB_PATH) o se il CLAUDE.md globale non ha il blocco di
// orchestrazione (marcatore scritto da /memoteca:kb-init), aggiunge un avviso al
// contesto. Le variabili si cercano prima nell'ambiente del processo, poi nella
// chiave `env` di settings.json (di questo si legge solo il nome delle chiavi,
// mai si stampa). Niente da configurare: nessun output in più.
//
// Schede proprie: MEMOTECA_STANDARDS_DIR = cartella con schede nello stesso
// formato. Una scheda con lo stesso `id` di una del plugin la sostituisce.

import { closeSync, existsSync, openSync, readdirSync, readFileSync, readSync, statSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';

const SCAN_MAX_READDIR = 40;
const SCAN_BUDGET_MS = 150;
const STDIN_TIMEOUT_MS = 300;
const CONTAINS_MAX_BYTES = 100 * 1024;
const OUTPUT_BUDGET = 8000;
const SKIP_DIRS = new Set([
  'node_modules', 'vendor', 'build', 'dist', 'Pods', 'venv', '__pycache__', 'target', 'coverage', 'storage',
]);
const TITLE = '## Standard del progetto';
const ORCH_MARKER = '<!-- memoteca:orchestrazione:inizio -->';
const SETUP_TITLE = '## Memoteca: configurazione incompleta';

main().catch(() => { process.exitCode = 0; });

async function main() {
  try {
    const input = await readHookInput(STDIN_TIMEOUT_MS);
    const entries = findStandards(resolveWorkDir(input));
    const text = [formatSetupNotice(checkSetup()), format(entries)].filter(Boolean).join('\n\n');
    if (text) {
      process.stdout.write(JSON.stringify({
        hookSpecificOutput: { hookEventName: 'SessionStart', additionalContext: text },
      }) + '\n');
    }
  } catch {
    // Un hook che esplode non deve mai impedire l'avvio della sessione.
  }
  // Niente process.exit() dopo write: con stdout su pipe potrebbe troncare l'output.
  // Lo stdin è già distrutto dal timeout di readHookInput, quindi il processo termina da solo.
  process.exitCode = 0;
}

/** JSON di input dello hook da stdin. Oggetto vuoto se assente, scaduto o illeggibile. */
function readHookInput(timeoutMs) {
  return new Promise((resolve) => {
    try {
      if (process.stdin.isTTY) return resolve({});
      let raw = '';
      let done = false;
      let timer = null;
      const finish = () => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        let value = {};
        try {
          const parsed = JSON.parse(raw);
          if (parsed && typeof parsed === 'object') value = parsed;
        } catch {
          value = {};
        }
        try {
          process.stdin.destroy();
        } catch {
          // niente da fare
        }
        resolve(value);
      };
      timer = setTimeout(finish, timeoutMs);
      process.stdin.setEncoding('utf8');
      process.stdin.on('data', (chunk) => { raw += chunk; });
      process.stdin.on('end', finish);
      process.stdin.on('error', finish);
    } catch {
      resolve({});
    }
  });
}

function resolveWorkDir(input) {
  if (typeof input.cwd === 'string' && input.cwd) return input.cwd;
  if (process.env.CLAUDE_PROJECT_DIR) return process.env.CLAUDE_PROJECT_DIR;
  try {
    return process.cwd();
  } catch {
    return null;
  }
}

/** [{dir, files, dirs}] per la cartella di lavoro e le sottocartelle fino a profondità 2.
 * Salta cartelle nascoste e pesanti; cartelle con errore (permesso negato) si saltano. */
function scanWorkDir(workDir) {
  const scanned = [];
  if (!workDir) return scanned;
  const queue = [{ dir: workDir, depth: 0 }];
  let reads = 0;
  const startedAt = Date.now();
  while (queue.length > 0 && reads < SCAN_MAX_READDIR) {
    if (Date.now() - startedAt > SCAN_BUDGET_MS) break;
    const { dir, depth } = queue.shift();
    reads += 1;
    let entries;
    try {
      entries = readdirSync(dir, { withFileTypes: true });
    } catch {
      continue;
    }
    const files = new Set();
    const dirs = new Set();
    for (const e of entries) {
      if (e.isDirectory()) {
        dirs.add(e.name);
        if (depth < 2 && !e.name.startsWith('.') && !SKIP_DIRS.has(e.name)) {
          queue.push({ dir: path.join(dir, e.name), depth: depth + 1 });
        }
      } else {
        files.add(e.name);
      }
    }
    scanned.push({ dir, files, dirs });
  }
  return scanned;
}

function globToRegExp(glob) {
  const parts = glob.split('*').map((p) => p.replace(/[.+?^${}()|[\]\\]/g, '\\$&'));
  return new RegExp('^' + parts.join('[^/]*') + '$', 'i');
}

function readHead(file, maxBytes) {
  const fd = openSync(file, 'r');
  try {
    const buf = Buffer.alloc(maxBytes);
    const n = readSync(fd, buf, 0, maxBytes, 0);
    return buf.toString('utf8', 0, n);
  } finally {
    closeSync(fd);
  }
}

/** true se il marcatore (file:NOME | dir:NOME | contains:FILE:REGEX) è presente. */
function markerMatches(marker, scanned) {
  const m = /^(file|dir|contains):(.*)$/.exec(marker.trim());
  if (!m) return false;
  const [, kind, rest] = m;
  try {
    if (kind === 'dir') return scanned.some((s) => s.dirs.has(rest));
    if (kind === 'file') {
      const re = globToRegExp(rest);
      return scanned.some((s) => [...s.files].some((f) => re.test(f)));
    }
    const sep = rest.indexOf(':');
    if (sep < 1) return false;
    const fileName = rest.slice(0, sep);
    const re = new RegExp(rest.slice(sep + 1), 'i');
    for (const s of scanned) {
      if (!s.files.has(fileName)) continue;
      if (re.test(readHead(path.join(s.dir, fileName), CONTAINS_MAX_BYTES))) return true;
    }
  } catch {
    // marcatore malformato o file illeggibile: non corrisponde.
  }
  return false;
}

/** Scheda standard: { id, markers, body } oppure null se non valida. */
function parseStandard(text) {
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  if (lines[0] !== '---') return null;
  const close = lines.indexOf('---', 1);
  if (close < 0) return null;
  const markers = [];
  let id = null;
  let inQuando = false;
  for (const line of lines.slice(1, close)) {
    const idMatch = /^id:\s*(.+)$/.exec(line);
    if (idMatch) id = idMatch[1].trim();
    if (/^quando:\s*$/.test(line)) {
      inQuando = true;
      continue;
    }
    const item = /^\s+-\s+(.+)$/.exec(line);
    if (inQuando && item) markers.push(item[1].trim());
    else if (!/^\s/.test(line)) inQuando = false;
  }
  const body = lines.slice(close + 1).join('\n').trim();
  if (!id || markers.length === 0 || !body) return null;
  return { id, markers, body };
}

/** Schede della cartella `dir` come Map id -> scheda. Mai un'eccezione. */
function loadCards(dir) {
  const cards = new Map();
  try {
    if (!dir || !existsSync(dir)) return cards;
    for (const name of readdirSync(dir).sort()) {
      if (!name.endsWith('.md') || name.toLowerCase() === 'readme.md') continue;
      try {
        const std = parseStandard(readFileSync(path.join(dir, name), 'utf8'));
        if (std) cards.set(std.id, std);
      } catch {
        // scheda illeggibile: saltata
      }
    }
  } catch {
    // cartella illeggibile
  }
  return cards;
}

/** Schede ({ id, body }) pertinenti alla cartella di lavoro, in ordine di id. */
function findStandards(workDir) {
  try {
    const scriptDir = path.dirname(fileURLToPath(import.meta.url));
    const cards = loadCards(path.join(scriptDir, '..', 'standards'));
    for (const [id, card] of loadCards(process.env.MEMOTECA_STANDARDS_DIR)) cards.set(id, card);
    if (cards.size === 0) return [];
    const scanned = scanWorkDir(workDir);
    if (scanned.length === 0) return [];
    return [...cards.values()]
      .filter((c) => c.markers.some((mk) => markerMatches(mk, scanned)))
      .sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0))
      .map((c) => ({ id: c.id, body: c.body }));
  } catch {
    return [];
  }
}

/** Titolo + schede intere finché c'è spazio; le escluse si nominano. */
function format(entries) {
  if (!entries || entries.length === 0) return '';
  const fit = [];
  const excluded = [];
  let room = OUTPUT_BUDGET - TITLE.length - 200;
  for (const e of entries) {
    if (e.body.length + 1 <= room) {
      fit.push(e);
      room -= e.body.length + 1;
    } else {
      excluded.push(e.id);
    }
  }
  const out = [TITLE, ...fit.map((e) => e.body)];
  if (excluded.length > 0) out.push(`[standard esclusi per spazio: ${excluded.join(', ')}; vedi standards/]`);
  return out.join('\n');
}

/** Cartella di configurazione di Claude Code. */
function configDir() {
  return process.env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), '.claude');
}

function isDirectory(p) {
  try {
    return statSync(p).isDirectory();
  } catch {
    return false;
  }
}

/** Chiave `env` di settings.json come oggetto; vuoto se manca, illeggibile o non valido. */
function readSettingsEnv(dir) {
  try {
    const parsed = JSON.parse(readFileSync(path.join(dir, 'settings.json'), 'utf8'));
    return parsed && typeof parsed.env === 'object' && parsed.env ? parsed.env : {};
  } catch {
    return {};
  }
}

/** Percorso con `~`, `$HOME/` e `%USERPROFILE%\\` iniziali espansi; null se il valore non è una stringa non vuota. */
function expandHome(value) {
  if (typeof value !== 'string' || !value.trim()) return null;
  const v = value.trim();
  const m = /^(?:~|\$HOME|\$\{HOME\}|%USERPROFILE%)(?:[\\/](.*))?$/i.exec(v);
  if (!m) return v;
  return m[1] ? path.join(os.homedir(), m[1]) : os.homedir();
}

/** Wiki e KB: ogni variabile vale se punta a una cartella esistente, nell'ambiente del
 * processo oppure in settings.json (si prova anche il secondo valore se il primo non va). */
function wikiKbConfigured(settingsEnv) {
  return ['LLM_WIKI_PATH', 'KB_PATH'].every((name) =>
    [process.env[name], settingsEnv[name]].some((raw) => {
      const value = expandHome(raw);
      return value !== null && isDirectory(value);
    }));
}

/** true se il CLAUDE.md contiene il marcatore, anche in un file importato con una riga
 * `@percorso` di primo livello (nessuna ricorsione oltre il primo livello). */
function hasOrchestrationMarker(claudeMdPath) {
  let text;
  try {
    text = readFileSync(claudeMdPath, 'utf8');
  } catch {
    return false;
  }
  if (text.includes(ORCH_MARKER)) return true;
  const baseDir = path.dirname(claudeMdPath);
  for (const line of text.split(/\r?\n/)) {
    const m = /^@(\S+)/.exec(line.trim());
    if (!m) continue;
    try {
      const target = path.resolve(baseDir, expandHome(m[1]));
      if (!statSync(target).isFile()) continue;
      if (readFileSync(target, 'utf8').includes(ORCH_MARKER)) return true;
    } catch {
      // import mancante o illeggibile: si ignora
    }
  }
  return false;
}

/** Elenco di ciò che manca: 'wiki/KB' e/o 'orchestrazione'. Mai un'eccezione. */
function checkSetup() {
  const missing = [];
  if (process.env.MEMOTECA_NO_SETUP_NOTICE === '1') return missing;
  try {
    if (!wikiKbConfigured(readSettingsEnv(configDir()))) missing.push('wiki/KB');
  } catch {
    // controllo non riuscito: non si segnala niente
  }
  try {
    if (!hasOrchestrationMarker(path.join(configDir(), 'CLAUDE.md'))) {
      missing.push('orchestrazione nel CLAUDE.md globale');
    }
  } catch {
    // niente
  }
  return missing;
}

function formatSetupNotice(missing) {
  if (!missing || missing.length === 0) return '';
  return [
    SETUP_TITLE,
    `Memoteca è installata ma non configurata (manca: ${missing.join(', ')}). ` +
      "All'inizio della conversazione di' all'utente di lanciare /memoteca:kb-init: " +
      'prepara wiki e KB e aggiunge le regole di orchestrazione al CLAUDE.md globale.',
  ].join('\n');
}
