#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""walk_s1606.py <finance dir> <finance.db> -- S1608 (on S1606, S1607): Sanjeevni's CMP-08 draft, Marg's check, the payment seen, the portal guide, Hemant told
once, the link on the packs page. From the real database only the table SHAPES are read (read only); every bill, SMS and figure here is
made up. Prints one line a check and RESULT S1608 n/n."""
import datetime as dt
import io
import os
import re
import sqlite3
import sys
import tempfile

D, SRC = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, D)
TMP = tempfile.mkdtemp()
DB = os.path.join(TMP, "w.db")
os.environ["GST_GUIDE_PICS"] = os.path.join(TMP, "pics")
os.environ["GST_PAPERS"] = os.path.join(TMP, "papers")
N = [0, 0]


def ck(name, ok, why=""):
    N[1] += 1
    N[0] += 1 if ok else 0
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  -- %s" % str(why)[:220]))


def safe(name, fn):
    try:
        r = fn()
        ck(name, r is True, r)
    except Exception as ex:                              # noqa: BLE001
        ck(name, False, "%s %s" % (type(ex).__name__, ex))


src = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True)
b = sqlite3.connect(DB)
for (q,) in src.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type='index', type='trigger', type='view'"):
    try:
        b.execute(q)
    except sqlite3.Error:
        pass
src.close()
b.commit()
b.close()


def con():
    c = sqlite3.connect(DB, timeout=8)
    return c


g = con()
for t in ("sale_bill", "bank_sms_yes", "gst_task", "gst_paper", "gst_log", "supplier_msg"):
    try:
        g.execute("DELETE FROM " + t)
    except sqlite3.Error:
        pass
g.execute("DELETE FROM setting WHERE key LIKE 'gst.%'")
g.execute("INSERT INTO setting (key, value) VALUES ('gst.hemant_wa', '12345')")
# made-up Marg bills, Oct-Dec 2026: every day but two Sundays; one credit note
d0, n, total_net = dt.date(2026, 10, 1), 0, 0
skip = {"2026-10-04", "2026-11-15"}
while d0 <= dt.date(2026, 12, 31):
    if d0.isoformat() not in skip:
        for i in range(3):
            n += 1
            net = 100000 + 3333 * i + d0.day            # paise
            total_net += net
            g.execute("INSERT INTO sale_bill (unit, business_date, bill_no, gross_p, disc_p, tax_p, drcr_p, net_p, cash_p, noncash_p, is_credit_note, "
                      "round_p, source_name, source_stamp, source_md5, written_at) VALUES ('medical',?,?,?,?,0,0,?,?,0,0,0,'w','w','w','w')",
                      (d0.isoformat(), "A%05d" % n, net + 500, 500, net, net))
    d0 += dt.timedelta(days=1)
g.execute("INSERT INTO sale_bill (unit, business_date, bill_no, gross_p, disc_p, tax_p, drcr_p, net_p, cash_p, noncash_p, is_credit_note, round_p, "
          "source_name, source_stamp, source_md5, written_at) VALUES ('medical','2026-11-20','CN0001',-25000,0,0,0,-25000,0,0,1,0,'w','w','w','w')")
g.execute("INSERT INTO sale_bill (unit, business_date, bill_no, gross_p, disc_p, tax_p, drcr_p, net_p, cash_p, noncash_p, is_credit_note, round_p, "
          "source_name, source_stamp, source_md5, written_at) VALUES ('clinic','2026-11-20','X1',999999,0,0,0,999999,0,0,0,0,'w','w','w','w')")
g.execute("INSERT INTO sale_bill (unit, business_date, bill_no, gross_p, disc_p, tax_p, drcr_p, net_p, cash_p, noncash_p, is_credit_note, round_p, "
          "source_name, source_stamp, source_md5, written_at) VALUES ('medical','2027-01-02','B1',777700,0,0,0,777700,0,0,0,0,'w','w','w','w')")
g.commit()
VALUE_P = total_net - 25000
try:
    import gst_draft as G                                            # noqa: E402
except ImportError:
    print("FAIL gst_draft.py is not here")
    print("RESULT S1608 0/1")
    sys.exit(0)
import packs as P                                                     # noqa: E402

K = "cmp08:2026-10"
safe("the module answers to its kit", lambda: G.KIT == "S1608")
d = G.draft(g, K, "2027-01-05")
safe("the draft adds the quarter's Marg bills, credit notes subtracted, no other unit, no other quarter",
     lambda: d["value_p"] == VALUE_P and d["bills"] == 3 * 90 + 1 or (d["value_p"], VALUE_P, d["bills"]))
safe("0.5% CGST and 0.5% SGST of the value, whole rupees", lambda: d["cgst_r"] == round(VALUE_P / 100 * 0.005) and d["sgst_r"] == d["cgst_r"]
     and d["total_r"] == 2 * d["cgst_r"] or (d["cgst_r"], VALUE_P))
safe("final from the 1st of the due month, no interest before the 18th", lambda: d["final"] is True and d["interest_r"] == 0 and d["due"] == "2027-01-18")
safe("the days with no Marg bills are named, never guessed", lambda: d["missing"] == ["2026-10-04", "2026-11-15"] or d["missing"])
r = G.draft(g, K, "2026-12-10")
safe("in the quarter: running, not final, counted to yesterday", lambda: r["final"] is False and r["upto"] == "2026-12-09" and r["missing"] == ["2026-10-04", "2026-11-15"]
     or (r["final"], r["upto"], r["missing"]))
late = G.draft(g, K, "2027-02-17")
safe("paid late: 18% a year from the 19th, CGST and SGST each", lambda: late["late_days"] == 30 and late["int_c"] == round(late["cgst_r"] * 0.18 * 30 / 365)
     and late["interest_r"] == late["int_c"] + late["int_s"] and late["total_r"] == late["cgst_r"] + late["sgst_r"] + late["interest_r"] or late)
g.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('gst.rate_cgst', '9')")
safe("a rate setting out of bounds falls back to 0.5%", lambda: G.draft(g, K, "2027-01-05")["cgst_r"] == d["cgst_r"])
g.execute("DELETE FROM setting WHERE key='gst.rate_cgst'")
safe("a key that is not a quarter's CMP-08 is refused", lambda: G.quarter_of("cmp08:2026-11") is None and G.quarter_of("gstr4:2026") is None and G.draft(g, "x", "2027-01-05") is None)
# Marg's report
os.makedirs(os.environ["GST_PAPERS"], exist_ok=True)
rep = os.path.join(os.environ["GST_PAPERS"], "marg.txt")
open(rep, "w").write("GST CMP-08 Sanjeevni\nTotal Sales   %s.00\nCGST  %s.00   SGST  %s.00\n" % ("{:,}".format(d["value_r"]), "{:,}".format(d["cgst_r"]), d["sgst_r"]))
g.execute("INSERT INTO gst_paper (key, paper, name, path, bytes, added_at, added_by) VALUES (?,?,?,?,?,?,?)", (K, "marg_report", "marg.txt", rep, 10, "x", "manoj"))
safe("Marg's report with the same figures: a tick", lambda: G.marg_check(g, K, d)["state"] == "match")
rep2 = os.path.join(os.environ["GST_PAPERS"], "marg2.txt")
open(rep2, "w").write("Total Sales %s.00\nCGST %s.00 SGST %s.00\n" % (d["value_r"] + 5000, d["cgst_r"] + 25, d["sgst_r"] + 25))
g.execute("INSERT INTO gst_paper (key, paper, name, path, bytes, added_at, added_by) VALUES (?,?,?,?,?,?,?)", (K, "marg_report", "marg2.txt", rep2, 10, "x", "manoj"))
safe("a newer report that differs: 'compare by eye', which figures", lambda: (lambda m: m["state"] == "differ" and not m["got"]["value"] and not m["got"]["cgst"] or m)(G.marg_check(g, K, d)))
g.execute("DELETE FROM gst_paper WHERE name='marg2.txt'")
safe("no report: says so", lambda: G.marg_check(g, "cmp08:2027-01", d)["state"] == "none")
# the payment
g.execute("INSERT INTO bank_sms_yes (kind, sms_date, amount_p, acct_tail, ref, balance_p, masked_text, phone_sender, received_at, seen) VALUES "
          "('neft_debit','2026-12-20',?, 'XX9999','r',0,'t','s','x',0)", (d["total_r"] * 100,))
safe("an NEFT before the due month is not this quarter's", lambda: G.neft_seen(g, d) is None)
g.execute("INSERT INTO bank_sms_yes (kind, sms_date, amount_p, acct_tail, ref, balance_p, masked_text, phone_sender, received_at, seen) VALUES "
          "('neft_debit','2027-01-12',?, 'XX9999','r',0,'t','s','x',0)", (d["total_r"] * 100 + 40,))
safe("the NEFT of the total in the due month is seen", lambda: (lambda s: s and s["date"] == "2027-01-12" and s["tail"] == "9999" or s)(G.neft_seen(g, d)))
# S1608: paid on the portal by net banking
g.execute("CREATE TEMP TABLE s1608_keep AS SELECT * FROM bank_sms_yes WHERE kind='neft_debit' AND sms_date='2027-01-12'")
g.execute("DELETE FROM bank_sms_yes WHERE kind='neft_debit' AND sms_date='2027-01-12'")
g.execute("INSERT INTO bank_sms_yes (kind, sms_date, amount_p, acct_tail, ref, balance_p, masked_text, phone_sender, received_at, seen) VALUES "
          "('other_debit','2027-01-05',?, 'XX9999','r',0,'t','s','x',0)", (d["total_r"] * 100 + 900,))
g.execute("INSERT INTO bank_sms_yes (kind, sms_date, amount_p, acct_tail, ref, balance_p, masked_text, phone_sender, received_at, seen) VALUES "
          "('other_credit','2027-01-06',?, 'XX9999','r',0,'t','s','x',0)", (d["total_r"] * 100,))
safe("S1608: a debit of another amount, or a credit of the total, is not the payment", lambda: G.neft_seen(g, d) is None)
g.execute("INSERT INTO bank_sms_yes (kind, sms_date, amount_p, acct_tail, ref, balance_p, masked_text, phone_sender, received_at, seen) VALUES "
          "('other_debit','2027-01-08',?, 'XX9999','r',0,'t','s','x',0)", (d["total_r"] * 100,))
safe("S1608: a net banking debit of the total in the due month is seen as net banking", lambda: (lambda s: s and s["date"] == "2027-01-08" and s["how"] == "net banking" or s)(G.neft_seen(g, d)))
g.execute("DELETE FROM bank_sms_yes WHERE sms_date IN ('2027-01-05','2027-01-06','2027-01-08')")
g.execute("INSERT INTO bank_sms_yes SELECT * FROM s1608_keep"); g.execute("DROP TABLE s1608_keep")
safe("S1608: an NEFT is still seen as NEFT", lambda: (lambda s: s and s["how"] == "NEFT" and s["date"] == "2027-01-12" or s)(G.neft_seen(g, d)))
# Hemant, once
P._s1103_ensure(g)
safe("the open quarter in its due month is the one shown", lambda: G.pick(g, "2027-01-05") == K and G.pick(g, "2026-12-20") == K)
os.environ["PACKS_TODAY"] = "2027-01-12"
safe("an open line: Hemant not told", lambda: G.tell(g, "2027-01-12") == 0 and g.execute("SELECT count(*) FROM supplier_msg WHERE ref=3").fetchone()[0] == 0)
g.execute("INSERT INTO gst_task (key, state, source, state_by, state_at, note) VALUES (?,?,?,?,?,?)", (K, "done_prov", "sms", "GST SMS", "2027-01-12T15:00:00", "sms"))
g.commit()
safe("done: one WhatsApp queued for Hemant with the figures", lambda: G.tell(g, "2027-01-12") == 1 and (lambda r: r and r[0] == "2026-10" and r[1] == "queued" and
     ("Rs %s" % G._rs(d["total_r"] * 100)) in r[2] and "GST department's SMS" in r[2] and "12-Jan-2027" in r[2] or r)(
     g.execute("SELECT month, status, body FROM supplier_msg WHERE vendor_norm='HEMANTGST' AND kind='gst' AND ref=3").fetchone()))
safe("told once only", lambda: G.tell(g, "2027-01-13") == 0 and g.execute("SELECT count(*) FROM supplier_msg WHERE ref=3").fetchone()[0] == 1)
safe("S1103 sends no reminder for a done line", lambda: (P.s1103_daily(g, "2027-01-13") or True) and g.execute(
     "SELECT count(*) FROM supplier_msg WHERE vendor_norm='HEMANTGST' AND ref=1 AND month='2027-01-13'").fetchone()[0] == 0)
g.execute("UPDATE supplier_msg SET status='sent' WHERE ref=3 AND month='2026-10'")
g.execute("DELETE FROM gst_told WHERE key=?", (K,))
g.commit()
safe("a message already sent is never queued again, even if its own record is lost", lambda: (G.tell(g, "2027-01-14") or True) and g.execute(
     "SELECT status, count(*) FROM supplier_msg WHERE ref=3 AND month='2026-10'").fetchone() == ("sent", 1))
s = g.execute("SELECT total_r FROM gst_draft_snap WHERE key=?", (K,)).fetchone()
safe("the figures are frozen at done", lambda: s is not None and s[0] == d["total_r"])
g.execute("DELETE FROM setting WHERE key='gst.hemant_wa'")
g.execute("INSERT INTO gst_task (key, state, source, state_by, state_at, note) VALUES ('cmp08:2027-01','done','owner','manoj','2027-04-10T10:00:00','')")
g.commit()
safe("no number: the message is kept as skipped, never sent", lambda: G.tell(g, "2027-04-10") == 1 and g.execute(
     "SELECT status FROM supplier_msg WHERE month='2027-01' AND ref=3").fetchone()[0] == "skipped")
g.execute("INSERT INTO setting (key, value) VALUES ('gst.hemant_wa', '12345')")
g.commit()
# the pages
from flask import Flask, request                                      # noqa: E402
app = Flask("walk")


def req(*roles, **kw):
    u = request.headers.get("X-U") or "manoj"
    r = ["checker"] if u == "manoj" else ["maker"]
    return ({"user": u, "roles": r}, None) if set(r) & set(roles) else (None, ("no", 403))


cn = con()
P.init(app, lambda: cn, req)
G.init(app, lambda: cn, req, lambda: {})
C = app.test_client()
os.environ["PACKS_TODAY"] = "2027-01-05"
pk = C.get("/finance/packs").get_data(as_text=True)
safe("the packs page carries the one link in the GST box", lambda: pk.count('href="/finance/packs/gst"') == 1 and pk.index('id="d_gst"') < pk.index('href="/finance/packs/gst"') < pk.index('id="gst"'))
app0 = Flask("walk0")
import importlib                                                       # noqa: E402
P0 = importlib.reload(importlib.import_module("packs"))
P0.init(app0, lambda: cn, req)
pk0 = app0.test_client().get("/finance/packs").get_data(as_text=True)
safe("the packs page otherwise exactly as before", lambda: pk.replace(G.LINK, G.ANCHOR) == pk0 or (len(pk), len(pk0)))
safe("staff are refused", lambda: C.get("/finance/packs/gst", headers={"X-U": "shavez"}).status_code == 403
     and C.get("/finance/packs/gst/api/q/" + K, headers={"X-U": "shavez"}).status_code == 403)
safe("/finance/packs/gst: Oct-Dec done, so the running quarter", lambda: (lambda r: r.status_code == 302 and r.headers["Location"].endswith("/finance/packs/gst/q/cmp08:2027-01") or r.headers.get("Location"))(C.get("/finance/packs/gst")))
h = C.get("/finance/packs/gst/q/" + K).get_data(as_text=True)
safe("his page: English, the key set, nothing left unfilled", lambda: '<html lang="en">' in h and 'var KEY="cmp08:2026-10"' in h and "__KEY__" not in h)
v = C.get("/finance/packs/gst/api/q/" + K).get_json()
safe("the door: the frozen draft, Marg's tick, the NEFT, Hemant told, six steps", lambda: v["ok"] and v["frozen"] and v["marg"]["state"] == "match" and v["neft"]
     and v["told"]["status"] == "queued" and len(v["step_names"]) == 6 or {k: v.get(k) for k in ("frozen", "marg", "neft", "told")})
r1 = C.post("/finance/packs/gst/api/step", json=dict(key=K, step="challan", done=True)).get_json()
safe("a step ticked and untucked", lambda: r1["ok"] and "challan" in C.get("/finance/packs/gst/api/q/" + K).get_json()["steps"] and
     C.post("/finance/packs/gst/api/step", json=dict(key=K, step="challan", done=False)).get_json()["ok"] and
     "challan" not in C.get("/finance/packs/gst/api/q/" + K).get_json()["steps"])
safe("a bad step is refused", lambda: C.post("/finance/packs/gst/api/step", json=dict(key=K, step="pay", done=True)).status_code == 400)
png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
rp = C.post("/finance/packs/gst/api/pic", data={"step": "file", "file": (io.BytesIO(png), "screen.png")}, content_type="multipart/form-data").get_json()
pid = (C.get("/finance/packs/gst/api/q/" + K).get_json()["pics"].get("file") or [{}])[0].get("id")
safe("a portal picture added to a step and served", lambda: rp["ok"] and pid and C.get("/finance/packs/gst/pic/%d" % pid).data == png)
safe("a picture for no step: refused", lambda: C.post("/finance/packs/gst/api/pic", data={"step": "pay", "file": (io.BytesIO(png), "s.png")},
     content_type="multipart/form-data").status_code == 400)
safe("not a picture: refused", lambda: C.post("/finance/packs/gst/api/pic", data={"step": "file", "file": (io.BytesIO(b"x"), "a.exe")},
     content_type="multipart/form-data").status_code == 400)
safe("a picture removed", lambda: C.post("/finance/packs/gst/api/pic", json=dict(remove=pid)).get_json()["ok"] and C.get("/finance/packs/gst/pic/%d" % pid).status_code == 404)
k2 = open(os.path.join(D, "aaj_kaam.py"), encoding="utf-8").read()
safe("aaj_kaam.py mounts it once, after everything before", lambda: k2.count("import gst_draft") == 1 and k2.rstrip().endswith("# ================================================================ S1606 end")
     and k2.index("S1575_OT_LIBRARY") < k2.index("S1606_GST_DRAFT_GUIDE"))
cn.close()
g.close()
import shutil                                                          # noqa: E402
shutil.rmtree(TMP, ignore_errors=True)

LOGIN = "https://services.gst.gov.in/services/login"
safe("S1607: the GST login button in the page's top bar", lambda: re.search(r'<header>.*?<a class="btn" id="gstlogin" href="' + re.escape(LOGIN) + r'" target="_blank" rel="noopener">GST login', h, re.S) is not None)
safe("S1607: step 1 opens the portal's login page", lambda: ("1 · Log in to the GST portal','<ol><li>Open <a class=\"btn\" href=\"" + LOGIN) in h)
safe("S1607: the portal's home page link is gone from step 1", lambda: 'href="https://www.gst.gov.in/"' not in h)
safe("S1608: step 2 makes an E-Payment challan, NEFT/RTGS the other way", lambda: "2 · Create the challan — E-Payment" in h and "<b>Payment Modes</b>: <b>E-Payment</b> → <b>GENERATE CHALLAN</b>" in h and "Paying by NEFT from the bank instead?" in h)
safe("S1608: step 3 pays on the portal: Net Banking, the bank, MAKE PAYMENT, the CIN; NEFT's mandate form kept", lambda: "3 · Pay on the portal by net banking" in h and "<b>MAKE PAYMENT</b>" in h and "<b>receipt</b>: <b>CIN</b>" in h and "<b>mandate form</b>" in h and "Reserve Bank of India" in h)
safe("S1608: the page says payment, not NEFT alone", lambda: "No payment of" in h and "No NEFT of" not in h)
safe("S1608: the step names the door gives", lambda: [x["t"] for x in v["step_names"]][1:4] == ["Create the challan — E-Payment", "Pay on the portal by net banking", "The CIN — the challan shows Paid"] or v["step_names"])
_lk = os.environ.get("LOOK8")
if _lk:
    open(_lk, "w", encoding="utf-8").write(h)
print("RESULT S1608 %d/%d" % tuple(N))
