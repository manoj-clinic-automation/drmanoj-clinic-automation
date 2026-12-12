# ====================================================================================================== S1227_RM_JOB_SIMPLE
# His words 06:46 IST 12-Dec-2026: "Job with bill estimate - check and refine, very cumbersome and confusing"; mock-up v3 board 4
# (https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR, 'Job with a bill or estimate -- simpler'), his 'Final, build here ?' 07:25.
#   /rm/job/new   the new form, in six steps on one screen:
#     1 Which machine or place?  type a few letters (the quick log's list: machines, printers, vehicles, UPS places, building) or a
#                                recent one; its place and who pays follow ('change' opens the payer)
#     2 The paper                'Scan / upload it now' (the phone's camera or a file -- it becomes a stamped paper on the desk, on
#                                this job's R&M place, read in the background as every scan is) or 'Already scanned (N waiting)'
#                                (the papers on R&M with no job yet); 'This paper is: Estimate / Bill / Receipt'
#     3 What was done?           the machine's own ticks, and 'anything more'
#     4 Done by                  recent people (the paper's supplier first when known), 'Someone else' (type to find), '+ New person'
#     5 Amount                   from the paper's printed total when it has one; change it only when the final differs (both kept)
#     6 Paid?                    Not yet / Cash / UPI / Bank
#     More (folded)              date of work (the paper's date, else today; a date picker), repeat every N months, note
#   Save -> the job card, as before. ?paper=<id> (the desk's 'make its entry', Needs attention) opens with that paper chosen;
#   ?again=<job> (Recurring upkeep's 'done again') opens with its machine, work, person and repeat; ?machine=<id> with that machine.
#   The form as it was stays one tap away: /rm/job/new?old=1 ('the full form' link at the bottom).
# The same saves underneath: _clean, make_job, link_paper, _place_paper, _confirm_line (Shavez's For whom / amount to confirm) --
# nothing new is stored, no table, no column. Every check passes before the first write; a new scan is made last (the scan app's own
# _create_intake_bill), placed on the job's R&M place and joined. Who: as the old form (the owner; Shavez while rm.on is ON).
# Re-bound at load (F-2038): init only (the address /rm/job/new re-pointed; the old page kept). Nothing above this line changes.
K18 = "S1227"
S1227_KIND = (("estimate", "Estimate"), ("bill", "Bill"), ("receipt", "Receipt"))
S1227_PAY = (("", "Not yet"), ("cash", "Cash"), ("upi", "UPI"), ("bank", "Bank"))
S1227_PAY_MODE = {"": "", "cash": "cash", "upi": "bank", "bank": "bank"}


def _s1227_items(db, owner):
    return quick_items(db, owner)


def _s1227_trade(it, works):
    if it["g"] == "building":
        tr = {BUILD_TRADE[w] for w in works if w in BUILD_TRADE}
        return tr.pop() if len(tr) == 1 and all(w in BUILD_TRADE for w in works) else "misc"
    return QG_TRADE.get(it["g"], "machine")


def _s1227_kind_of(b):
    dk = (b["doc_kind"] or "bill") if b is not None else "bill"
    return dk if dk in ("estimate", "bill", "receipt") else "bill"


