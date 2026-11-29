#!/usr/bin/env python3
"""pages_s995.py -- kit S995: render the entry form and the change page of a made-up advance (on his
Nov 3,000 + 2,000 x 3 schedule) from STAFF_LEDGER_PY into OUT_DIR, for js_s995.js.
Usage: python3 pages_s995.py STAFF_LEDGER_PY OUT_DIR"""
import os, sys, csv, secrets, tempfile, importlib.util
PY, OUT = os.path.abspath(sys.argv[1]), sys.argv[2]
TMP = tempfile.mkdtemp(prefix="p995_")
os.environ["LEDGER_DIR"] = TMP; os.environ["STAFF_CSV"] = os.path.join(TMP, "staff.csv"); os.environ["NTFY_URL"] = ""
with open(os.environ["STAFF_CSV"], "w", newline="") as f:
    w = csv.writer(f); w.writerow(["user_id", "name", "active", "base_salary"]); w.writerow([1, "Alpha", "Y", 40000])
spec = importlib.util.spec_from_file_location("sl_p995", PY)
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
L.LEDGER_DIR = TMP; L.STAFF_CSV = os.environ["STAFF_CSV"]
salt = secrets.token_hex(16); u = L.load_users()
u["doc"] = {"pw": L.hash_pw("pw", salt), "salt": salt, "role": "checker", "staff_link": "", "active": True}; L.save_users(u)
L.append_ledger({"id": "aaaa1111bbbb", "ts_entry": "2026-11-29 14:40:00", "maker": "doc", "staff": "Alpha",
                 "category": "ADVANCE_ISSUE", "date_from": "2026-11-29", "date_to": "2026-11-29", "days": 0,
                 "amount": 9000, "instalment": 9000, "narration": "ok", "self_flag": False, "direct": True,
                 "status": "APPROVED", "checker": "doc", "ts_decision": "2026-11-29 14:41:00", "contra_of": "",
                 "closed_month": "", "interest": False, "against_month": "2026-11", "special": True,
                 "schedule": [{"month": "2026-11", "amount": 3000}, {"month": "2026-12", "amount": 2000},
                              {"month": "2027-01", "amount": 2000}, {"month": "2027-02", "amount": 2000}]})
app = L.create_app(); c = app.test_client(); c.post(L.URL_PREFIX + "/login", data={"u": "doc", "p": "pw"})
os.makedirs(OUT, exist_ok=True)
a = c.get(L.URL_PREFIX + "/"); b = c.get(L.URL_PREFIX + "/repay/aaaa1111bbbb")
open(os.path.join(OUT, "entry.html"), "w").write(a.data.decode())
open(os.path.join(OUT, "repay.html"), "w").write(b.data.decode())
print("PAGES S995: entry %d . repay %d" % (a.status_code, b.status_code))
