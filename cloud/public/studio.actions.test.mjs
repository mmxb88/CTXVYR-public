// Exercise browser event handlers against the actual public Worker and Python core.
// No network, provider API, real clipboard, storage or user files are accessed.
import assert from 'node:assert/strict';
import test from 'node:test';
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import app from './public.mjs';

const source = readFileSync(new URL('studio.js', import.meta.url), 'utf8');
class Element {
 value = ''; files = []; children = []; style = {}; isConnected = true;
 append(el) { this.children.push(el); }
 replaceChildren() { this.children = []; }
 setAttribute() {}
 focus() { this.focused = true; }
 scrollIntoView() {}
 select() { this.selected = true; }
 click() { this.clicked = true; }
 querySelector(tag) { return this.children.find(el => el.tag === tag); }
}
const allow = async () => ({success: true});
const env = {RATE: {limit: allow}, COMPUTE_LIMIT: {limit: allow}, NATIVE_CONTEXT: {getByName: () => ({fetch: async (_, req) => Response.json(JSON.parse(execFileSync('python3', ['-c', 'import sys,json;from core import compute;print(json.dumps(compute(json.load(sys.stdin))))'], {cwd: new URL('../native/', import.meta.url), input: req.body})))})}};
function harness(location) {
 const nodes = {}, calls = [], downloads = [], copied = [];
 const el = id => nodes[id] ??= new Element();
 for (const [id, value] of Object.entries({project: 'Atlas', goal: 'Launch a website', rules: 'No paid services\nFrench and English', notes: 'Try blue\nTry blue', task: 'Prepare the next task with a checklist.', model: 'custom', tokens: '1000', cash: '1', rate: '2', reserve: '0', volume: '100'})) el(id).value = value;
 const document = {documentElement: {}, getElementById: el, querySelectorAll: () => [], createElement: tag => Object.assign(new Element(), {tag})};
 const navigator = {language: 'en-CA', clipboard: {writeText: async value => copied.push(value)}};
 let accept = true, intercept;
 const fetch = async (path, options) => {
  const request = JSON.parse(options.body); calls.push({path, options, request});
  if (intercept) { const result = await intercept(request, options); if (result !== undefined) return result; }
  return app.fetch(new Request('https://example.org' + path, options), env);
 };
 // Download timers do not need wall-clock waiting; request deadlines are cleared.
 const context = {document, navigator, fetch, location, URLSearchParams, TextEncoder, AbortController, innerWidth: 400, Blob,
  URL: {createObjectURL: blob => {downloads.push(blob); return 'blob:fixture';}, revokeObjectURL() {}},
  confirm: () => accept, setTimeout: () => 1, clearTimeout() {}};
 const helpers = runInNewContext(source + '\n({projectFromForm,validateProject,applyProject,validateResult,render,getState:()=>state})', context);
 return {el, calls, downloads, copied, navigator, helpers,
  submit: () => el('form').onsubmit({preventDefault() {}}),
  button: label => el('tools').children.find(b => b.textContent === label),
  intercept: fn => {intercept = fn;}, confirm: value => {accept = value;},
  async import(text, size = new TextEncoder().encode(text).length) { el('project-file').files = [{size, text: async () => text}]; await el('project-file').onchange(); }
 };
}

test('Studio uses the v2 result verbatim, counts once, retains mandatory task and constraints', async () => {
 const h = harness(); await h.submit();
 assert.deepEqual(h.calls.map(c => c.path), ['/v2/mcp', '/v2/mcp', '/v2/mcp']);
 const {y} = h.helpers.getState();
 assert.equal(h.calls.at(-1).request.params.arguments.task, h.el('task').value);
 assert.equal(h.calls.at(-1).request.params.arguments.budget_bytes, undefined);
 assert.ok(h.calls.every(c => c.options.credentials === 'omit'));
 await h.button('Copy for AI').onclick(); assert.equal(h.copied.at(-1), y.prompt);
 assert.ok(y.prompt.startsWith('Prepare the next task with a checklist.'));
 assert.ok(y.prompt.includes('No paid services'));
 assert.equal(h.el('summary').textContent, `Estimate · ${y.input_tokens} / ${y.effective_tokens} tokens`);
 h.helpers.render(); assert.match(h.el('stats').textContent, /Calculations · 1/);
 h.el('clear').onclick(); h.helpers.render(); assert.match(h.el('stats').textContent, /Calculations · 0/);
 h.navigator.clipboard = undefined; await h.button('Copy for AI').onclick();
 const field = h.el('result').querySelector('textarea'); assert.ok(field.selected && field.readOnly); assert.equal(field.value, y.prompt);
});

test('token and USD refusals withhold the prompt and never raise limits', async () => {
 const h = harness(); h.el('tokens').value = '1'; await h.submit();
 assert.equal(h.helpers.getState().y.error, 'critical_budget_exceeded');
 assert.equal(h.button('Copy for AI'), undefined); assert.equal(h.el('tokens').value, '1');
 assert.match(h.el('stats').textContent, /Calculations · 0/);
 h.el('tokens').value = '1000'; h.el('cash').value = '0'; await h.submit();
 assert.equal(h.helpers.getState().y.error, 'critical_budget_exceeded'); assert.equal(h.el('cash').value, '0');
});