def s1227_save(db, owner, form, files, again=None):
    """One job with (optionally) its paper. Every check before the first write; Refused on any gap. Returns the job id."""
    items = {i["k"]: i for i in _s1227_items(db, owner)}
    it = items.get(str(form.get("item") or ""))
    if it is None:
        raise Refused("1 · Pick the machine or place (type a few letters, then choose from the list).")
    allowed = QG_WORKS[it["g"]]
    works = [w for w in allowed if w in form.getlist("work")]
    more = _txt(form.get("more"), 200)
    if not works and not more:
        raise Refused("3 · Tick what was done (or write it under 'anything more').")
    label = [w for w in works if w != "Other"] + ([more] if more else [])
    if "Other" in works and not more:
        raise Refused("3 · Other — write in a few words what was done.")
    fw = str(form.get("fw") or it["fw"] or "clinic").strip()
    if fw not in PAYER_WORD:
        raise Refused("Paid by: Clinic, NK Pathology, Sanjeevni or Dr MK.")
    src = str(form.get("src") or "").strip()
    kind = str(form.get("kind") or "bill").strip()
    if kind not in dict(S1227_KIND):
        kind = "bill"
    paper, upload = None, None
    if src == "old":
        paper = next((b for b in loose_papers(db, owner) if b["id"] == _int(form.get("paper") or "", 1)), None)
        if paper is None:
            raise Refused("2 · Choose the paper from the list (or 'Scan / upload it now').")
    elif src == "new":
        f = files.get("paper_file") if files is not None else None
        if f is None or not (f.filename or "").strip() or "." not in f.filename:
            raise Refused("2 · Take the photo or choose the file of the paper (or pick one already scanned).")
        if f.filename.rsplit(".", 1)[1].lower() not in AR.ALLOWED_EXT:
            raise Refused("2 · That file type is not taken — a photo or a PDF.")
        upload = f
    if (paper is not None or upload is not None) and fw == "sanj":
        raise Refused("A job with a paper stays Clinic, Dr MK personal or NK Pathology — Sanjeevni papers go on the pharmacy side.")
    who = str(form.get("who") or "").strip()
    pid, ph, name = None, "", ""
    if who == "new":
        name = _txt(form.get("new_name"), 80)
        if not name:
            raise Refused("4 · Type the name of the person who did it.")
        if not str(form.get("new_mobile") or "").strip():
            raise Refused("4 · Type %s's mobile number." % name)
        ph = phone(form.get("new_mobile"))
    elif who == "find":
        nm = _txt(form.get("find_name"), 80)
        pid = person_by_name(db, nm) if nm else None
        if not pid:
            raise Refused("4 · '%s' is not a saved name — pick it from the list, or + New person." % (nm or ""))
    elif who:
        pid = _int(who, 1)
        if not (pid and person(db, pid) and person(db, pid)["active"]):
            raise Refused("4 · Pick who did it — or + New person.")
    final = _amount(form.get("final"))
    pay = str(form.get("pay") or "").strip()
    if pay not in S1227_PAY_MODE:
        raise Refused("6 · Paid? Not yet, Cash, UPI or Bank.")
    day = iso(form.get("work_date")) if str(form.get("work_date") or "").strip() else (
        (paper["bill_date"] if (paper is not None and paper["bill_date"]) else None) or _today().isoformat())
    if day > _today().isoformat():
        raise Refused("The date of work cannot be after today.")
    rep = str(form.get("repeat") or "").strip()
    if rep and not _int(rep, 1, 120):
        raise Refused("Repeat every … months: a number from 1 to 120, or leave it empty.")
    trade = _s1227_trade(it, works)
    f = {"title": " + ".join(label), "trade": trade, "place": it["place"], "what": ", ".join(label), "work_date": day,
         "person": "", "machine": str(it["id"] or ""), "for_whom": fw, "final": "" if final is None else str(final),
         "paid": S1227_PAY_MODE[pay], "paid_on": day if pay else "", "repeat": rep, "note": _txt(form.get("note"), 500)}
    fields = _clean(db, f, owner)                                     # its own checks (Refused) before any write
    # ---- every check passed: the writes
    if who == "new":
        pid = person_by_name(db, name) or add_person(db, name, [trade] if trade in TRADE_WORD else [])
    if pid and ph and ph not in {c["phone"] for c in contacts(db, pid)}:
        n = db.execute("SELECT COUNT(*) FROM rm_contact WHERE person_id=?", (pid,)).fetchone()[0]
        db.execute("INSERT INTO rm_contact(person_id, name, role, phone, sort, added_by, added_at) VALUES(?,?,?,?,?,?,?)",
                   (pid, "", "", ph, n, _who() or "system", _now()))
        _audit(db, None, "contact_added", {"person": pid, "from": "job with a paper"})
    fields["person_id"] = pid
    fields["works"] = ", ".join(works)
    jid = make_job(db, fields, owner, made_from=(paper["id"] if paper is not None else None), again_of=again)
    if it.get("bplace"):
        db.execute("UPDATE rm_job SET bplace_id=? WHERE id=?", (it["bplace"], jid))
    if upload is not None:
        bid = AR._create_intake_bill(upload, "R&M %s" % job_no(jid))   # commits: the job above is kept with it
        if not bid:
            raise Refused("2 · The paper's file could not be read — the job %s is saved without it; add the paper on its card." % job_no(jid))
        paper = _bill(db, bid)
    if paper is not None:
        if not on_rm_place(paper, fw):
            _place_paper(db, paper, fw)
            paper = _bill(db, paper["id"])
        link_paper(db, jid, paper, kind)
    conf = _confirm_line(db, jid, None, fields, owner)
    if conf:
        db.execute("UPDATE rm_job SET confirm=? WHERE id=?", (conf, jid))
    _audit(db, jid, "job_with_paper", {"src": src or "none", "kind": kind if (src or "") else "", "works": label})
    sync_safe(db)
    return jid


