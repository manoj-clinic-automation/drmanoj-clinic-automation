# ====================================================================================================== S1221_RM_PAGE_BATCH
# Part 2 of the R&M quick log -- the owner's 'Looks right' 22:41 IST 11-Dec-2026 on mock-up v3 (FINAL, D1364):
# https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR, board 2 'the R&M page reworked' and board 3 'Batch entry'; his 'Go' 02:05 12-Dec.
# His words 21:44-22:18 11-Dec: R&M lists all machines, vehicles etc.; easy and clutter free; everything open inline on this page,
# collapsed, entries from this page too; a BATCH entry to add many in one sitting; the R&M page needs improvement over the current one.
#   /rm   one totals line (this month . last 12 months) . + Log a service . + Batch entry (inline, at the top) . + Job with a bill /
#         estimate . a search box . 'Needs attention' collapsed (unpaid . paper without a job . upkeep due within 30 days) . Machines by
#         the quick log's seven groups, collapsed, each with its 12-month spend; a machine opens inline: its history (R&M jobs and its
#         Service-log rows, newest first) and '+ Log a service' inline (the quick log's own save) . four tiles: By month . Recurring upkeep
#         . Technicians . Vehicles -- fuel & km.
#   The page as it was stays one tap away: /rm?view=list (and any of its filters: trade / person / place / clinic) -- By month and
#   Recurring upkeep open there. /rm?machine=<id> (the machine block's 'All repairs' link) opens that machine on the new page.
#   POST /rm/batch   several services in one sitting: date and paid-by copy down from the row above; 'work done' typed or picked
#         (comma for more than one; a word not on the machine's list is kept as 'Other'); a saved name fills its mobile; a slip per row;
#         ALL rows saved or NONE (a refusal names the row and keeps what was typed). Each row is the quick log's own save (S1220).
# Who: as the R&M page today (the owner whole; Shavez without the Dr MK personal entries while rm.on is ON); the inline entry and the
# batch only for whoever may use the quick log (the owner; Shavez while rm.quick_on is ON). Nothing new is stored: no table, no column.
# S1223 (built on it): a UPS / inverter place's jobs (bplace_id) show under that place; the inline entry has the battery box.
# Re-bound at load (F-2038): page_main (the old one kept for ?view=list), QUICK_TPL (one counted anchor: 'back'), init (the quick log's
# door re-pointed so a save from this page comes back here). Nothing above this line changes.
K13 = "S1221"
S1221_LIST_ARGS = ("view", "trade", "person", "place", "clinic")
_page_main_pre1221 = page_main


def _s1221_mode(j):
    if not j["paid_mode"]:
        return ""
    return {"cash": "cash", "bank": "UPI", "cheque": "cheque"}.get(j["paid_mode"], j["paid_mode"])


