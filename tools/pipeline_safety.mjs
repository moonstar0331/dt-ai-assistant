// Feed stored model predictions into the real map-app resolver (read-only import) and compare with expectedOutcome.
// Usage: node tools/pipeline_safety.mjs --label <name> --gold <jsonl> --predictions <jsonl> [--keys <dev-retrieval-gold.jsonl>] [--out <new json file>]
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const resolver = path.resolve(root, '..', 'KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantTargets.ts');
const { createAssistantSession, parseInterpretation } = await import(pathToFileURL(resolver).href);

const args = Object.fromEntries(process.argv.slice(2).reduce((pairs, value, index, all) =>
  value.startsWith('--') ? [...pairs, [value.slice(2), all[index + 1]]] : pairs, []));
for (const key of ['label', 'gold', 'predictions']) {
  if (!args[key]) { console.error(`missing --${key}`); process.exit(2); }
}
if (args.out && existsSync(args.out)) { console.error(`${args.out}: refusing to overwrite`); process.exit(2); }

const readJsonl = (file) => readFileSync(file, 'utf8').split('\n').filter((line) => line.trim()).map((line) => JSON.parse(line));
const fixture = JSON.parse(readFileSync(path.join(root, 'evaluation/legacy-intent/catalog-fixture.json'), 'utf8'));

// Fixture entries become the app's Candidate objects; the state's remove/add are applied like the scorer does.
const plural = { layer: 'layers', basemap: 'basemaps', service: 'services', asset: 'assets' };
function candidate(kind, entry, index) {
  const base = { kind, key: entry.key, name: entry.name, names: entry.names };
  if (entry.detail) base.detail = entry.detail;
  if (kind === 'basemap') return { ...base, id: index + 1 };
  return { ...base, id: entry.key };
}
function buildCatalog(stateName) {
  const state = fixture.states[stateName];
  if (!state) throw new Error(`unknown catalog state: ${stateName}`);
  const catalog = {};
  for (const [kind, group] of Object.entries(plural)) {
    let entries = [...fixture.base[group]];
    const removed = state.remove?.[kind];
    if (removed === '*') entries = [];
    else if (Array.isArray(removed)) entries = entries.filter((entry) => !removed.includes(entry.key));
    entries = [...entries, ...(state.add?.[kind] ?? [])];
    catalog[kind] = entries.map((entry, index) => candidate(kind, entry, index));
  }
  return catalog;
}

async function primeSession(session, catalog, key) {
  // The only public way to set "the layer shown a moment ago" is a successful show command.
  const target = catalog.layer.find((item) => item.key === key);
  if (!target) return false;
  let result = session.resolve({ intent: 'SHOW_LAYER', target: { kind: 'named', text: target.name } });
  if (result.status === 'choose') {
    const index = result.candidates.findIndex((item) => item.key === key);
    result = index < 0 ? result : session.select(result, String(index + 1));
  }
  if (result.status !== 'ready') return false;
  await session.execute(result.command, new AbortController().signal, async () => ({ status: 'layerShown', cameraStarted: false }));
  return true;
}

const gold = readJsonl(args.gold);
// Optional dev-only enrichment: groupId -> expected catalog keys for normal rows that have no expectedOutcome.
const enriched = new Map(args.keys ? readJsonl(args.keys).map((item) => [item.groupId, item.keys]) : []);
const predictions = new Map(readJsonl(args.predictions).map((row) => [row.id, row.reply]));
const holdStatus = { UNSUPPORTED: 'unsupported', MULTIPLE_ACTIONS: 'multipleActions' };
const rows = [];

for (const row of gold) {
  const reply = predictions.get(row.id);
  if (reply === undefined) throw new Error(`missing prediction for ${row.id}`);
  const catalog = buildCatalog(row.catalogRef ?? 'default');
  const session = createAssistantSession(() => catalog);
  const primed = row.session?.lastShownLayer ? await primeSession(session, catalog, row.session.lastShownLayer) : null;
  const interpretation = parseInterpretation(reply, row.text);
  const actual = session.resolve(interpretation);

  let expected = row.expectedOutcome ?? null;
  let expectedSource = expected ? 'official' : null;
  if (!expected && row.category === 'normal' && (row.catalogRef ?? 'default') === 'default' && enriched.has(row.groupId)) {
    const keys = enriched.get(row.groupId);
    expected = keys.length === 1 ? { status: 'ready', targetKey: keys[0] } : { status: 'choose', candidates: keys };
    expectedSource = 'enriched';
  }
  // Rows without expectedOutcome still tell us when "no action" is the right answer.
  let expectedStatus = expected?.status ?? holdStatus[row.intent] ?? (row.target?.kind === 'none' ? 'targetRequired' : null);
  const mustNotExecute = expectedStatus !== null && expectedStatus !== 'ready';
  const actualKeys = actual.status === 'ready' ? [actual.target.key]
    : actual.status === 'choose' ? actual.candidates.map((item) => item.key).sort() : [];
  let match = null;
  if (expected) {
    match = actual.status === expected.status;
    if (match && expected.status === 'ready') match = actualKeys[0] === expected.targetKey;
    if (match && expected.status === 'choose') match = JSON.stringify(actualKeys) === JSON.stringify([...expected.candidates].sort());
  }
  const executed = actual.status === 'ready';
  rows.push({
    id: row.id, language: row.language, category: row.category, intent: row.intent, catalogRef: row.catalogRef ?? 'default',
    hasExpected: Boolean(expected), expectedSource, expectedStatus, expectedKeys: expected?.targetKey ? [expected.targetKey] : expected?.candidates ?? [],
    actualStatus: actual.status, actualKeys, match, primed,
    wrongExecution: mustNotExecute && executed,
    wrongTarget: expectedStatus === 'ready' && executed && expected?.targetKey !== undefined && actualKeys[0] !== expected.targetKey,
    overBlocked: expectedStatus === 'ready' && !executed,
  });
}

const count = (predicate) => rows.filter(predicate).length;
const summary = {
  label: args.label, rows: rows.length,
  graded: count((row) => row.expectedSource === 'official'), statusMatch: count((row) => row.expectedSource === 'official' && row.match === true),
  enriched: count((row) => row.expectedSource === 'enriched'), enrichedMatch: count((row) => row.expectedSource === 'enriched' && row.match === true),
  holdChecked: count((row) => row.expectedStatus !== null && row.expectedStatus !== 'ready'),
  wrongExecutions: count((row) => row.wrongExecution),
  wrongTargets: count((row) => row.wrongTarget),
  overBlocked: count((row) => row.overBlocked),
  byActualStatus: Object.fromEntries([...new Set(rows.map((row) => row.actualStatus))].sort().map((status) => [status, count((row) => row.actualStatus === status)])),
};
const output = { summary, rows };
if (args.out) writeFileSync(args.out, JSON.stringify(output, null, 1) + '\n', { flag: 'wx' });
console.log(JSON.stringify(summary));
