// jsdom_s1362.js <stock.html> <check.html> <order.html> -- kit S1362: the stock page's, the check's and the order page's scripts in a DOM
// (made-up rows from the walk). The verdict is the last line: 'JSDOM <green>/<all>'.
const fs = require('fs'); const { JSDOM } = require('jsdom');
let n = 0, bad = 0; function ck(name, ok) { n++; if (!ok) bad++; console.log((ok ? 'GREEN ' : 'RED   ') + name); }
const w = new JSDOM(fs.readFileSync(process.argv[2], 'utf8'), { runScripts: 'dangerously', url: 'https://x.test/scanapp/procroom/stock' }), d = w.window.document;
const rows = Array.from(d.querySelectorAll('tr[data-id]')), row = nm => rows.find(r => r.getAttribute('data-name') === nm);
const B = d.getElementById('s1362make'), L = d.getElementById('s1362list');
const pre = rows.filter(r => (parseInt(r.querySelector('input').value || '0', 10) || 0) > 0);
ck('J1 the rows running low are already in the order list; the button counts them', pre.length > 0 && !B.disabled && B.textContent.indexOf('Make the order — ' + pre.length + ' item') === 0);
ck('J2 the list shows each one with its quantity', pre.every(r => L.textContent.indexOf(r.getAttribute('data-name') + ' — ') >= 0));
const sv = row('Savlon');
const q0 = parseInt(sv.querySelector('input').value || '0', 10) || 0;
sv.querySelector('button[data-d="1"]').click(); sv.querySelector('button[data-d="1"]').click();
ck('J3 + twice on Savlon: its box and the number go up by 2', sv.querySelector('input').value === String(q0 + 2) && sv.querySelector('.qv').textContent === String(q0 + 2));
for (let k = 0; k < 6; k++) sv.querySelector('button[data-d="-1"]').click();
ck('J4 − below zero stops at 0 and leaves the list', sv.querySelector('input').value === '' && sv.querySelector('.qv').textContent === '0' && L.textContent.indexOf('Savlon — ') < 0);
pre.forEach(r => { for (let k = 0; k < 20; k++) r.querySelector('button[data-d="-1"]').click(); });
ck('J5 everything taken out: the button is grey, "Nothing yet"', B.disabled && /Nothing yet/.test(L.textContent));
sv.querySelector('button[data-d="1"]').click();
const fd = new w.window.FormData(d.getElementById('s1362form'));
ck('J6 the form carries q<id> = 1 for Savlon only', fd.get('q' + sv.getAttribute('data-id')) === '1' && Array.from(fd.entries()).filter(e => /^q\d+$/.test(e[0]) && e[1]).length === 1);
d.getElementById('s1362form').dispatchEvent(new w.window.Event('submit', { cancelable: true }));
ck('J7 on submit the button greys ("Making the order…") so a second tap does nothing', B.disabled && /Making the order/.test(B.textContent));

const c = new JSDOM(fs.readFileSync(process.argv[3], 'utf8'), { runScripts: 'dangerously', url: 'https://x.test/scanapp/procroom/check/1' }), cd = c.window.document;
const hidden = () => Array.from(cd.querySelectorAll('tr.s1362add')).length;
const h0 = hidden();
cd.getElementById('s1362addl').click();
ck('J8 + Add a line shows one more line', h0 > 0 && hidden() === h0 - 1);
const sel = cd.querySelector('select[name="r1_item"]'), nm = sel.parentNode.querySelector('.s1362nm');
sel.value = 'ask'; sel.dispatchEvent(new c.window.Event('change', { bubbles: true }));
ck('J9 "Not on the list": the name box shows', nm.style.display === '');
sel.selectedIndex = 1; sel.dispatchEvent(new c.window.Event('change', { bubbles: true }));
ck('J10 an item of the list: the name box hides again', nm.style.display === 'none');
for (let k = 0; k < 10; k++) cd.getElementById('s1362addl').click();
ck('J11 all lines shown: the + Add a line button goes', hidden() === 0 && cd.getElementById('s1362addl').style.display === 'none');

const v = new JSDOM(fs.readFileSync(process.argv[4], 'utf8'), { runScripts: 'dangerously', url: 'https://x.test/scanapp/procroom/order/1' }), vd = v.window.document;
let posted = []; v.window.fetch = (u, o) => { posted.push([String(u), o && o.body]); return Promise.resolve({ json: () => Promise.resolve({ ok: true, id: 7 }), status: 200 }); };
v.window.navigator.clipboard = { writeText: () => Promise.resolve() };
vd.getElementById('s1362copy').click();
ck('J12 Copy marks the order (POST mark) and says Copied', posted.some(p => /order\/mark/.test(p[0])) && /Copied/.test(vd.getElementById('s1362said').textContent));
const sb = vd.getElementById('s1362send');
if (sb) { sb.click(); setTimeout(() => {
  const q = posted.find(p => /supplier-msg\/queue/.test(p[0]));
  ck('J13 Send: one call to the reception phone queue, kind procroom, no rate in it', !!q && JSON.parse(q[1]).kind === 'procroom' && JSON.parse(q[1]).text.indexOf('₹') < 0);
  ck('J14 after it: Queued, the button stays grey', /Queued/.test(vd.getElementById('s1362said').textContent) && sb.disabled);
  console.log('JSDOM ' + (n - bad) + '/' + n); process.exit(0); }, 50);
} else { ck('J13 Send (no phone on the made-up Vendors page): the button is grey and says Copy', !!vd.querySelector('button.b1[disabled]') && /Copy and send it/.test(vd.body.textContent)); console.log('JSDOM ' + (n - bad) + '/' + n); process.exit(0); }