def s1221_model(db, owner):
    """Everything the page shows, read once: the jobs this person may see, the machines' service logs, the quick log's items."""
    t = _today()
    this = t.strftime("%Y-%m")
    y0 = (t - datetime.timedelta(days=365)).isoformat()
    rows = jobs(db, owner)
    items = quick_items(db, owner)
    keyed = {i["k"]: dict(i, rows=[]) for i in items}
    order = [i["k"] for i in items]
    amap = {}
    for v in rows:
        j, a = v["j"], v["machine"]
        if a is not None:
            k = "a%d" % a["id"]
            if k not in keyed:                                        # a machine no longer on the list (retired / hidden): still shown
                try:
                    vids = {r[0] for r in db.execute("SELECT asset_id FROM rm_vehicle WHERE active=1 AND asset_id IS NOT NULL")}
                except sqlite3.Error:
                    vids = set()
                keyed[k] = {"k": k, "id": a["id"], "name": a["name"], "g": qgroup(a, vids), "fw": j["for_whom"] or "clinic",
                            "where": PAYER_WORD.get(j["for_whom"], "Clinic"), "place": j["place"] or "", "rows": [], "gone": True}
                order.append(k)
        elif _jcol(j, "bplace_id") and ("b%d" % j["bplace_id"]) in keyed:      # S1223: a UPS / inverter from the Batteries page
            k = "b%d" % j["bplace_id"]
        else:
            k = "p" + (j["for_whom"] if j["for_whom"] in PAYER_WORD else "clinic")
            if k not in keyed:                                        # Home for Shavez is not offered; its jobs are not his to see anyway
                continue
        day = j["work_date"] or (j["made_at"] or "")[:10]
        keyed[k]["rows"].append({"day": day, "what": v["title"], "who": v["person"]["name"] if v["person"] else "", "rs": v["spend"],
                                 "paid": (PAYER_WORD.get(j["for_whom"], v["fw"]) + (" · " + _s1221_mode(j) if _s1221_mode(j) else "")) if v["paid"] else "Unpaid",
                                 "href": url_for("s1059_job", jid=j["id"]), "open": not v["paid"], "src": "job", "id": j["id"]})
        amap.setdefault(k, 0)
    vis_ids = {i["id"]: i["k"] for i in keyed.values() if i["id"]}
    try:
        for s in db.execute("SELECT * FROM service_logs ORDER BY log_date DESC, id DESC"):
            k = vis_ids.get(s["asset_id"])
            if k is None:
                continue
            keyed[k]["rows"].append({"day": s["log_date"] or "", "what": _s1213_log_what(s), "who": s["done_by"] or "",
                                     "rs": float(s["cost"]) if s["cost"] is not None else 0.0, "paid": "service log", "href": "",
                                     "open": False, "src": "log", "id": s["id"]})
    except sqlite3.Error:
        pass
    groups = []
    for gk, gl, gw in QGROUPS:
        ms = []
        for k in order:
            m = keyed[k]
            if m["g"] != gk:
                continue
            m["rows"].sort(key=lambda r: (r["day"], 0 if r["src"] == "job" else 1, r["id"]), reverse=True)
            last = m["rows"][0] if m["rows"] else None
            m["last"] = ("%s · %s" % (last["what"], dmy(last["day"])[:5])) if last else "—"
            m["spent"] = sum(r["rs"] for r in m["rows"] if r["day"] >= y0)
            m["hay"] = " ".join([m["name"], m["where"]] + [r["what"] + " " + r["who"] for r in m["rows"]]).lower()
            ms.append(m)
        n_m = len([m for m in ms if m["id"]])
        groups.append({"k": gk, "name": gl, "works": list(gw), "machines": ms, "spent": sum(m["spent"] for m in ms),
                       "count": ("%d machine%s" % (n_m, "" if n_m == 1 else "s")) if gk != "building" else ("%d place%s" % (len(ms), "" if len(ms) == 1 else "s"))})
    allrows = [r for m in keyed.values() for r in m["rows"]]
    unpaid = [v for v in rows if not v["paid"]]
    up = upkeep(db, owner, rows)
    soon = (t + datetime.timedelta(days=30)).isoformat()
    due = [u for u in up if u["due"] <= soon]
    loose = loose_papers(db, owner)
    need = []
    for v in unpaid:
        need.append({"text": "Unpaid · %s%s · %s" % (v["title"], (" — " + v["person"]["name"]) if v["person"] else "", rs(v["spend"])),
                     "href": url_for("s1059_job", jid=v["j"]["id"]), "act": "mark paid"})
    for b in loose:
        need.append({"text": "Paper without a job · %s %s %s" % (b["stamp_no"] or ("#%d" % b["id"]), b["vendor"] or "", rs(b["total_amount"]) if b["total_amount"] is not None else ""),
                     "href": url_for("s1059_job_new", paper=b["id"]), "act": "make its entry"})
    for u in due:
        need.append({"text": "Upkeep due %s · %s (every %d month%s)" % (dmy(u["due"])[:5], u["title"], u["every"], "" if u["every"] == 1 else "s"),
                     "href": url_for("s1059_job_new", again=u["j"]["id"]), "act": "done — log it"})
    bits = []
    if unpaid:
        bits.append("%d unpaid" % len(unpaid))
    if loose:
        bits.append("%d paper%s without a job" % (len(loose), "" if len(loose) == 1 else "s"))
    if due:
        bits.append("upkeep due %s" % dmy(due[0]["due"])[:5])
    return {"groups": groups, "need": need, "need_sub": " · ".join(bits), "unpaid": sum(v["spend"] for v in unpaid),
            "month_word": t.strftime("%B"), "month": sum(r["rs"] for r in allrows if r["day"][:7] == this),
            "year": sum(r["rs"] for r in allrows if r["day"] >= y0), "up_n": len(up), "up_next": dmy(up[0]["due"])[:5] if up else ""}


