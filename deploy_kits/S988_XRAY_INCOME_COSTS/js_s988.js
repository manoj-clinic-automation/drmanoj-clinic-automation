// js_s988.js -- kit S988: the Income & costs tab's own browser script, run in jsdom on the page check_s988.py drew, with a made-up
// Scan App feed. Checks every month's costs, net and running net, the year's costs and net, the film sizes, and the two failure roads
// (the feed answers a sign-in page; the feed lacks a month). Usage: node js_s988.js PAGE.html [--expect-red]. Counts only.
const fs = require('fs'); const { JSDOM } = require(process.env.JSDOM_PATH || 'jsdom');
const html = fs.readFileSync(process.argv[2], 'utf8'); const red = process.argv.includes('--expect-red');
const ok = []; const chk = (n, c) => { ok.push(!!c); console.log((c ? 'PASS ' : 'FAIL ') + n); };
function g3(n){let s=String(n);if(s.length<=3)return s;let h=s.slice(0,-3),t=s.slice(-3),p=[];while(h.length>2){p.unshift(h.slice(-2));h=h.slice(0,-2);}if(h)p.unshift(h);return p.join(',')+','+t;}
function rs(v){const n=Math.round(v);return (n<0?'-':'')+'Rs '+g3(Math.abs(n));}
function run(feed, cb){
  let asked = '';
  const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'https://followup.dr-manoj.in/finance/slips/xray?tab=costs',
    beforeParse(w){ w.fetch = (u, o) => { asked = u + '|' + (o && o.credentials); return Promise.resolve(feed()); }; } });
  setTimeout(() => cb(dom.window.document, asked), 300);
}
const doc0 = new JSDOM(html).window.document;
const months = [...doc0.querySelectorAll('details.ic')].map(e => [e.getAttribute('data-ym'), e.getAttribute('data-inc')]);
const rows = months.map(([ym], i) => ({ ym, films: 1000 + i * 111.5, papers: 50 * i, machines: 1000, batteries: i % 2 ? 250.25 : 0 }));
rows.forEach(r => { r.total = r.films + r.papers + r.machines + r.batteries; });
const resp = (body, ct, status) => ({ ok: (status || 200) < 300, status: status || 200, headers: { get: () => ct }, json: () => Promise.resolve(body) });
const fz = {}; if (months.length) fz[months[0][0]] = { '8×10': { boxes: 2, rs: 4000, nobox: 0 }, '11×14': { boxes: 0, rs: 3000, nobox: 1 } };
const feedA = () => resp({ ok: true, rows: rows.slice().reverse(), total: rows.reduce((a, r) => a + r.total, 0), films_by_size: fz }, 'application/json');
run(feedA, (d, asked) => {
  chk('J0 the page has month rows with income', months.length > 0 && months.some(m => m[1] !== ''));
  chk('J1 the feed is asked once, the same origin, his session', /\/scanapp\/xray\/api\/fy\?ym=\d{4}-\d\d\|same-origin$/.test(asked));
  const els = [...d.querySelectorAll('details.ic')]; let good = true, runv = null, ytot = 0, yinc = 0, ysince = 0;
  const byym = {}; rows.forEach(r => byym[r.ym] = r);
  els.slice().reverse().forEach(el => { const ym = el.getAttribute('data-ym'), ip = el.getAttribute('data-inc'), c = byym[ym];
    const t = s => el.querySelector('[data-ic=' + s + ']').textContent;
    ytot += c.total; if (t('cost') !== rs(c.total)) good = false;
    if (ip === '') { if (t('net') !== '—' || t('run') !== '—') good = false; return; }
    const inc = parseInt(ip, 10) / 100, net = inc - c.total; runv = (runv || 0) + net; yinc += inc; ysince += c.total;
    if (t('net') !== rs(net) || t('run') !== rs(runv)) good = false; });
  chk('J2 every month: costs = the feed total; net = income - costs; running net added up from the first month with income', good);
  chk('J3 the year: costs = the feed months added up; net = income - costs of the months with income',
      d.querySelector('[data-ic=ytot]').textContent === rs(ytot) && d.querySelector('[data-ic=ynet]').textContent === rs(yinc - ysince));
  chk('J4 the year says the costs of the months with income when they differ', ysince === ytot || d.querySelector('[data-ic=ysince]').textContent.indexOf(rs(ysince)) >= 0);
  const l0 = els.find(e => e.getAttribute('data-ym') === months[0][0]).querySelector('[data-ic=lines]').textContent;
  chk('J5 the open month lists films, papers, service and batteries, and the film sizes bought (before credit notes)', ['before any credit note', 'X-ray films', 'Papers marked for X-ray', 'Service, AMC and repairs', 'Batteries', '8×10 · 2 boxes', 'Rs 4,000', '11×14', 'boxes not read on 1'].every(w => l0.indexOf(w) >= 0));
  chk('J6 no warning when the feed answers', d.getElementById('ic-warn').hidden === true);
  chk('J7 a loss shows red, a gain green', [...d.querySelectorAll('[data-ic=net]')].every(e => e.textContent === '—' || (e.textContent[0] === '-' ? /ic-neg/.test(e.className) : /ic-pos/.test(e.className))));
  run(() => resp(null, 'text/html', 200), (d2) => {
    chk('J8 a sign-in page instead of the feed: the warning shows, every cost cell a dash', d2.getElementById('ic-warn').hidden === false
        && [...d2.querySelectorAll('[data-ic=cost]')].every(e => e.textContent === '—') && d2.querySelector('[data-ic=ytot]').textContent === '—');
    const part = () => resp({ ok: true, rows: rows.filter(r => r.ym !== months[0][0]), total: 0, films_by_size: {} }, 'application/json');
    run(part, (d3) => {
      const e0 = [...d3.querySelectorAll('details.ic')].find(e => e.getAttribute('data-ym') === months[0][0]);
      chk('J9 a month the feed lacks: costs a dash and said so, the others filled', e0.querySelector('[data-ic=cost]').textContent === '—'
          && /no figures for this month/.test(e0.querySelector('[data-ic=lines]').textContent) && d3.querySelector('[data-ic=ytot]').textContent !== '…');
      const incm = months.filter(m => m[1] !== '').map(m => m[0]);          // newest first
      const drop = incm[incm.length - 1];                                       // the oldest month with income
      const part2 = () => resp({ ok: true, rows: rows.filter(r => r.ym !== drop), total: 0, films_by_size: {} }, 'application/json');
      run(part2, (d4) => {
        const el = ym => [...d4.querySelectorAll('details.ic')].find(e => e.getAttribute('data-ym') === ym);
        const later = incm.filter(m => m > drop);
        chk('J10 a month with income the feed lacks: its net and running net a dash, every later running net a dash, the year says so',
            el(drop).querySelector('[data-ic=net]').textContent === '—' && el(drop).querySelector('[data-ic=run]').textContent === '—'
            && later.every(m => el(m).querySelector('[data-ic=run]').textContent === '—' && el(m).querySelector('[data-ic=net]').textContent !== '…')
            && /could not be read/.test(d4.querySelector('[data-ic=ysince]').textContent));
        const h2 = html.replace("data-ym='" + drop + "' data-inc='" + months.find(m => m[0] === drop)[1] + "'", "data-ym='" + drop + "' data-inc='err'");
        const dom = new JSDOM(h2, { runScripts: 'dangerously', url: 'https://followup.dr-manoj.in/finance/slips/xray?tab=costs',
          beforeParse(w){ w.fetch = () => Promise.resolve(feedA()); } });
        setTimeout(() => { const d5 = dom.window.document, e5 = [...d5.querySelectorAll('details.ic')].find(e => e.getAttribute('data-ym') === drop);
          chk('J11 a month whose income could not be read: its net and running net a dash, the year says so', h2 !== html
              && e5.querySelector('[data-ic=net]').textContent === '—' && e5.querySelector('[data-ic=run]').textContent === '—'
              && /could not be read/.test(d5.querySelector('[data-ic=ysince]').textContent));
          const n = ok.filter(Boolean).length; console.log('JS S988: ' + n + '/' + ok.length + ', ' + (ok.length - n) + ' FAIL');
          process.exit(red ? (n < ok.length ? 0 : 1) : (n === ok.length ? 0 : 1)); }, 300);
      });
    });
  });
});
