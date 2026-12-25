#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""srv_s1606.py <finance dir> <finance.db> <out dir> -- the GST draft page over MADE-UP bills (only table shapes read from the database,
read only), written out with its door's answers (open quarter; done quarter) and the packs page, for a look in a browser."""
import datetime as dt
import json
import os
import sqlite3
import sys
import tempfile

D, SRC, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
sys.path.insert(0, D)
TMP = tempfile.mkdtemp()
DB = os.path.join(TMP, "w.db")
os.environ["GST_PAPERS"] = os.path.join(TMP, "papers")
src = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True)
b = sqlite3.connect(DB)
for (q,) in src.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type='index', type='trigger', type='view'"):
    try:
        b.execute(q)
    except sqlite3.Error:
        pass
src.close()
for t in ("sale_bill", "bank_sms_yes", "gst_task", "gst_paper", "supplier_msg"):
    b.execute("DELETE FROM " + t)
b.execute("DELETE FROM setting WHERE key LIKE 'gst.%'")
b.execute("INSERT INTO setting (key, value) VALUES ('gst.hemant_wa', '12345')")
d0, n = dt.date(2026, 10, 1), 0
while d0 <= dt.date(2026, 12, 31):
    if d0.weekday() != 6 or d0.day > 20:
        for i in range(20):
            n += 1
            b.execute("INSERT INTO sale_bill (unit, business_date, bill_no, gross_p, disc_p, tax_p, drcr_p, net_p, cash_p, noncash_p, is_credit_note, "
                      "round_p, source_name, source_stamp, source_md5, written_at) VALUES ('medical',?,?,0,0,0,0,?,0,0,0,0,'w','w','w','w')",
                      (d0.isoformat(), "A%05d" % n, 85000 + 911 * i))
    d0 += dt.timedelta(days=1)
b.commit()
import gst_draft as G                                                # noqa: E402
import packs as P                                                     # noqa: E402
P._s1103_ensure(b)
G.ensure(b)
b.commit()
from flask import Flask, request                                      # noqa: E402
app = Flask("look")


def req(*roles, **kw):
    return ({"user": "manoj", "roles": ["checker"]}, None)


P.init(app, lambda: b, req)
G.init(app, lambda: b, req, lambda: {})
C = app.test_client()
os.makedirs(OUT, exist_ok=True)
K = "cmp08:2026-10"
os.environ["PACKS_TODAY"] = "2027-01-05"
open(os.path.join(OUT, "gst_page.html"), "w", encoding="utf-8").write(C.get("/finance/packs/gst/q/" + K).get_data(as_text=True))
json.dump(C.get("/finance/packs/gst/api/q/" + K).get_json(), open(os.path.join(OUT, "api_open.json"), "w"))
open(os.path.join(OUT, "packs.html"), "w", encoding="utf-8").write(C.get("/finance/packs").get_data(as_text=True))
os.environ["PACKS_TODAY"] = "2027-01-20"
json.dump(C.get("/finance/packs/gst/api/q/" + K).get_json(), open(os.path.join(OUT, "api_late.json"), "w"))
b.execute("INSERT INTO bank_sms_yes (kind, sms_date, amount_p, acct_tail, ref, balance_p, masked_text, phone_sender, received_at, seen) VALUES "
          "('neft_debit','2027-01-12',?, 'XX9999','r',0,'t','s','x',0)", (G.draft(b, K, "2027-01-12")["total_r"] * 100,))
b.execute("INSERT INTO gst_task (key, state, source, state_by, state_at, note) VALUES (?,?,?,?,?,?)", (K, "done_prov", "sms", "GST SMS", "2027-01-12T15:00:00", "sms"))
b.commit()
G.tell(b, "2027-01-12")
b.execute("INSERT INTO gst_guide_step (key, step, done_at, done_by) VALUES (?,?,?,?)", (K, "login", "2027-01-12T11:00:00", "manoj"))
b.commit()
os.environ["PACKS_TODAY"] = "2027-01-13"
json.dump(C.get("/finance/packs/gst/api/q/" + K).get_json(), open(os.path.join(OUT, "api_done.json"), "w"))
b.close()
print("written", sorted(os.listdir(OUT)))