def _s1227_model(db, owner, form=None):
    a = request.args
    items = _s1227_items(db, owner)
    keys = {i["k"] for i in items}
    papers = []
    for b in loose_papers(db, owner)[:40]:
        papers.append({"id": b["id"], "stamp": _stamp(b), "vendor": (b["vendor"] or "supplier not read yet")[:40],
                       "day": dmy(b["bill_date"])[:5] if b["bill_date"] else "", "date": b["bill_date"] or "",
                       "amt": b["total_amount"], "kind": _s1227_kind_of(b), "who": person_by_name(db, b["vendor"]) or 0})
    pre = {"item": "", "works": [], "who": "", "paper": 0, "src": "", "repeat": "", "fw": ""}
    again = _int(a.get("again") or (form.get("again") if form else "") or "", 1)
    if again:
        o = job(db, again)
        if visible(o, owner):
            k = ("a%d" % o["asset_id"]) if o["asset_id"] else ""
            pre.update(item=k if k in keys else "", works=[w.strip() for w in (_jcol(o, "works", "") or "").split(",") if w.strip()],
                       who=str(o["person_id"] or ""), repeat=str(o["repeat_months"] or ""))
        else:
            again = None
    mid = _int(a.get("machine") or "", 1)
    if mid and ("a%d" % mid) in keys:
        pre["item"] = "a%d" % mid
    pv = _int(a.get("paper") or "", 1)
    if pv and any(p["id"] == pv for p in papers):
        pre.update(paper=pv, src="old")
    if form is not None:                                              # a refusal keeps what was typed
        pre.update(item=form.get("item") or "", works=form.getlist("work"), who=form.get("who") or "", paper=_int(form.get("paper") or "", 1) or 0,
                   src=form.get("src") or "", repeat=form.get("repeat") or "", fw=form.get("fw") or "")
    ppl = quick_people(db)
    data = {"items": items, "groups": [[k, l, list(w)] for k, l, w in QGROUPS], "recent": quick_recent(db, keys),
            "people": ppl[:4], "all_people": [p["name"] for p in ppl], "papers": papers, "pre": pre,
            "payers": [list(p) for p in PAYERS], "payword": PAYER_WORD, "today": _today().isoformat()}
    return data, again


def page_job_simple():
    if request.args.get("old"):
        return page_job_new()
    db = AR.get_db()
    owner = _owner()
    err, form = "", None
    data, again = _s1227_model(db, owner)
    if request.method == "POST":
        try:
            jid = s1227_save(db, owner, request.form, request.files, again=again)
            db.commit()
            _state(db)
            flash("Job %s made." % job_no(jid))
            return redirect(url_for("s1059_job", jid=jid))
        except Refused as e:
            db.rollback()
            err, form = str(e), request.form
            data, again = _s1227_model(db, owner, form)
    return AR.page(S1227_TPL, data=data, again=again, err=err, form=form or {}, kinds=S1227_KIND, pays=S1227_PAY, old=url_for("s1059_job_new", old=1),
                   back=url_for("s1059_rm"), log=url_for("s1220_log"))


