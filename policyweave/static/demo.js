'use strict';
const $ = id => document.getElementById(id);
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
const pretty = obj => el('pre', JSON.stringify(obj, null, 2));
const title = s => s.replace(/_/g,' ').replace(/^./, t => t.toUpperCase());
function details(summary, ...children) {
  const node = el('details');
  node.append(el('summary', summary), ...children);
  return node;
}
function list(items, ordered=false) {
  const node = el(ordered ? 'ol' : 'ul');
  for (const text of items) node.append(el('li',text));
  return node;
}
function button(text, action) {
  const node = el('button', text);
  node.type = 'button';
  node.onclick = action;
  return node;
}
function save(name, data) {
  const a = el('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)], {type:'application/json'}));
  a.download = name + '.json';
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
async function api(url, payload) {
  const res = await fetch(url, payload ? {
    method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)
  } : {});
  const data = await res.json();
  if (!res.ok) throw Error(data.error || 'Analysis unavailable.');
  return data;
}
const factNames = {
  generative_model:'Generative model',
  modifies_parameters:'Modifies parameters',
  exclusively_non_generative:'Exclusively non-generative task',
  direct_user_input:'Direct user input',
  user_url_reference:'Ambiguous user URL reference',
  primary_search:'Primary purpose is search',
  links_to_source:'Links to source',
  relevance_excerpts:'Excerpts show relevance',
  generated_summaries:'Generates summaries',
  exclusive_search_use:'Exclusively for search',
  internal_model_processing:'Internal model processing'
};
const outcomes = {
  confirmed_unresolved_conflict:['Opposing preferences','Both declarations apply to this hypothetical use and disagree. Neither takes precedence.','oppose'],
  no_disagreement_established:['Matching values','The effective preferences match on this comparison axis.','agree'],
  apparent_conflict:['Apparent disagreement','The opposite values do not cover the same use under these conditions.',''],
  potential_conflict:['Potential disagreement','Opposite values are present. Additional scenario facts are needed to establish a shared use.','unsure'],
  no_comparable_evidence:['No comparable pair','The selected use lacks a known pair of applicable preferences.',''],
  indeterminate_interpretation:['Interpretation uncertain','A scope, identity or semantic condition cannot be established within this profile.','unsure']
};
const reasons = {
  outside_V08_generative_training:'The stated use falls outside generative training in vocabulary §4.1.',
  outside_V08_ai_use:'The stated use falls outside indirect generative input in vocabulary §4.2.',
  not_qualifying_search:'Search conditions in vocabulary §4.3 are not met.',
  cf_internal_search_processing_not_resolved:'Content Signals does not settle the internal search-processing case.',
  unsupported_or_uncertain_scenario_evidence:'Check parsed evidence for unsupported forms or missing identity.',
  no_known_cross_mechanism_category_pair:'Check omitted keys, unknown values and excluded groups.',
  modifies_parameters:'Specify whether the use changes model parameters.',
  outside_qualifying_search:'Specify whether the search exception can apply.',
  V08_issue249_direct_URL_reference:'The draft leaves direct user URL references unsettled.'
};
const activityDefaults = {
  training:{generative_model:true,modifies_parameters:true,exclusively_non_generative:false,primary_search:false},
  inference:{generative_model:true,modifies_parameters:false,direct_user_input:false,primary_search:false},
  search:{primary_search:true,links_to_source:true,relevance_excerpts:true,generated_summaries:false,exclusive_search_use:true,internal_model_processing:false}
};
let library = [], witnesses = [], revision = 0;
function setFacts(facts) {
  $('facts').replaceChildren();
  for (const [name, label] of Object.entries(factNames)) {
    const field = el('label',label), select = el('select');
    select.id = name;
    if (name !== 'user_url_reference') select.add(new Option('Unknown',''));
    select.add(new Option('Yes','true'));
    select.add(new Option('No','false'));
    select.value = String(facts[name] ?? (name === 'user_url_reference' ? false : ''));
    field.append(select);
    $('facts').append(field);
  }
}
function inputData() {
  const data = {facts:{}};
  for (const key of ['operation','http','robots','actor','path','representation']) data[key] = $(key).value;
  for (const name of Object.keys(factNames)) data.facts[name] = $(name).value ? $(name).value==='true' : null;
  return data;
}
function preset(id, world, unknown=false) {
  const c = witnesses.find(item => item.id === id);
  const w = c.worlds[world], context = {...c.context,...w.context};
  $('http').value = c.declarations.flatMap(d => (d.headers || []).map(h=>h.join(': '))).join('\n');
  $('robots').value = c.declarations.map(d => d.body || '').join('').trimEnd();
  $('actor').value = context.agent || '';
  $('path').value = new URL(context.url).pathname;
  $('representation').value = context.representation;
  $('operation').value = w.scenario.operation;
  setFacts({...w.scenario, ...(unknown ? {modifies_parameters:null} : {})});
  for (const node of $('samples').querySelectorAll('button')) {
    node.setAttribute('aria-pressed', String(node.dataset.preset===id+world+unknown));
  }
  run(false, unknown ? id+' · one fact withheld' : id+' · use '+(world+1));
}
function changed() {
  revision++;
  $('output').replaceChildren(el('p','Inputs changed. Run the comparison to update the evidence.','context'));
  $('download').disabled=true;
  document.querySelectorAll('#samples button').forEach(b=>b.setAttribute('aria-pressed','false'));
}
function pair(name, key, value) {
  const row=el('div',undefined,'pair'), lhs=el('strong',name+' ');
  lhs.append(el('code',key));
  row.append(lhs,el('b',value,value));
  return row;
}
function diagnostic(data, source) {
  const r=data.result, [heading,description,tone]=outcomes[r.classification];
  const banner=el('div',undefined,'banner '+tone);
  banner.append(el('h3', heading),el('p',description));
  if (r.comparable && !r.evaluable && r.aipref===r.cloudflare)
    banner.append(el('p','Shared activity is still uncertain.'));
  const context = data.context;
  const line=[source, title(data.scenario.operation), context.agent || 'Unknown actor',
    data.inputs.path || 'Unknown path', context.representation || 'Unknown representation'].join(' · ');
  const notes = el('div',undefined,'context');
  notes.append(el('p',line));
  if (r.reasons.length) notes.append(list(r.reasons.map(k=>reasons[k] || title(k))));
  if (data.diagnostics.includes('unsupported_cf_multiple_declarations'))
    notes.append(el('p','Several Content Signals lines were found. This profile cannot combine them.'));
  const facts=el('dl');
  for (const [k,v] of Object.entries(factNames)) {
    facts.append(el('dt',v),el('dd',data.scenario[k]===null ? 'Unknown':data.scenario[k] ? 'Yes':'No'));
  }
  const trace=[...r.trace, 'Global raw opposition: '+r.raw_opposition+' (ignores scope)',
    'Native AIPREF disagreement resolved: '+r.native_resolved_disagreement,
    'Comparable values: '+r.comparable, 'Evaluable use: '+r.evaluable];
  const proof=details('Decision trace',list(trace,true),el('code',[r.classification,...r.reasons].join(' · ')));
  const lines = data.evidence.map(e => {
    const loc=e.carrier==='http'? 'HTTP field '+e.spans.map(s=>s.header_index+1).join(', ') : 'robots.txt line '+e.spans[0].line;
    return loc+' · '+e.category+' = '+e.value+' · '+e.applicability+(e.uncertainty.length?' · '+e.uncertainty.join(', '):'');
  });
  const evidence=details('Parsed evidence ('+lines.length+')',el('p','Includes unknown entries for omitted AIPREF categories.'),
      list(lines),pretty(data.evidence));
  const sources=el('p','AIPREF V08 §§4–6 · A05 §§2–3 · Cloudflare Content Signals Policy (2025) · RFC 9309 §2.2. ');
  const link=el('a','Sources and limits'); link.href='#guide'; sources.append(link);
  const verdict=data.crawl.allowed===null?'unknown':data.crawl.allowed?'allowed':'disallowed';
  $('output').replaceChildren(banner,el('p','Effective values after scope checks. Unknown includes values withheld when comparison stops. See parsed evidence for raw declarations.','note'),
    pair('AIPREF', r.candidate_categories[0],r.aipref),
    pair('Content Signals', r.candidate_categories[1], r.cloudflare),notes,
    details('Activity conditions',facts),proof,evidence,
    details('Crawl check · '+verdict,el('p','REP access is separate from downstream use.'),list(data.crawl.trace)),
    details('Parser diagnostics',list(data.diagnostics)),details('Specification references',sources));
  $('download').disabled=false;
  $('download').onclick=()=>save('policyweave-scenario',data);
}
async function run(scroll,source='Custom') {
  const request=++revision;
  $('download').disabled=true;
  $('output').textContent='Checking applicability…';
  try {
    const data=await api('/api/inspect',inputData());
    if (revision!==request) return;
    diagnostic(data,source);
  } catch(e) {
    if (revision!==request) return;
    $('output').replaceChildren(el('p',e.message,'invalid'));
  }
  if (scroll && matchMedia('(max-width:760px)').matches) $('output').parentNode.scrollIntoView();
}
const classes={A:'Opposing witness',B:'Agreement throughout shared domain',C:'Disjoint applicability',D:'Undetermined'};
async function showWitness() {
  const id=$('pick').value, c=witnesses.find(item=>item.id===id);
  $('worlds').textContent='Checking listed uses…';
  try {
    const d=await api('/api/witness/'+id);
    if (id!==$('pick').value) return;
    const panel=el('div',undefined,'panel');
    panel.append(el('h2',d.full.label+' · '+classes[d.full.label]),
      el('p','Same-question comparator: '+d.baseline.label+' · '+classes[d.baseline.label]),
      el('p','Author rationale: '+c.rationale),el('p',c.source,'note'),
      el('h3','Policy declarations'),
      ...c.declarations.map(item=>el('pre',item.body || item.headers.map(h=>h.join(': ')).join('\n'))),
      details('Fixed context and bindings',pretty({context:c.context,declarations:c.declarations})),
      el('h3','Hypothetical uses in this domain'));
    d.worlds.forEach((world,i)=>{
      const s=c.worlds[i], info=[title(s.scenario.operation),world.full.state].join(' · ');
      panel.append(details((i+1)+'. '+info,pretty(s),pretty(world.full),pretty(world.evidence)));
    });
    panel.append(el('p','These cases describe hypothetical uses only. The conclusion is bounded by the listed use conditions.'),
      button('Download case and results ↓',()=>save('policyweave-'+id,{case:c,prediction:d})));
    $('worlds').replaceChildren(panel);
  } catch(e) {
    if (id===$('pick').value) $('worlds').textContent=e.message;
  }
}
function browse() {
  const items=library.filter(c=>(!$('suite').value || c.suite===$('suite').value) &&
    JSON.stringify(c).toLowerCase().includes($('query').value.trim().toLowerCase()));
  $('count').textContent=items.length ? items.length+' records' : 'No results. Clear the search or choose a different suite.';
  $('catalog').replaceChildren(...items.map(c=>{
    const row=details(title(c.suite)+' / '+c.id+' · '+c.title,el('p',c.rationale),el('p',c.source,'note'),pretty(c),
      button('Download case ↓',()=>save(c.suite+'-'+c.id,c)));
    if(c.suite==='phase6') row.append(button('Run witness',()=>{
      $('pick').value=c.id;
      location.hash='witnesses';
    }));
    return row;
  }));
}
function view() {
  const key=location.hash.slice(1);
  const current=['scenario','witnesses','library','guide'].includes(key)?key:'scenario';
  document.querySelectorAll('main > section').forEach(s=>s.hidden=s.id!==current);
  document.querySelectorAll('nav a').forEach(a=>{
    if (a.hash==='#'+current) a.setAttribute('aria-current','page'); else a.removeAttribute('aria-current');
  });
  if(current==='library') browse();
  if(current==='witnesses' && witnesses.length) showWitness();
  window.scrollTo(0,0);
}
async function init() {
  setFacts(activityDefaults.training);
  $('editor').onsubmit=e=>{e.preventDefault();run(true);};
  $('editor').oninput=changed;
  $('operation').onchange=()=>{setFacts(activityDefaults[$('operation').value]);$('settings').open=true;changed();};
  $('clear').onclick=()=>{$('http').value='';$('robots').value='';changed();$('http').focus();};
  $('query').oninput=browse;
  $('suite').onchange=browse;
  $('pick').onchange=showWitness;
  window.onhashchange=view;
  view();
  const data=await api('/api/cases');
  $('version').textContent='v'+data.version;
  library=data.cases;
  witnesses=library.filter(c=>c.suite==='phase6');
  witnesses.forEach(c=>$('pick').add(new Option(c.id+' · '+c.title,c.id)));
  $('samples').append(el('small','Constructed examples'));
  for (const [label,id,i,missing] of [
    ['Training','W01',0,false],['Agreement','W03',0,false],['Mismatch','W01',1,false],
    ['Missing fact','W01',0,true],['Unsupported','W13',0,false],['Inference','W04',0,false],['Search','W06',0,false]
  ]) {
    const b=button(label,()=>preset(id,i,missing));
    b.dataset.preset=id+i+missing;
    $('samples').append(b);
  }
  if (!revision) preset('W01',0);
  view();
}
init().catch(()=>{$('error').hidden=false;$('error').textContent='Could not load packaged examples. Check the resource installation.';});
