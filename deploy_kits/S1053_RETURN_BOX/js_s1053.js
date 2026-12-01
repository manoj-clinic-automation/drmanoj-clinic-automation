// js_s1053.js -- S1053's Add to return script on the REAL Expiry watch page (the walk's copy), in jsdom; fetch is made up here.
// node js_s1053.js <page.html>   (NODE_PATH must reach jsdom)
const fs = require("fs"); const { JSDOM } = require("jsdom");
const html = fs.readFileSync(process.argv[2], "utf8");
const posts = []; let missing = false;
function hit(q){ if (missing) return {ok:true,hits:[]};
  const near = JSON.parse(html.match(/id="s1053d">(.*?)<\/script>/)[1]).near.find(x => x.item === q);
  return {ok:true, hits:[{item:q, packing:"1*10", batches:[
    {sup:"S1",supplier:"DEALER ONE",batch:"OLD1",bill_no:"11",bill_date:"2026-01-14",rate_p:3642,packing:"1*10"},
    {sup:"S2",supplier:"DEALER TWO",batch:(near?near.batch:"Z9"),bill_no:"22",bill_date:"2026-05-14",rate_p:1900,packing:"1*10"}]}]}; }
const dom = new JSDOM(html, { runScripts: "dangerously", url: "https://followup.dr-manoj.in/finance/sanjeevni/expiry",
  beforeParse(w){ w.fetch = (u, o) => { const r = (j) => Promise.resolve({ json: () => Promise.resolve(j) });
    if (String(u).includes("/items?q=")) return r(hit(decodeURIComponent(String(u).split("q=")[1])));
    if (String(u).includes("/act")) { posts.push(JSON.parse(o.body)); return r({ok:true, rno:"R-0099"}); }
    return r({}); }; } });
const w = dom.window, d = w.document, wait = () => new Promise(r => setTimeout(r, 30));
function ck(n, ok, det){ console.log((ok ? "GREEN " : "RED   ") + n + (ok ? "" : " -- " + det)); }
function sec(n){ return [...d.querySelectorAll("details")].find(x => { const h = x.querySelector("summary h3"); return h && h.textContent.trim().startsWith(n + " ") && !x.classList.contains("inner"); }); }
(async () => {
  await wait();
  const D = JSON.parse(d.getElementById("s1053d").textContent);
  const nearRows = [...sec(2).querySelectorAll("tr")].filter(t => t.querySelectorAll("td").length >= 5);
  const withBtn = nearRows.filter(t => t.lastChild.querySelector("button")), withChip = nearRows.filter(t => t.lastChild.textContent.startsWith("In return"));
  const bx = (D.box || [])[0] || {}; const eto = [...sec(2).querySelectorAll("tr"), ...sec(3).querySelectorAll("tr")].find(t => t.querySelectorAll("td").length >= 5 && t.firstChild.childNodes[0].nodeValue.trim() === bx.item);
  ck("J1 every Near expiry row has Add to return or its chip; the row already in the box shows 'In return R-…'",
     nearRows.length === D.near.length && withBtn.length + withChip.length === nearRows.length && eto && eto.lastChild.textContent.indexOf("In return " + bx.rno) === 0,
     nearRows.length + " " + withBtn.length + " " + withChip.length);
  const tabs = [...sec(2).querySelectorAll("table"), ...sec(3).querySelectorAll("table")];
  const even = tabs.every(t => { const h = t.querySelector("tr").children.length; return [...t.querySelectorAll("tr")].every(r => { const tds = r.children; return tds.length === h || (tds.length === 1 && +tds[0].getAttribute("colspan") === h); }); });
  ck("J5 the tables stay even (a header cell added; group and gap rows widened)", even, "uneven");
  const tr = withBtn[0], item = tr.firstChild.childNodes[0].nodeValue.trim(), batch = tr.children[1].textContent.trim();
  const nx = D.near.find(x => x.item === item && x.batch === batch);
  tr.lastChild.querySelector("button").click(); await wait(); await wait();
  const f = tr.nextSibling, sel = f.querySelector("select"), q = f.querySelector("input"), bs = [...f.querySelectorAll("button")];
  const on = bs.filter(b => /background:#0F5F5F|background: rgb\(15, 95, 95\)/.test(b.getAttribute("style") || "")).map(b => b.textContent);
  ck("J2 the form opens on the row's own batch, its stock in whole strips, Near expiry chosen",
     f.getAttribute("data-s1053") === "1" && sel.value === "1" && q.value === String(Math.max(1, Math.floor(nx.units / nx.pack))) && on.includes("Near expiry") && bs.length === 7,
     [sel.value, q.value, on.join("|"), bs.length]);
  q.value = "2"; q.dispatchEvent(new w.Event("input"));
  const go = bs.find(b => b.textContent.startsWith("Add to return"));
  ck("J2b the button names the value at the batch's purchase rate", go.textContent === "Add to return · ₹38", go.textContent);
  go.click(); await wait(); await wait();
  const p = posts[posts.length - 1] || {};
  ck("J3 Add posts to the returns desk's own door: add, the medicine, the batch, its dealer, 2, expiry -- then the chip",
     p.do === "add" && p.item === item && p.batch === batch && p.sup === "S2" && p.qty === 2 && p.reason === "expiry"
     && !(tr.nextSibling && tr.nextSibling.getAttribute && tr.nextSibling.getAttribute("data-s1053")) && tr.lastChild.textContent.startsWith("In return R-0099 · DEALER TWO · 2 strips"),
     JSON.stringify(p) + " " + tr.lastChild.textContent);
  const dr = [...sec(3).querySelectorAll("tr")].find(t => t.querySelectorAll("td").length >= 5 && t.lastChild.querySelector("button"));
  dr.lastChild.querySelector("button").click(); await wait(); await wait();
  const f2 = dr.nextSibling, on2 = [...f2.querySelectorAll("button")].filter(b => /background:#0F5F5F/.test(b.getAttribute("style") || "")).map(b => b.textContent);
  ck("J4 a Dump row opens on the newest batch bought with Not selling chosen", f2.querySelector("select").value === "0" && on2.includes("Not selling"), [f2.querySelector("select").value, on2]);
  [...f2.querySelectorAll("button")].find(b => b.textContent === "Cancel").click(); await wait();
  ck("J4b Cancel closes the form, the button stays", !(dr.nextSibling && dr.nextSibling.getAttribute && dr.nextSibling.getAttribute("data-s1053")) && dr.lastChild.querySelector("button"), "still open");
  missing = true; const t3 = withBtn[1]; t3.lastChild.querySelector("button").click(); await wait(); await wait();
  ck("J6 a medicine with no purchase bill found: says so, nothing posted", t3.nextSibling.textContent.indexOf("No purchase bill") === 0 && posts.length === 1, t3.nextSibling.textContent);
})();
