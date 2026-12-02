// jswalk_s1073.js -- K7's page walk in jsdom: the dressed Stock check with the desk / vouchers answers of the copy and stand-in rows
// (the spine is out of reach here). node jswalk_s1073.js PAGE.html APIS.json [--control]
const fs = require('fs');
const { JSDOM, VirtualConsole } = require(process.env.JSDOM || 'jsdom');
const [page, apis] = process.argv.slice(2, 4); const CONTROL = process.argv.includes('--control');
const A = JSON.parse(fs.readFileSync(apis, 'utf8')); const res = []; const errs = [];
const ok = (c, cond, w) => { res.push([c, !!cond]); console.log((cond ? 'ok   ' : 'RED  ') + c + ' ' + w); };
const vc = new VirtualConsole(); vc.on('jsdomError', e => errs.push(String(e.message || e).slice(0, 160)));
const dom = new JSDOM(fs.readFileSync(page, 'utf8'), { url: 'https://followup.dr-manoj.in/finance/stockcheck/', runScripts: 'dangerously', virtualConsole: vc, pretendToBeVisual: true,
  beforeParse(w) { w.fetch = (u) => { const p = String(u).split('?')[0]; const b = A[p] || (p.indexOf('/checks/api/bar') >= 0 ? '{"ok":true}' : null);
      return Promise.resolve({ ok: !!b, status: b ? 200 : 404, json: () => Promise.resolve(b ? JSON.parse(b) : { ok: false }), text: () => Promise.resolve(b || '') }); };
    w.scrollTo = () => {}; w.alert = () => {}; w.confirm = () => true; } });
const w = dom.window, d = w.document; const tick = ms => new Promise(r => setTimeout(r, ms));
const vis = id => { const e = d.getElementById(id); return !!e && w.getComputedStyle(e).display !== 'none'; };
const rows = () => [...d.querySelectorAll('#s1073tb tr')].filter(t => t.children.length === 5);
(async () => {
  await tick(2200);
  const L = d.getElementById('s1073list'), wr = d.querySelector('.wrap');
  ok('J01', L && wr.classList.contains('s1073') && w.getComputedStyle(L).order === '10' && w.getComputedStyle(d.getElementById('desk')).display === 'contents'
     && w.getComputedStyle(d.getElementById('body')).display === 'contents', 'the Stock list laid first (order 10); #desk and #body flattened, nothing moved');
  ok('J02', rows().length === 12 && /12 items/.test((d.getElementById('s1073n') || {}).textContent || ''), 'every item of the record listed (12 stand-ins), sorted, the count on its title');
  const want = { look: ['WALK BEHIND F', 'WALK LOOK C', 'WALK LOOK K', 'WALK WAIT D'], marg: ['WALK ARRIVED G'], zero: ['WALK NOSHELF I', 'WALK ZERO B', 'WALK ZERO L'] };
  let fok = true;
  for (const f of ['look', 'marg', 'zero']) { const fb = d.querySelector('.s1073f[data-f="' + f + '"]'); if (!fb) { fok = false; continue; } fb.click(); const got = rows().map(r => r.children[0].textContent);
    if (JSON.stringify(got) !== JSON.stringify(want[f])) { fok = false; console.log('  ' + f + ': ' + got.join(', ')); } }
  const fa = d.querySelector('.s1073f[data-f="all"]'); if (fa) fa.click();
  ok('J03', fok, 'the three filters = the page\'s own rules (need a look 4 · waiting for Marg 1 · at zero 3)');
  const q = d.getElementById('s1073q'); let sr = []; if (q) { q.value = 'noshelf'; q.dispatchEvent(new w.Event('input'));
  sr = rows().map(r => [r.children[0].textContent, r.children[1].textContent]); q.value = ''; q.dispatchEvent(new w.Event('input')); }
  ok('J04', sr.length === 2 && sr.every(x => x[1] === '—'), 'search finds by name; no shelf figure shows a dash, not a made-up zero');
  const sec = ['band1', 'band2', 'band3', 'counts', 'look', 'behind', 'arrived', 'noshelf', 'agree', 'cons'];
  const present = sec.filter(id => d.getElementById(id)); const inbox = present.every(id => ['desk', 'body'].includes(d.getElementById(id).parentNode.id));
  ok('J05', present.length >= 8 && inbox && present.every(id => !vis(id)) && !vis('vwrap'), 'the page drew its sections where it always does (' + present.length + '), every group folded');
  (d.getElementById('s1073h3') || { click() {} }).click(); const g3 = vis('look') && vis('noshelf') && !vis('arrived') && !vis('band1');
  (d.getElementById('s1073h3') || { click() {} }).click(); const g3c = !vis('look');
  (d.getElementById('s1073h2') || { click() {} }).click(); const g2 = vis('band1') && vis('band3') && vis('arrived') && !vis('look'); (d.getElementById('s1073h2') || { click() {} }).click();
  (d.getElementById('s1073h1') || { click() {} }).click(); const g1 = vis('band2') && vis('counts') && !vis('band1'); (d.getElementById('s1073h1') || { click() {} }).click();
  (d.getElementById('s1073h4') || { click() {} }).click(); const g4 = vis('agree') && vis('vwrap') && !vis('look') && !vis('counts'); (d.getElementById('s1073h4') || { click() {} }).click();
  ok('J06', g1 && g2 && g3 && g3c && g4, 'each group opens its own sections only, and folds again');
  const chip = d.querySelector('#chips a[href="#arrived"]'); if (chip) chip.click();
  ok('J07', chip && vis('arrived') && (d.getElementById('s1073h2') || { classList: { contains() { return false; } } }).classList.contains('on'), 'a chip pointing into a folded group opens it');
  const hd = [1, 2, 3, 4].map(g => (d.getElementById('s1073n' + g) || {}).textContent || '');
  ok('J08', /need a look/.test(hd[2]) && /3 need a look/.test(hd[2]) && /deliveries waiting for Marg/.test(hd[1]) && /agree/.test(hd[3]) && /counted today/.test(hd[0]), 'each group line carries its counts: ' + hd.join(' | '));
  ok('J09', !/← Sanjeevni Hub/.test(d.body.textContent) && d.querySelectorAll('#desk details').length > 0 && !!d.querySelector('#desk details[id]'),
     "the old Hub link gone; the page's own guards still find #desk's rows");
  ok('J10', errs.length === 0, 'no script error' + (errs.length ? ': ' + errs.join(' | ') : ''));
  const red = res.filter(r => !r[1]).map(r => r[0]);
  console.log(CONTROL ? 'CONTROL: ' + red.length + ' of ' + res.length + ' red (' + red.join(',') + ')' : 'S1073 jswalk ' + res.filter(r => r[1]).length + '/' + res.length);
  process.exit(0);
})();