S1221_TPL = """<style>
#rm1221{font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1C1C1C;display:flex;flex-direction:column;gap:12px;max-width:1100px}
#rm1221 a{color:#0B5F5F}#rm1221 .sub{font-size:13px;color:#5A5A5A}#rm1221 .top{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap}
#rm1221 h2{margin:0;font-size:22px}#rm1221 .acts{display:flex;flex-wrap:wrap;gap:8px}
#rm1221 .b1{background:#0B5F5F;color:#fff;border-radius:10px;padding:11px 16px;font-size:14px;font-weight:700;text-decoration:none;min-height:44px;box-sizing:border-box;border:0;cursor:pointer;font-family:inherit}
#rm1221 .b2{background:#fff;color:#0B5F5F;border:1px solid #0B5F5F;border-radius:10px;padding:11px 16px;font-size:14px;font-weight:600;text-decoration:none;min-height:44px;box-sizing:border-box;cursor:pointer;font-family:inherit}
#rm1221 .srch{flex:1;min-width:220px;border:1px solid #C9CFCF;border-radius:10px;padding:10px 12px;font-size:14px;background:#fff}
#rm1221 .need{background:#FFF7E8;border:1px solid #F0D9A8;border-radius:12px}#rm1221 .card{background:#fff;border:1px solid #DDE2E2;border-radius:12px}
#rm1221 details>summary{list-style:none;cursor:pointer}#rm1221 details>summary::-webkit-details-marker{display:none}
#rm1221 .sum{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 16px;min-height:48px;font-size:15px}
#rm1221 details>summary .ar::before{content:"▸ "}#rm1221 details[open]>summary .ar::before{content:"▾ "}
#rm1221 .ml{display:grid;grid-template-columns:34% 12% 34% 20%;align-items:center;padding:11px 16px 11px 34px;font-size:14px;min-height:44px;border-top:1px solid #EEF1F1}
#rm1221 .hr{display:grid;grid-template-columns:16% 30% 22% 12% 20%;font-size:13px;padding:6px 0;border-bottom:1px dashed #E3E7E7}
#rm1221 .tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}#rm1221 .tile{background:#fff;border:1px solid #DDE2E2;border-radius:12px;padding:12px 14px;color:#1C1C1C;text-decoration:none;font-size:14px;font-weight:600}
#rm1221 .chip{border-radius:999px;padding:8px 12px;font-size:13px;min-height:40px;font-family:inherit;cursor:pointer;background:#fff;color:#1C1C1C;border:1px solid #C9CFCF}
#rm1221 .chip.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F;font-weight:600}
#rm1221 .lf{display:flex;flex-direction:column;gap:10px;background:#F2F6F6;border-radius:10px;padding:12px}
#rm1221 .lf input,#rm1221 .lf select,#rm1221 .bt input,#rm1221 .bt select{background:#fff;border:1px solid #C9CFCF;border-radius:8px;padding:9px;font-size:14px;min-width:0;box-sizing:border-box;width:100%;font-family:inherit}
#rm1221 .ok{background:#E6F2EE;color:#0E5A45;border-radius:8px;padding:10px 12px;font-size:14px}#rm1221 .bad{background:#FDE8E1;color:#8F2D0E;border-radius:8px;padding:10px 12px;font-size:14px}
#rm1221 .bt{border-collapse:separate;border-spacing:0;width:100%;background:#fff;border:1px solid #DDE2E2;border-radius:12px}
#rm1221 .bt th,#rm1221 .bt td{padding:6px 5px;border-bottom:1px solid #E3E7E7;text-align:left;vertical-align:middle;font-size:12px}
#rm1221 .bt th{background:#EEF3F3;color:#3E4A4A}#rm1221 [hidden]{display:none!important}
@media (max-width:820px){ #rm1221 .tiles{grid-template-columns:1fr 1fr}#rm1221 .ml{grid-template-columns:1fr 1fr;padding-left:20px}#rm1221 .hr{grid-template-columns:1fr 1fr}}
</style>
<div id=rm1221>
<div class=top><div><div class=sub><a href="{{url_for('dashboard')}}">Scan app</a> › Repair &amp; maintenance</div><h2>Repair &amp; maintenance</h2></div>
<div class=sub>{{m.month_word}} <b style="color:#1C1C1C">{{rs(m.month)}}</b> · last 12 months <b style="color:#1C1C1C">{{rs(m.year)}}</b></div></div>
{% if saved %}<div class=ok><b>Saved — {{saved.no}}</b> · {{saved.what}} · {{saved.where}} · {{saved.rs}} · paid by {{saved.fw}}, {{saved.mode}}{% if saved.slip %} · slip kept{% elif saved.scan %} · <a href="{{saved.scan}}">scan the slip ›</a>{% endif %}</div>{% endif %}
{% if batch_ok %}<div class=ok><b>Saved {{batch_ok}}</b></div>{% endif %}
{% for fm in get_flashed_messages() %}<div class=ok>{{fm}}</div>{% endfor %}
<div class=acts>{% if quick %}<a class=b1 href="{{url_for('s1220_log')}}">+ Log a service</a><button type=button class=b2 id=bopen>+ Batch entry</button>{% endif %}
<a class=b2 href="{{url_for('s1059_job_new')}}">+ Job with a bill / estimate</a><input class=srch id=srch placeholder="Search a machine, person or work…" aria-label=Search></div>
{% if quick %}<form id=batch method=post action="{{url_for('s1221_batch')}}" enctype=multipart/form-data {{'' if batch_err or batch_pre else 'hidden'}} style="display:flex;flex-direction:column;gap:10px">
<div class=top><b style="font-size:16px">Batch entry — several services in one sitting</b><span class=sub>Date and paid-by copy down from the row above</span></div>
{% if batch_err %}<div class=bad>{{batch_err}}</div>{% endif %}
<div style="overflow-x:auto"><table class=bt><thead><tr><th style="width:9%">Date</th><th style="width:18%">Machine</th><th style="width:15%">Work done</th><th style="width:12%">Done by</th><th style="width:10%">Mobile</th>
<th style="width:7%">Parts Rs</th><th style="width:7%">Service Rs</th><th style="width:9%">Paid by</th><th style="width:6%">How</th><th style="width:7%">Slip</th></tr></thead><tbody id=brows></tbody></table></div>
<input type=hidden name=n id=bn value=0>
<div class=top><button type=button class=b2 id=badd>+ Add row</button><div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap"><span class=sub id=btot></span><button class=b1 id=bsave>Save all</button></div></div>
<div class=sub>Work done: type or pick (comma for more than one). A name saved before fills its mobile. An empty row is ignored. All rows are saved together, or none.</div>
<datalist id=bnames>{% for p in people %}<option value="{{p.name}}">{% endfor %}</datalist></form>{% endif %}
{% if m.need %}<details class=need id=need><summary class=sum><span><b class=ar>Needs attention</b> <span style="color:#6B4E16;font-size:13px">· {{m.need_sub}}</span></span>{% if m.unpaid %}<b>{{rs(m.unpaid)}} unpaid</b>{% endif %}</summary>
<div style="display:flex;flex-direction:column;gap:6px;padding:0 16px 14px 34px;font-size:13px">{% for n in m.need %}<div>{{n.text}} · <a href="{{n.href}}">{{n.act}}</a></div>{% endfor %}</div></details>{% endif %}
<div style="font-size:13px;font-weight:700;color:#3E4A4A;margin-top:4px">Machines</div>
{% for g in m.groups %}<details class=card data-g="{{g.k}}"{{' open' if g.k == open_g}}><summary class=sum><span><b class=ar>{{g.name}}</b> <span class=sub>· {{g.count if g.machines else 'none yet'}}</span></span><b>{{rs(g.spent)}}</b></summary>
{% for x in g.machines %}<details class=mc data-k="{{x.k}}" data-hay="{{x.hay}}"{{' open' if x.k == open_k}}><summary class=ml><b class=ar>{{x.name}}</b><span class=sub>{{x.where}}{% if x.gone %} · off the list{% endif %}</span><span style="color:#3E4A4A;font-size:13px">{{x.last}}</span><b style="text-align:right">{{rs(x.spent)}}</b></summary>
<div style="display:flex;flex-direction:column;gap:10px;padding:4px 16px 16px 54px">
{% for r in x.rows[:12] %}<div class=hr><span class=sub>{{dmy(r.day)}}</span><span style="font-weight:600">{% if r.href %}<a href="{{r.href}}">{{r.what}}</a>{% else %}{{r.what}}{% endif %}</span><span>{{r.who or '—'}}</span><span style="text-align:right">{{rs(r.rs)}}</span><span class=sub style="text-align:right">{{r.paid}}</span></div>
{% else %}<div class=sub>Nothing recorded yet.</div>{% endfor %}
{% if x.rows|length > 12 %}<div class=sub>{{x.rows|length - 12}} older — {% if x.id %}<a href="{{url_for('asset_view', aid=x.id)}}">the machine's page ›</a>{% else %}<a href="{{url_for('s1059_rm')}}?view=list">the list view ›</a>{% endif %}</div>{% endif %}
{% if quick and not x.gone %}<div class=lfbox data-k="{{x.k}}"><button type=button class="b2 lfopen">+ Log a service</button></div>{% endif %}
</div></details>{% endfor %}</details>{% endfor %}
<div class=tiles style="margin-top:4px">
<a class=tile href="{{url_for('s1059_rm')}}?view=list#rmmonths">▸ By month<div class=sub style="font-weight:400">every entry, newest first</div></a>
<a class=tile href="{{url_for('s1059_rm')}}?view=list#rmupkeep">▸ Recurring upkeep<div class=sub style="font-weight:400">{{m.up_n}} item{{'' if m.up_n == 1 else 's'}}{% if m.up_next %} · next {{m.up_next}}{% endif %}</div></a>
<a class=tile href="{{url_for('s1059_people')}}">▸ Technicians<div class=sub style="font-weight:400">names, mobiles, Call / WhatsApp</div></a>
<a class=tile href="{{url_for('s1120_vehicles')}}">▸ Vehicles — fuel &amp; km<div class=sub style="font-weight:400">kept on the vehicle pages</div></a></div>
<div class=sub>{% if is_owner %}Shavez sees this page without the Dr MK personal entries, as today. · <a href="{{url_for('s1059_view')}}">Your view ›</a> · {% endif %}<a href="{{url_for('s1059_rm')}}?view=list">The list view ›</a></div>
</div>
{% if quick %}<script>
var Q = {{ qdata|tojson }};
(function(){
var $ = function(i){ return document.getElementById(i); };
function el(t, c, x){ var e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; }
function item(k){ for (var i = 0; i < Q.items.length; i++) if (Q.items[i].k === k) return Q.items[i]; return null; }
function works(g){ for (var i = 0; i < Q.groups.length; i++) if (Q.groups[i][0] === g) return Q.groups[i][2]; return []; }
function pbyname(n){ n = String(n || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); for (var i = 0; i < Q.people.length; i++) if (Q.people[i].name.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim() === n) return Q.people[i]; return null; }
function num(v){ var x = parseFloat(String(v || "").replace(/[^0-9.]/g, "")); return isNaN(x) ? 0 : x; }
function inr(x){ return "Rs " + Math.round(x).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g, ","); }
function hid(f, n, v){ var h = el("input"); h.type = "hidden"; h.name = n; h.value = v; f.appendChild(h); return h; }
/* the inline '+ Log a service' on a machine: the quick log's own form, posted to it, coming back here */
function inline(box){
  var k = box.getAttribute("data-k"), it = item(k); if (!it) return;
  var S = {works: {}, who: null, mode: "cash", fw: it.fw};
  var f = el("form", "lf"); f.method = "post"; f.action = Q.log; f.enctype = "multipart/form-data";
  var wk = el("div"); wk.style.cssText = "display:flex;flex-wrap:wrap;gap:6px"; f.appendChild(wk);
  var other = el("input"); other.name = "other"; other.placeholder = "Other — what was done"; other.hidden = true; f.appendChild(other);
  var bb = el("div"); bb.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;align-items:center;background:#E6F2EE;border-radius:8px;padding:8px"; bb.hidden = true;
  var nbl = el("label"); nbl.style.cssText = "display:flex;gap:6px;align-items:center;font-size:13px;font-weight:600"; var nb = el("input"); nb.type = "checkbox"; nb.name = "newbat"; nb.value = "1"; nb.checked = true; nb.style.width = "auto";
  nbl.appendChild(nb); nbl.appendChild(document.createTextNode("New battery fitted — record it on the Batteries page" + (it.bpw ? " (" + it.bpw + ")" : ""))); bb.appendChild(nbl);
  var bbr = el("input"); bbr.name = "bat_brand"; bbr.placeholder = "Battery make / model"; bbr.style.maxWidth = "220px"; bb.appendChild(bbr);
  var bwm = el("input"); bwm.name = "bat_wm"; bwm.placeholder = "Warranty (months)"; bwm.inputMode = "numeric"; bwm.style.maxWidth = "160px"; if (it.bpwm) bwm.value = it.bpwm; bb.appendChild(bwm);
  f.appendChild(bb);
  var pp = el("div"); pp.style.cssText = "display:flex;flex-wrap:wrap;gap:6px"; f.appendChild(pp);
  var known = el("div", "sub"); f.appendChild(known);
  var g4 = el("div"); g4.style.cssText = "display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px";
  var nn = el("input"); nn.name = "new_name"; nn.placeholder = "Done by (name)"; var nm = el("input"); nm.name = "new_mobile"; nm.placeholder = "Mobile (new person)"; nm.inputMode = "tel";
  var am = el("input"); am.name = "mobile"; am.placeholder = "Mobile (none saved)"; am.inputMode = "tel";
  var pa = el("input"); pa.name = "parts"; pa.placeholder = "Parts Rs"; pa.inputMode = "decimal"; var se = el("input"); se.name = "service"; se.placeholder = "Service Rs"; se.inputMode = "decimal";
  g4.appendChild(nn); g4.appendChild(nm); g4.appendChild(am); g4.appendChild(pa); g4.appendChild(se); f.appendChild(g4);
  var row = el("div"); row.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:13px"; f.appendChild(row);
  var dl = el("span", "sub"); row.appendChild(dl);
  var mc = el("button", "chip", "Cash"), mu = el("button", "chip", "UPI"); mc.type = mu.type = "button"; row.appendChild(mc); row.appendChild(mu);
  var sc = el("button", "chip", "Scan"); sc.type = "button"; sc.style.borderStyle = "dashed"; row.appendChild(sc);
  var ul = el("label", "chip", "Upload"); ul.style.borderStyle = "dashed"; var up = el("input"); up.type = "file"; up.name = "slip"; up.accept = "image/*,application/pdf"; up.hidden = true; ul.appendChild(up); row.appendChild(ul);
  var pay = el("select"); pay.name = "fw"; pay.style.width = "auto"; Q.payers.forEach(function(x){ var o = el("option", "", "paid by " + x[1]); o.value = x[0]; pay.appendChild(o); }); pay.value = it.fw; row.appendChild(pay);
  var sv = el("button", "b1", "Save"); sv.style.marginLeft = "auto"; row.appendChild(sv);
  var go = hid(f, "go", "save"); hid(f, "item", k); hid(f, "back", "rm"); var mo = hid(f, "mode", "cash"); var wh = hid(f, "who", "");
  function draw(){
    wk.innerHTML = ""; works(it.g).forEach(function(w){ var b = el("button", "chip" + (S.works[w] ? " on" : ""), (S.works[w] ? "✓ " : "") + w); b.type = "button"; b.onclick = function(){ S.works[w] = !S.works[w]; draw(); }; wk.appendChild(b); });
    other.hidden = !S.works["Other"]; bb.hidden = !(S.works["Battery"] && it.bp);
    pp.innerHTML = ""; Q.people.slice(0, 8).forEach(function(p){ var b = el("button", "chip" + (String(S.who) === String(p.id) ? " on" : ""), p.name); b.type = "button"; b.onclick = function(){ S.who = String(p.id); draw(); }; pp.appendChild(b); });
    var nb = el("button", "chip" + (S.who === "new" ? " on" : ""), "+ New person"); nb.type = "button"; nb.onclick = function(){ S.who = "new"; draw(); }; pp.appendChild(nb);
    var kp = null; for (var i = 0; i < Q.people.length; i++) if (String(Q.people[i].id) === String(S.who)) kp = Q.people[i];
    known.textContent = kp && kp.mob ? "Mobile " + kp.mob + " — already saved" : "";
    nn.hidden = nm.hidden = S.who !== "new"; am.hidden = !(kp && !kp.mob); wh.value = S.who || "";
    mc.className = "chip" + (S.mode === "cash" ? " on" : ""); mu.className = "chip" + (S.mode === "upi" ? " on" : ""); mo.value = S.mode;
    sc.textContent = S.scan ? "✓ Scan after Save" : "Scan"; ul.firstChild.nodeValue = up.files && up.files[0] ? "✓ " + up.files[0].name : "Upload";
    go.value = (S.scan && !(up.files && up.files[0])) ? "scan" : "save";
    dl.textContent = "Today ·"; sv.textContent = "Save — " + inr(num(pa.value) + num(se.value));
  }
  mc.onclick = function(){ S.mode = "cash"; draw(); }; mu.onclick = function(){ S.mode = "upi"; draw(); };
  sc.onclick = function(){ S.scan = !S.scan; if (S.scan) up.value = ""; draw(); }; up.onchange = function(){ if (up.files.length) S.scan = false; draw(); };
  pa.oninput = se.oninput = draw;
  f.onsubmit = function(){ if (sv.disabled) return false; works(it.g).forEach(function(w){ if (S.works[w]) hid(f, "work", w); }); sv.disabled = true; sv.textContent = "Saving…"; return true; };
  box.innerHTML = ""; box.appendChild(f); draw();
}
document.querySelectorAll(".lfopen").forEach(function(b){ b.onclick = function(){ inline(b.parentNode); }; });
/* the search: a machine stays when its name, place, work or person has the words; its group opens */
var sr = $("srch");
sr.oninput = function(){
  var q = sr.value.toLowerCase().trim();
  document.querySelectorAll("#rm1221 details.card").forEach(function(g){
    var any = false; g.querySelectorAll("details.mc").forEach(function(mc){ var hit = !q || mc.getAttribute("data-hay").indexOf(q) >= 0; mc.hidden = !hit; if (hit) any = true; });
    g.hidden = q && !any; if (q && any) g.open = true; });
};
/* the batch */
var B = $("batch"), TB = $("brows"), N = 0;
function opt(sel, v, t){ var o = el("option", "", t); o.value = v; sel.appendChild(o); return o; }
function addRow(p){
  p = p || {}; var i = N++; var tr = el("tr"); tr.setAttribute("data-i", i);
  function cell(x){ var td = el("td"); td.appendChild(x); tr.appendChild(td); return x; }
  var prev = TB.lastElementChild;
  var d = cell(el("input")); d.name = "r" + i + "_day"; d.placeholder = "dd-mm"; d.value = p.day || "";
  var m = cell(el("select")); m.name = "r" + i + "_item"; opt(m, "", "pick…");
  Q.groups.forEach(function(g){ var og = el("optgroup"); og.label = g[1]; Q.items.forEach(function(it){ if (it.g === g[0]) { var o = el("option", "", it.name); o.value = it.k; og.appendChild(o); } }); if (og.children.length) m.appendChild(og); });
  m.value = p.item || "";
  var w = cell(el("input")); w.name = "r" + i + "_works"; w.value = p.works || ""; w.setAttribute("list", "bw" + i);
  var wl = el("datalist"); wl.id = "bw" + i; tr.appendChild(wl);
  var who = cell(el("input")); who.name = "r" + i + "_who"; who.value = p.who || ""; who.setAttribute("list", "bnames");
  var mtd = el("td"); var mob = el("input"); mob.name = "r" + i + "_mobile"; mob.inputMode = "tel"; mob.value = p.mobile || ""; var mk = el("span", "sub"); mtd.appendChild(mob); mtd.appendChild(mk); tr.appendChild(mtd);
  var pa = cell(el("input")); pa.name = "r" + i + "_parts"; pa.inputMode = "decimal"; pa.value = p.parts || "";
  var se = cell(el("input")); se.name = "r" + i + "_service"; se.inputMode = "decimal"; se.value = p.service || "";
  var fw = cell(el("select")); fw.name = "r" + i + "_fw"; Q.payers.forEach(function(x){ opt(fw, x[0], x[1]); });
  var hw = cell(el("select")); hw.name = "r" + i + "_mode"; opt(hw, "cash", "Cash"); opt(hw, "upi", "UPI");
  var std = el("td"); var sl = el("label", "sub"); sl.style.cssText = "color:#0B5F5F;font-weight:600;cursor:pointer"; sl.textContent = "Upload"; var sf = el("input"); sf.type = "file"; sf.name = "r" + i + "_slip"; sf.accept = "image/*,application/pdf"; sf.hidden = true; sl.appendChild(sf); std.appendChild(sl); tr.appendChild(std);
  if (prev) { var pd = prev.querySelector("input[name$=_day]"), pf = prev.querySelector("select[name$=_fw]"); if (!p.day) d.value = pd.value; fw.value = p.fw || pf.value; } else fw.value = p.fw || "clinic";
  hw.value = p.mode || "cash";
  function sync(){
    var it = item(m.value); wl.innerHTML = ""; if (it) works(it.g).forEach(function(x){ opt(wl, x, x); });
    if (it && !tr.getAttribute("data-fwset")) fw.value = it.fw;
    var kp = pbyname(who.value); mob.hidden = !!(kp && kp.mob); mk.textContent = kp && kp.mob ? kp.mob : "";
    sl.firstChild.nodeValue = sf.files && sf.files[0] ? "1 scan ✓" : "Upload"; total(); }
  m.onchange = sync; who.oninput = sync; pa.oninput = se.oninput = total; sf.onchange = sync;
  /* copy down: a date typed, or a payer chosen, fills the rows below that have none of their own */
  d.oninput = function(){ var nx = tr.nextElementSibling; while (nx) { var x = nx.querySelector("input[name$=_day]"); if (x.value && !nx.getAttribute("data-dayauto")) break; x.value = d.value; nx.setAttribute("data-dayauto", "1"); nx = nx.nextElementSibling; } };
  fw.onchange = function(){ tr.setAttribute("data-fwset", "1"); tr.removeAttribute("data-fwauto"); var nx = tr.nextElementSibling;
    while (nx) { if (nx.getAttribute("data-fwset") && !nx.getAttribute("data-fwauto")) break; nx.querySelector("select[name$=_fw]").value = fw.value; nx.setAttribute("data-fwset", "1"); nx.setAttribute("data-fwauto", "1"); nx = nx.nextElementSibling; }
    total(); };
  d.addEventListener("input", function(){ tr.removeAttribute("data-dayauto"); });
  if (p.fw) tr.setAttribute("data-fwset", "1");
  TB.appendChild(tr); $("bn").value = N; sync();
}
function total(){
  var n = 0, t = 0, by = {};
  TB.querySelectorAll("tr").forEach(function(tr){ var i = tr.getAttribute("data-i"); var r = num(B.elements["r" + i + "_parts"].value) + num(B.elements["r" + i + "_service"].value);
    if (!B.elements["r" + i + "_item"].value) return; n++; t += r; var w = Q.payword[B.elements["r" + i + "_fw"].value]; by[w] = (by[w] || 0) + r; });
  $("btot").textContent = n + " entr" + (n === 1 ? "y" : "ies") + Object.keys(by).map(function(k){ return " · " + k + " " + inr(by[k]); }).join("");
  $("bsave").textContent = "Save all " + n + " — " + inr(t);
}
if (B) {
  $("bopen").onclick = function(){ B.hidden = !B.hidden; if (!B.hidden && !TB.children.length) { for (var i = 0; i < 4; i++) addRow(); } };
  $("badd").onclick = function(){ addRow(); };
  B.onsubmit = function(){ var b = $("bsave"); if (b.disabled) return false; b.disabled = true; b.textContent = "Saving…"; return true; };
  if (Q.bpre && Q.bpre.length) { Q.bpre.forEach(function(p){ addRow(p); }); addRow(); }
}
})();
</script>{% endif %}"""


