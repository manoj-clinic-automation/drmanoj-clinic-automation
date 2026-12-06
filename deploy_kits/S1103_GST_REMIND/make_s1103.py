"""make_s1103 -- kit S1103_GST_REMIND (the parent, S606, 06-Dec-2026). Remakes the two TO files from the LIVE bytes (S1100's TO):
packs.py gains ONE appended block; packs.html four exact, counted edits. No patient data, no phone number.

THE OWNER, 06:41-07:14 IST 06-Dec: Sanjeevni's GST lines on the packs page -- CMP-08 each quarter (Marg's report + the paid
challan, due the 18th after the quarter) and GSTR-4 each year (the acknowledgement, due 30 June). From the 7th of the due month
a WhatsApp goes to Hemant Maurya every day, from the reception phone (the supplier_msg queue, as the NEFT and Amir's messages go),
in his words: 'Sanjeevni Medicos, Bareilly: GST CMP-08 for Oct–Dec 2026 is due on 18-Jan-2027 (6 days left). Please file it and
send the paid challan.  — Dr Manoj Agarwal'; his own reminder comes with it, daily, until he marks the line 'Done -- filed and paid'
or 'Done -- papers to come' (or the GST department's SMS says it was filed). No Marg -> Tally line (his word: not needed).
A daily job at 10:00 IST (cron # S1103_GST_REMIND) calls packs.s1103_daily(). The first CMP-08 listed is Oct-Dec 2026 and the
first GSTR-4 FY 2026-27 (setting gst.first_quarter / gst.first_fy), so nothing past is chased.
Usage: make_s1103.py <live packs.py> <live packs.html> <outdir>"""
import hashlib
import os
import sys

FROM = {"packs.py": "b3a4cc973c72d0db6616288507dca6fa", "packs.html": "cc0e15ffa4544880a2711036b9ce5db8"}

