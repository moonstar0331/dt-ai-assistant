// Turns stored hybrid interpretations into one-step plans with the map app's real resolver (read-only import).
// Usage: node tools/hybrid_plan_baseline.mjs --gold <v4 jsonl> --predictions <hybrid jsonl> --out <new jsonl>
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const resolver = path.resolve(root, '..', 'KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantTargets.ts');
const { createAssistantSession, parseInterpretation } = await import(pathToFileURL(resolver).href);

const args = Object.fromEntries(process.argv.slice(2).reduce((pairs, value, index, all) =>
  value.startsWith('--') ? [...pairs, [value.slice(2), all[index + 1]]] : pairs, []));
for (const key of ['gold', 'predictions', 'out']) if (!args[key]) { console.error(`missing --${key}`); process.exit(2); }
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
const replies = new Map(readJsonl(args.predictions).map((row) => [row.id, row]));
const lines = [];
for (const row of readJsonl(args.gold)) {
  const prediction = replies.get(row.id);
  const result = createAssistantSession(() => catalog).resolve(parseInterpretation(prediction.reply, row.text));
  let steps = [];
  if (result.status === 'ready') {
    const c = result.command;
    if (c.action === 'set_layer_visibility') steps = [{ tool: c.visible ? 'layer.show' : 'layer.hide', args: { layer: c.targetKey } }];
    else if (c.action === 'fly_to_layer') steps = [{ tool: 'layer.flyTo', args: { layer: c.targetKey } }];
    else if (c.action === 'select_basemap') steps = [{ tool: 'basemap.select', args: { basemap: c.targetKey } }];
    else if (c.action === 'open_service') steps = [{ tool: 'service.open', args: { service: c.targetKey } }];
    else if (c.action === 'set_asset_type') steps = [{ tool: 'asset.setFacilityType', args: { assetType: c.assetType } }];
  }
  lines.push(JSON.stringify({ id: row.id, appStatus: result.status, steps, latencyMs: prediction.latencyMs }));
}
writeFileSync(args.out, lines.join('\n') + '\n', { flag: 'wx' });
console.log(`${lines.length} rows`);