test('export/import preserves omitted and duplicate notes, task and budgets without a network call', async () => {
 const h = harness(); await h.submit(); const full = h.helpers.getState().y;
 h.el('tokens').value = String(full.input_tokens - 1); await h.submit();
 assert.equal(h.helpers.getState().y.omitted_notes.length, 1);
 h.el('export-project').onclick();
 const text = await h.downloads.at(-1).text(), p = JSON.parse(text);
 assert.deepEqual(p.inputs.notes, ['Try blue', 'Try blue']);
 assert.equal(p.inputs.task, 'Prepare the next task with a checklist.');
 h.el('notes').value = 'replacement'; const before = h.calls.length;
 await h.import(text); assert.equal(h.calls.length, before); assert.equal(h.el('tools').children.length, 0);
 assert.equal(JSON.stringify(h.helpers.projectFromForm()), JSON.stringify(p));
 assert.match(h.el('file-status').textContent, /Project loaded/);
});

test('invalid, foreign, oversized and line-splitting project files preserve existing inputs', async () => {
 const h = harness(), p = JSON.parse(JSON.stringify(h.helpers.projectFromForm()));
 for (const bad of [null, {}, {...p, schema: 'foreign'}, {...p, extra: true}, {...p, inputs: {...p.inputs, notes: ['one\ntwo']}}, {...p, inputs: {...p.inputs, objective: '\ud800'}}, {...p, budget: {...p.budget, model: 'constructor'}}, {...p, budget: {...p.budget, max_usd: 1e-10}}, {...p, budget: {...p.budget, reserve_tokens: -1}}, {...p, requests_per_month: 1.5}]) {
  const before = JSON.stringify(h.helpers.projectFromForm()); await h.import(JSON.stringify(bad));
  assert.equal(JSON.stringify(h.helpers.projectFromForm()), before); assert.match(h.el('file-status').textContent, /Invalid or oversized/);
 }
 await h.import('{broken'); await h.import(JSON.stringify(p), 131073);
 assert.equal(h.calls.length, 0);
 h.confirm(false); await h.import(JSON.stringify({...p, inputs: {...p.inputs, project: 'Replacement'}}));
 assert.equal(h.el('project').value, 'Atlas');
});

test('an edit during file reading and a newer import prevent stale replacement', async () => {
 const h = harness(), text = JSON.stringify(h.helpers.projectFromForm()); let release;
 h.el('project-file').files = [{size: text.length, text: () => new Promise(resolve => {release = resolve;})}];
 const pending = h.el('project-file').onchange(); h.el('project').value = 'Edited'; h.el('form').oninput();
 release(text); await pending; assert.equal(h.el('project').value, 'Edited');
 assert.match(h.el('file-status').textContent, /Load cancelled/);
 h.el('project-file').files = [{size: text.length, text: () => new Promise(resolve => {release = resolve;})}];
 const old = h.el('project-file').onchange();
 await h.import(text.replace('Atlas', 'Newest')); release(text); await old;
 assert.equal(h.el('project').value, 'Newest');
});

test('editing a submitted project aborts its request and ignores a late result', async () => {
 const h = harness(); let release, reached;
 const started = new Promise(resolve => {reached = resolve;});
 h.intercept(async request => { if (request.method === 'tools/call') {reached(); await new Promise(resolve => {release = resolve;});} });
 const pending = h.submit(); await started;
 const signal = h.calls.at(-1).options.signal; h.el('goal').value = 'New goal'; h.el('form').oninput();
 assert.equal(signal.aborted, true); release(); await pending;
 assert.equal(h.helpers.getState(), null); assert.equal(h.el('tools').children.length, 0);
 assert.match(h.el('stats').textContent, /Calculations · 0/);
});

test('invalid server results and rate limits are visible with no clipboard action', async () => {
 const h = harness(); await h.submit(); const p = h.helpers.getState().project, valid = h.helpers.getState().y;
 for (const change of [{input_tokens: Infinity}, {input_usd: 2}, {prompt: 'missing requirements'}, {omitted_notes: [{index: 0, reason: 'unknown'}]}, {omitted_notes: [{index: 0, reason: 'estimated_budget'}, {index: 0, reason: 'estimated_budget'}]}]) {
  assert.throws(() => h.helpers.validateResult({...valid, ...change}, p));
 }
 h.intercept(() => new Response('', {status: 429})); await h.submit();
 assert.match(h.el('summary').textContent, /Rate limit reached/); assert.equal(h.button('Copy for AI'), undefined);
});

test('French task, non-Latin values, numeric note order and reserve use API results', async () => {
 const h = harness(); h.el('lang').onclick(); h.el('resume').onclick();
 h.el('goal').value = 'Préparer الموقع 🎯'; h.el('notes').value = Array.from({length: 12}, (_, i) => 'note-' + i + '!').join('\n');
 h.el('reserve').value = '10'; await h.submit();
 const {y} = h.helpers.getState(); assert.equal(y.language, 'fr'); assert.equal(y.reserve_tokens, 10);
 assert.ok(y.prompt.indexOf('note-9!') < y.prompt.indexOf('note-10!'));
 assert.ok(y.prompt.includes('Préparer الموقع 🎯'));
 assert.ok(h.button('Copier pour une IA'));
});

test('resume entry prefills the handoff without network requests and honors English',async()=>{
 const h=harness({pathname:'/resume',search:'?lang=en'});
 assert.match(h.el('task').value,/Prepare a project handoff/);assert.equal(h.calls.length,0);
 await h.submit();assert.ok(h.helpers.getState().y.prompt.startsWith(h.el('task').value));
});
