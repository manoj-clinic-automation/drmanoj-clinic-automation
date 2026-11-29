// js_s993.js -- kit S993: the costing's browser half on the pages check_s992.py drew (Today and Income & costs), in jsdom with a
// made-up Scan App feed. November is the control (his design: 165 X-rays, income Rs 89,400, bills films 11,858 . papers 0 . AMC
// 5,417 . batteries 2,180). Also: every month's costs = bills + his running costs (worked again by check_s992 in plain arithmetic),
// net, per X-ray, running net, the year; the feed failing (a sign-in page) and lacking a month; the break-even not reached.
// Usage: node js_s993.js OUT_DIR [--expect-red]. Counts and sums only.
const fs = require('fs'); const path = require('path'); const { JSDOM } = require(process.env.JSDOM_PATH || 'jsdom');
const dir = process.argv[2]; const red = process.argv.includes('--expect-red');
const T = fs.readFileSync(path.join(dir, 'today.html'), 'utf8'), C = fs.readFileSync(path.join(dir, 'costs.html'), 'utf8');
const E = JSON.parse(fs.readFileSync(path.join(dir, 'expect.json'), 'utf8'));
const ok = []; const chk = (n, c) => { ok.push(!!c); console.log((c ? 'PASS ' : 'FAIL ') + n); };
function g3(n){let s=String(n);if(s.length<=3)return s;let h=s.slice(0,-3),t=s.slice(-3),p=[];while(h.length>2){p.unshift(h.slice(-2));h=h.slice(0,-2);}if(h)p.unshift(h);return p.join(',')+','+t;}
function rs(v){const n=Math.round(v);return (n<0?'-':'')+'Rs '+g3(Math.abs(n));}
const resp = (body, ct, status) => ({ ok: (status || 200) < 300, status: status || 200, headers: { get: () => ct }, json: () => Promise.resolve(body) });
function run(html, url, feed){ return new Promise(res => { let asked = '';
  const dom = new JSDOM(html, { runScripts: 'dangerously', url, beforeParse(w){ w.fetch = (u, o) => { asked = u + '|' + (o && o.credentials); return Promise.resolve(feed()); }; } });
  setTimeout(() => res([dom.window.document, asked]), 400); }); }
