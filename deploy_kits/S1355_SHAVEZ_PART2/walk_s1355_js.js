// walk_s1355_js.js -- S1355's browser walk (jsdom, made-up answers): node walk_s1355_js.js <shavez.html> <jsdom dir>
const fs = require('fs'), path = require('path'); const JD = require(path.join(process.argv[3], 'node_modules', 'jsdom'));
const html = fs.readFileSync(process.argv[2], 'utf8');
const NM = {ok: true, n: 2, legend: [['<svg class="ic" id="lg1"></svg>', 'In'], ['<svg class="ic"></svg>', 'Missed']],
  rows: [{who: 'Made Up One · X-1', unknown: false, chain: [{kind: 'in_miss', t_h: '10:42', svg: '<svg class="ic" id="i1"></svg>'}, {kind: 'out_miss', t_h: '10:50', svg: '<svg class="ic"></svg>'}],
          text: 'nobody has answered', sub: 'waiting 1 h', n: 2, phone: '1234'},
         {who: '97..x2', unknown: true, chain: [{kind: 'wa_in', t_h: '12:10', svg: '<svg class="ic"></svg>'}], text: 'WhatsApp not answered', sub: 'waiting 20 min', n: 1, phone: ''}]};
const CARD = {ok: true, card: {figs: {net_missed: 2, missed: 5, missed_known: true}}};
let R = []; function ok(n, c, w) { R.push(!!c); console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : ' -- ' + w)); }
function run(url, cb) { const asked = []; const d = new JD.JSDOM(html, {runScripts: 'dangerously', url, beforeParse(w) {
  w.fetch = u => { asked.push(u); const k = u.split('?')[0]; let v = null;
    if (k === '/portal/console/api/mynetmissed') v = NM; else if (k === '/portal/console/api/mycard' || k.indexOf('/portal/console/api/card/') === 0) v = CARD;
    return Promise.resolve({ok: !!v, json: () => Promise.resolve(v ? JSON.parse(JSON.stringify(v)) : {ok: false})}); }; w.scrollTo = () => {}; }});
  setTimeout(() => cb(d.window, asked), 300); }
run('https://x.test/finance/mine', (w, asked) => {
  const $ = i => w.document.getElementById(i), rows = $('crows').querySelectorAll('.nyr');
  ok('N1 two rows: who, icons with times, the red words, waiting, the count', rows.length === 2 && /Made Up One · X-1/.test(rows[0].textContent) && rows[0].querySelector('#i1')
     && /10:42/.test(rows[0].textContent) && /nobody has answered/.test(rows[0].textContent) && /waiting 1 h/.test(rows[0].textContent), $('crows').innerHTML.slice(0, 200));
  ok('N2 Call back dials the number; no number -> no button; unknown tag', rows[0].querySelector('a.cb').getAttribute('href') === 'tel:1234'
     && !rows[1].querySelector('a.cb') && /unknown number/.test(rows[1].textContent), rows[1].innerHTML.slice(0, 160));
  ok('N3 the legend uses the console icons; header net missed 2 · 5 missed calls', $('clegend').querySelector('#lg1') && /net missed: 2 patients/.test($('cnet').textContent) && /5 missed calls/.test($('cmiss').textContent), $('cnet').textContent);
  ok('N4 his own login asks the plain doors', asked.includes('/portal/console/api/mycard?span=today') && asked.includes('/finance/mine/api') && asked.includes('/portal/console/api/mynetmissed'), asked);
  run('https://x.test/finance/mine?as=shavez', (w2, a2) => {
    ok('N5 the owner preview asks for his answers (?as=shavez)', a2.includes('/finance/mine/api?as=shavez') && a2.includes('/finance/aaj/api/list?as=shavez')
       && a2.includes('/portal/console/api/card/shavez?span=today') && a2.includes('/portal/console/api/mynetmissed?as=shavez'), a2);
    console.log('RESULT S1355-JS ' + R.filter(Boolean).length + '/' + R.length); process.exit(0); });
});
