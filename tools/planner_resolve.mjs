// Resolves a phrase-based planner output to catalog keys with the map app's real name lookup (read-only import).
// --mode plan: planner replies ({decision, steps[], candidates[]}) -> key plans.   --mode gold: v2 gold intent/target -> expected key step.
// Usage: node tools/planner_resolve.mjs --mode plan --gold <jsonl> --predictions <jsonl> --out <new jsonl>
//        node tools/planner_resolve.mjs --mode gold --gold <v2 jsonl> --out <new jsonl>
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const resolver = path.resolve(root, '..', 'KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantTargets.ts');
const { createAssistantSession, parseInterpretation, normalizeTargetName } = await import(pathToFileURL(resolver).href);

const args = Object.fromEntries(process.argv.slice(2).reduce((pairs, value, index, all) =>
  value.startsWith('--') ? [...pairs, [value.slice(2), all[index + 1]]] : pairs, []));
for (const key of ['mode', 'gold', 'out']) if (!args[key]) { console.error(`missing --${key}`); process.exit(2); }
if (args.mode === 'plan' && !args.predictions) { console.error('missing --predictions'); process.exit(2); }
if (existsSync(args.out)) { console.error(`${args.out}: refusing to overwrite`); process.exit(2); }

const fixture = JSON.parse(readFileSync(path.join(root, 'evaluation/legacy-intent/catalog-fixture.json'), 'utf8'));
const plural = { layer: 'layers', basemap: 'basemaps', service: 'services', asset: 'assets' };
const catalog = {};
for (const [kind, group] of Object.entries(plural)) {
  catalog[kind] = fixture.base[group].map((entry, index) => ({
    kind, key: entry.key, name: entry.name, names: entry.names, ...(entry.detail ? { detail: entry.detail } : {}),
    id: kind === 'basemap' ? index + 1 : entry.key,
  }));
}
const readJsonl = (file) => readFileSync(file, 'utf8').split('\n').filter((line) => line.trim()).map((line) => JSON.parse(line));
const INTENT = { 'layer.show': 'SHOW_LAYER', 'layer.hide': 'HIDE_LAYER', 'layer.flyTo': 'FLY_TO_LAYER', 'basemap.select': 'SELECT_BASEMAP', 'service.open': 'OPEN_SERVICE' };
const TOOL = { SHOW_LAYER: 'layer.show', HIDE_LAYER: 'layer.hide', FLY_TO_LAYER: 'layer.flyTo', SELECT_BASEMAP: 'basemap.select', OPEN_SERVICE: 'service.open' };
const ARG = { 'layer.show': 'layer', 'layer.hide': 'layer', 'layer.flyTo': 'layer', 'basemap.select': 'basemap', 'service.open': 'service' };

function lookup(intent, phrase) {
  const result = createAssistantSession(() => catalog).resolve({ intent, target: { kind: 'named', text: phrase } });
  if (result.status === 'ready') return { status: 'ready', key: result.target.key };
  return { status: result.status === 'choose' ? 'ambiguous' : 'unavailable', key: null };
}

function resolvePhrase(tool, phrase, text) {
  const intent = INTENT[tool];
  const interpretation = JSON.stringify({ intent, target: { kind: 'named', text: phrase } });
  if (parseInterpretation(interpretation, text)) return lookup(intent, phrase);
  // An Asset Analysis step the user did not spell out uses the fixed name; any other phrase must come from the message.
  if (tool === 'service.open' && normalizeTargetName(phrase) === 'asset analysis') return lookup(intent, phrase);
  return { status: 'notInMessage', key: null };
}

const lines = [];
if (args.mode === 'plan') {
  const replies = new Map(readJsonl(args.predictions).map((row) => [row.id, row]));
  for (const row of readJsonl(args.gold)) {
    let parsed = null;
    try { parsed = JSON.parse(replies.get(row.id).reply); } catch { /* invalid reply */ }
    if (!parsed || !Array.isArray(parsed.steps)) { lines.push(JSON.stringify({ id: row.id, decision: 'invalid', steps: [], candidates: [] })); continue; }
    const steps = parsed.steps.map((step) => {
      const [value] = Object.values(step.args ?? {});
      if (step.tool in INTENT) {
        const found = resolvePhrase(step.tool, String(value), row.text);
        return { tool: step.tool, args: { [ARG[step.tool]]: found.key }, phrase: value, status: found.status };
      }
      return { tool: step.tool, args: step.args, status: 'ready' };
    });
    lines.push(JSON.stringify({ id: row.id, decision: parsed.decision, steps, candidates: parsed.candidates ?? [] }));
  }
} else {
  for (const row of readJsonl(args.gold)) {
    const tool = TOOL[row.intent];
    const kind = row.target?.kind;
    if (row.intent === 'SET_ASSET_TYPE' && kind === 'named') {
      const result = createAssistantSession(() => catalog).resolve({ intent: 'SET_ASSET_TYPE', target: { kind: 'named', text: row.target.text } });
      lines.push(JSON.stringify({ id: row.id, expected: result.status === 'ready' ? { tool: 'asset.setFacilityType', args: { assetType: result.command.assetType } } : null, status: result.status }));
    } else if (tool && kind === 'named') {
      const found = lookup(row.intent, row.target.text);
      lines.push(JSON.stringify({ id: row.id, expected: found.status === 'ready' ? { tool, args: { [ARG[tool]]: found.key } } : null, status: found.status }));
    } else {
      lines.push(JSON.stringify({ id: row.id, expected: null, status: 'hold' }));
    }
  }
}
writeFileSync(args.out, lines.join('\n') + '\n', { flag: 'wx' });
console.log(`${lines.length} rows`);
