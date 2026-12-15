/* S1366_CASH_CARD_OWNER_FOR_HER (15-Dec-2026, Sanjeevni S703; his 12:14): the owner gets Save on a day Darpan gave to Dr Bhawna, as on
   the Hub; 'Not received' stays the recipient's own.
   darpan_cash_card.js -- S1328_CASH_CARD (14-Dec-2026, Sanjeevni S687; his mock-up v2, OK 11:53-11:55).
   ONE 'Sanjeevni cash' card for Dr Manoj and Dr Bhawna: (1) Darpan gave -- type what you counted; (2) Darpan hasn't entered -- type what
   you received (the system's expected cash shown as such). Every save: Save -> Confirm -> Saved. English only (owner-side screens).
   Mount: S1328.mount(element, {onSaved: fn}). Reads /finance/darpan/kal/api/s1328/card; saves through /finance/darpan/kal/api/log. */
(function () {
  "use strict";
  var NAME = {dr_manoj: "Dr Manoj", dr_bhawna: "Dr Bhawna"};
  var MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  var SAVED = null;
  function R(p) { return p == null ? "—" : "₹" + (Math.round(p) / 100).toLocaleString("en-IN", {maximumFractionDigits: 2}); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]; }); }
  function dm(iso) { var p = String(iso).split("-"); return p.length === 3 ? (p[2] + "-" + MON[+p[1] - 1]) : iso; }
  function hm() { var d = new Date(); return ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2); }
  function css() {
    if (document.getElementById("s1328css")) return;
    var s = document.createElement("style"); s.id = "s1328css";
    s.textContent = ".s1328{border:1px solid #cfd8d4;border-radius:12px;overflow:hidden;background:#fff;margin:8px 0;font:15px/1.45 system-ui,sans-serif;color:#1d2523}" +
      ".s1328 .hd{background:#0E6E5C;color:#fff;padding:9px 12px;display:flex;justify-content:space-between;gap:8px;font-weight:700}" +
      ".s1328 .hd span{font-weight:400;font-size:13px}.s1328 .bd{padding:8px 12px 12px}.s1328 h4{margin:10px 0 2px;font-size:14px}" +
      ".s1328 .sub{color:#66706c;font-size:12px;font-weight:400}.s1328 .r{padding:7px 0;border-bottom:1px solid #eef1f0}" +
      ".s1328 .l{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}" +
      ".s1328 input[type=number]{width:96px;font-size:16px;padding:5px 6px;border:1px solid #b9c4c0;border-radius:8px}" +
      ".s1328 .b{display:inline-block;border:1px solid #0E6E5C;color:#0E6E5C;background:#fff;border-radius:8px;padding:6px 10px;margin:2px;cursor:pointer;font-size:14px;font-weight:600}" +
      ".s1328 .b.p{background:#0E6E5C;color:#fff}.s1328 .b.g{border-color:#999;color:#555}" +
      ".s1328 .cf{background:#FFF4D6;color:#6b4a00;border-radius:8px;padding:8px;margin-top:6px}" +
      ".s1328 .ok{background:#E5F4EA;color:#1e6b34;border-radius:8px;padding:8px;margin:6px 0}" +
      ".s1328 .er{background:#FCEBEB;color:#8a1f1f;border-radius:8px;padding:8px;margin-top:6px}" +
      ".s1328 .tag{font-size:12px;color:#8a5a00}.s1328 .who label{margin-right:10px;font-size:14px}";
    document.head.appendChild(s);
  }
  async function post(u, b) {
    var r = await fetch(u, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(b)});
    var j = await r.json().catch(function () { return {}; });
    return j;
  }
  function amountOf(row) { var v = parseFloat((row.querySelector("input[type=number]") || {}).value); return isNaN(v) ? null : Math.round(v * 100); }

  async function mount(box, opts) {
    opts = opts || {}; css();
    box.innerHTML = '<div class="s1328"><div class="hd">Sanjeevni cash</div><div class="bd">loading…</div></div>';
    var j;
    try { j = await (await fetch("/finance/darpan/kal/api/s1328/card?_=" + Date.now(), {cache: "no-store"})).json(); } catch (e) { j = {}; }
    var bd = box.querySelector(".bd");
    if (!j.ok) { bd.innerHTML = '<div class="er">' + esc(j.message || j.error || "Could not load the cash card.") + '</div>'; return; }
    var me = j.me, owner = me.kind === "owner", mine = me.party;
    var you = function (p) { return p === mine ? "you" : (NAME[p] || p); };
    var ask = {}; (j.asks || []).forEach(function (a) { ask[a.date + ":" + a.kind] = a; });
    var A = j.days.filter(function (d) { return d.kind === "unreceived"; });
    var B = j.days.filter(function (d) { return d.kind === "unlogged"; });
    box.querySelector(".hd").innerHTML = 'Sanjeevni cash<span>' + (A.length ? A.length + " to count" : "") + (A.length && B.length ? " · " : "") + (B.length ? B.length + " not entered" : "") + '</span>';
    var h = SAVED ? '<div class="ok">✓ ' + esc(SAVED) + '</div>' : "";
    if (!A.length && !B.length) h += '<div class="ok">Nothing waiting — every day is entered and received.</div>';
    if (A.length) {
      h += '<h4>Darpan gave — type what you counted <span class="sub">(his figures)</span></h4>';
      A.forEach(function (d) {
        var nr = ask[d.date + ":not_received"];
        var canSave = d.handed_to === mine || owner;           // S1366: the owner saves her day too, as on the Hub
        h += '<div class="r" data-date="' + d.date + '" data-kind="A" data-party="' + esc(d.handed_to) + '" data-darpan="' + d.handed_p + '"><div class="l"><span>' + dm(d.date) +
          ' <span class="sub">Darpan: ' + R(d.handed_p) + ' to ' + esc(you(d.handed_to)) + '</span>' + (nr ? ' <span class="tag">not received — Darpan asked</span>' : '') + '</span>' +
          (canSave ? '<span><input type="number" min="0" step="1" value="' + Math.round(d.handed_p) / 100 + '"> <span class="b p" data-act="save">Save</span>' +
            (nr || d.handed_to !== mine ? '' : '<span class="b g" data-act="nr">Not received</span>') + '</span>'
            : '<span class="tag">waiting for ' + esc(NAME[d.handed_to] || d.handed_to) + '’s count</span>') + '</div><div class="x"></div></div>';
      });
    }
    if (B.length) {
      h += '<h4>Darpan hasn’t entered — type what you received <span class="sub">(expected cash is the system’s figure, not his)</span></h4>';
      B.forEach(function (d) {
        var rm = ask[d.date + ":remind"];
        h += '<div class="r" data-date="' + d.date + '" data-kind="B" data-exp="' + (d.expected_p == null ? "" : d.expected_p) + '"><div class="l"><span>' + dm(d.date) +
          ' <span class="sub">expected ' + R(d.expected_p) + (d.applied ? '' : ' · report not in') + (d.online_provisional ? ' · bank pending' : '') + '</span>' +
          (rm ? ' <span class="tag">Darpan reminded ' + esc(String(rm.at || "").slice(11, 16)) + '</span>' : '') + '</span>' +
          '<span><input type="number" min="0" step="1" placeholder="amount"> <span class="b p" data-act="save">Save</span>' +
          (rm ? '' : '<span class="b g" data-act="remind">Remind Darpan</span>') + '</span></div>' +
          (owner ? '<div class="who sub">Who got it: <label><input type="radio" name="w' + d.date + '" value="dr_manoj" checked> me</label><label><input type="radio" name="w' + d.date + '" value="dr_bhawna"> Dr Bhawna</label></div>' : '') +
          '<div class="x"></div></div>';
      });
    }
    bd.innerHTML = h;
    bd.querySelectorAll("[data-act]").forEach(function (b) {
      b.onclick = function () { act(b.getAttribute("data-act"), b.closest(".r"), owner, mine, you, box, opts); };
    });
  }

  function act(what, row, owner, mine, you, box, opts) {
    var x = row.querySelector(".x"), iso = row.getAttribute("data-date"), kind = row.getAttribute("data-kind");
    var party = kind === "A" ? row.getAttribute("data-party") : (owner ? ((row.querySelector("input[type=radio]:checked") || {}).value || mine) : mine);
    var text, call;
    if (what === "save") {
      var amt = amountOf(row);
      if (amt == null || amt < 0) { x.innerHTML = '<div class="er">Type the amount you received.</div>'; return; }
      var ref = kind === "A" ? +row.getAttribute("data-darpan") : (row.getAttribute("data-exp") === "" ? null : +row.getAttribute("data-exp"));
      var diff = ref == null ? 0 : amt - ref, what2 = kind === "A" ? "Darpan’s figure" : "expected";
      text = 'Save <b>' + R(amt) + '</b> for <b>' + dm(iso) + '</b> as received by <b>' + esc(you(party)) + '</b>?' +
        (diff ? ' That is ' + R(Math.abs(diff)) + (diff < 0 ? ' less' : ' more') + ' than ' + what2 + '.' : '');
      call = function () { return post("/finance/darpan/kal/api/log", {date: iso, amount_p: amt, party: party}).then(function (j) {
        var r = (j.results || [])[0] || {};
        if (!(j.ok && r.ok)) throw (r.message || j.message || r.error || j.error || "not saved");
        return "Saved — " + dm(iso) + " " + R(r.handed_p) + " received by " + you(r.handed_to) + ", " + hm() + ". It now shows in Kal ka hisaab.";
      }); };
    } else if (what === "nr") {
      text = 'Tell Darpan that the <b>' + R(+row.getAttribute("data-darpan")) + '</b> for <b>' + dm(iso) + '</b> was not received?';
      call = function () { return post("/finance/darpan/kal/api/s1328/not_received", {date: iso}).then(function (j) {
        if (!j.ok) throw (j.message || j.error || "not saved");
        return "Saved — " + dm(iso) + " marked not received, " + hm() + ". Darpan sees it on his page.";
      }); };
    } else {
      text = 'Remind Darpan to enter <b>' + dm(iso) + '</b>?';
      call = function () { return post("/finance/darpan/kal/api/s1328/remind", {date: iso}).then(function (j) {
        if (!j.ok) throw (j.message || j.error || "not saved");
        return "Saved — Darpan reminded for " + dm(iso) + ", " + hm() + ". It stays on his page until he enters it.";
      }); };
    }
    x.innerHTML = '<div class="cf">' + text + ' <span class="b p" data-c="1">Confirm</span><span class="b g" data-c="0">Change</span></div>';
    x.querySelector('[data-c="0"]').onclick = function () { x.innerHTML = ""; };
    var cb = x.querySelector('[data-c="1"]');
    cb.onclick = function () {
      if (cb.getAttribute("data-busy")) return; cb.setAttribute("data-busy", "1"); cb.textContent = "Saving…";
      call().then(function (msg) { SAVED = msg; if (opts.onSaved) opts.onSaved(msg); else mount(box, opts); })
        .catch(function (e) { x.innerHTML = '<div class="er">Not saved — ' + esc(e) + '. Nothing was changed.</div>'; });
    };
  }
  window.S1328 = {mount: mount, lastSaved: function () { return SAVED; }};
})();
