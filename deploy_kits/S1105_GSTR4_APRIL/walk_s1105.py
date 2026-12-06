"""walk_s1105 -- kit S1105_GSTR4_APRIL (S1103's walk + G19: GSTR-4 from 07-Apr). A COPY of the database; days chosen by hand (PACKS_TODAY); a made-up number that is no
phone (5550001111) for the queue; the routes through a test request; the GST paper store in the scratch folder; the owner's
reminder caught, never sent; the page's GST table drawn by node. Prints pass / fail and counts only.
Usage: walk_s1105.py <finance code dir> <db> <side> <scratch dir>"""
import io
import json
import os
import re
import sqlite3
import subprocess
import sys

code, dbsrc, side, tmpd = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4])
store = os.path.join(tmpd, "gst1103_%s" % side)
os.makedirs(store, exist_ok=True)
os.environ.update(TZ="Asia/Kolkata", GST_PAPERS=store, PACKS_TODAY="2026-12-06")
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk1103_%s.db" % side)
if os.path.exists(work):
    os.remove(work)
_s = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True)
con = sqlite3.connect(work)
_s.backup(con)
_s.close()
res = []


def ok(name, cond):
    res.append(bool(cond))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


def day(d):
    os.environ["PACKS_TODAY"] = d


try:
    from flask import Flask
    import packs as P
    P.ensure(con)
    con.execute("DELETE FROM setting WHERE key LIKE 'gst.%'")
    for t in ("gst_task", "gst_paper", "gst_log"):
        con.execute("DROP TABLE IF EXISTS %s" % t)
    con.execute("DELETE FROM supplier_msg WHERE vendor_norm='HEMANTGST'")
    con.commit()
    P._owner = lambda: ({"user": "walk"}, None)
    sent = []
    if hasattr(P, "_s1103_ntfy"):
        P._s1103_ntfy = lambda t, b: (sent.append((t, b)), "ntfy caught")[1]
    app = Flask("walk1103")

    def call(fn, method="GET", data=None, form=None, path="/", **kw):
        P._db = lambda: con
        if not hasattr(P, fn):
            return {}, 0
        if method == "GET":
            ctx = app.test_request_context(path)
        elif form is not None:
            ctx = app.test_request_context(path, method="POST", data=form)
        else:
            ctx = app.test_request_context(path, method="POST", json=data)
        with ctx:
            r = getattr(P, fn)(**kw)
        code_ = 200
        if isinstance(r, tuple):
            r, code_ = r[0], r[1]
        if r.is_json:
            return r.get_json() or {}, code_
        r.direct_passthrough = False
        return {"_file": True, "_len": len(r.get_data())}, r.status_code

    def hemant_rows():
        return con.execute("SELECT month, ref, status, to_number, body FROM supplier_msg WHERE vendor_norm='HEMANTGST' ORDER BY id").fetchall()

    day("2026-12-06")
    d, _c = call("api_gst")
    keys = [x["key"] for x in d.get("items", [])]
    by = {x["key"]: x for x in d.get("items", [])}
    ok("G01 today (06-Dec-2026): CMP-08 Oct-Dec 2026 due 18-Jan-2027 and GSTR-4 FY 2026-27 due 30-Jun-2027, both not due; nothing past",
       d.get("ok") and sorted(keys) == ["cmp08:2026-10", "gstr4:2026"] and by["cmp08:2026-10"]["due"] == "2027-01-18"
       and by["gstr4:2026"]["due"] == "2027-06-30" and all(x["status"] == "notdue" for x in d["items"]) and d.get("number_set") is False)
    r = P.s1103_daily(con) if hasattr(P, "s1103_daily") else {}
    ok("G02 the 10:00 run in December: nothing open, nothing queued, no reminder", r.get("live") == 0 and not hemant_rows() and not sent)
    day("2027-01-06")
    r = P.s1103_daily(con) if hasattr(P, "s1103_daily") else {}
    ok("G03 06-Jan (before the 7th): still nothing sent", r.get("live") == 0 and not hemant_rows())
    day("2027-01-07")
    r = P.s1103_daily(con) if hasattr(P, "s1103_daily") else {}
    rows = hemant_rows()
    ok("G04 07-Jan, number not set: one line open, the row kept as 'number not set', your reminder sent and says so",
       r.get("live") == 1 and len(rows) == 1 and rows[0][2] == "skipped" and rows[0][3] is None and len(sent) == 1 and "not set" in sent[0][1])
    j, c = call("api_gst_hemant", method="POST", data={"number": "12345"})
    ok("G05 a number of another shape is refused (%s)" % c, j.get("ok") is False and c == 400)
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('gst.hemant_wa', '5550001111')")
    con.commit()
    day("2027-01-12")
    r = P.s1103_daily(con)
    rows = hemant_rows()
    want = "Sanjeevni Medicos, Bareilly: GST CMP-08 for Oct–Dec 2026 is due on 18-Jan-2027 (6 days left). Please file it and send the paid challan.  — Dr Manoj Agarwal"
    ok("G06 12-Jan: queued for Hemant in the owner's words, to the reception phone", len(rows) == 2 and rows[-1][2] == "queued" and rows[-1][4] == want)
    P.s1103_daily(con)
    ok("G07 the same day twice: still one message for the day", len(hemant_rows()) == 2)
    d, _c = call("api_gst")
    x = {i["key"]: i for i in d["items"]}["cmp08:2026-10"]
    ok("G08 the page: CMP-08 'Due soon', amber, Hemant's line shows today's message waiting for the phone; the number shows only as set",
       x["status"] == "due" and "waiting for the reception phone" in x["hemant_words"] and d.get("number_set") is True and "5550001111" not in json.dumps(d))
    j, c = call("api_gst_mark", method="POST", data={"key": "cmp08:2026-10", "state": "done_prov"})
    day("2027-01-13")
    n0, s0 = len(hemant_rows()), len(sent)
    r = P.s1103_daily(con)
    ok("G09 'Done -- papers to come': the next day nothing goes to Hemant or to you", j.get("ok") and r.get("live") == 0 and len(hemant_rows()) == n0 and len(sent) == s0)
    j, c = call("api_gst_mark", method="POST", data={"key": "cmp08:2026-10", "state": "open"})
    day("2027-01-20")
    r = P.s1103_daily(con)
    ok("G10 Undo -> the reminders resume; after the due date the message says overdue",
       j.get("ok") and r.get("live") == 1 and "(2 days overdue)" in hemant_rows()[-1][4])
    con.execute("CREATE TABLE IF NOT EXISTS bank_sms_ignored (id INTEGER PRIMARY KEY, received_at TEXT NOT NULL, phone_sender TEXT NOT NULL DEFAULT '', "
                "bank_guess TEXT NOT NULL, reason TEXT NOT NULL, masked_text TEXT NOT NULL, fields TEXT NOT NULL DEFAULT '')")
    con.execute("INSERT INTO bank_sms_ignored (received_at, phone_sender, bank_guess, reason, masked_text) VALUES (?,?,?,?,?)",
                ("2027-01-20T18:02:00", "", "UNKNOWN", "not a bank sms", "Your Form GSTR-4 has been filed successfully. ARN ########"))
    day("2027-01-21")
    r = P.s1103_daily(con)
    ok("G11 a GSTR-4 SMS does not close the CMP-08 line", r.get("live") == 1)
    con.execute("INSERT INTO bank_sms_ignored (received_at, phone_sender, bank_guess, reason, masked_text) VALUES (?,?,?,?,?)",
                ("2027-01-21T12:10:00", "", "UNKNOWN", "not a bank sms", "Dear Taxpayer, Form GST CMP-08 for the quarter has been filed successfully. ARN ####"))
    day("2027-01-22")
    n0 = len(hemant_rows())
    r = P.s1103_daily(con)
    d, _c = call("api_gst")
    x = {i["key"]: i for i in d["items"]}["cmp08:2026-10"]
    ok("G12 the department's CMP-08 SMS: the line reads 'Done · GST SMS', nothing more to Hemant",
       r.get("sms") == ["cmp08:2026-10"] and r.get("live") == 0 and len(hemant_rows()) == n0 and x["status"] == "sms")
    day("2027-04-02")
    d, _c = call("api_gst")
    ks = {i["key"]: i for i in d["items"]}
    ok("G13 in April: Jan-Mar 2027 CMP-08 open (due 18-Apr), GSTR-4 FY 2026-27 open (due 30-Jun), Apr-Jun not yet listed past the next",
       "cmp08:2027-01" in ks and ks["cmp08:2027-01"]["due"] == "2027-04-18" and ks["gstr4:2026"]["status"] == "open" and "cmp08:2027-07" not in ks)
    day("2027-04-06")
    P.s1103_daily(con)
    r06 = [x for x in hemant_rows() if x[0] == "2027-04-06" and x[1] == 2]
    day("2027-04-07")
    P.s1103_daily(con)
    r07 = [x for x in hemant_rows() if x[0] == "2027-04-07" and x[1] == 2]
    ok("G19 GSTR-4 FY 2026-27: nothing to Hemant on 06-Apr; from 07-Apr daily -- due 30-Jun-2027 (84 days left)",
       not r06 and len(r07) == 1 and "GSTR-4 annual return for FY 2026-27 is due on 30-Jun-2027 (84 days left)" in r07[0][4])
    day("2027-06-07")
    P.s1103_daily(con)
    last = hemant_rows()[-1]
    ok("G14 07-Jun: the GSTR-4 message asks for the acknowledgement", last[1] == 2 and "GSTR-4 annual return for FY 2026-27 is due on 30-Jun-2027 (23 days left)" in last[4]
       and "send the acknowledgement" in last[4])
    pdf = P._text_pdf("walk", ["a made-up challan"])
    j, c = call("api_gst_upload", method="POST", form={"key": "cmp08:2026-10", "paper": "challan", "file": (io.BytesIO(pdf), "challan.pdf")})
    pid = con.execute("SELECT id FROM gst_paper ORDER BY id DESC LIMIT 1").fetchone() if j.get("ok") else None
    f, fc = call("gst_file", pid=pid[0]) if pid else ({}, 0)
    bad, bc = call("api_gst_upload", method="POST", form={"key": "cmp08:2026-10", "paper": "ack", "file": (io.BytesIO(pdf), "x.pdf")})
    ok("G15 the paid challan uploads, opens back, and a paper of the wrong kind is refused",
       j.get("ok") and pid and f.get("_file") and f.get("_len") == len(pdf) and bad.get("ok") is False and bc == 400)
    hp = open(os.path.join(code, "packs.html"), encoding="utf-8").read()
    ok("G16 the page: the GST section open, drawn after the pack", 'id="d_gst" open' in hp and "s1103Load();" in hp and 'id="d_lanes" open' in hp)
    js = "\n".join(re.findall(r"<script>(.*?)</script>", hp, re.S))
    if js and subprocess.run(["sh", "-c", "command -v node"], capture_output=True).returncode == 0:
        p = os.path.join(tmpd, "packs1103_%s.js" % side)
        open(p, "w").write(js)
        ok("G17 the page's script parses", subprocess.run(["node", "--check", p], capture_output=True).returncode == 0)
        fn = re.search(r"^function s1103Draw\(d\)\{.*?(?=^function )", js, re.S | re.M)
        qf = os.path.join(tmpd, "draw1103_%s.js" % side)
        open(qf, "w").write("function esc(s){return (s==null?'':String(s)).replace(/[&<>\"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]})}\n"
                            + (fn.group(0) if fn else "") + "\nprocess.stdout.write(s1103Draw(" + json.dumps(d) + "));\n")
        pr = subprocess.run(["node", qf], capture_output=True, text=True)
        ok("G18 node draws the GST table: open lines first with both Done buttons, the number box",
           pr.returncode == 0 and pr.stdout.count("<tr class=") >= 3 and "Done — papers to come" in pr.stdout and 'id="gstnum"' in pr.stdout)
except Exception as ex:                                    # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran to its end (%s)" % type(ex).__name__, False)
print("RESULT %s %d/%d" % (side, sum(res), len(res)))
