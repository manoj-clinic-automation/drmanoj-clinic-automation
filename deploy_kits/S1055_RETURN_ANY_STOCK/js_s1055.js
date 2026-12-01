// js_s1055.js -- S1055's form (the three cases) on the REAL Expiry watch page (the walk's copy), in jsdom; fetch is made up here.
const fs = require("fs"); const { JSDOM } = require("jsdom");
const html = fs.readFileSync(process.argv[2], "utf8");
const D0 = JSON.parse(html.match(/id="s1053d">(.*?)<\/script>/)[1]);
const NB = D0.dump.find(x => !D0.box.some(b => b.item === x.item)).item;            // made to have no bill here
const EX = D0.near[D0.near.length - 1];                                              // made to have its own batch on a bill
const posts = [];
function hit(q){ if (q === NB) return {ok:true,hits:[]};
  const bs = [{sup:"S1",supplier:"DEALER ONE",batch:"OTHER1",bill_no:"11",bill_date:"2026-09-14",rate_p:2500,packing:"1*10"},
              {sup:"S1",supplier:"DEALER ONE",batch:"OTHER2",bill_no:"12",bill_date:"2026-08-14",rate_p:2400,packing:"1*10"},
              {sup:"S2",supplier:"DEALER TWO",batch:"OTHER3",bill_no:"13",bill_date:"2026-07-14",rate_p:2300,packing:"1*10"}];
  if (q === EX.item) bs.push({sup:"S3",supplier:"DEALER THREE",batch:EX.batch,bill_no:"14",bill_date:"2026-06-14",rate_p:1000,packing:"1*10"});
  return {ok:true, hits:[{item:q, packing:"1*10", batches:bs}]}; }
const dom = new JSDOM(html, { runScripts: "dangerously", url: "https://followup.dr-manoj.in/finance/sanjeevni/expiry",
  beforeParse(w){ w.fetch = (u, o) => { const r = (j) => Promise.resolve({ json: () => Promise.resolve(j) });
    if (String(u).includes("/items?q=")) return r(hit(decodeURIComponent(String(u).split("q=")[1])));
    if (String(u).includes("/act")) { posts.push(JSON.parse(o.body)); return r({ok:true, rno:"R-0777"}); }
    return r({}); }; } });
const w = dom.window, d = w.document, wait = () => new Promise(r => setTimeout(r, 30));
function ck(n, ok, det){ console.log((ok ? "GREEN " : "RED   ") + n + (ok ? "" : " -- " + det)); }
function sec(n){ return [...d.querySelectorAll("details")].find(x => { const h = x.querySelector("summary h3"); return h && h.textContent.trim().startsWith(n + " ") && !x.classList.contains("inner"); }); }
function rowOf(n, item){ return [...sec(n).querySelectorAll("tr")].find(t => t.querySelectorAll("td").length >= 5 && t.firstChild.childNodes[0].nodeValue.trim() === item && t.lastChild.querySelector("button")); }
const btns = f => [...f.querySelectorAll("button")];
(async () => {
  await wait();
  // K1 shelf
  const SR = D0.near.find(x => x.item !== EX.item && x.item !== NB && rowOf(2, x.item));
  let tr = rowOf(2, SR.item); tr.lastChild.querySelector("button").click(); await wait(); await wait();
  let f = tr.nextSibling, sel = f.querySelector("select");
  const o1 = [...sel.options].map(o => o.textContent);
  ck("K1 a near batch on no bill: one option per dealer (rate from its newest bill), the note names the shelf's batch",
     o1.length === 2 && o1[0].startsWith("DEALER ONE · rate from bill 11") && f.textContent.includes("prints the shelf's batch " + SR.batch), o1.join(" | ") + " / " + f.textContent.slice(-200));
  btns(f).find(b => b.textContent.startsWith("Add to return")).click(); await wait(); await wait();
  let p = posts[posts.length - 1] || {};
  ck("K1b it posts the bill's batch for the rate and the shelf's batch and expiry for the slip",
     p.do === "add" && p.sup === "S1" && p.bill_batch === "OTHER1" && p.shelf_batch === SR.batch && p.shelf_expiry === SR.expiry && !p.batch && !p.nobill
     && tr.lastChild.textContent.startsWith("In return R-0777 · DEALER ONE"), JSON.stringify(p) + " " + tr.lastChild.textContent);
  // K2 no bill
  const nbSec = D0.near.some(x => x.item === NB) ? 2 : 3;
  tr = rowOf(nbSec, NB); tr.lastChild.querySelector("button").click(); await wait(); await wait();
  f = tr.nextSibling; sel = f.querySelector("select"); const flt = f.querySelector("input[type=search]");
  const n0 = posts.length;
  btns(f).find(b => b.textContent.startsWith("Add to return")).click(); await wait();
  ck("K2 no bill: a dealer search and the whole dealer list; Add without a dealer says so and posts nothing",
     flt && sel.options.length === D0.dealers.length + 1 && sel.value === "" && posts.length === n0 && f.textContent.includes("Pick the dealer it came from.")
     && btns(f).find(b => b.textContent.startsWith("Add to return")).textContent === "Add to return", [!!flt, sel.options.length, D0.dealers.length, sel.value, posts.length - n0]);
  const want = D0.dealers[2]; flt.value = want.supplier.slice(0, 5); flt.dispatchEvent(new w.Event("input"));
  const shown = [...sel.options].filter(o => o.value !== "").map(o => o.textContent);
  ck("K2b typing filters the dealers", shown.length >= 1 && shown.length < D0.dealers.length && shown.every(t => t.toUpperCase().includes(want.supplier.slice(0, 5).toUpperCase())), shown.length);
  sel.value = [...sel.options].find(o => o.textContent === want.supplier).value; sel.dispatchEvent(new w.Event("change"));
  btns(f).find(b => b.textContent.startsWith("Add to return")).click(); await wait(); await wait();
  p = posts[posts.length - 1] || {}; const nbx = (nbSec === 2 ? D0.near : D0.dump).find(x => x.item === NB);
  ck("K2c it posts no bill, the dealer picked, the row's packing (and its batch/expiry when the row has them); the chip after",
     p.nobill === true && p.sup === want.sup && p.item === NB && p.packing === nbx.packing && p.shelf_batch === (nbx.batch || "") && !p.bill_batch
     && tr.lastChild.textContent.startsWith("In return R-0777 · " + want.supplier), JSON.stringify(p));
  // K3 the bill holds the shelf's batch: as S1053
  tr = rowOf(2, EX.item);
  if (tr) { tr.lastChild.querySelector("button").click(); await wait(); await wait(); f = tr.nextSibling; sel = f.querySelector("select");
    btns(f).find(b => b.textContent.startsWith("Add to return")).click(); await wait(); await wait(); p = posts[posts.length - 1] || {};
    ck("K3 a batch the bills hold: the plain add, that bill's batch and dealer", sel.options.length === 4 && p.batch === EX.batch && p.sup === "S3" && !p.shelf_batch && !p.nobill, JSON.stringify(p)); }
  else ck("K3 a batch the bills hold: the plain add, that bill's batch and dealer", false, "no row");
})();