BLOCK = '''

# ---------------------------------------------------------------------------------------------------- S1103 (the parent, S606)
# THE OWNER, 06:41-07:14 IST 06-Dec-2026: Sanjeevni's GST -- CMP-08 each quarter, GSTR-4 each year; from the 7th of the due month
# Hemant Maurya gets a WhatsApp every day (the reception phone's supplier_msg queue -- Sanjeevni's table, kind 'gst', PLANNED on the
# board) and the owner his own reminder with it, until a line is marked done (by him, or by the GST department's SMS).
S1103_DIR = os.environ.get("GST_PAPERS", os.path.join(HERE, "gst_papers"))
S1103_PAPERS = {"cmp08": (("marg_report", "Marg's CMP-08 report"), ("challan", "Paid challan")), "gstr4": (("ack", "Acknowledgement"),)}
S1103_HOUR = "10:00"
S1103_SMS = {"cmp08": re.compile(r"(?i)\\bCMP[\\s-]?0?8\\b"), "gstr4": re.compile(r"(?i)\\bGSTR[\\s-]?0?4\\b")}
S1103_FILED = re.compile(r"(?i)\\b(filed|submitted|success(?:fully)?)\\b")


def _s1103_ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS gst_task (key TEXT PRIMARY KEY, state TEXT NOT NULL DEFAULT 'open', source TEXT, "
                "state_by TEXT, state_at TEXT, note TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS gst_paper (id INTEGER PRIMARY KEY, key TEXT NOT NULL, paper TEXT NOT NULL, name TEXT NOT NULL, "
                "path TEXT NOT NULL, bytes INTEGER, added_at TEXT, added_by TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS gst_log (id INTEGER PRIMARY KEY, at TEXT, key TEXT, what TEXT, who TEXT)")


def _s1103_mon(ym):
    return dt.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%b")


def s1103_items(con, today):
    """Every GST line from the first one listed to the next not yet open: key, kind, title, opens, start (7th of the due month), due."""
    out = []
    ym = (_setting(con, "gst.first_quarter") or "2026-10").strip()
    if not _good_month(ym) or int(ym[5:7]) % 3 != 1:
        ym = "2026-10"
    for _i in range(60):
        due_m = _s1100_add(ym, 3)
        end_ym = _s1100_add(ym, 2)
        period = "%s–%s %s" % (_s1103_mon(ym), _s1103_mon(end_ym), end_ym[:4])
        it = dict(key="cmp08:" + ym, kind="cmp08", title="GST CMP-08 — %s" % period, period=period, opens=due_m + "-01",
                  start=due_m + "-07", due=due_m + "-18", what="Marg's CMP-08 report + the paid challan")
        out.append(it)
        if it["opens"] > today:
            break
        ym = _s1100_add(ym, 3)
    try:
        fy = int((_setting(con, "gst.first_fy") or "2026").strip())
    except ValueError:
        fy = 2026
    for _i in range(30):
        it = dict(key="gstr4:%d" % fy, kind="gstr4", title="GSTR-4 annual return — FY %d-%02d" % (fy, (fy + 1) % 100),
                  period="FY %d-%02d" % (fy, (fy + 1) % 100), opens="%d-04-01" % (fy + 1), start="%d-06-07" % (fy + 1),
                  due="%d-06-30" % (fy + 1), what="the acknowledgement of the filed return")
        out.append(it)
        if it["opens"] > today:
            break
        fy += 1
    return out


def _s1103_state(con, key):
    r = con.execute("SELECT state, source, state_by, state_at, note FROM gst_task WHERE key=?", (key,)).fetchone()
    return dict(zip(("state", "source", "by", "at", "note"), tuple(r))) if r else dict(state="open", source=None, by=None, at=None, note=None)


def s1103_body(it, today):
    d = (dt.date.fromisoformat(it["due"]) - dt.date.fromisoformat(today)).days
    left = ("%d day%s left" % (d, "" if d == 1 else "s")) if d > 0 else ("due today" if d == 0 else "%d day%s overdue" % (-d, "" if d == -1 else "s"))
    what = ("GST CMP-08 for %s" % it["period"]) if it["kind"] == "cmp08" else ("GSTR-4 annual return for %s" % it["period"])
    ask = "send the paid challan" if it["kind"] == "cmp08" else "send the acknowledgement"
    return "Sanjeevni Medicos, Bareilly: %s is due on %s (%s). Please file it and %s.  — Dr Manoj Agarwal" % (what, _dmy(it["due"]), left, ask)


def _s1103_sms_check(con, items, today):
    """The GST department's SMS (posted to the bank-SMS door; kept masked in bank_sms_ignored): a filing word + the return's name
    after the line opened -> 'done, papers to come' by SMS. -> keys marked."""
    marked = []
    try:
        rows = con.execute("SELECT received_at, masked_text FROM bank_sms_ignored WHERE received_at>=? ORDER BY received_at",
                           (min(i["opens"] for i in items),)).fetchall()
    except (sqlite3.Error, ValueError):
        return marked
    for it in items:
        if _s1103_state(con, it["key"])["state"] != "open" or it["opens"] > today:
            continue
        for at, txt in rows:
            if str(at) >= it["opens"] and S1103_SMS[it["kind"]].search(txt or "") and S1103_FILED.search(txt or ""):
                con.execute("INSERT OR REPLACE INTO gst_task (key, state, source, state_by, state_at, note) VALUES (?,?,?,?,?,?)",
                            (it["key"], "done_prov", "sms", "GST SMS", _now(), "the GST department's SMS of %s" % str(at)[:16].replace("T", " ")))
                con.execute("INSERT INTO gst_log (at, key, what, who) VALUES (?,?,?,?)", (_now(), it["key"], "done_prov by SMS", "sms"))
                marked.append(it["key"])
                break
    return marked


def _s1103_ntfy(title, body):
    try:
        import urllib.request                                     # noqa: PLC0415
        import reports_watch                                      # noqa: PLC0415
        url = reports_watch._conf_url()
        if not url:
            return "ntfy not set"
        urllib.request.urlopen(urllib.request.Request(url, data=body.encode("utf-8"), method="POST",
                                                      headers={"Title": title.encode("ascii", "replace").decode("ascii"),
                                                               "Priority": "default", "Tags": "warning"}), timeout=20).read()
        return "ntfy sent"
    except Exception as ex:                              # noqa: BLE001
        return "ntfy failed (%s)" % type(ex).__name__


def s1103_daily(con=None, today=None):
    """The 10:00 run: the SMS check, then for every line open from the 7th of its due month -- one WhatsApp to Hemant (queued for the
    reception phone, one per line per day) and one reminder to the owner. Prints one line; never raises."""
    own = con is None
    try:
        if own:
            con = sqlite3.connect(os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db")), timeout=30)
        _s1103_ensure(con)
        today = today or _today().isoformat()
        items = s1103_items(con, today)
        sms = _s1103_sms_check(con, items, today)
        live = [i for i in items if _s1103_state(con, i["key"])["state"] == "open" and i["start"] <= today]
        to = re.sub(r"\\D", "", _setting(con, "gst.hemant_wa") or "")
        q = 0
        for it in live:
            con.execute("INSERT OR IGNORE INTO supplier_msg (month, vendor_norm, vendor, kind, ref, to_number, body, status, queued_at, last_error) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?)", (today, "HEMANTGST", "Hemant Maurya (GST)", "gst", 1 if it["kind"] == "cmp08" else 2,
                                                         to or None, s1103_body(it, today), "queued" if to else "skipped",
                                                         dt.datetime.now().replace(microsecond=0).isoformat(), None if to else "number not set"))
            q += 1
        con.commit()
        note = "none due"
        if live:
            lines = [s1103_body(i, today).split(": ", 1)[1].split(" Please")[0] for i in live]
            note = _s1103_ntfy("GST: %d line%s open" % (len(live), "" if len(live) == 1 else "s"),
                               "\\n".join(lines) + ("\\nHemant reminded today." if to else "\\nHemant's number is not set on the packs page.")
                               + "\\nMark it done on the packs page.")
        print("GST S1103 %s: open %d . queued for Hemant %d%s . sms marked %d . %s" % (today, len(live), q if to else 0, "" if to else " (number not set)", len(sms), note))
        return dict(live=len(live), queued=q if to else 0, sms=sms)
    except Exception as ex:                              # noqa: BLE001
        print("GST S1103 ERROR %s" % type(ex).__name__)
        return dict(error=type(ex).__name__)
    finally:
        if own and con is not None:
            con.close()


def _s1103_view(con, today):
    items = s1103_items(con, today)
    last = {}
    try:
        for ref, st, qa, sa, le in con.execute("SELECT ref, status, queued_at, sent_at, last_error FROM supplier_msg WHERE vendor_norm='HEMANTGST' "
                                               "AND kind='gst' ORDER BY id"):
            last[int(ref)] = (st, qa, sa, le)
    except sqlite3.Error:
        pass
    out = []
    for it in items:
        s = _s1103_state(con, it["key"])
        d = (dt.date.fromisoformat(it["due"]) - dt.date.fromisoformat(today)).days
        if s["state"] in ("done", "done_prov"):
            status = "sms" if s["source"] == "sms" else ("done" if s["state"] == "done" else "prov")
            words = {"sms": "Done · GST SMS", "done": "Done", "prov": "Done · papers to come"}[status]
        elif today < it["opens"]:
            status, words = "notdue", "Not due"
        elif d < 0:
            status, words = "over", "%d day%s overdue" % (-d, "" if d == -1 else "s")
        elif today >= it["start"]:
            status, words = "due", "Due soon"
        else:
            status, words = "open", "Open"
        papers = []
        for p, lab in S1103_PAPERS[it["kind"]]:
            fs = [dict(id=r[0], name=r[1]) for r in con.execute("SELECT id, name FROM gst_paper WHERE key=? AND paper=? ORDER BY id", (it["key"], p))]
            papers.append(dict(paper=p, label=lab, files=fs))
        lm = last.get(1 if it["kind"] == "cmp08" else 2)
        if s["state"] != "open":
            hw = "Stopped — marked done"
        elif today < it["start"]:
            hw = "From %s, daily at %s" % (_dmy(it["start"]), S1103_HOUR)
        elif lm:
            hw = "Daily at %s · last: %s %s" % (S1103_HOUR, {"sent": "sent", "queued": "waiting for the reception phone", "failed": "failed, retried",
                                                              "skipped": "not sent (number not set)"}.get(lm[0], lm[0]), str(lm[2] or lm[1] or "")[:16].replace("T", " "))
        else:
            hw = "Daily at %s · starts at the next 10:00" % S1103_HOUR
        out.append(dict(key=it["key"], kind=it["kind"], title=it["title"], what=it["what"], due=it["due"], due_words=_dmy(it["due"]),
                        days_words=("opens %s" % _dmy(it["opens"])) if status == "notdue" else (("%d days left" % d) if d > 0 else ("due today" if d == 0 else "")),
                        status=status, status_words=words, state=s["state"],
                        state_note=((s["note"] or ("by %s %s" % (s["by"] or "", str(s["at"] or "")[:16].replace("T", " ")))) if s["state"] != "open" else ""),
                        papers=papers, hemant_words=hw))
    rk = {"over": 0, "due": 1, "prov": 2, "open": 3, "sms": 4, "done": 5, "notdue": 6}
    out.sort(key=lambda x: (rk.get(x["status"], 9), x["due"]))
    return out


@bp.route("/finance/packs/api/gst")
def api_gst():
    u, err = _owner()
    if err:
        return err
    con = _db()
    _s1103_ensure(con)
    today = _today().isoformat()
    return jsonify(ok=True, today=today, items=_s1103_view(con, today), number_set=bool(re.sub(r"\\D", "", _setting(con, "gst.hemant_wa") or "")))


@bp.route("/finance/packs/api/gst/mark", methods=["POST"])
def api_gst_mark():
    u, err = _owner()
    if err:
        return err
    b = request.get_json(silent=True) or {}
    k, st = str(b.get("key") or ""), str(b.get("state") or "")
    if not re.fullmatch(r"(cmp08:\\d{4}-\\d{2}|gstr4:\\d{4})", k) or st not in ("open", "done", "done_prov"):
        return jsonify(ok=False, error="bad_request"), 400
    con = _db()
    _s1103_ensure(con)
    if st == "open":
        con.execute("DELETE FROM gst_task WHERE key=?", (k,))
    else:
        con.execute("INSERT OR REPLACE INTO gst_task (key, state, source, state_by, state_at, note) VALUES (?,?,?,?,?,?)",
                    (k, st, "owner", _who(u), _now(), None))
    con.execute("INSERT INTO gst_log (at, key, what, who) VALUES (?,?,?,?)", (_now(), k, st, _who(u)))
    con.commit()
    return jsonify(ok=True, key=k, state=st)


@bp.route("/finance/packs/api/gst/hemant", methods=["POST"])
def api_gst_hemant():
    u, err = _owner()
    if err:
        return err
    v = re.sub(r"\\D", "", str((request.get_json(silent=True) or {}).get("number") or ""))
    if not (re.fullmatch(r"[6-9]\\d{9}", v) or re.fullmatch(r"91[6-9]\\d{9}", v)):
        return jsonify(ok=False, error="bad_number", message="A 10-digit mobile number, please."), 400
    con = _db()
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('gst.hemant_wa', ?)", (v,))
    _s1103_ensure(con)
    con.execute("INSERT INTO gst_log (at, key, what, who) VALUES (?,?,?,?)", (_now(), "-", "Hemant's number set (ends %s)" % v[-4:], _who(u)))
    con.commit()
    return jsonify(ok=True, ends=v[-4:])


@bp.route("/finance/packs/api/gst/upload", methods=["POST"])
def api_gst_upload():
    u, err = _owner()
    if err:
        return err
    k, p = str(request.form.get("key") or ""), str(request.form.get("paper") or "")
    kind = k.split(":", 1)[0]
    if not re.fullmatch(r"(cmp08:\\d{4}-\\d{2}|gstr4:\\d{4})", k) or p not in [x for x, _l in S1103_PAPERS.get(kind, ())]:
        return jsonify(ok=False, error="bad_request"), 400
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify(ok=False, error="no_file", message="Choose a file first."), 400
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in (".pdf", ".jpg", ".jpeg", ".png", ".xls", ".xlsx", ".htm", ".html", ".txt"):
        return jsonify(ok=False, error="bad_type", message="A PDF, a photo or Marg's report file, please."), 400
    blob = f.read(UPLOAD_MAX_BYTES + 1)
    if not blob or len(blob) > UPLOAD_MAX_BYTES:
        return jsonify(ok=False, error="too_big", message="Empty or over 12 MB."), 400
    os.makedirs(S1103_DIR, exist_ok=True)
    path = os.path.join(S1103_DIR, "%s_%s_%s%s" % (k.replace(":", "_"), p, dt.datetime.now().strftime("%Y%m%d_%H%M%S"), ext))
    with open(path, "wb") as fh:
        fh.write(blob)
    con = _db()
    _s1103_ensure(con)
    name = re.sub(r"[^\\w .()-]", "_", os.path.basename(f.filename))[:80]
    con.execute("INSERT INTO gst_paper (key, paper, name, path, bytes, added_at, added_by) VALUES (?,?,?,?,?,?,?)",
                (k, p, name, path, len(blob), _now(), _who(u)))
    con.execute("INSERT INTO gst_log (at, key, what, who) VALUES (?,?,?,?)", (_now(), k, "upload " + p, _who(u)))
    con.commit()
    return jsonify(ok=True, name=name)


@bp.route("/finance/packs/gst/file/<int:pid>")
def gst_file(pid):
    u, err = _owner()
    if err:
        return err
    con = _db()
    _s1103_ensure(con)
    r = con.execute("SELECT path, name FROM gst_paper WHERE id=?", (pid,)).fetchone()
    if not r or not os.path.isfile(r[0]) or not os.path.abspath(r[0]).startswith(os.path.abspath(S1103_DIR) + os.sep):
        return jsonify(ok=False, error="not_found"), 404
    return send_file(r[0], download_name=r[1], as_attachment=False)
'''

