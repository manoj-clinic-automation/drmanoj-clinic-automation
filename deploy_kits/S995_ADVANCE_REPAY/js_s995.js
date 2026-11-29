// js_s995.js -- kit S995: the chooser on the real pages (rendered by the TO file), driven in jsdom.
// Usage: node js_s995.js ENTRY_HTML REPAY_HTML      (prints 'JS S995: n/m, k FAIL' last)
const fs = require("fs");
const { JSDOM } = require("jsdom");
let ok = 0, n = 0;
function t(name, cond) { n++; if (cond) { ok++; console.log("PASS " + name); } else console.log("FAIL " + name); }
// jsdom lacks a form's named-element properties (form.amount), which every browser has: add them first.
const POLY = "<script>document.querySelectorAll('form').forEach(function(f){Array.prototype.forEach.call(f.elements,"
  + "function(e){if(e.name&&!(e.name in f)){Object.defineProperty(f,e.name,{configurable:true,get:function(){"
  + "var x=f.elements.namedItem(e.name);return x;}});}});});</script>";
function load(p) {
  const html = fs.readFileSync(p, "utf8").split("<script>").join(POLY + "<script>");
  const dom = new JSDOM(html, { runScripts: "dangerously", pretendToBeVisual: true });
  dom.window.HTMLElement.prototype.scrollIntoView = function () {};
  return dom.window;
}
function fire(w, el, type) { el.dispatchEvent(new w.Event(type, { bubbles: true })); }
function submit(w, f) { const ev = new w.Event("submit", { bubbles: true, cancelable: true }); f.dispatchEvent(ev); return !ev.defaultPrevented; }

// ---------------- the entry form
let w = load(process.argv[2]), d = w.document, f = d.getElementById("ef");
const cat = d.getElementById("cat"); cat.value = "ADVANCE_ISSUE"; fire(w, cat, "change");
f.amount.value = "9000"; fire(w, f.amount, "input");
d.getElementById("am").value = "2026-11"; fire(w, d.getElementById("am"), "change");
t("J1 at first 'All from one month' is chosen and the instalment box is hidden",
  d.querySelector("input[name=rmode]:checked").value === "full" && d.getElementById("rp_box").style.display === "none");
t("J2 a 'full' save sends no schedule", submit(w, f) && d.getElementById("rp_sched").value === "");
d.querySelector("input[name=rmode][value=inst]").checked = true; fire(w, d.querySelector("input[name=rmode][value=inst]"), "change");
t("J3 'In instalments' opens: 3 equal rows from Nov 2026, 3,000 each, adds up",
  d.getElementById("rp_box").style.display === "" && d.querySelectorAll("#rp_rows input[data-m]").length === 3
  && d.getElementById("rp_start").value === "2026-11"
  && [...d.querySelectorAll("#rp_rows input[data-m]")].every(x => x.value === "3000" && x.readOnly)
  && d.getElementById("rp_sum").textContent.indexOf("✓") >= 0);
t("J4 equal save sends 2026-11:3000,2026-12:3000,2027-01:3000",
  submit(w, f) && d.getElementById("rp_sched").value === "2026-11:3000,2026-12:3000,2027-01:3000");
// HIS case: 4 instalments, his own amounts 3000 / 2000 / 2000 / 2000
const nEl = d.getElementById("rp_n"); nEl.value = "4"; fire(w, nEl, "input");
d.querySelector("input[name=rp_kind][value=own]").checked = true; fire(w, d.querySelector("input[name=rp_kind][value=own]"), "change");
const ins = [...d.querySelectorAll("#rp_rows input[data-m]")];
t("J5 four rows Nov..Feb, editable for his own amounts",
  ins.length === 4 && ins.map(x => x.getAttribute("data-m")).join() === "2026-11,2026-12,2027-01,2027-02" && !ins[0].readOnly);
ins[0].value = "3000"; ins[1].value = "2000"; ins[2].value = "2000"; ins[3].value = "1000"; fire(w, ins[3], "input");
t("J6 not adding up: the total says so and the save is STOPPED",
  d.getElementById("rp_sum").textContent.indexOf("must match") >= 0 && submit(w, f) === false);
ins[3].value = "2000"; fire(w, ins[3], "input");
t("J7 HIS ASK adds up and sends 2026-11:3000,2026-12:2000,2027-01:2000,2027-02:2000",
  submit(w, f) && d.getElementById("rp_sched").value === "2026-11:3000,2026-12:2000,2027-01:2000,2027-02:2000");
const li = f.interest;
if (li) { li.checked = true; fire(w, li, "change"); }
t("J8 an interest-bearing loan hides the choice and shows its monthly instalment; no schedule sent",
  !!li && d.getElementById("rp_modes").style.display === "none" && d.getElementById("f_li").style.display === ""
  && submit(w, f) && d.getElementById("rp_sched").value === "");

// ---------------- the change page (an advance already on HIS schedule)
w = load(process.argv[3]); d = w.document; f = d.getElementById("rf");
const rows2 = [...d.querySelectorAll("#rp_rows input[data-m]")];
t("J9 the change page opens on its present instalments (own amounts, 4 rows, 3,000 first)",
  d.querySelector("input[name=rmode]:checked").value === "inst" && rows2.length === 4 && rows2[0].value === "3000"
  && rows2[1].value === "2000" && d.querySelector("input[name=rp_kind]:checked").value === "own");
t("J10 saving it unchanged sends the same schedule",
  submit(w, f) && d.getElementById("rp_sched").value === "2026-11:3000,2026-12:2000,2027-01:2000,2027-02:2000");
d.querySelector("input[name=rmode][value=full]").checked = true; fire(w, d.querySelector("input[name=rmode][value=full]"), "change");
t("J11 'All from the salary of' sends no schedule and carries its month box",
  submit(w, f) && d.getElementById("rp_sched").value === "" && !!f.querySelector("input[name=full_month]"));
console.log("JS S995: " + ok + "/" + n + ", " + (n - ok) + " FAIL");