def _s1221_page(db, owner, batch_err="", batch_pre=None, batch_ok=""):
    m = s1221_model(db, owner)
    quick = may_quick(db)
    a = request.args
    open_k = ""
    mid = _int(a.get("machine") or "", 1)
    if mid:
        open_k = "a%d" % mid
    if a.get("open"):
        open_k = str(a.get("open"))[:20]
    open_g = next((x["g"] for gg in m["groups"] for x in gg["machines"] if x["k"] == open_k), "")
    sv = _int(a.get("saved") or "", 1)
    qdata = {}
    if quick:
        its = quick_items(db, owner)
        qdata = {"items": its, "groups": [[k, l, list(w)] for k, l, w in QGROUPS], "people": quick_people(db),
                 "payers": [list(p) for p in PAYERS], "payword": PAYER_WORD, "log": url_for("s1220_log"), "bpre": batch_pre or []}
    return AR.page(S1221_TPL, m=m, quick=quick, qdata=qdata, people=quick_people(db) if quick else [], open_k=open_k, open_g=open_g,
                   saved=quick_line(db, sv) if sv else None, batch_err=batch_err, batch_pre=batch_pre, batch_ok=batch_ok,
                   rs=rs, dmy=dmy, get_flashed_messages=get_flashed_messages)


def page_main():
    """The reworked page; the page as it was for ?view=list and its own filters (trade / person / place / clinic)."""
    if any(request.args.get(k) for k in S1221_LIST_ARGS):
        return _page_main_pre1221()
    db = AR.get_db()
    return _s1221_page(db, _owner(), batch_ok=request.args.get("batch_ok", "")[:80])


