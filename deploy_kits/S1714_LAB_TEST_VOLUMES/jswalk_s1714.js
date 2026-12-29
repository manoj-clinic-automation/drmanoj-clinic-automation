// jswalk_s1714.js -- S1714_LAB_TEST_VOLUMES: the page's own script run in jsdom on the walk's made-up state (page.html + state.json from walk_s1714.py
// with W1714_DUMP). The PC only (the box has no node). usage: node jswalk_s1714.js <folder with page.html and state.json>
const fs = require('fs'), path = require('path'), { JSDOM } = require('jsdom');
const dir = process.argv[2];
const html = fs.readFileSync(path.join(dir, 'page.html'), 'utf8'), S = JSON.parse(fs.readFileSync(path.join(dir, 'state.json'), 'utf8'));
const res = [], errs = [];
const ok = (n, c) => res.push([n, !!c]);
const posts = [];
const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'https://followup.dr-manoj.in/finance/lab/volumes', beforeParse(w) {
  w.fetch = (u, o) => { if (o && o.method === 'POST') { posts.push([u, o.body]); return Promise.resolve({ ok: true, json: () => Promise.resolve({ ok: true }) }); }
    return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(JSON.parse(JSON.stringify(S))) }); };
  w.addEventListener('error', e => errs.push(String(e.message)));
} });
const w = dom.window, d = w.document;
const tick = () => new Promise(r => setTimeout(r, 30));
const txt = () => d.getElementById('body').textContent;
const n = v => Math.round(v).toLocaleString('en-IN');
(async () => {
  await tick(); await tick();
  const tot = m => Object.values(S.vol[m]).reduce((a, v) => a + v[0] + v[1] + v[2] + v[3], 0);
  ok('the month view draws, the live month first, its total ' + tot(S.live), txt().includes('This month') && txt().includes(n(tot(S.live))) && txt().includes('live'));
  ok('Biochemistry open, the other groups closed', d.querySelectorAll('tr.g').length >= 3 && txt().includes('▾ Biochemistry') && txt().includes('▸ Haematology'));
  const g = [...d.querySelectorAll('tr.g')].find(r => r.textContent.includes('Haematology')); g.click(); await tick();
  ok('a tap opens Haematology: the CBC row shows', txt().includes('CBC'));
  d.querySelector("#mode button[data-m='em']").click(); await tick();
  ok('the EM200 toggle changes the column', txt().includes('Reagents this period, EM200'));
  const mon = d.getElementById('mon'); mon.value = '2026-11'; mon.dispatchEvent(new w.Event('change')); await tick();
  ok('November: frozen badge or live-until-freeze, its total ' + tot('2026-11'), txt().includes(n(tot('2026-11'))) && (txt().includes('closed month')));
  mon.value = 'FY'; mon.dispatchEvent(new w.Event('change')); await tick();
  ok('the year so far: the sum of all months', txt().includes(n(S.months.reduce((a, m) => a + tot(m), 0))));
  for (const [v, word] of [['year', 'Darker = busier'], ['one', 'Where it comes from'], ['source', 'Walk-in (NK)'], ['em200', 'ERBA sheet']]) {
    d.querySelector("#tabs button[data-v='" + v + "']").click(); await tick();
    ok('the ' + v + ' view draws (' + word + ')', txt().includes(word) && w.location.hash === '#' + v);
  }
  d.querySelector("#tabs button[data-v='one']").click(); await tick();
  const sel = d.getElementById('one'); sel.value = 'lm:G03'; sel.dispatchEvent(new w.Event('change')); await tick();
  ok('one test: picking Urine R/M draws its bars', d.querySelectorAll('.chart div').length === S.months.length && txt().includes('Urine'));
  d.querySelector("#tabs button[data-v='month']").click(); await tick();
  const q = d.getElementById('q'); q.value = 'urea'; q.dispatchEvent(new w.Event('input')); await tick();
  const shown = [...d.querySelectorAll('tr.t')].filter(r => r.style.display !== 'none').map(r => r.firstChild.textContent);
  ok('the search keeps only the matching rows', shown.length >= 1 && shown.every(x => x.toLowerCase().includes('urea')));
  ok('no patient name on the page', !['Ramkali', 'Shyam Lal', 'Fatima', 'Kishan'].some(x => d.body.textContent.includes(x)));
  ok('no script error', errs.length === 0);
  const bad = res.filter(x => !x[1]);
  console.log('JSWALK ' + (res.length - bad.length) + '/' + res.length);
  bad.forEach(x => console.log('  RED: ' + x[0]));
  errs.forEach(x => console.log('  ERROR: ' + x));
  process.exit(bad.length ? 1 : 0);
})();
