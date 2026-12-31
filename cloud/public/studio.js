'use strict';
const $ = id => document.getElementById(id);
const dict = {
 title: ['Préparer la prochaine étape de votre projet', 'Prepare your project’s next step'],
 intro: ['Transmettez à votre IA une tâche précise, vos contraintes et les notes qui tiennent dans votre budget.', 'Give your AI a specific task, your constraints and the notes that fit your budget.'],
 safe: ['Service public. Utilisez uniquement des informations non sensibles. Aucun projet n’est conservé entre les demandes.', 'Public service. Use non-sensitive information only. Projects are not retained between requests.'],
 privacy: ['Confidentialité', 'Privacy'], input: ['Votre projet', 'Your project'], example: ['Charger un exemple', 'Load example'],
 project: ['Nom', 'Name'], goal: ['Objectif du projet', 'Project objective'], rules: ['Contraintes obligatoires', 'Required constraints'], notes: ['Notes facultatives', 'Optional notes'],
 task: ['Ce que vous voulez demander à l’IA', 'What you want to ask the AI'], taskHint: ['Facultatif. Sans tâche, le contexte demande un plan en trois étapes.', 'Optional. Without a task, the prompt asks for a three-step plan.'],
 resume: ['Préparer une reprise', 'Prepare a handoff'], blockers: ['Examiner les blocages', 'Review blockers'],
 resumeTask: ['Prépare une reprise du projet : rappelle l’objectif et les contraintes, distingue les faits déclarés des points à vérifier et propose la prochaine étape réalisable.', 'Prepare a project handoff: restate the objective and constraints, distinguish reported facts from points to verify, and suggest the next feasible step.'],
 blockersTask: ['Repère les blocages décrits dans ces notes, les informations manquantes et les questions à résoudre avant la prochaine étape. Ne suppose pas qu’un travail annoncé est terminé.', 'Identify blockers described in these notes, missing information and questions to resolve before the next step. Do not assume that reported work is complete.'],
 limits: ['Une entrée par ligne. Maximum de 12 par liste et de 1 024 caractères par entrée.', 'One item per line. Up to 12 per list and 1,024 characters per item.'],
 plan: ['Budget par demande', 'Per-request budget'], model: ['Modèle de référence', 'Reference model'], custom: ['Tarif personnalisé', 'Custom rate'],
 tokens: ['Limite de tokens', 'Token limit'], cash: ['Plafond en $ US', 'USD limit'], rate: ['$ US / million de tokens', 'USD / million tokens'], volume: ['Demandes / mois', 'Requests / month'],
 reserve: ['Réserve de tokens à déduire du plafond', 'Tokens to reserve from the limit'],
 scope: ['Estimation du texte à copier uniquement. Hors réponses, historique, outils, cache et abonnements. Aucun appel payant.', 'Estimated for the copied AI prompt only. Excludes output, history, tools, caching and subscriptions. No paid calls.'],
 method: ['Méthode et tarifs', 'Method and pricing'],
 explain: ['Le même moteur calcule les budgets de l’atelier et de l’API. Tarifs de référence figés au 27 décembre 2026, modifiables avec le tarif personnalisé. Le décompte local estimé peut différer du fournisseur. Aucun plafond de facturation garanti.', 'Studio and the API use the same budget calculation. Reference rates are pinned to Dec 27, 2026; use a custom rate to change them. Local estimates can differ from provider counts. No guaranteed billing cap.'],
 go: ['Préparer le contexte', 'Build context'], output: ['Prêt à transmettre', 'Ready to hand off'], empty: ['Votre contexte apparaîtra ici.', 'Your context will appear here.'],
 loading: ['Calcul en cours…', 'Computing…'], invalid: ['Vérifiez les champs et les limites du projet.', 'Check the project fields and limits.'],
 large: ['Réduisez la taille des données envoyées.', 'Reduce the size of your input.'], limit: ['Limite de requêtes atteinte. Attendez une minute avant de réessayer.', 'Rate limit reached. Wait a minute before retrying.'],
 error: ['Calcul indisponible. Réessayez plus tard.', 'Computation unavailable. Try again later.'],
 low: ['Minimum estimé pour conserver la tâche, l’objectif, les contraintes et la réserve', 'Estimated minimum to keep the task, objective, constraints and reserve'],
 capacity: ['Les informations obligatoires dépassent la capacité du moteur. Raccourcissez la tâche, l’objectif ou les contraintes.', 'Required information exceeds engine capacity. Shorten the task, objective or constraints.'],
 adjust: ['Modifier mes limites', 'Edit limits'], estimated: ['Estimation', 'Estimate'], before: ['Avant sélection', 'Before selection'], after: ['Après sélection', 'After selection'],
 saving: ['Écart estimé par mois', 'Estimated monthly difference'], kept: ['Notes retenues, non vérifiées', 'Included notes, unverified'], missing: ['Notes écartées', 'Omitted notes'],
 estimated_budget: ['Budget estimé', 'Estimated budget'], engine_capacity: ['Capacité du moteur', 'Engine capacity'],
 preview: ['Texte exact pour l’IA', 'Exact AI prompt'], prompt: ['Copier pour une IA', 'Copy for AI'], ready: ['Instruction copiée', 'Prompt copied'],
 guide: ['Collez ce texte dans votre IA. CTXVYR prépare le contexte ; votre IA répond à la tâche.', 'Paste this text into your AI. CTXVYR prepares the context; your AI answers the task.'],
 manual: ['Sélectionnez et copiez le texte ci-dessous.', 'Select and copy the text below.'], edit: ['Modifier le projet', 'Edit project'],
 copy: ['Copier le résumé', 'Copy summary'], copied: ['Résumé copié', 'Summary copied'], json: ['Voir le résultat JSON', 'View result JSON'], download: ['Télécharger le résultat', 'Download result'],
 exportProject: ['Exporter le projet', 'Export project'], importProject: ['Recharger un projet', 'Load a project'],
 localFile: ['Le fichier contient toutes vos notes, même celles écartées. Recharger un projet reste local jusqu’à « Préparer le contexte ». Relisez la tâche importée avant de l’envoyer.', 'The file contains all notes, including omitted ones. Loading stays local until you choose “Build context”. Review the imported task before sending it.'],
 imported: ['Projet rechargé. Relisez les champs puis préparez le contexte.', 'Project loaded. Review the fields, then build context.'], exported: ['Projet exporté avec toutes ses notes.', 'Project exported with all its notes.'],
 compareProject: ['Comparer avec un projet sauvegardé', 'Compare with a saved project'],
 compareTitle: ['Évolution locale du projet', 'Local project changes'],
 compareLocal: ['Comparaison déclarative : aucune preuve de réalisation ni autorisation. Les deux versions restent dans cet onglet; aucune donnée n’est envoyée.', 'Comparison of declared content, not evidence of completion or authority. Both versions stay in this tab; nothing is sent.'],
 compareDownload: ['Télécharger les différences', 'Download changes'], compareClose: ['Fermer', 'Close'],
 compareSame: ['Aucun changement dans les champs comparés.', 'No change in the compared fields.'],
 compareDifferent: ['Les noms des projets diffèrent. Aucune comparaison n’est effectuée.', 'Project names differ. No comparison is performed.'],
 compareDone: ['Comparaison prête. Le projet actuel est inchangé.', 'Comparison ready. The current project is unchanged.'],
 compareStale: ['Comparaison annulée : le projet a changé pendant la lecture.', 'Comparison cancelled: the project changed while reading.'],
 compareOld: ['Avant', 'Before'], compareNew: ['Maintenant', 'Now'],
 compareAdded: ['Ajouté', 'Added'], compareRemoved: ['Retiré', 'Removed'], compareOrder: ['Ordre des entrées modifié.', 'Entry order changed.'],
 compareLang: ['Langue', 'Language'], compareUnset: ['Non défini', 'Not set'],
 importError: ['Fichier de projet CTXVYR invalide ou trop volumineux. Vos champs sont conservés.', 'Invalid or oversized CTXVYR project file. Your fields are unchanged.'],
 importStale: ['Chargement annulé : le projet a été modifié pendant la lecture du fichier.', 'Load cancelled: the project changed while the file was being read.'],
 confirm: ['Remplacer les champs du projet actuel ?', 'Replace the current project fields?'],
 session: ['Estimations de cette session', 'Session estimates'], clear: ['Réinitialiser', 'Reset totals'], runs: ['Calculs', 'Calculations'], avoided: ['Tokens écartés', 'Tokens omitted'], cost: ['Coût simulé', 'Simulated cost'], diff: ['Écart simulé', 'Simulated difference'],
 temporary: ['Calculs réussis dans cet onglet, y compris les essais répétés. Totaux effacés au rechargement. Aucune facture réelle.', 'Successful calculations in this tab, including retries. Reloading clears totals. No actual charges.'],
 checks: ['Tests publics', 'Public tests'], help: ['Assistance', 'Support'], terms: ['Conditions', 'Terms']
};
const SCHEMA = 'ctxvyr-studio-project-v1', MAX_PROJECT_BYTES = 131072;
const rates = {'gpt-6.1-terra': 1, 'claude-sonnet-4-6': 3, 'gemini-4-carbon': 4};
let lang = navigator.language.startsWith('fr') ? 0 : 1, seq = 0, state = null, active = null, importSeq = 0, compareSeq = 0, comparison = null;
let totals = {runs: 0, tokens: 0, avoided: 0, cost: 0, diff: 0};
const t = key => dict[key][lang];
const size = text => new TextEncoder().encode(text).length;
const money = dollars => dollars.toLocaleString(lang ? 'en-US' : 'fr-CA', {minimumFractionDigits: 2, maximumFractionDigits: 9}) + ' USD';
const rows = id => $(id).value.split('\n').filter(value => value.trim());
function add(parent, tag, text) { const el = document.createElement(tag); el.textContent = text; parent.append(el); return el; }
function btn(key, fn) { const el = add($('tools'), 'button', t(key)); el.type = 'button'; el.onclick = fn; return el; }
function edit() { $('form').focus(); $('form').scrollIntoView({block: 'start'}); }
function notice(key) { $('file-status').textContent = key ? t(key) : ''; }
function exactKeys(value, required, optional = []) {
 return value && typeof value === 'object' && !Array.isArray(value) && required.every(k => Object.hasOwn(value, k)) && Object.keys(value).every(k => required.includes(k) || optional.includes(k));
}
function textValue(value, max = 1024) { return typeof value === 'string' && value.trim() && [...value].length <= max && !/[\uD800-\uDFFF]/u.test(value); }
function amount(value, scale, max) { return typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= max && Math.round(value * scale) / scale === value; }
function validateProject(p) {
 if (!exactKeys(p, ['schema', 'language', 'inputs', 'budget', 'requests_per_month']) || p.schema !== SCHEMA || !['fr', 'en'].includes(p.language)) throw Error('project');
 const x = p.inputs, b = p.budget;
 if (!exactKeys(x, ['project', 'objective', 'constraints', 'notes'], ['task']) || !textValue(x.project, 100) || /[\r\n]/.test(x.project) || !textValue(x.objective)) throw Error('inputs');
 if (x.task !== undefined && !textValue(x.task)) throw Error('task');
 for (const list of [x.constraints, x.notes]) if (!Array.isArray(list) || list.length > 12 || !list.every(v => textValue(v) && !/[\r\n]/.test(v))) throw Error('list');
 if (!exactKeys(b, ['model', 'max_tokens', 'max_usd', 'reserve_tokens'], ['usd_per_million']) || typeof b.model !== 'string' || !(b.model === 'custom' || Object.hasOwn(rates, b.model))) throw Error('model');
 if (!Number.isSafeInteger(b.max_tokens) || b.max_tokens < 1 || b.max_tokens > 1000000 || !Number.isSafeInteger(b.reserve_tokens) || b.reserve_tokens < 0 || b.reserve_tokens > 1000000 || !amount(b.max_usd, 1e9, 1000)) throw Error('budget');
 if (b.model === 'custom' ? !amount(b.usd_per_million, 1000, 10000) || b.usd_per_million < 0.001 : b.usd_per_million !== undefined) throw Error('rate');
 if (!Number.isSafeInteger(p.requests_per_month) || p.requests_per_month < 1 || p.requests_per_month > 1000000 || size(JSON.stringify(p)) > MAX_PROJECT_BYTES) throw Error('volume');
 return p;
}
// Refuse ambiguous imported JSON (including escaped duplicate keys).
// Never interpret user content as code or an instruction.
function strictProjectJSON(text) {
 if (typeof text !== 'string' || size(text) > MAX_PROJECT_BYTES) throw Error('size');
 let i = 0, visited = 0;
 const ws = () => { while (i < text.length && /[ \n\r\t]/.test(text[i])) i++; };
 const str = () => {
  const m = /^"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"/.exec(text.slice(i));
  if (!m) throw Error('string');
  i += m[0].length; return JSON.parse(m[0]);
 };
 function value(depth) {
  if (depth > 8 || ++visited > 512) throw Error('structure bound');
  ws(); const c = text[i];
  if (c === '{') {
   i++; ws(); const keys = new Set(); if (text[i] === '}') { i++; return; }
   for (;;) {
    ws(); const k = str(); if (keys.has(k)) throw Error('duplicate key'); keys.add(k);
    ws(); if (text[i++] !== ':') throw Error('colon'); value(depth + 1);
    ws(); const end = text[i++]; if (end === '}') return; if (end !== ',') throw Error('comma');
   }
  }
  if (c === '[') {
   i++; ws(); if (text[i] === ']') { i++; return; }
   for (;;) { value(depth + 1); ws(); const end = text[i++]; if (end === ']') return; if (end !== ',') throw Error('comma'); }
  }
  if (c === '"') { str(); return; }
  const m = /^(?:true|false|null|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)/.exec(text.slice(i));
  if (!m) throw Error('value'); i += m[0].length;
 }
 value(0); ws(); if (i !== text.length) throw Error('trailing');
 return validateProject(JSON.parse(text));
}
function listChanges(before, after) {
 const count = values => { const m = new Map(); for (const v of values) m.set(v, (m.get(v) || 0) + 1); return m; };
 const a = count(before), b = count(after), added = [], removed = [];
 for (const [v, n] of b) if (n > (a.get(v) || 0)) added.push({value: v, count: n - (a.get(v) || 0)});
 for (const [v, n] of a) if (n > (b.get(v) || 0)) removed.push({value: v, count: n - (b.get(v) || 0)});
 // Compare only common occurrences, including duplicates: insertion alone
 // is not a reorder. Preserve exact original/current order when changed.
 const common = new Map([...a].filter(([v])=>b.has(v)).map(([v,n])=>[v,Math.min(n,b.get(v))]));
 const shared = values => { const used = new Map(); return values.filter(v=>{ const n=(used.get(v)||0)+1; used.set(v,n);return n<=(common.get(v)||0);}); };
 const reordered = JSON.stringify(shared(before)) !== JSON.stringify(shared(after));
 const changed = added.length || removed.length || reordered;
 return {added, removed, reordered, ...(changed?{before:[...before],after:[...after]}:{})};
}
function compareProjects(previous, current) {
 const a = validateProject(previous), b = validateProject(current);
 if (a.inputs.project !== b.inputs.project) return null;
 const fields = [], compare = (key, before, after) => { if (before !== after) fields.push({key, before: before ?? null, after: after ?? null}); };
 compare('goal', a.inputs.objective, b.inputs.objective); compare('task', a.inputs.task, b.inputs.task); compare('compareLang', a.language, b.language);
 for (const [key, field] of Object.entries({model: 'model', tokens: 'max_tokens', cash: 'max_usd', reserve: 'reserve_tokens', rate: 'usd_per_million'})) compare(key, a.budget[field], b.budget[field]);
 compare('volume', a.requests_per_month, b.requests_per_month);
 return {schema: 'ctxvyr-studio-local-comparison-v1', project: b.inputs.project, fields, constraints: listChanges(a.inputs.constraints,b.inputs.constraints), notes: listChanges(a.inputs.notes,b.inputs.notes), independent_evidence: false, action_authorized: false};
}
function clearComparison() {
 comparison = null; compareSeq++; $('compare-output').replaceChildren(); $('compare-panel').hidden = true;
}
function renderComparison(result) {
 const host = $('compare-output'); host.replaceChildren(); $('compare-panel').hidden = false;
 const changed = result.fields.length || [result.constraints,result.notes].some(x=>x.added.length||x.removed.length||x.reordered);
 if (!changed) add(host,'p',t('compareSame'));
 for (const row of result.fields) {
  add(host,'h3',t(row.key)); add(host,'pre',t('compareOld')+': '+(row.before??t('compareUnset'))+'\n'+t('compareNew')+': '+(row.after??t('compareUnset')));
 }
 for (const [key, list] of [['rules',result.constraints],['notes',result.notes]]) {
  if (!list.added.length && !list.removed.length && !list.reordered) continue;
  add(host,'h3',t(key));const ul=add(host,'ul','');
  for (const x of list.removed) add(ul,'li',t('compareRemoved')+' ('+x.count+') — '+x.value);
  for (const x of list.added) add(ul,'li',t('compareAdded')+' ('+x.count+') — '+x.value);
  if (list.reordered) { add(host,'p',t('compareOrder'));add(host,'pre',t('compareOld')+': '+list.before.join(' → ')+'\n'+t('compareNew')+': '+list.after.join(' → ')); }
 }
}
function projectFromForm() {
 const inputs = {project: $('project').value, objective: $('goal').value, constraints: rows('rules'), notes: rows('notes')};
 if ($('task').value.trim()) inputs.task = $('task').value;
 const budget = {model: $('model').value, max_tokens: Number($('tokens').value), max_usd: Number($('cash').value), reserve_tokens: Number($('reserve').value)};
 if (budget.model === 'custom') budget.usd_per_million = Number($('rate').value);
 return validateProject({schema: SCHEMA, language: lang ? 'en' : 'fr', inputs, budget, requests_per_month: Number($('volume').value)});
}
function setModel() {
 const preset = rates[$('model').value];
 $('rate').readOnly = preset !== undefined;
 if (preset !== undefined) $('rate').value = preset;
}
function applyProject(p) {
 const {inputs: x, budget: b} = validateProject(p);
 lang = p.language === 'fr' ? 0 : 1;
 for (const [id, value] of Object.entries({project: x.project, goal: x.objective, rules: x.constraints.join('\n'), notes: x.notes.join('\n'), task: x.task || '', model: b.model, tokens: b.max_tokens, cash: b.max_usd, reserve: b.reserve_tokens, volume: p.requests_per_month})) $(id).value = value;
 setModel();
 if (b.model === 'custom') $('rate').value = b.usd_per_million;
 reset();
}
function download(text, filename) {
 const a = document.createElement('a'), url = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
 a.href = url; a.download = filename; a.click(); setTimeout(() => URL.revokeObjectURL(url), 3000);
}
function stats() {
 $('stats').textContent = t('runs') + ' · ' + totals.runs + ' / ' + totals.tokens + ' tokens\n' + t('avoided') + ' · ' + totals.avoided + '\n' + t('cost') + ' · ' + money(totals.cost / 1e9) + ' / ' + t('diff') + ' · ' + money(totals.diff / 1e9);
}
function clipboardButton(label, success, text) {
 const button = btn(label, async () => {
  const current = state;
  try { await navigator.clipboard.writeText(text); if (state === current) button.textContent = t(success); }
  catch {
   if (state !== current || !button.isConnected) return;
   const r = $('result'); let field = r.querySelector('textarea');
   if (!field) { add(r, 'p', t('manual')); field = add(r, 'textarea', ''); field.readOnly = true; field.rows = 8; field.setAttribute('aria-label', t('manual')); }
   field.value = text; field.focus(); field.select();
  }
 });
}
function render() {
 document.documentElement.lang = lang ? 'en' : 'fr'; $('lang').textContent = lang ? 'Français' : 'English';
 document.querySelectorAll('[data-t]').forEach(el => el.textContent = t(el.dataset.t)); stats();
 const r = $('result'), s = $('summary'); r.replaceChildren(); $('tools').replaceChildren(); $('go').disabled = state === 'loading';
 if (!state || typeof state === 'string') { s.textContent = t(state || 'empty'); return; }
 const {y, project: p} = state, x = p.inputs;
 if (y.error) {
  s.textContent = y.error === 'critical_budget_exceeded' ? t('low') + ' · ' + y.minimum_tokens + ' tokens · ' + money(y.minimum_usd) : t('capacity');
  btn('adjust', () => $('tokens').focus()); btn('edit', edit); return;
 }
 s.textContent = t('estimated') + ' · ' + y.input_tokens + ' / ' + y.effective_tokens + ' tokens';
 const bar = add(r, 'progress', ''); bar.max = y.effective_tokens; bar.value = y.input_tokens; bar.setAttribute('aria-label', t('tokens'));
 add(r, 'strong', money(y.input_usd) + ' / ' + money(y.max_usd));
 add(r, 'p', t('before') + ' · ' + y.original_tokens + ' tokens · ' + money(y.original_usd) + '\n' + t('after') + ' · ' + y.input_tokens + ' tokens · ' + money(y.input_usd) + '\n' + t('saving') + ' · ' + money(y.saved_usd * p.requests_per_month));
 add(r, 'small', t('scope')); add(r, 'h3', x.project);
 const omitted = new Map(y.omitted_notes.map(item => [item.index, item.reason]));
 const groups = [['goal', [x.objective]], ['rules', x.constraints], ['kept', x.notes.filter((_, i) => !omitted.has(i))]];
 for (const [key, values] of groups) if (values.length) { add(r, 'h3', t(key)); const list = add(r, 'ul', ''); values.forEach(value => add(list, 'li', value)); }
 add(r, 'h3', t('missing') + ' · ' + omitted.size);
 if (omitted.size) { const list = add(r, 'ul', ''); for (const [i, reason] of omitted) add(list, 'li', x.notes[i] + ' — ' + t(reason)); }
 add(r, 'p', t('guide'));
 const preview = add(r, 'details', ''); preview.open = true; add(preview, 'summary', t('preview'));
 const pre = add(preview, 'pre', y.prompt); pre.style.whiteSpace = 'pre-wrap'; pre.style.userSelect = 'all';
 const details = add(r, 'details', ''); add(details, 'summary', t('json')); const json = JSON.stringify(y, null, 2); add(details, 'pre', json).id = 'details';
 clipboardButton('prompt', 'ready', y.prompt);
 const summary = [x.project, ...groups.flatMap(([key, values]) => values.length ? ['', t(key), ...values.map(v => '- ' + v)] : [])].join('\n');
 clipboardButton('copy', 'copied', summary);
 btn('edit', edit); btn('download', () => download(json, 'ctxvyr-context.json'));
}
function reset() { seq++; active?.abort(); active = null; state = null; clearComparison(); notice(''); render(); }
$('form').oninput = reset;
$('model').onchange = () => { setModel(); reset(); };
$('lang').onclick = () => { lang = 1 - lang; reset(); };
$('clear').onclick = () => { for (const k in totals) totals[k] = 0; stats(); };
for (const [id, key] of [['resume', 'resumeTask'], ['blockers', 'blockersTask']]) $(id).onclick = () => { if ($('task').value && !confirm(t('confirm'))) return; $('task').value = t(key); reset(); };
$('example').onclick = () => {
 if (['project', 'goal', 'rules', 'notes', 'task'].some(id => $(id).value) && !confirm(t('confirm'))) return;
 const x = lang ? {project: 'Atlas', objective: 'Launch a bilingual website', constraints: ['No paid services', 'French and English'], notes: ['The design is approved according to the team', 'The mobile checkout still needs testing'], task: dict.resumeTask[1]} : {project: 'Atlas', objective: 'Lancer un site bilingue', constraints: ['Aucun service payant', 'Français et anglais'], notes: ['Le design est approuvé selon l’équipe', 'Le paiement sur mobile reste à tester'], task: dict.resumeTask[0]};
 for (const [id, value] of Object.entries({project: x.project, goal: x.objective, rules: x.constraints.join('\n'), notes: x.notes.join('\n'), task: x.task})) $(id).value = value;
 reset();
};
$('export-project').onclick = () => {
 try { const p = projectFromForm(); download(JSON.stringify(p, null, 2), 'ctxvyr-project.json'); notice('exported'); }
 catch { notice('invalid'); }
};
$('import-project').onclick = () => $('project-file').click();
$('project-file').onchange = async () => {
 const file = $('project-file').files[0], generation = seq, request = ++importSeq;
 $('project-file').value = ''; if (!file) return;
 try {
  if (file.size > MAX_PROJECT_BYTES) throw Error('size');
  const text = await file.text();
  if (size(text) > MAX_PROJECT_BYTES) throw Error('size');
  const p = strictProjectJSON(text);
  if (request !== importSeq) return;
  if (generation !== seq) { notice('importStale'); return; }
  if (['project', 'goal', 'rules', 'notes', 'task'].some(id => $(id).value) && !confirm(t('confirm'))) return;
  applyProject(p); notice('imported'); edit();
 } catch { if (request === importSeq) notice('importError'); }
};
$('compare-project').onclick = () => { clearComparison(); notice(''); $('compare-file').click(); };
$('compare-file').onchange = async () => {
 const file = $('compare-file').files[0], generation = seq, request = ++compareSeq;
 $('compare-file').value = ''; comparison = null; $('compare-panel').hidden = true; if (!file) return;
 let current;
 try { current = projectFromForm(); } catch { notice('invalid'); return; }
 try {
  if (file.size > MAX_PROJECT_BYTES) throw Error('size');
  const text = await file.text(), previous = strictProjectJSON(text);
  if (request !== compareSeq) return;
  if (generation !== seq) { notice('compareStale'); return; }
  const result = compareProjects(previous, current);
  if (!result) { notice('compareDifferent'); return; }
  comparison = result; renderComparison(result); notice('compareDone');
 } catch { if (request === compareSeq) notice('importError'); }
};
$('download-comparison').onclick = () => { if (comparison) download(JSON.stringify(comparison,null,2),'ctxvyr-project-changes.json'); };
$('close-comparison').onclick = () => { clearComparison(); notice(''); };
function validateResult(y, p) {
 const b = p.budget, x = p.inputs;
 if (!y || typeof y !== 'object' || y.model !== b.model || y.language !== p.language || y.max_tokens !== b.max_tokens || y.max_usd !== b.max_usd || y.reserve_tokens !== b.reserve_tokens || y.estimated !== true || y.scope !== 'prompt_input_only') throw Error('response');
 if (y.error === 'critical_budget_exceeded') {
  if (!Number.isSafeInteger(y.minimum_tokens) || y.minimum_tokens < 1 || !Number.isFinite(y.minimum_usd) || y.minimum_usd < 0 || y.prompt !== undefined) throw Error('minimum');
  return;
 }
 if (y.error === 'engine_capacity_exceeded') { if (y.prompt !== undefined) throw Error('capacity'); return; }
 if (y.error || typeof y.prompt !== 'string' || !y.prompt || !Number.isSafeInteger(y.effective_tokens) || y.effective_tokens < 0 || !Number.isSafeInteger(y.input_tokens) || y.input_tokens < 1 || y.input_tokens > y.effective_tokens || y.effective_tokens + b.reserve_tokens > b.max_tokens || !Number.isSafeInteger(y.original_tokens) || y.original_tokens < y.input_tokens) throw Error('tokens');
 for (const key of ['input_usd', 'original_usd', 'saved_usd', 'usd_per_million']) if (!Number.isFinite(y[key]) || y[key] < 0) throw Error('cost');
 if (y.input_usd > b.max_usd || (b.model === 'custom' && y.usd_per_million !== b.usd_per_million) || !Array.isArray(y.omitted_notes) || y.omitted_notes.length > x.notes.length) throw Error('budget');
 const seen = new Set();
 for (const item of y.omitted_notes) {
  if (!Number.isInteger(item.index) || item.index < 0 || item.index >= x.notes.length || seen.has(item.index) || !['estimated_budget', 'engine_capacity'].includes(item.reason)) throw Error('omission');
  seen.add(item.index);
 }
 if ([x.objective, ...x.constraints, ...(x.task ? [x.task] : [])].some(value => !y.prompt.includes(value))) throw Error('required text');
}
$('form').onsubmit = async event => {
 event.preventDefault(); reset(); let p;
 try { p = projectFromForm(); } catch { state = 'invalid'; render(); return; }
 const id = seq, controller = new AbortController(); active = controller;
 const timer = setTimeout(() => controller.abort(), 20000);
 state = 'loading'; render();
 if (innerWidth <= 760) { $('panel').focus(); $('panel').scrollIntoView({block: 'start'}); }
 try {
  async function rpc(n, method, params) {
   if (seq !== id) throw Error('stale');
   const body = JSON.stringify({jsonrpc: '2.0', id: n, method, params});
   if (size(body) > 24576) throw 'large';
   const res = await fetch('/v2/mcp', {method: 'POST', credentials: 'omit', headers: {'Content-Type': 'application/json', Accept: 'application/json, text/event-stream'}, body, signal: controller.signal});
   if (!res.ok) throw res.status === 429 ? 'limit' : res.status === 413 ? 'large' : 'error';
   if (n === undefined) return;
   const v = await res.json(); if (v.id !== n || !v.result) throw v.error?.code === -32602 ? 'invalid' : 'error'; return v.result;
  }
  await rpc(1, 'initialize', {protocolVersion: '2025-06-18', capabilities: {}, clientInfo: {name: 'CTXVYR Studio', version: '2'}});
  await rpc(undefined, 'notifications/initialized', {});
  const result = await rpc(2, 'tools/call', {name: 'build_project_context', arguments: {...p.inputs, ...p.budget, language: p.language}});
  const y = result.structuredContent || JSON.parse(result.content[0].text);
  validateResult(y, p);
  if (!!result.isError !== !!y.error) throw Error('status');
  if (seq === id) {
   state = {project: p, y};
   if (!y.error) { totals.runs++; totals.tokens += y.input_tokens; totals.avoided += y.original_tokens - y.input_tokens; totals.cost += Math.round(y.input_usd * 1e9); totals.diff += Math.round(y.saved_usd * 1e9); }
  }
 } catch (err) { if (seq === id) state = typeof err === 'string' && Object.hasOwn(dict, err) ? err : 'error'; }
 finally { clearTimeout(timer); if (active === controller) active = null; if (seq === id) render(); }
};
// Dedicated handoff entry: no submission or storage on page load.
if(typeof location!=='undefined'&&location.pathname==='/resume'){
 lang=new URLSearchParams(location.search).get('lang')==='en'?1:0;
 dict.title=['Reprendre mon projet','Resume my project'];
 dict.intro=['1. Décrivez où vous en êtes. 2. Préparez le contexte. 3. Copiez-le dans votre assistant. Exportez votre projet pour le reprendre plus tard.','1. Describe your progress. 2. Build the context. 3. Copy it into your assistant. Export your project to resume later.'];
 dict.notes=['Avancement, blocages et points à vérifier — une note par ligne','Progress, blockers and points to verify — one note per line'];
 $('task').value=t('resumeTask');
}
setModel(); render();