def _s1221_day(v):
    """A batch row's date: 'dd-mm' (this year; last year when that is ahead of today) or any form iso() takes; '' -> today."""
    s = str(v or "").strip()
    if not s:
        return ""
    mm = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})", s)
    if mm:
        t = _today()
        try:
            d = datetime.date(t.year, int(mm.group(2)), int(mm.group(1)))
        except ValueError:
            raise Refused("The date “%s” is not a date." % s[:12])
        if d > t:
            d = d.replace(year=t.year - 1)
        return d.isoformat()
    return iso(s) or ""


def _s1221_works(raw, grp):
    """'Refill, drum, roller' -> (['Refill', 'Drum', 'Other'], 'roller'): words on the machine's list ticked, the rest kept as Other."""
    allowed = QG_WORKS[grp]
    low = {w.lower(): w for w in allowed}
    ticked, other = [], []
    for part in re.split(r"[,+]", str(raw or "")):
        p = _txt(part, 60)
        if not p:
            continue
        w = low.get(p.lower())
        if w and w != "Other":
            if w not in ticked:
                ticked.append(w)
        else:
            other.append(p)
    if other:
        ticked.append("Other")
    return [w for w in allowed if w in ticked], ", ".join(other)[:120]


def post_batch():
    """Several services at once: every row through the quick log's own save (S1220); all rows or none."""
    import os as _os
    from werkzeug.datastructures import MultiDict
    db = AR.get_db()
    owner = _owner()
    if not may_quick(db):
        return QUICK_OFF, 403
    fm = request.form
    n = _int(fm.get("n") or "0", 0, 60) or 0
    items = {i["k"]: i for i in quick_items(db, owner)}
    keep = []
    for i in range(n):
        g = (lambda k, _i=i: (fm.get("r%d_%s" % (_i, k)) or "").strip())   # noqa: E731 -- each row's own reader (bound now, not at the loop's end)
        f = request.files.get("r%d_slip" % i)
        if not any(g(k) for k in ("item", "works", "who", "mobile", "parts", "service")) and not (f and f.filename):   # a copied-down date alone is an empty row
            continue
        keep.append((i, g, f))
    pre = [{k: g(k) for k in ("day", "item", "works", "who", "mobile", "parts", "service", "fw", "mode")} for _i, g, _f in keep]
    if not keep:
        return _s1221_page(db, owner, batch_err="Nothing to save — fill at least one row.", batch_pre=pre), 200
    qdir = _os.path.join(AR.UPLOAD_DIR, QSLIP_DIR)
    before = set(_os.listdir(qdir)) if _os.path.isdir(qdir) else set()
    total, by = 0.0, {}
    try:
        db.execute("SAVEPOINT rm_s1221")
        for row_no, (_i, g, f) in enumerate(keep, 1):
            try:
                it = items.get(g("item"))
                if it is None:
                    raise Refused("Pick the machine.")
                works, other = _s1221_works(g("works"), it["g"])
                who = g("who")
                pid = person_by_name(db, who) if who else None
                md = MultiDict([("item", g("item")), ("other", other), ("parts", g("parts")), ("service", g("service")),
                                ("mode", g("mode") or "cash"), ("fw", g("fw") or it["fw"]), ("day", _s1221_day(g("day")))]
                               + [("work", w) for w in works])
                if not who:
                    raise Refused("Type who did it.")
                if pid:
                    md.add("who", str(pid))
                    md.add("mobile", g("mobile"))
                else:
                    md.add("who", "new")
                    md.add("new_name", who)
                    md.add("new_mobile", g("mobile"))
                jid = quick_save(db, owner, md, {"slip": f} if (f and f.filename) else {})
                j = db.execute("SELECT final_amount, for_whom FROM rm_job WHERE id=?", (jid,)).fetchone()
                total += float(j[0] or 0)
                by[PAYER_WORD.get(j[1], j[1])] = by.get(PAYER_WORD.get(j[1], j[1]), 0.0) + float(j[0] or 0)
            except Refused as e:
                raise Refused("Row %d: %s" % (row_no, e))
        db.execute("RELEASE SAVEPOINT rm_s1221")
        sync_safe(db)
        db.commit()
        _state(db)
    except Refused as e:
        db.rollback()
        try:                                                          # the slips this batch wrote are removed with its rows
            for nm in set(_os.listdir(qdir)) - before if _os.path.isdir(qdir) else []:
                _os.remove(_os.path.join(qdir, nm))
        except OSError:
            pass
        return _s1221_page(db, owner, batch_err=str(e) + " Nothing was saved — correct it and Save all again (choose any slip again).",
                           batch_pre=pre), 200
    word = "%d entr%s — %s (%s)" % (len(keep), "y" if len(keep) == 1 else "ies", rs(total), " · ".join("%s %s" % (k, rs(v)) for k, v in by.items()))
    return redirect(url_for("s1059_rm") + "?" + urllib.parse.urlencode({"batch_ok": word}))


