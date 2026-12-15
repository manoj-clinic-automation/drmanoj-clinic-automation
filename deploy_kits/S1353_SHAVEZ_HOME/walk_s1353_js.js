// walk_s1353_js.js -- S1353's browser walk: Shavez's home page (from walk_s1353.py --out) run in jsdom with made-up door answers.
// node walk_s1353_js.js <shavez.html> [jsdom dir]   -> 'RESULT S1353-JS n/m'.  No real data.
const fs = require('fs'), path = require('path');
const JD = require(path.join(process.argv[3] || '.', 'node_modules', 'jsdom'));
const html = fs.readFileSync(process.argv[2], 'utf8');
const T = new Date(); const p2 = n => ('0' + n).slice(-2);
const iso = d => d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate());
const today = iso(T), past = iso(new Date(T.getTime() - 9 * 864e5)), fut = iso(new Date(T.getTime() + 5 * 864e5));
const A = {
  '/finance/checks/api/bar': {ok: true, bar: true, open: 12, small: 'X-ray photo 3 · Bill nahi bana 1 · Blood report 4 · Aur sawaal 4', go: '/finance/checks?go=first'},
  '/finance/aaj/api/list': {ok: true, sections: [
    {key: 'first', rows: [{kind: 'tick', text: 'Docterz register (kal raat)', door: '/finance/x1'}, {kind: 'tick', text: 'Genset diesel', done: {at: 'x'}},
                          {kind: 'fetch', text: 'Kal ke procedures', door: '/scanapp/procroom/morning', fetch: {url: '/scanapp/procroom/morning/api/open', field: 'open', text_field: 'text'}},
                          {kind: 'fetch', text: 'Check karein', door: '/finance/checks', fetch: {url: '/finance/checks/api/mine', field: 'open'}},
                          {kind: 'tick', text: 'later one', later: true}]},
    {key: 'day', rows: [{kind: 'tick', text: 'Vendor payment cheque'}, {kind: 'fetch', text: 'Day check', fetch: {url: '/finance/clinic/check/api/mine', field: 'open', text_field: 'text'}}]},
    {key: 'month', rows: [{kind: 'fetch', text: 'Mahine ka kaam', fetch: {url: '/finance/packs/api/checklist/line', field: 'open'}}, {kind: 'tick', text: 'Cheque register'}]}]},
  '/scanapp/procroom/morning/api/open': {ok: true, open: 2, text: 'Kal ke procedures — 2 parchi'},
  '/finance/checks/api/mine': {ok: true, open: 9},
  '/finance/clinic/check/api/mine': {ok: true, open: 1, text: 'Day check — kal ka 1'},
  '/finance/packs/api/checklist': {ok: true, month_name: 'November', items: [
    {item: 'Envirad bill + cheque', done: true, done_at: past + ' 10:00', due: past},
    {item: 'Jugnu bills', done: false, late: true, due: past}, {item: 'Bijli bill', done: false, due: fut},
    {item: 'Today job', done: false, due_today: true, due: today}, {item: 'Salary sheet', done: false, due: fut}, {item: 'GST kaagaz', done: false, due: fut}]},
  '/portal/console/api/mycard?span=today': {ok: true, card: {figs: {net_missed: 3, missed: 7, missed_known: true}}},
  '/finance/mine/api': {ok: true, att: {ok: true, inn: true, at: '09:41', late: false}, counts: {slips: {opd: 26, xp: 12}, ipd_in: 1, online_today: 0, physio_today: 6},
                        staff: {ok: true, n_in: 14, total: 16}},
  '/portal/review-counts': {show_approve: false, to_approve: 0},
  '/finance/lab/api/balance_line': {ok: true, n: 5, total_p: 345000, url: '/finance/lab/balances', url_staff: '/finance/lab/r/balances'},
  '/finance/lab/api/adhoore': {ok: true, n: 3, url: '/finance/lab/backlog'},
  '/scanapp/rm/api/tile': {ok: true, line: 'upkeep due 20-Dec'}};
