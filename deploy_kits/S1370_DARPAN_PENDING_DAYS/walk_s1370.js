// walk_s1370.js -- S1370_DARPAN_PENDING_DAYS: Darpan's page whole in jsdom, its reads stubbed with answers of the server's own shape.
// node walk_s1370.js <darpan_kal.html under test> <jsdom module dir> <answers.json: api/day by date + order, from a copy of the database>
const fs = require("fs");
const [HTML, JSD, PAY] = process.argv.slice(2);
const { JSDOM, VirtualConsole } = require(JSD);
const SRC = fs.readFileSync(HTML, "utf8"), LIVE = JSON.parse(fs.readFileSync(PAY, "utf8"));
const clone = o => JSON.parse(JSON.stringify(o));
const T0 = Date.parse("2026-12-15T06:30:00Z");                 // 15-Dec 12:00 IST: 'yesterday' is 14-Dec
const PEND = [{ date: "2026-12-10", expected_p: 464400, applied: true, online_provisional: 0, reminded: true },
              { date: "2026-12-12", expected_p: 1532900, applied: true, online_provisional: 1, reminded: false },
              { date: "2026-12-13", expected_p: null, applied: false, online_provisional: 1, reminded: false }];
function dayOf(o) { const d = clone(LIVE["2026-12-13"]); return Object.assign(d, { me: { kind: "staff", party: null }, order_sheet: { ok: true, refused: false, sheet: { date: "10-12", dawa: 22, suppliers: 8 } } }, o); }
async function open(path, day, order, asks) {
  const errs = [], vc = new VirtualConsole(); vc.on("jsdomError", e => { if (!/Could not load|not implemented/i.test(e.message)) errs.push(e.message); }); vc.on("error", e => errs.push("" + e));
  const dom = new JSDOM(SRC, { url: "https://x.test" + path, runScripts: "dangerously", virtualConsole: vc, beforeParse(w) {
    const D = w.Date; w.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(T0); } static now() { return T0; } };
    w.fetch = async u => { let j = { ok: false };
      if (/api\/day\?/.test(u)) j = day; else if (/s1328\/asks/.test(u)) j = { ok: true, asks: asks || [] };
      else if (/api\/order\/flow/.test(u)) j = { ok: false }; else if (/api\/order\?/.test(u)) j = order || { ok: false };
      return { ok: true, status: 200, json: async () => clone(j) }; }; } });
  await new Promise(r => setTimeout(r, 120));
  return { w: dom.window, d: dom.window.document, errs, t: id => ((dom.window.document.getElementById(id) || {}).textContent || "").replace(/\s+/g, " ") };
}
const R = []; function check(n, ok, x) { R.push(!!ok); console.log((ok ? "OK  " : "RED ") + n + (x ? "  [" + String(x).slice(0, 200) + "]" : "")); }
const REM = [{ kind: "remind", date: "2026-12-10", by: "manoj", party: "dr_manoj", amount_p: null }, { kind: "not_received", date: "2026-12-11", by: "bhawna", party: "dr_bhawna", amount_p: 1383100 }];
(async () => {
  let p = await open("/finance/darpan/kal", dayOf({ my_pending: PEND }), null, REM), b = p.d.getElementById("body");
  const box = p.d.getElementById("s1370pend"), rows = box ? [...box.querySelectorAll("[data-d]")] : [];
  check("J1 the list is first on the page with its three days, oldest first", box && b.firstElementChild === box && rows.map(r => r.dataset.d).join() === "2026-12-10,2026-12-12,2026-12-13", p.t("s1370pend"));
  check("J2 a row says 10-Dec, Thursday, the amount, and opens that day", rows[0] && /10-Dec · Thursday/.test(rows[0].textContent) && /₹4,644/.test(rows[0].textContent) && rows[0].querySelector("a").getAttribute("href") === "/finance/darpan/kal/2026-12-10");
  check("J3 the reminder is a mark on its own day; a day without its report says so", rows[0] && /याद दिलाया/.test(rows[0].textContent) && !/याद दिलाया/.test(rows[1].textContent) && /report अभी नहीं आई/.test(rows[2].textContent) && /bank बाकी/.test(rows[1].textContent));
  check("J4 the reminder is not told twice; 'not received' is still told, as 11-Dec", !/हिसाब अभी नहीं लिखा/.test(p.t("s1328asks")) && /11-Dec का ₹13,831 Dr Bhawna को नहीं मिला/.test(p.t("s1328asks")), p.t("s1328asks"));
  check("J5 the form says its own day, and 'कल' for yesterday", p.t("s1370day") === "14-Dec · Monday" && /कल की बिक्री \(Marg\)/.test(p.t("body")) && /कल की वापसी/.test(p.t("body")), p.t("s1370day"));
  check("J6 the old card's link and the read order sheet's tile are gone", !p.d.querySelector('a[href="/finance/darpan"]') && !/Order sheet|sheet mil gayi|TEXT mein save/.test(p.t("body")));
  check("J7 the title stands once", p.w.getComputedStyle(p.d.getElementById("ttl")).display === "none" && /Kal ka hisaab/.test(p.t("s1327bt")));
  check("J8 the form itself is whole (amount, both doctors, save)", p.d.getElementById("handed") && /Dr Manoj/.test(p.t("body")) && /Dr Bhawna/.test(p.t("body")) && !p.errs.length, p.errs[0]);
  p = await open("/finance/darpan/kal/2026-12-10", Object.assign(clone(LIVE["2026-12-10"]), { my_pending: PEND }), null, REM);
  check("J9 an older day: its own date in place of 'कल', itself not in the list", p.t("s1370day") === "10-Dec · Thursday" && /10-Dec की बिक्री \(Marg\)/.test(p.t("body")) && /10-Dec की वापसी/.test(p.t("body")) && !/कल की/.test(p.t("body")) && !p.d.querySelector('#s1370pend [data-d="2026-12-10"]') && p.d.querySelector('#s1370pend [data-d="2026-12-12"]'));
  p = await open("/finance/darpan/kal", dayOf({ my_pending: [] }), null, []);
  check("J10 nothing pending: no block", !p.d.getElementById("s1370pend") && p.d.getElementById("s1370day"));
  const nolist = dayOf({}); delete nolist.my_pending;
  p = await open("/finance/darpan/kal", nolist, null, REM);
  check("J11 switched off: the reminder shows as before", !p.d.getElementById("s1370pend") && /10-Dec का कैश हिसाब अभी नहीं लिखा/.test(p.t("s1328asks")) && p.d.getElementById("s1370day"), p.t("s1328asks"));
  p = await open("/finance/darpan/kal", dayOf({ my_pending: [], order_sheet: { ok: true, refused: true, sheet: null } }));
  check("J12 a refused order sheet is still told, with what to do", /adhoori thi/.test(p.t("body")) && /dobara TEXT mein save kijiye/.test(p.t("body")) && !/Naam badalne/.test(p.t("body")));
  p = await open("/finance/darpan/kal", dayOf({ my_pending: [], orders_today: { ok: true, n: 0, sent: 0, unsent: 0, sheet_day: "2026-12-12" } }));
  const q = await open("/finance/darpan/kal", dayOf({ my_pending: [], orders_today: { ok: true, n: 5, sent: 3, unsent: 2, sheet_day: "2026-12-12", url: "/finance/porders" } }));
  const s = await open("/finance/darpan/kal", dayOf({ my_pending: [], orders_today: { ok: true, n: 4, sent: 4, unsent: 0, url: "/finance/porders" } }));
  check("J13 'Aaj ke order' only for today; an older sheet's rest by its own day", !/ke order —/.test(p.t("body").replace(/12-12 ke order:/g, "")) && /12-Dec ke order — 5 \(3 bheja, 2 baaki\)/.test(q.t("body")) && /Aaj ke order — 4/.test(s.t("body")));
  // the order tab
  const kc = { day: "2026-12-15", when: "Tue 15-Dec", n: 15, n_dealers: 7, dealers: [{ vendor: "KEDAR", lines: [{ item: "TYRO BR", qty: "91", unit: "strip" }] }] };
  const ord = (n, locked) => ({ ok: true, me: "staff", source: "marg_sheet", frozen: false, suppliers: [], yesterday: [], sell_first: [], kc_hold: kc,
    d1053: { on: true, old: [], raised: [], wrong: [], cards: [], sent: [], sheet: { present: true, at: "12-12 11:31", suppliers: 8, count: 22 }, final: locked ? { at: "12:02", by: "Darpan" } : null },
    book: { on: true, can: !locked, locked, day_text: "Tue 15-12-2026", ok_at: locked ? "12:02" : "", ok_by: locked ? "Darpan" : "", n_lines: n, others: [], sent: [],
      dealers: n ? [{ sn: "K", short: "Kedar", open: false, pending: [], lines: [{ item: "TYRO BR", qty_text: "30 strip", stock: "1", days: 2, src: "sheet", ref: 1 }] }] : [] } });
  const tab = async o => { const z = await open("/finance/darpan/kal", dayOf({ my_pending: [] }), o); z.d.getElementById("tabOrder").onclick(); await new Promise(r => setTimeout(r, 80)); return z; };
  p = await tab(ord(0, true));
  check("J14 OK on an empty order: one line says both, no second green OK", /Aaj 12:02 baje OK hua, par order khaali hai — system ke hisaab se 15 dawa \(7 dealer\) due/.test(p.t("order")) && !/record nahi hua/.test(p.t("order")) && !p.d.getElementById("b27ok"), p.t("order"));
  check("J15 the system's list is still in the fold", /TYRO BR \(91 strip\)/.test(p.t("s1102box")) && !p.errs.length, p.errs[0]);
  p = await tab(ord(0, false));
  check("J16 no OK yet: 'record nahi hua' as before", /Aaj ka order record nahi hua — system ke hisaab se 15/.test(p.t("order")) && !/khaali/.test(p.t("order")));
  const full = ord(1, true); delete full.kc_hold; p = await tab(full);
  check("J17 OK on a real order: the green OK as before, no warning", p.d.getElementById("b27ok") && /✓ OK — Tue 15-12-2026 12:02/.test(p.t("b27ok")) && !p.d.getElementById("s1102box"));
  // Dr Bhawna and the owner: unchanged pages
  p = await open("/finance/darpan/kal", { ok: false, error: "not_yours" });
  check("J18 Dr Bhawna's page opens (her list, no error)", /Cash handed to you/.test(p.t("ttl")) && !p.d.getElementById("s1370pend") && !p.errs.length, p.errs[0]);
  p = await open("/finance/darpan/kal", dayOf({ me: { kind: "owner", party: "dr_manoj" }, my_pending: PEND }));
  check("J19 the owner's own view carries no Darpan list", /the day/.test(p.t("ttl")) && !p.d.getElementById("s1370pend") && !p.errs.length, p.errs[0]);
  console.log("WALK " + R.filter(Boolean).length + "/" + R.length + " " + (R.every(Boolean) ? "GREEN" : "RED"));
  process.exit(R.every(Boolean) ? 0 : 1);
})().catch(e => { console.log("RED crash " + (e && e.stack || e)); console.log("WALK 0/19 RED"); process.exit(1); });