# the quick log's own form keeps 'back' after a refusal (one counted anchor); a save from this page comes back to this page
S1221_Q_AT = "<input type=hidden name=go id=f_go value=save>"
S1221_Q_PLACED = QUICK_TPL.count(S1221_Q_AT) == 1
if S1221_Q_PLACED:
    QUICK_TPL = QUICK_TPL.replace(S1221_Q_AT, S1221_Q_AT + "{% if request.form.get('back') == 'rm' %}<input type=hidden name=back value=rm>{% endif %}")


def page_quick_back():
    out = page_quick()
    try:
        if (request.method == "POST" and (request.form.get("back") or "") == "rm" and getattr(out, "status_code", 0) == 302
                and "saved=" in (out.headers.get("Location") or "")):
            jid = out.headers["Location"].split("saved=")[-1]
            return redirect(url_for("s1059_rm") + "?" + urllib.parse.urlencode({"open": request.form.get("item") or "", "saved": jid}))
    except Exception as ex:                                          # noqa: BLE001
        print("S1221 back: %s" % ex, file=sys.stderr)
    return out


_init_pre1221 = init


def init(ar):
    """Every earlier mount, then the batch's address and the quick log's door re-pointed (only when R&M mounted)."""
    v = _init_pre1221(ar)
    if not MOUNTED:
        return v
    try:
        ar.app.add_url_rule("/rm/batch", "s1221_batch", ar.checker_required(_gate(post_batch)), methods=["POST"])
        if "s1220_log" in ar.app.view_functions:
            ar.app.view_functions["s1220_log"] = _quick_door(page_quick_back)
    except Exception as ex:                                          # noqa: BLE001
        print("S1221 page NOT mounted: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1221 end


