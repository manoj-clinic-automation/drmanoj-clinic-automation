// walk_s1354_js.js -- S1354's browser walk (jsdom, made-up answers): node walk_s1354_js.js <bhawna.html> <sukhveer.html> <jsdom dir>
const fs = require('fs'), path = require('path'); const JD = require(path.join(process.argv[4], 'node_modules', 'jsdom'));
const A = {'/finance/lab/api/bhawna_home': {ok: true, counts: {samples: 4}, critical: [], urgent: [], pending: [],
  alerts: {n: 3, red_n: 1, url: '/finance/lab/alerts', items: [{kind: 'k', level: 'amber', title: 'Report given on balance', text: 'two', at: '10:05', url: '/finance/lab/alerts/2'},
                                                                {kind: 'k', level: 'red', title: 'Off-time result: retest', text: 'one', at: '09:40', url: '/finance/lab/alerts/1'},
                                                                {kind: 'k', level: 'blue', title: 'Laptop closed early', text: '', at: '', url: null}]}},
  '/finance/lab/api/staff_home': {ok: true, counts: {}, offtime: {rows: [{ipd: '12', at: '22:10', tests: 'CBC', say: 'Retest', tone: 'red', url: '/finance/lab/offtime/do?e=7'}, {ipd: '13', say: 'OK', tone: 'green'}]}}};
let R = []; function ok(n, c, w) { R.push(!!c); console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : ' -- ' + w)); }
function run(f, cb) { const d = new JD.JSDOM(fs.readFileSync(f, 'utf8'), {runScripts: 'dangerously', url: 'https://x.test/finance/mine', beforeParse(w) {
  w.fetch = u => { const k = u.split('?')[0]; const v = A[k]; return Promise.resolve({ok: !!v, json: () => Promise.resolve(v ? JSON.parse(JSON.stringify(v)) : {ok: false})}); }; w.scrollTo = () => {}; }});
  setTimeout(() => cb(d.window), 300); }
run(process.argv[2], w => {
  const lb = w.document.getElementById('labbody'), t = lb.textContent, links = [...lb.querySelectorAll('a')].map(a => a.getAttribute('href'));
  ok('B1 alerts drawn: 3 · 1 red, red first', /Alerts · 3 · 1 red/.test(t) && t.indexOf('retest') < t.indexOf('Report given'), t.slice(0, 200));
  ok('B2 a row with a url opens it; one without is not a link; Open all', links.includes('/finance/lab/alerts/1') && links.includes('/finance/lab/alerts/2') && links.includes('/finance/lab/alerts') && /Laptop closed early/.test(t), links);
  run(process.argv[3], w2 => {
    const L = w2.document.getElementById('olines'), as = [...L.querySelectorAll('a.oln')];
    ok('B3 Sukhveer: the off-time row with a url is a link to it, the other is not', as.length === 1 && as[0].getAttribute('href') === '/finance/lab/offtime/do?e=7' && L.querySelectorAll('.oln').length === 2, L.innerHTML.slice(0, 200));
    console.log('RESULT S1354-JS ' + R.filter(Boolean).length + '/' + R.length); process.exit(0); });
});
