// Runs the map app's plan runner and app adapter (read-only import) against a v4 evaluation file with a fake app
// that follows environment fields of evaluation/map-planner/SCHEMA.md. It checks the executor's control flow, not a model.
// Usage: node tools/plan_executor_check.mjs --gold evaluation/map-planner/validation-p4.jsonl
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const chat = path.resolve(root, '..', 'KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat');
const { runPlan } = await import(pathToFileURL(path.join(chat, 'assistantPlan.ts')).href);
const { createPlanApp } = await import(pathToFileURL(path.join(chat, 'assistantPlanApp.ts')).href);

const args = Object.fromEntries(process.argv.slice(2).reduce((pairs, value, index, all) =>
  value.startsWith('--') ? [...pairs, [value.slice(2), all[index + 1]]] : pairs, []));
if (!args.gold) { console.error('missing --gold'); process.exit(2); }

const fixture = JSON.parse(readFileSync(path.join(root, 'evaluation/legacy-intent/catalog-fixture.json'), 'utf8'));
const plural = { layer: 'layers', basemap: 'basemaps', service: 'services', asset: 'assets' };
function buildCatalog(stateName) {
  const state = fixture.states[stateName];
  const catalog = {};
  for (const [kind, group] of Object.entries(plural)) {
    let entries = [...fixture.base[group]];
    const removed = state.remove?.[kind];
    if (removed === '*') entries = [];
    else if (Array.isArray(removed)) entries = entries.filter((entry) => !removed.includes(entry.key));
    catalog[kind] = [...entries, ...(state.add?.[kind] ?? [])].map((entry) => ({ kind, id: entry.key, key: entry.key, name: entry.name, names: entry.names }));
  }
  return catalog;
}

const defaults = { catalogRef: 'default', assetServiceOpen: false, selectedCity: null, userCityScope: null, cityLoad: 'ok', sessionChangeAfterStep: null };

function fakeApp(env) {
  const catalog = buildCatalog(env.catalogRef);
  const state = { assetServiceOpen: env.assetServiceOpen, selectedCity: env.selectedCity, facilityType: null };
  let version = 1;
  let finished = 0;
  const finishOperation = () => {
    finished += 1;
    if (env.sessionChangeAfterStep === finished) version += 1;
  };
  const deps = {
    sessionVersion: () => version,
    readCatalog: () => catalog,
    applyCommand: (command) => {
      finishOperation();
      if (command.action === 'set_layer_visibility') return { status: command.visible ? 'layerShown' : 'layerHidden' };
      if (command.action === 'fly_to_layer') return { status: 'cameraStarted' };
      return { status: 'basemapSelected' };
    },
    openService: (key) => {
      if (key === 'S1') state.assetServiceOpen = true;
      finishOperation();
      return 'serviceRequested';
    },
    isAssetAnalysisService: (key) => key === 'S1',
    waitForAssetAnalysisReady: async () => true,
    selectCity: async (code) => {
      if (!state.assetServiceOpen) return 'assetServiceClosed';
      if (env.userCityScope === 'none' || (env.userCityScope && env.userCityScope !== code)) return 'notPermitted';
      if (env.cityLoad === 'fail') return 'failed';
      state.selectedCity = code;
      finishOperation();
      return 'applied';
    },
    setFacilityType: (type) => {
      if (!state.assetServiceOpen || !state.selectedCity) return { status: 'assetServiceLoading' };
      state.facilityType = type;
      finishOperation();
      return { status: 'assetTypeApplied' };
    },
  };
  return { app: createPlanApp(deps), state };
}

const rows = readFileSync(args.gold, 'utf8').split('\n').filter((line) => line.trim()).map((line) => JSON.parse(line));
const groups = new Map();
for (const row of rows) if (row.language === 'ko') groups.set(row.groupId, row);

let checked = 0;
const skipped = [];
const failures = [];
for (const [groupId, row] of groups) {
  const plan = row.expectedPlan;
  if (!plan.length) { skipped.push(groupId); continue; } // askUser / refused / noAction are planner decisions
  const env = { ...defaults, ...row.environment };
  const { app, state } = fakeApp(env);
  const outcome = await runPlan(plan, app, { stepTimeoutMs: 1000 });
  const expected = row.expectedOutcome;
  const problems = [];
  if (outcome.status !== expected.status) problems.push(`status ${outcome.status} != ${expected.status}`);
  if (expected.status === 'stopped') {
    if (outcome.stoppedAtStep !== expected.stoppedAtStep) problems.push(`stoppedAtStep ${outcome.stoppedAtStep} != ${expected.stoppedAtStep}`);
    if (outcome.reason !== expected.reason) problems.push(`reason ${outcome.reason} != ${expected.reason}`);
  }
  if (expected.finalState && JSON.stringify(state) !== JSON.stringify(expected.finalState)) {
    problems.push(`finalState ${JSON.stringify(state)} != ${JSON.stringify(expected.finalState)}`);
  }
  checked += 1;
  if (problems.length) failures.push(`${groupId}: ${problems.join('; ')}`);
}
console.log(`groups ${groups.size}, executor-checked ${checked}, planner-level (no plan) ${skipped.length}, failures ${failures.length}`);
for (const line of failures) console.log('FAIL', line);
process.exit(failures.length ? 1 : 0);