SECTION = ('<!-- S1103: Sanjeevni GST -- CMP-08 and GSTR-4, Hemant Maurya\'s daily WhatsApp -->\n'
           '<details class="sec" id="d_gst" open><summary>Sanjeevni GST — CMP-08 and GSTR-4 <span class="sm">Hemant Maurya and you are '
           'reminded every day from the 7th of the due month until it is marked done</span></summary><div class="in"><div id="gst">loading…</div>'
           '</div></details>\n<details class="sec" id="d_lanes" open>')

JS = r'''
/* S1103: Sanjeevni's GST -- CMP-08 each quarter, GSTR-4 each year; Hemant Maurya's WhatsApp and the owner's reminder every day
   from the 7th of the due month until the line is marked done (by him or by the GST department's SMS) */
function s1103Load(){fetch("/finance/packs/api/gst?_="+Date.now(),{cache:"no-store"}).then(function(r){return r.json()}).then(function(d){$("gst").innerHTML=d.ok?s1103Draw(d):'<span class="bad">'+esc(d.message||d.error)+'</span>'}).catch(function(){$("gst").innerHTML='<span class="bad">could not be read</span>'})}
function s1103Draw(d){
  var chip={done:"cr",sms:"cr",prov:"cw",due:"cw",over:"cm",open:"cn",notdue:"cn"}, rc={over:"r-miss",due:"r-wait",prov:"r-wait"};
  var h='<table class="t99"><tr><th>Item</th><th>Due</th><th>Status</th><th>Papers</th><th>Hemant\'s WhatsApp</th><th>Mark</th></tr>';
  (d.items||[]).forEach(function(x){
    var pp=x.papers.map(function(p){return esc(p.label)+': '+(p.files.length?p.files.map(function(f){return '<a href="/finance/packs/gst/file/'+f.id+'" target="_blank">'+esc(f.name)+'</a>'}).join(", "):'<span class="c99 cm">not yet</span>')+
      ' <label style="cursor:pointer;text-decoration:underline;color:#1c5cab">upload<input type="file" style="display:none" onchange="s1103Up(\''+esc(x.key)+'\',\''+esc(p.paper)+'\',this)"></label>'}).join("<br>");
    var mk=x.state==="open"?'<button onclick="s1103Mark(\''+esc(x.key)+'\',\'done\')">'+(x.kind==="cmp08"?"Done — filed and paid":"Done — filed")+'</button><br><button class="ghost" style="margin-top:4px" onclick="s1103Mark(\''+esc(x.key)+'\',\'done_prov\')">Done — papers to come</button>':'<button class="ghost" onclick="s1103Mark(\''+esc(x.key)+'\',\'open\')">Undo</button>';
    h+='<tr class="'+(rc[x.status]||"")+'"><td><b>'+esc(x.title)+'</b><br><span class="mut">'+esc(x.what)+'</span></td><td>'+esc(x.due_words)+'<br><span class="mut">'+esc(x.days_words)+'</span></td><td><span class="c99 '+(chip[x.status]||"cn")+'">'+esc(x.status_words)+'</span>'+(x.state_note?'<br><span class="mut">'+esc(x.state_note)+'</span>':'')+'</td><td>'+pp+'</td><td class="mut">'+esc(x.hemant_words)+'</td><td>'+(x.status==="notdue"?'<span class="mut">—</span>':mk)+'</td></tr>'});
  h+='</table><div class="mut" style="margin-top:8px">Your reminder comes with Hemant\'s, every day at 10:00 from the 7th of the due month, until you mark the line done. · Hemant Maurya\'s WhatsApp number: '+(d.number_set?'<span class="ok">set</span>':'<span class="bad">not set</span>')+
    ' <input id="gstnum" type="tel" inputmode="numeric" placeholder="'+(d.number_set?"replace it":"10-digit mobile")+'" style="width:150px"> <button class="ghost" onclick="s1103Num()">Save</button> <span>(kept on the server, never shown again)</span></div>';
  return h}
function s1103Mark(k,s){post("/finance/packs/api/gst/mark",{key:k,state:s}).then(function(j){flash(j.ok?(s==="open"?"Opened again -- the reminders resume.":"Marked done -- Hemant's messages and your reminder stop."):(j.message||j.error));s1103Load()})}
function s1103Up(k,p,inp){var f=inp.files&&inp.files[0]; if(!f)return; var fd=new FormData(); fd.append("key",k); fd.append("paper",p); fd.append("file",f);
  fetch("/finance/packs/api/gst/upload",{method:"POST",body:fd}).then(function(r){return r.json()}).then(function(j){flash(j.ok?("Uploaded: "+j.name):(j.message||j.error));s1103Load()}).catch(function(){flash("The upload did not go through.")})}
function s1103Num(){var v=($("gstnum").value||"").trim(); if(!v){flash("Type the number first.");return}
  post("/finance/packs/api/gst/hemant",{number:v}).then(function(j){$("gstnum").value=""; flash(j.ok?("Saved -- Hemant's number ending "+j.ends+"."):(j.message||j.error)); s1103Load()})}
function tick(k){'''


