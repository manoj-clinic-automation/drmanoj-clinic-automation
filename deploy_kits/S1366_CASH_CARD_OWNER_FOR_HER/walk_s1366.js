// walk_s1366.js -- S1366_CASH_CARD_OWNER_FOR_HER: the card rendered in jsdom for each login, its one read stubbed, its saves caught.
// node walk_s1366.js <darpan_cash_card.js under test> <jsdom module dir>
const fs = require("fs");
const [JSF, JSD] = process.argv.slice(2);
const { JSDOM } = require(JSD);
const SRC = fs.readFileSync(JSF, "utf8");
const DAYS = [
  { date: "2026-12-05", kind: "unreceived", handed_p: 2082700, handed_to: "dr_manoj" },
  { date: "2026-12-11", kind: "unreceived", handed_p: 1383100, handed_to: "dr_bhawna" },
  { date: "2026-12-10", kind: "unlogged", expected_p: 464400, applied: true },
];
async function render(me) {
  const dom = new JSDOM('<!doctype html><html><head></head><body><div id="box"></div></body></html>', { runScripts: "outside-only" });
  const w = dom.window, posts = [];
  w.fetch = async (u, o) => {
    if (o && o.method === "POST") { posts.push({ u, b: JSON.parse(o.body) }); return { json: async () => ({ ok: true, results: [{ ok: true, handed_p: 1, handed_to: JSON.parse(o.body).party }] }) }; }
    return { json: async () => ({ ok: true, me, days: DAYS, asks: [] }) };
  };
  w.eval(SRC);
  const box = w.document.getElementById("box");
  await w.S1328.mount(box, { onSaved: () => {} });
  return { w, box, posts };
}
const R = [];
function check(n, ok, d) { R.push(!!ok); console.log((ok ? "OK  " : "RED ") + n + (d ? " " + d : "")); }
function row(box, date) { return box.querySelector('.r[data-date="' + date + '"]'); }
(async () => {
  // owner
  let o = await render({ kind: "owner", party: "dr_manoj" });
  let r5 = row(o.box, "2026-12-05"), r11 = row(o.box, "2026-12-11");
  check("C1 owner, his own day: Save and Not received", r5 && r5.querySelector('[data-act="save"]') && r5.querySelector('[data-act="nr"]'));
  check("C2 owner, Dr Bhawna's day: Save is there (as on the Hub)", r11 && r11.querySelector('[data-act="save"]') && r11.querySelector("input[type=number]"),
        r11 ? r11.textContent.slice(0, 90) : "");
  check("C3 owner, Dr Bhawna's day: no 'Not received' (only she can say it)", r11 && !r11.querySelector('[data-act="nr"]'));
  check("C4 owner, Dr Bhawna's day: no 'waiting for Dr Bhawna' tag", r11 && !/waiting for/.test(r11.textContent));
  // owner saves her day -> api/log with party dr_bhawna, Darpan's amount
  if (r11 && r11.querySelector('[data-act="save"]')) {
    r11.querySelector('[data-act="save"]').onclick();
    const x = r11.querySelector(".x");
    check("C5 the confirm names Dr Bhawna as the receiver", /received by <b>Dr Bhawna<\/b>/.test(x.innerHTML), x.textContent.slice(0, 100));
    x.querySelector('[data-c="1"]').onclick();
    await new Promise(res => setTimeout(res, 30));
    const p = o.posts[0] || {};
    check("C6 the save goes to api/log for 11-Dec, party dr_bhawna, Rs 13,831", p.u === "/finance/darpan/kal/api/log" && p.b && p.b.date === "2026-12-11"
          && p.b.party === "dr_bhawna" && p.b.amount_p === 1383100, JSON.stringify(p));
  } else { check("C5 the confirm names Dr Bhawna as the receiver", false); check("C6 the save goes to api/log ...", false); }
  // Dr Bhawna: her own day both buttons; the owner's day not hers
  let b = await render({ kind: "recipient", party: "dr_bhawna" });
  let b11 = row(b.box, "2026-12-11"), b5 = row(b.box, "2026-12-05");
  check("C7 Dr Bhawna, her day: Save and Not received (unchanged)", b11 && b11.querySelector('[data-act="save"]') && b11.querySelector('[data-act="nr"]'));
  check("C8 Dr Bhawna, the owner's day: no Save, 'waiting for Dr Manoj' (unchanged)", b5 && !b5.querySelector('[data-act="save"]') && /waiting for Dr Manoj/.test(b5.textContent));
  // the not-entered day unchanged for the owner
  let r10 = row(o.box, "2026-12-10");
  check("C9 owner, a day Darpan did not enter: Save + Remind + who got it (unchanged)", r10 && r10.querySelector('[data-act="save"]') && r10.querySelector('[data-act="remind"]')
        && r10.querySelector('input[type=radio][value="dr_bhawna"]'));
  check("C10 the header counts 2 to count · 1 not entered", /2 to count · 1 not entered/.test(o.box.querySelector(".hd").textContent), o.box.querySelector(".hd").textContent);
  console.log("WALK " + R.filter(Boolean).length + "/" + R.length + " " + (R.every(Boolean) ? "GREEN" : "RED"));
  process.exit(R.every(Boolean) ? 0 : 1);
})().catch(e => { console.log("RED crash " + e); console.log("WALK 0/10 RED"); process.exit(1); });
