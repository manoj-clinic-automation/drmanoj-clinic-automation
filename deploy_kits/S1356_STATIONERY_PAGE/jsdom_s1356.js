// jsdom_s1356.js <page.html> <issue.html> -- kit S1356: the two pages' scripts run in a DOM (made-up rows from the walk).
const fs = require('fs'); const { JSDOM } = require('jsdom');
let n = 0, bad = 0; function ck(name, ok) { n++; if (!ok) bad++; console.log((ok ? 'GREEN ' : 'RED   ') + name); }
function load(f, url) { return new JSDOM(fs.readFileSync(f, 'utf8'), { runScripts: 'dangerously', url: url, pretendToBeVisual: true }); }
// the owner's page: tabs filter the rows; a 'data-open' link opens its fold
let d = load(process.argv[2], 'https://x.test/scanapp/stationery').window.document;
const vis = () => Array.from(d.querySelectorAll('table.st tr[data-kind]')).filter(r => r.style.display !== 'none');
ck('J1 page: All shows every row', vis().length === d.querySelectorAll('table.st tr[data-kind]').length && vis().length >= 5);
d.querySelector('.tabs button[data-k="reg"]').click();
ck('J2 page: Regular shows only the regular rows, its tab marked', vis().every(r => r.getAttribute('data-kind') === 'reg') && vis().length === 3 && d.querySelector('.tabs button[data-k="reg"]').classList.contains('on'));
d.querySelector('.tabs button[data-k="flag"]').click();
ck('J3 page: Needs a look shows only flagged rows', vis().length >= 1 && vis().every(r => r.getAttribute('data-flag') === '1'));
d.querySelector('.tabs button[data-k="lab"]').click();
ck('J4 page: an empty tab says Nothing here', vis().length === 0 && d.getElementById('s1356none').style.display === '');
d.querySelector('a[data-open=s1356recv]').click();
ck('J5 page: Received opens its fold', d.getElementById('s1356recv').open === true);
let dw = load(process.argv[2], 'https://x.test/scanapp/stationery#s568items').window.document;
ck('J6 page: a return to #s568items (after an item Save) opens Settings', dw.getElementById('s1356set').open === true);
// the issue screen
let w = load(process.argv[3], 'https://x.test/scanapp/stationery/diya'), i = w.window.document;
const S = i.getElementById('s1356save'), B = i.getElementById('s1356bk');
const it = (name) => Array.from(i.querySelectorAll('.it')).find(b => b.getAttribute('data-name') === name);
ck('J7 issue: Save grey and asks who first', S.disabled && /Pehle chuno/.test(S.textContent));
it('WALK Register 104').click();
ck('J8 issue: a tap adds the item at 1 (a q<id> field), the item marked', B.querySelectorAll('.bk').length === 1 && B.querySelector('input').value === '1' && /^q\d+$/.test(B.querySelector('input').name) && it('WALK Register 104').classList.contains('on'));
it('WALK Register 104').click();
ck('J9 issue: a second tap makes it 2', B.querySelector('input').value === '2');
const rec = Array.from(i.querySelectorAll('input[name=place]')).find(x => x.value === 'reception'); rec.checked = true; rec.dispatchEvent(new w.window.Event('change', { bubbles: true }));
ck('J10 issue: a place chosen -> Save karo — 1 item, Reception', !S.disabled && S.textContent === 'Save karo — 1 item, Reception');
B.querySelector('.bk button').click(); B.querySelector('.bk button').click();
ck('J11 issue: − twice takes it out of the basket; Save grey again', B.querySelectorAll('.bk').length === 0 && S.disabled);
const lab = Array.from(i.querySelectorAll('input[name=place]')).find(x => x.value === 'lab'); lab.checked = true; lab.dispatchEvent(new w.window.Event('change', { bubbles: true }));
ck('J12 issue: Lab chosen -> the item the Lab got most comes first, the hint says so', i.querySelector('#s1356list .it').getAttribute('data-name') === 'WALK Register 104' && /aksar/.test(i.getElementById('s1356hint').textContent));
const q = i.getElementById('s1356q'); q.value = 'a4'; q.dispatchEvent(new w.window.Event('input', { bubbles: true }));
ck('J13 issue: the search shows only matching items', Array.from(i.querySelectorAll('.it')).filter(b => b.style.display !== 'none').map(b => b.getAttribute('data-name')).join() === 'WALK A4 paper');
const id = it('WALK A4 paper').getAttribute('data-id');
let w2 = load(process.argv[3], 'https://x.test/scanapp/stationery/diya?item=' + id), i2 = w2.window.document;
ck('J14 issue: ?item=<id> starts the basket with that item', i2.querySelectorAll('#s1356bk .bk').length === 1 && i2.querySelector('#s1356bk input').name === 'q' + id);
const f2 = i2.getElementById('s1356f'); const ev = new w2.window.Event('submit', { cancelable: true }); f2.dispatchEvent(ev);
ck('J15 issue: Save with no place is stopped in the page', ev.defaultPrevented);
console.log('JSDOM ' + (n - bad) + '/' + n);