def sub(src, old, new, n=1, what=""):
    c = src.count(old)
    if c != n:
        sys.stderr.write("ANCHOR %s: found %d, expected %d\n" % (what or old[:60], c, n))
        sys.exit(1)
    return src.replace(old, new)


def make_py(s):
    if "S1103" in s or "S1100 (the parent, S606)" not in s:
        sys.stderr.write("ANCHOR: the S1100 block must be the tail and S1103 absent\n")
        sys.exit(1)
    for need in ("\ndef _s1100_add(ym, n):", '\ndef _setting(con, key, default=""):', "\ndef _good_month(", "\ndef _today():",
                 "\ndef _dmy(iso):", "\ndef _owner():", "\ndef _who(", "\ndef _now(", "\nUPLOAD_MAX_BYTES = ", "\nHERE = ",
                 "from flask import Blueprint, jsonify, render_template_string, request, send_file"):
        if s.count(need) != 1:
            sys.stderr.write("ANCHOR %s: found %d\n" % (need.strip()[:50], s.count(need)))
            sys.exit(1)
    return s.rstrip("\n") + "\n" + BLOCK


def make_html(s):
    if "S1103" in s or "s1100Load" not in s:
        sys.stderr.write("ANCHOR: S1100's page must be the ground and S1103 absent\n")
        sys.exit(1)
    s = sub(s, '<details class="sec" id="d_lanes" open>', SECTION, what="lanes section")
    s = sub(s, "s1100Load(j.month);   /* S1099 . S1100: parts 2 and 4 below */",
            "s1100Load(j.month); s1103Load();   /* S1099 . S1100: parts 2 and 4 below . S1103: GST */", what="rows line")
    s = sub(s, "\nfunction tick(k){", JS, what="functions")
    return s


def main():
    py_in, html_in, outd = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(outd, exist_ok=True)
    for path, name, fn in ((py_in, "packs.py", make_py), (html_in, "packs.html", make_html)):
        raw = open(path, "rb").read()
        h = hashlib.md5(raw).hexdigest()
        if h != FROM[name]:
            sys.stderr.write("FROM %s is %s, not %s\n" % (name, h[:8], FROM[name][:8]))
            sys.exit(1)
        out = fn(raw.decode("utf-8")).encode("utf-8")
        with open(os.path.join(outd, name), "wb") as fh:
            fh.write(out)
        print("MADE %s %s" % (name, hashlib.md5(out).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
