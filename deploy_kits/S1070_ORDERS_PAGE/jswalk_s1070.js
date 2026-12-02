// jswalk_s1070.js -- K6's page walk in jsdom: the dressed Purchase orders page with the three doors' real answers (drawn from the copy).
// node jswalk_s1070.js PAGE.html APIS.json [--control]
const fs = require('fs'); const path = require('path');
const { JSDOM, VirtualConsole } = require(process.env.JSDOM || 'jsdom');
const [page, apis] = process.argv.slice(2, 4); const CONTROL = process.argv.includes('--control');
const A = JSON.parse(fs.readFileSync(apis, 'utf8')); const res = []; const errs = []; const posts = [];
const ok = (c, cond, w) => { res.push([c, !!cond]); console.log((cond ? 'ok   ' : 'RED  ') + c + ' ' + w); };
const vc = new VirtualConsole(); vc.on('jsdomError', e => errs.push(String(e.message || e).slice(0, 160)));
const dom = new JSDOM(fs.readFileSync(page, 'utf8'), { url: 'https://followup.dr-manoj.in/finance/porders/flow', runScripts: 'dangerously', virtualConsole: vc,
  beforeParse(w) {
    w.fetch = (u, o) => { u = String(u); const p = u.split('?')[0]; if (o && o.method === 'POST') posts.push([p, o.body || '']);
      let key = p.endsWith('/act') ? p.slice(0, -4) : p; const body = A[key];
      return Promise.resolve({ ok: !!body, status: body ? 200 : 404, json: () => Promise.resolve(body ? JSON.parse(body) : { ok: false }), text: () => Promise.resolve(body || '') }); };
    w.scrollTo = () => {}; w.alert = () => {}; w.confirm = () => true;
  } });
const w = dom.window, d = w.document; const tick = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  await tick(400);
  const nav = d.getElementById('s1060nav'); const of = d.querySelector('div.of');
  const strip = d.querySelector('details.strip'); const sheet = d.getElementById('s937sheet');
  ok('J01', of && sheet && (of.compareDocumentPosition(sheet) & w.Node.DOCUMENT_POSITION_FOLLOWING) && strip && /Not complete/.test(strip.querySelector('summary').textContent)
      && !d.getElementById('s1005').compareDocumentPosition(of) .toString().match(/^$/) && (d.getElementById('s1005').compareDocumentPosition(of) & w.Node.DOCUMENT_POSITION_PRECEDING),
     'the status line ("Not complete: ...") comes first -- above today\'s order and the system order');
  const g = [...d.querySelectorAll('details.grp')];
  ok('J02', g.length >= 5 && g.every(x => !x.open) && strip.open, 'every state is its own folded section (' + g.length + ' folded), the status line stays open');
  ok('J03', g.slice(0, 5).every(x => /\S/.test(x.querySelector('summary').textContent)), 'each state carries its one-line summary');
  const hf = d.getElementById('s1070held'), hb = d.getElementById('s1070heldb'), how = d.getElementById('s1033');
  const ht = hb && hb.querySelector('table'); const n = ht ? ht.querySelectorAll('tr').length - 1 : 0;
  ok('J04', hf && !hf.hidden && !hf.open && n === 14 && d.getElementById('s1070heldn').textContent === '14', 'held items: its own folded section, 14 rows, the count on its line');
  ok('J05', how && !/Held items/.test(how.textContent) && /How far the system/.test(how.textContent), 'held items gone from "how it came together", which still draws');
  const rel = hb && hb.querySelector('button.bw');
  if (rel) { rel.click(); rel.click(); await tick(400); }
  const p = posts.find(x => /s1033\/act$/.test(x[0]) && /release/.test(x[1]));
  const ht2 = hb && hb.querySelector('table');
  ok('J06', p && ht2 && ht2.querySelectorAll('tr').length - 1 === 14 && !/Held items/.test(how.textContent), 'Release (two taps) posts its own act from the moved row; the redraw moves the held rows again');
  const rs = d.getElementById('s1070retn'), rf = d.getElementById('s1070ret');
  ok('J07', rf && !rf.open && rs && /\S/.test(rs.textContent) && !/[\s₹]0(\s|·|$)/.test(rs.textContent), 'returns: folded, its line = its own open counts ("' + (rs ? rs.textContent : '') + '")');
  ok('J08', rf && rf.querySelector('#s1014 .chips') && d.getElementById('s1070how') && !d.getElementById('s1070how').open, 'returns draw inside their fold; the match folded');
  ok('J09', !/← BACK/.test(d.body.textContent) && /Reception's screen/.test(d.body.textContent), 'the old BACK link gone, Reception\'s screen link kept');
  ok('J10', errs.length === 0, 'no script error' + (errs.length ? ': ' + errs.join(' | ') : ''));
  const red = res.filter(r => !r[1]).map(r => r[0]);
  if (CONTROL) console.log('CONTROL: ' + red.length + ' of ' + res.length + ' red (' + red.join(',') + ')');
  else console.log('S1070 jswalk ' + res.filter(r => r[1]).length + '/' + res.length);
  process.exit(0);
})();