S1227_TPL = """<style>
#rm1227{font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1C1C1C;max-width:560px;display:flex;flex-direction:column;gap:20px}
#rm1227 a{color:#0B5F5F}#rm1227 .sub{font-size:13px;color:#5A5A5A}#rm1227 h2{margin:0;font-size:20px}
#rm1227 .st{display:flex;flex-direction:column;gap:8px}#rm1227 .lb{font-size:15px;font-weight:700}
#rm1227 input[type=text],#rm1227 input[type=date],#rm1227 input[type=number],#rm1227 input:not([type]),#rm1227 select{background:#fff;border:1px solid #C9CFCF;border-radius:10px;padding:12px;font-size:16px;font-family:inherit;box-sizing:border-box;width:100%}
#rm1227 .chips{display:flex;flex-wrap:wrap;gap:8px}
#rm1227 .chip{position:relative}#rm1227 .chip input{position:absolute;opacity:0;width:1px;height:1px}
#rm1227 .chip span{display:inline-flex;align-items:center;border-radius:999px;padding:10px 14px;font-size:14px;min-height:44px;box-sizing:border-box;cursor:pointer;background:#fff;color:#1C1C1C;border:1px solid #C9CFCF}
#rm1227 .chip input:checked+span{background:#0B5F5F;color:#fff;border-color:#0B5F5F;font-weight:600}
#rm1227 .chip input:focus-visible+span{outline:2px solid #0B5F5F;outline-offset:2px}
#rm1227 .two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}#rm1227 .four{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
#rm1227 .four .chip span,#rm1227 .three .chip span{width:100%;justify-content:center}#rm1227 .three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
#rm1227 .bx span{display:flex;align-items:center;justify-content:center;text-align:center;border-radius:10px;min-height:48px;font-size:14px;font-weight:600;background:#fff;color:#0B5F5F;border:1px dashed #0B5F5F;cursor:pointer;padding:6px}
#rm1227 .bx input:checked+span{background:#0B5F5F;color:#fff;border-style:solid}
#rm1227 .plist{display:flex;flex-direction:column;background:#fff;border:1px solid #DDE2E2;border-radius:12px}
#rm1227 .plist label{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:12px 14px;border-bottom:1px solid #EEF1F1;font-size:14px;min-height:46px;cursor:pointer}
#rm1227 .plist label:has(input:checked){background:#E6F2F2;color:#0B5F5F}#rm1227 .plist input{width:auto;accent-color:#0B5F5F}
#rm1227 details.more{background:#fff;border:1px solid #DDE2E2;border-radius:12px}#rm1227 details.more>summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;padding:13px 14px;min-height:46px;font-size:14px;box-sizing:border-box}
#rm1227 details.more>summary::-webkit-details-marker{display:none}#rm1227 details.more>summary b::before{content:"\\25B8  "}#rm1227 details.more[open]>summary b::before{content:"\\25BE  "}
#rm1227 .mv{display:flex;flex-direction:column;gap:10px;padding:0 14px 14px}#rm1227 .mv label{display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600}
#rm1227 .save{background:#0B5F5F;color:#fff;border:0;border-radius:12px;padding:15px;font-size:17px;font-weight:700;min-height:52px;font-family:inherit;cursor:pointer}
#rm1227 .bad{background:#FDECEC;border:1px solid #F3B8B8;color:#8F1D1D;border-radius:10px;padding:10px 12px;font-size:14px}
#rm1227 .hd{background:#0B5F5F;color:#fff;border-radius:12px;padding:14px 16px}#rm1227 .hd h2{color:#fff}#rm1227 .hd .sub{color:#E6F2F2}
#rm1227 .two .bx{display:flex}#rm1227 .two .bx span{flex:1;height:100%;box-sizing:border-box}
#rm1227 .st.need{border-left:4px solid #B42318;padding-left:10px}
</style>
<div id=rm1227>
<p style="margin:0"><a href="{{back}}">‹ Repair &amp; maintenance</a></p>
<div class=hd><h2>Job with a bill or estimate{% if again %} — done again{% endif %}</h2><div class=sub>For bigger work that comes with a paper. Small services: <a href="{{log}}" style="color:#fff;text-decoration:underline">Log a service</a>.</div></div>
{% if err %}<div class=bad>{{err}}</div>{% endif %}
<form method=post enctype=multipart/form-data id=jf style="display:flex;flex-direction:column;gap:20px">
{% if again %}<input type=hidden name=again value="{{again}}">{% endif %}
<div class=st data-n=1><div class=lb>1 · Which machine or place?</div>
<input id=mn list=jitems placeholder="type a few letters…" autocomplete=off aria-label="Machine or place"><input type=hidden name=item id=mk>
<datalist id=jitems></datalist>
<div class=chips id=rec></div>
<div class=sub id=pl>—</div>
<select name=fw id=fw hidden aria-label="Paid by"></select></div>
<div class=st data-n=2><div class=lb>2 · The paper</div>
<div class=two><label class="chip bx"><input type=radio name=src value=new id=srcn><span>Scan / upload it now</span></label>
<label class="chip bx"><input type=radio name=src value=old id=srco><span>Already scanned ({{data.papers|length}} waiting)</span></label></div>
<input type=file name=paper_file id=pf accept="image/*,application/pdf" hidden>
<div class=sub id=pfw hidden></div>
<div class=plist id=pls hidden>{% for p in data.papers %}<label><span><input type=radio name=paper value="{{p.id}}" data-amt="{{'' if p.amt is none else ('%g' % p.amt)}}" data-kind="{{p.kind}}" data-date="{{p.date}}" data-who="{{p.who}}" data-vendor="{{p.vendor}}"> {{p.stamp}} · {{p.vendor}}{% if p.day %} · {{p.day}}{% endif %}</span><b>{{'' if p.amt is none else ('Rs %s' % ('{:,.0f}'.format(p.amt)))}}</b></label>
{% else %}<div class=sub style="padding:12px 14px">No paper is waiting on R&amp;M — use 'Scan / upload it now'.</div>{% endfor %}</div>
<div class=sub>This paper is:</div>
<div class=three>{% for k, w in kinds %}<label class=chip><input type=radio name=kind value="{{k}}"{{' checked' if k == (form.get('kind') or 'bill')}}><span>{{w}}</span></label>{% endfor %}</div></div>
<div class=st data-n=3><div class=lb>3 · What was done? <span class=sub style="font-weight:400">(tick all that apply)</span></div>
<div class=chips id=wk></div>
<input name=more placeholder="anything more (optional)" aria-label="Anything more" value="{{form.get('more') or ''}}"></div>
<div class=st data-n=4><div class=lb>4 · Done by</div>
<div class=chips id=ppl></div>
<div id=fnd hidden><input name=find_name list=jppl placeholder="type a name…" autocomplete=off aria-label="Name" value="{{form.get('find_name') or ''}}"><datalist id=jppl>{% for n in data.all_people %}<option value="{{n}}">{% endfor %}</datalist></div>
<div class=two id=nw hidden><input name=new_name placeholder=Name aria-label=Name value="{{form.get('new_name') or ''}}"><input name=new_mobile placeholder=Mobile inputmode=tel aria-label=Mobile value="{{form.get('new_mobile') or ''}}"></div>
<div class=sub id=wl></div></div>
<div class=st data-n=5><div class=lb>5 · Amount</div>
<input name=final id=fa inputmode=decimal aria-label="Final amount" value="{{form.get('final') or ''}}" style="font-size:17px;font-weight:600">
<div class=sub id=al>The amount on the paper.</div></div>
<div class=st data-n=6><div class=lb>6 · Paid?</div>
<div class=four>{% for k, w in pays %}<label class=chip><input type=radio name=pay value="{{k}}"{{' checked' if k == (form.get('pay') or '')}}><span>{{w}}</span></label>{% endfor %}</div></div>
<details class=more{{' open' if (form.get('repeat') or form.get('note') or form.get('work_date')) else ''}}><summary><b>More</b><span class=sub>date · repeat · note</span></summary><div class=mv>
<label>Date of work <span class=sub id=dl style="font-weight:400">(from the paper; else today)</span><input type=date name=work_date id=wd max="{{data.today}}" value="{{form.get('work_date') or ''}}"></label>
<label>Repeat every … months<input name=repeat inputmode=numeric placeholder="empty = no repeat" value="{{data.pre.repeat}}"></label>
<label>Note<input name=note value="{{form.get('note') or ''}}"></label></div></details>
<button class=save id=sv>Save job</button>
<div class=sub>An estimate now, the bill later: save it with the estimate. When the bill comes, open the job and add the bill — counted once.</div>
<div class=sub><a href="{{old}}">the full form (every field)</a></div>
</form></div>
<script>
(function(){
var D = {{ data|tojson }}, P = D.pre;
function $(i){ return document.getElementById(i); }
function el(t, c, x){ var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
function inr(n){ return "Rs " + Math.round(n).toLocaleString("en-IN"); }
var byk = {}, byn = {}, glab = {};
D.groups.forEach(function(g){ glab[g[0]] = g[1]; });
var dl = $("jitems");
D.groups.forEach(function(g){ D.items.forEach(function(it){ if (it.g !== g[0]) return; var nm = it.name; if (byn[nm.toLowerCase()]) nm = it.name + " (" + g[1] + ")";
  byn[nm.toLowerCase()] = it.k; it.label = nm; byk[it.k] = it; var o = el("option"); o.value = nm; o.label = g[1]; dl.appendChild(o); }); });
D.payers.forEach(function(p){ var o = el("option", "", "Paid by " + p[1]); o.value = p[0]; $("fw").appendChild(o); });
function chip(box, name, val, label, on, type){ var l = el("label", "chip"), i = el("input"); i.type = type || "radio"; i.name = name; i.value = val; i.checked = !!on; var s = el("span", "", label); l.appendChild(i); l.appendChild(s); box.appendChild(l); return i; }
var fwset = !!P.fw;
function setItem(k){
  var it = byk[k]; $("mk").value = it ? k : ""; if (it) $("mn").value = it.label;
  $("mn").style.borderColor = ($("mn").value.trim() && !it) ? "#B42318" : ""; $("mn").style.borderWidth = ($("mn").value.trim() && !it) ? "2px" : "";
  if (it && !fwset) $("fw").value = it.fw;
  $("pl").innerHTML = ""; if (it) { $("pl").appendChild(document.createTextNode((it.place ? it.place + " · " : "") + "paid by " + (D.payword[$("fw").value] || "") + " · "));
    var ch = el("a", "", "change"); ch.href = "#"; ch.onclick = function(e){ e.preventDefault(); $("fw").hidden = false; ch.remove(); }; $("pl").appendChild(ch); }
  var had = {}; $("wk").querySelectorAll("input:checked").forEach(function(x){ had[x.value] = 1; });
  $("wk").innerHTML = ""; var g = it ? D.groups.find(function(x){ return x[0] === it.g; }) : null;
  (g ? g[2] : []).forEach(function(w){ chip($("wk"), "work", w, w, had[w] || P.works.indexOf(w) >= 0, "checkbox"); });
  $("rec").querySelectorAll("input").forEach(function(x){ x.checked = x.value === k; });
}
D.recent.forEach(function(k){ var it = byk[k]; if (!it) return; var i = chip($("rec"), "_rec", k, it.name.split(" — ")[0], false); i.onchange = function(){ fwset = false; setItem(k); }; });
$("mn").addEventListener("input", function(){ var k = byn[$("mn").value.trim().toLowerCase()] || ""; fwset = false; setItem(k); });
$("fw").onchange = function(){ fwset = true; var k = $("mk").value; var keep = $("fw").value; setItem(k); $("fw").value = keep; $("fw").hidden = false; };
function people(sel){
  $("ppl").innerHTML = "";
  D.people.forEach(function(p){ chip($("ppl"), "who", String(p.id), p.name, String(p.id) === String(sel)).onchange = whoLine; });
  chip($("ppl"), "who", "find", "Someone else", sel === "find").onchange = whoLine;
  chip($("ppl"), "who", "new", "+ New person", sel === "new").onchange = whoLine; whoLine();
}
function whoLine(){
  var v = ($("ppl").querySelector("input:checked") || {}).value || ""; $("fnd").hidden = v !== "find"; $("nw").hidden = v !== "new";
  var p = D.people.find(function(x){ return String(x.id) === v; }); $("wl").textContent = p ? (p.mob ? "Mobile " + p.mob + " — already saved" : "No mobile saved yet") : "";
}
function src(){
  var s = ($("jf").querySelector("input[name=src]:checked") || {}).value || "";
  $("pls").hidden = s !== "old"; $("pf").hidden = s !== "new";
  if (s === "new" && !$("pf").files.length && !src.asked) { src.asked = 1; $("pf").click(); }
  $("pfw").hidden = s !== "new"; $("pfw").textContent = $("pf").files.length ? ("1 file ✓ " + $("pf").files[0].name) : "Take the photo or choose the file";
}
$("srcn").onchange = function(){ src.asked = 0; src(); }; $("srco").onchange = src; $("pf").onchange = src;
$("pls").querySelectorAll("input").forEach(function(r){ r.onchange = function(){
  var a = r.getAttribute("data-amt"); if (a) { $("fa").value = Number(a).toLocaleString("en-IN"); $("al").textContent = "From the paper (" + inr(Number(a)) + "). Change it only if the final amount differs — both stay visible."; }
  var k = r.getAttribute("data-kind"); var kr = $("jf").querySelector("input[name=kind][value=" + k + "]"); if (kr) kr.checked = true;
  var d = r.getAttribute("data-date"); if (d && !$("wd").value) { $("wd").value = d; }
  var w = r.getAttribute("data-who"); if (w && w !== "0" && !$("ppl").querySelector("input:checked")) {
    if (!D.people.some(function(p){ return String(p.id) === w; })) { D.people.unshift({id: parseInt(w, 10), name: r.getAttribute("data-vendor"), mob: ""}); } people(w); }
  sv(); }; });
function sv(){ var a = parseFloat(String($("fa").value).replace(/[^0-9.]/g, "")); var pay = ($("jf").querySelector("input[name=pay]:checked") || {}).value || "";
  $("sv").textContent = "Save job" + (a > 0 ? " — " + inr(a) : "") + (pay ? "" : " (unpaid)"); }
$("fa").addEventListener("input", sv); $("jf").querySelectorAll("input[name=pay]").forEach(function(x){ x.onchange = sv; });
$("jf").onsubmit = function(){ var b = $("sv"); if (b.disabled) return false; b.disabled = true; b.textContent = "Saving…"; return true; };
// start
if (P.fw) { $("fw").value = P.fw; $("fw").hidden = false; }
setItem(P.item || "");
if (P.src) { var s = $("jf").querySelector("input[name=src][value=" + P.src + "]"); if (s) s.checked = true; }
if (P.paper) { var pr = $("pls").querySelector("input[value='" + P.paper + "']"); if (pr) { pr.checked = true; pr.onchange(); } }
src.asked = 1; src();
people(P.who); sv();
var E = {{ err|tojson }}, mm = /^(\\d) \u00b7/.exec(E || ""); if (mm) { var st = document.querySelector("#rm1227 .st[data-n='" + mm[1] + "']"); if (st) { st.classList.add("need"); st.scrollIntoView({block: "center"}); } }
})();
</script>"""


_init_pre1227 = init


def init(ar):
    """Every earlier mount, then /rm/job/new re-pointed to the simpler form (the old one at ?old=1); only when R&M mounted."""
    v = _init_pre1227(ar)
    if not MOUNTED:
        return v
    try:
        if "s1059_job_new" in ar.app.view_functions:
            ar.app.view_functions["s1059_job_new"] = ar.checker_required(_gate(page_job_simple))
    except Exception as ex:                                          # noqa: BLE001
        print("S1227 job form NOT mounted: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1227 end