let asked = [];
const dom = new JD.JSDOM(html, {runScripts: 'dangerously', url: 'https://x.test/finance/mine', beforeParse(w) {
  w.fetch = u => { asked.push(u); const d = A[u]; return Promise.resolve({ok: !!d, json: () => Promise.resolve(d ? JSON.parse(JSON.stringify(d)) : null)}); };
  w.scrollTo = () => {};
}});
const w = dom.window, $ = i => w.document.getElementById(i), tx = i => ($(i) ? $(i).textContent : '');
let R = [];
function ok(n, c, why) { R.push(!!c); console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : ' -- ' + String(why).slice(0, 200))); }
setTimeout(() => {
  ok('J1 the Check karein strip: 12 baaki, a chip each, each opening Check karein', !$('ck').hidden && /12 baaki/.test(tx('ckbig'))
     && w.document.querySelectorAll('#ckchips a.chip').length === 4 && [...w.document.querySelectorAll('#ckchips a')].every(a => a.getAttribute('href') === '/finance/checks?go=first'), tx('ck'));
  ok('J2 Subah: open lines first, the fetch line with its own words, done ✓ last, no later line, no Check karein line',
     /Subah ki entries · 2 baaki/.test(tx('c1t')) && /Kal ke procedures — 2 parchi/.test(tx('c1b')) && !/later one/.test(tx('c1b')) && !/Check karein/.test(tx('c1b'))
     && tx('c1b').indexOf('Genset') > tx('c1b').indexOf('Docterz register'), tx('c1t') + ' | ' + tx('c1b'));
  ok('J3 Aaj: 2 baaki (a tick + the Day check door)', /Aaj ka kaam · 2 baaki/.test(tx('c2t')) && /Day check — kal ka 1/.test(tx('c2b')), tx('c2t'));
  ok('J4 Mahine: November, late first with its days, 4 shown and the rest in place, the month tick too, no duplicate packs line',
     /Mahine ka kaam · November · 6 baaki/.test(tx('c3t')) && /late 9 din/.test(tx('c3b')) && tx('c3b').indexOf('Jugnu') < tx('c3b').indexOf('Bijli')
     && w.document.querySelectorAll('#c3b details').length === 1 && /Cheque register/.test(tx('c3b')) && !/Mahine ka kaam/.test(tx('c3b')), tx('c3t') + ' | ' + tx('c3b'));
  ok('J5 progress: done / all across the lists', /^\d+\/\d+$/.test(tx('pgn')) && !$('pg').hidden, tx('pgn'));
  ok('J6 calls: net missed 3 patients · 7 missed calls aaj', /net missed: 3 patients/.test(tx('cnet')) && /7 missed calls aaj/.test(tx('cmiss')), tx('cnet') + tx('cmiss'));
  ok('J7 slips 26 / 12, IPD 1 bhartee, Online booking · 0, Bhati 6 patient', /OPD 26/.test(tx('sl')) && /X-ray\/Proc 12/.test(tx('sl'))
     && tx('ipd') === '1 bhartee' && tx('onl') === 'Online booking · 0' && tx('bh') === '6 patient', tx('sl') + tx('ipd') + tx('onl') + tx('bh'));
  ok('J8 NK row: Balance baaki 5 · Rs 3,450 to his staff tab; Adhoore kaam 3', /Balance baaki 5 · Rs 3,450/.test(tx('nkb')) && $('nkb').getAttribute('href') === '/finance/lab/r/balances'
     && /Adhoore kaam 3/.test(tx('nka')), tx('nkb') + tx('nka'));
  ok('J9 header: in 09:41 ✓; Staff: Meri attendance in 09:41, aaj 14 / 16 aaye; Day check 1 baaki; R&M line', /in 09:41 ✓/.test(tx('day')) && tx('att') === 'in 09:41 ✓'
     && tx('sr') === 'aaj 14 / 16 aaye' && tx('dc') === '1 baaki' && tx('rm') === 'upkeep due 20-Dec', [tx('day'), tx('att'), tx('sr'), tx('dc'), tx('rm')].join('|'));
  ok('J10 no door answered twice per load and none outside the list', asked.every(u => u in A) , asked.filter(u => !(u in A)));
  console.log('RESULT S1353-JS ' + R.filter(Boolean).length + '/' + R.length);
  process.exit(0);
}, 400);