const NOV = { ym: E.ym, films: 11858, papers: 0, machines: 5417, batteries: 2180 }; NOV.total = NOV.films + NOV.papers + NOV.machines + NOV.batteries;
const rows = E.want.map((ym, i) => ym === E.ym ? NOV : ({ ym, films: 1000 + i * 111.5, papers: 50 * i, machines: 1000, batteries: i % 2 ? 250.25 : 0 }));
rows.forEach(r => { r.total = r.films + r.papers + r.machines + r.batteries; });
const feedA = () => resp({ ok: true, rows: rows.slice().reverse(), films_by_size: { [E.ym]: { '8×10': { boxes: 2, rs: 4000, nobox: 0 } } } }, 'application/json');
const bills = r => ({ v: r.films + r.papers, f: r.machines + r.batteries });
(async () => { try {
  // ---- Today
  let [d, asked] = await run(T, 'https://followup.dr-manoj.in/finance/slips/xray', feedA);
  const yv = E.yours[E.ym][0], yf = E.yours[E.ym][1], n = E.n[E.ym], inc = E.inc[E.ym] / 100;
  const V = NOV.films + NOV.papers + yv, F = NOV.machines + NOV.batteries + yf, A = V + F, fee = inc / n, be = Math.ceil(F / (fee - V / n) - 1e-9);
  const q = k => d.querySelector('[data-xc=' + k + ']');
  chk('T1 Today asks the feed for this month only, same origin, his session', asked === '/scanapp/xray/api/fy?ym=' + E.ym + '|same-origin');
  chk('T2 November control: 165 X-rays, income Rs 89,400', n === 165 && E.inc[E.ym] === 8940000);
  chk('T3 net after all costs = income - (bills + his running costs) = Rs 29,883 after the income tax Rs 13,946', q('net').textContent === rs(inc - A) && rs(inc - A) === 'Rs 29,883' && /xp-pos/.test(q('net').className));
  chk('T4 the real cost of one X-ray = all costs / X-rays = Rs 361 with the tax, of an average fee Rs 542', q('per').textContent.indexOf(rs(A / n)) === 0 && rs(A / n) === 'Rs 361' && q('per').textContent.indexOf('Rs 542') > 0);
  chk('T5 break-even = fixed / (fee - variable per X-ray), rounded up = 87 with the tax as a variable cost; this month 165, 78 above', be === 87 && q('be').textContent.indexOf('87 X-rays a month') === 0 && q('be').textContent.indexOf('78 above') > 0);
  chk('T8 before his first save Today says the figures are the starting ones', q('note').textContent.indexOf('starting figures') >= 0 && !q('note').hidden);
  chk('T6 the control lines: variable Rs 26,464 (Rs 12,518 + tax Rs 13,946); fixed Rs 33,053; all Rs 59,517', rs(V) === 'Rs 26,464' && rs(F) === 'Rs 33,053' && rs(A) === 'Rs 59,517');
  // a running month half gone: his fixed running costs halved on the lines, the break-even still on the whole month
  const cmRe = /(<script type='application\/json' id='xp-cm'>)(.*?)(<\/script>)/s; const cmv = JSON.parse(T.match(cmRe)[2].replace(/<\\\//g, '</'));
  const mm = cmv.m[E.ym]; mm.fxfull = mm.f.filter(x => x[1] === 'yours' || x[1] === '').reduce((a, x) => a + x[2], 0);
  mm.f = mm.f.map(x => (x[1] === 'yours' || x[1] === '') ? [x[0], x[1], x[2] / 2, x[3]] : x); mm.frac = 0.5;
  const T2 = T.replace(cmRe, (a, p, b, s) => p + JSON.stringify(cmv).replace(/<\//g, '<\\/') + s);
  [d] = await run(T2, 'https://followup.dr-manoj.in/finance/slips/xray', feedA);
  chk('T9 a half-gone month: the break-even still 87 on the whole month, against the X-rays it is on course for (330)', d.querySelector('[data-xc=be]').textContent.indexOf('87 X-rays a month') === 0
      && d.querySelector('[data-xc=be]').textContent.indexOf('on course for 330') > 0);
  mm.frac = 1 / 30; const T3 = T.replace(cmRe, (a, p, b, s) => p + JSON.stringify(cmv).replace(/<\//g, '<\\/') + s);
  [d] = await run(T3, 'https://followup.dr-manoj.in/finance/slips/xray', feedA);
  chk('T10 the first days of a month: no forecast, "too early in the month to say"', d.querySelector('[data-xc=be]').textContent.indexOf('too early') > 0 && d.querySelector('[data-xc=be]').textContent.indexOf('on course') < 0);
  [d] = await run(T, 'https://followup.dr-manoj.in/finance/slips/xray', () => resp('<html>sign in</html>', 'text/html'));
  chk('T7 the feed answers a sign-in page: dashes and a plain note, no figure made up', d.querySelector('[data-xc=net]').textContent === '—' && !d.querySelector('[data-xc=note]').hidden);
  // ---- Income & costs
  [d, asked] = await run(C, 'https://followup.dr-manoj.in/finance/slips/xray?tab=costs', feedA);
  chk('J1 the feed is asked once, the same origin, his session', /\/scanapp\/xray\/api\/fy\?ym=\d{4}-\d\d\|same-origin$/.test(asked));
  const els = [...d.querySelectorAll('details.ic')]; let good = true, run_ = null, ytot = 0, ysince = 0, yinc = 0, yn = 0;
  const by = {}; rows.forEach(r => by[r.ym] = r);
  els.slice().reverse().forEach(el => { const ym = el.getAttribute('data-ym'), ip = el.getAttribute('data-inc'), r = by[ym], b = bills(r), y = E.yours[ym];
    const t = s => el.querySelector('[data-ic=' + s + ']').textContent; const a = b.v + b.f + y[0] + y[1]; ytot += a;
    if (t('cost') !== rs(a)) good = false;
    const nn = E.n[ym]; if (nn && t('per') !== rs(a / nn)) good = false;
    if (ip === '') { if (t('net') !== '—' || t('run') !== '—') good = false; return; }
    const i = parseInt(ip, 10) / 100, net = i - a; run_ = (run_ || 0) + net; yinc += i; ysince += a; yn += nn;
    if (t('net') !== rs(net) || t('run') !== rs(run_)) good = false; });
  chk('J2 every month: costs = its bills + his running costs; per X-ray; net = income - costs; the running net from the first month with income', good);
  chk('J3 the year: costs (all) every month; net and cost per X-ray from the months with income', d.querySelector('[data-ic=ytot]').textContent === rs(ytot)
      && d.querySelector('[data-ic=ynet]').textContent === rs(yinc - ysince) && d.querySelector('[data-ic=yper]').textContent === rs(ysince / yn));
  const nov = els.find(e => e.getAttribute('data-ym') === E.ym), L = nov.querySelector('[data-ic=lines]').textContent;
  chk('J4 the open month: Variable and Fixed groups, bill / yours tags, All costs with per X-ray, the green break-even sentence',
      ['Variable', 'Fixed', 'X-ray films', 'bill', 'yours', 'Envelopes · 165 × Rs 4', 'Replacement fund · next machine Jul 2033', 'Staff · 29% of Rs 35,000',
       'AMC and service', 'Electricity and generator', 'Batteries', 'Cleaning and maintenance', 'paid back with interest, Jul 2023 – Jun 2026', 'Other (your estimate)',
       'All costs', rs(A) + ' · ' + rs(A / n) + ' per X-ray', 'Break-even: 87 X-rays a month.', 'Average fee Rs 542 − variable Rs 160 = Rs 381 per X-ray towards the fixed Rs 33,053',
       '165 X-rays, 78 above break-even', 'Income tax · 50% of income at 30% + 4% cess (44ADA)', '8×10 · 2 boxes'].every(w => L.indexOf(w) >= 0));
  chk('J5 no warning when the feed answers', d.getElementById('ic-warn').hidden === true);
  chk('J6 a loss shows red, a gain green', [...d.querySelectorAll('[data-ic=net]')].every(e => e.textContent === '—' || (e.textContent[0] === '-' ? /ic-neg/.test(e.className) : /ic-pos/.test(e.className))));
  [d] = await run(C, 'https://followup.dr-manoj.in/finance/slips/xray?tab=costs', () => resp('<html>sign in</html>', 'text/html'));
  chk('J7 the feed answers a sign-in page: the warning shows, every cost and net a dash', d.getElementById('ic-warn').hidden === false
      && [...d.querySelectorAll('[data-ic=cost],[data-ic=net],[data-ic=per],[data-ic=ytot]')].every(e => e.textContent === '—'));
  [d] = await run(C, 'https://followup.dr-manoj.in/finance/slips/xray?tab=costs', () => resp({ ok: true, rows: rows.map(r => r.ym === E.ym ? Object.assign({}, r, { machines: null }) : r) }, 'application/json'));
  const nm0 = [...d.querySelectorAll('details.ic')].find(e => e.getAttribute('data-ym') === E.ym);
  chk('J10 a bill missing from the feed row is a dash and said, not Rs 0', nm0.querySelector('[data-ic=cost]').textContent === '—' && nm0.querySelector('[data-ic=lines]').textContent.indexOf('incomplete') >= 0);
  [d] = await run(C, 'https://followup.dr-manoj.in/finance/slips/xray?tab=costs', () => resp({ ok: true, rows: rows.filter(r => r.ym !== E.ym) }, 'application/json'));
  const nv = [...d.querySelectorAll('details.ic')].find(e => e.getAttribute('data-ym') === E.ym);
  chk('J8 the feed lacks a month: that month says so, its net a dash, the year says it is left out', nv.querySelector('[data-ic=cost]').textContent === '—'
      && nv.querySelector('[data-ic=net]').textContent === '—' && d.querySelector('[data-ic=ysince]').textContent.indexOf('could not be read') >= 0);
  const big = rows.map(r => r.ym === E.ym ? Object.assign({}, r, { films: 120000, total: r.total + 108142 }) : r);
  [d] = await run(C, 'https://followup.dr-manoj.in/finance/slips/xray?tab=costs', () => resp({ ok: true, rows: big }, 'application/json'));
  const nb = [...d.querySelectorAll('details.ic')].find(e => e.getAttribute('data-ym') === E.ym).querySelector('[data-ic=lines]').textContent;
  chk('J9 a fee that does not cover the variable cost: break-even "not reached", no number made up', nb.indexOf('Break-even: not reached.') >= 0);
  } catch (e) { chk('X the page script could not run on this page (' + String(e && e.message || e).slice(0, 60) + ')', false); }
  const nok = ok.filter(Boolean).length; console.log('JS S993: ' + nok + '/' + ok.length + ', ' + (ok.length - nok) + ' FAIL');
  process.exit(red ? (nok < ok.length ? 0 : 1) : (nok === ok.length ? 0 : 1));
})();
