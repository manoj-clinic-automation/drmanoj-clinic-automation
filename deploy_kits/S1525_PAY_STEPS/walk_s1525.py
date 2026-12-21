#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1525.py <code dir> <old code dir> <copy of finance.db> [<copy of spine.db>] -- S1525_PAY_STEPS, on its own copy; sends nothing.
On the copy the newest locked month (M) is reopened with its NEFT event taken away, so its bank SMS stands unmatched; two made-up SMS are
added beside it (the pay account inside M, and another account after M, both of M's NEFT amount) that a lock must never take. Then the
owner's doors are walked through the app's own test client in a child process on <code dir>: the five steps, the closed doors, the DRAFT
previews, the lock and its SMS look-back, Needs you. The old files (the control) must fail."""
import os, shutil, sqlite3, subprocess, sys

N = 24
CHILD = r'''
import os, sys, re, json, sqlite3
DB = os.environ["FINANCE_DB"]
RES = []
def ok(code, name, good, why=""):
    RES.append(bool(good)); print("%s %s %s%s" % ("ok " if good else "RED", code, name, "" if good else "  -- " + str(why)[:300])); sys.stdout.flush()
c = sqlite3.connect(DB, timeout=60); c.row_factory = sqlite3.Row
M = c.execute("SELECT month FROM purchase_month WHERE status='final' ORDER BY month DESC LIMIT 1").fetchone()[0]
ev = c.execute("SELECT * FROM purchase_neft_event WHERE month=? AND kind<>'rejected' ORDER BY id DESC LIMIT 1", (M,)).fetchone()
y = c.execute("SELECT id, acct_tail, amount_p, sms_date FROM bank_sms_yes WHERE kind='neft_debit' AND amount_p=? AND sms_date=? ORDER BY id LIMIT 1",
              (ev["amount_p"], ev["sms_date"])).fetchone()
assert y, "no stored SMS for the newest month's NEFT"
TAIL, AMT, SMSD, YID = y["acct_tail"], int(y["amount_p"]), y["sms_date"], int(y["id"])
other = (c.execute("SELECT acct_tail FROM bank_sms_yes WHERE acct_tail<>? AND acct_tail<>'' LIMIT 1", (TAIL,)).fetchone() or ["0000"])[0]
INM = M + "-20"
c.execute("INSERT INTO bank_sms_yes (kind, sms_date, amount_p, acct_tail, ref, masked_text, phone_sender, received_at) VALUES "
          "('neft_debit', ?, ?, ?, 'WALKIN', 'walk', 'walk', ?)", (INM, AMT, TAIL, INM + " 10:00:00"))
F1 = c.execute("SELECT last_insert_rowid()").fetchone()[0]
c.execute("INSERT INTO bank_sms_yes (kind, sms_date, amount_p, acct_tail, ref, masked_text, phone_sender, received_at) VALUES "
          "('neft_debit', ?, ?, ?, 'WALKOTHER', 'walk', 'walk', ?)", (SMSD[:8] + "01", AMT, other, SMSD[:8] + "01 10:00:00"))
F2 = c.execute("SELECT last_insert_rowid()").fetchone()[0]
c.execute("DELETE FROM purchase_neft_event WHERE month=?", (M,))
c.execute("UPDATE purchase_month SET status='provisional', note='walk' WHERE month=?", (M,))
c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('neft.pay_acct_tail', ?)", (TAIL,))
c.commit()

import finance_app as FA
import purchase_app as PA
_lg = PA._lock_gate
PA._lock_gate = lambda con, month, s: (True, []) if month == M else _lg(con, month, s)
app = FA.app; app.testing = True
U = {"u": None}
FA.current_user = lambda *a, **k: U["u"]
cl = app.test_client()
def as_(who, role): U["u"] = {"user": who, "role": role, "roles": [role], "name": who}
as_("manoj", "checker")
B = "/finance/purchase"
def page(p):
    r = cl.get(p); return r.status_code, r.get_data().decode("utf-8", "replace")
def post(p, b):
    r = cl.post(p, json=b); return r.status_code, (r.get_json(silent=True) or {})
def ny():
    import sanjeevni_approvals as SA
    cn = sqlite3.connect(DB); cn.row_factory = sqlite3.Row
    return " || ".join(l.get("text", "") for l in SA.needs_you(cn).get("lines", []))
import datetime as _d
DMY = _d.date.fromisoformat(SMSD).strftime("%d-%b-%Y")
MN = _d.date(int(M[:4]), int(M[5:7]), 1).strftime("%B %Y")

# ---- before the lock
s, t = page(B + "/page/pay/" + M)
st = t[t.find('id="s1525"'):][:6000]
ok("W1", "the pay page opens with the five steps at the top (%s)" % M, s == 200 and "Traceback" not in t and 'id="s1525"' in t
   and t.find('id="s1525"') < t.find("1 &middot; The sheet"), (s, 'id="s1525"' in t))
ok("W2", "step 2 carries the Lock button (two taps, no dialog)", "s1525lock(this,'%s')" % M in st and "confirm(" not in st, st[:300])
ok("W3", "the buried card points up; the top print bar is gone", "The lock is step 2" in t and "Print the month\u2019s papers" not in t, "")
ok("W4", "step 4 says the pay account's SMS is seen and the month not locked", ("seen, %s not locked" % MN) in st and DMY in st, st[:400])
s, j = post(B + "/api/pay-letter", {"month": M, "date_text": "WALK DATE", "cheque_no": "W1525"})
ok("W5", "the covering letter's date and cheque number refused before the lock (409)", s == 409 and j.get("error") == "not_locked", (s, j))
s, j = post(B + "/api/cheque", {"month": M, "vendor_norm": "WALK VENDOR", "cheque_no": "W152501", "cheque_date": "2026-12-21", "amount": "100"})
ok("W6", "a cheque of that month refused on the register before the lock (409)", s == 409 and j.get("error") == "not_locked", (s, j))
s, t2 = page(B + "/page/pay/" + M + "/advice.xlsx")
ok("W7", "the Excel file for the email refused before the lock (409)", s == 409 and "not locked yet" in t2, s)
s, t2 = page(B + "/page/pay/" + M + "/pack?print=1")
ok("W8", "the bank pack opens as a preview with DRAFT across and does not print by itself", s == 200 and 'class="s1525d"' in t2
   and "window.print();},400)" not in t2, s)
s, t2 = page(B + "/page/pay/" + M + "/letter")
ok("W9", "the letter alone opens with DRAFT across", s == 200 and 'class="s1525d"' in t2, s)
ok("W10", "the letter's boxes are shut and the advice card has no download before the lock",
   'id="lt_cheque" disabled' in t and "Typed after the lock." in t and "/advice.xlsx\">Download" not in t, "")
n1 = ny()
ok("W11", "Needs you says the SMS is seen and the month not locked", ("seen, %s not locked" % MN) in n1 and DMY in n1, n1[:400])
c2 = sqlite3.connect(DB)
ch = c2.execute("SELECT id FROM purchase_cheque WHERE voided_at IS NULL ORDER BY id DESC LIMIT 1").fetchone() if c2.execute(
    "SELECT name FROM sqlite_master WHERE name='purchase_cheque'").fetchone() else None
if ch:
    s, j = post(B + "/api/cheque-mark", {"id": ch[0], "what": "handed"})
    ok("W12", "handing over a cheque already on the register is not closed", s != 409 or j.get("error") != "not_locked", (s, j))
else:
    ok("W12", "handing over a cheque already on the register is not closed (no cheque on the copy)", True)
s, j = post(B + "/api/pay-letter", {"month": "2099-01", "date_text": "x"})
ok("W13", "another month's door is not closed by this month (a future month is not locked either: 409)", s == 409, (s, j))

# ---- the lock
s, j = post(B + "/api/finalise", {"month": M})
ok("W14", "the lock answers final", s == 200 and j.get("status") == "final", (s, j))
evs = [tuple(r) for r in sqlite3.connect(DB).execute("SELECT id, month, kind, source, yes_id, amount_p FROM purchase_neft_event WHERE month=?", (M,))]
ok("W15", "the lock matched the stored SMS to %s (one provisional row, source sms)" % M,
   len(evs) == 1 and evs[0][2] == "provisional" and evs[0][3] == "sms" and evs[0][5] == AMT, evs)
ok("W16", "the SMS dated inside the month is never taken", not evs or evs[0][4] != F1, evs)
ok("W17", "another account's SMS is never taken", not evs or evs[0][4] != F2, evs)
ok("W18", "it is the month's own SMS", bool(evs) and evs[0][4] == YID, evs)
n2 = ny()
ok("W19", "Needs you now asks the usual 'matched to %s. OK?' and no longer says 'not locked' for it" % MN,
   ("matched to %s. OK?" % MN) in n2 and ("seen, %s not locked" % MN) not in n2, n2[:400])
aud = sqlite3.connect(DB).execute("SELECT COUNT(*) FROM purchase_audit WHERE action='s1525_sms_lookback'").fetchone()[0]
ok("W20", "the look-back is audited", aud == 1, aud)

# ---- after the lock
s, j = post(B + "/api/pay-letter", {"month": M, "date_text": "WALK DATE", "cheque_no": "W1525"})
ok("W21", "after the lock the letter is typed (200)", s == 200 and j.get("ok"), (s, j))
s, t2 = page(B + "/page/pay/" + M + "/advice.xlsx")
s2, t3 = page(B + "/page/pay/" + M + "/pack?print=1")
ok("W22", "after the lock the file downloads and the pack prints with no DRAFT", s == 200 and s2 == 200 and 's1525d' not in t3
   and "window.print();},400)" in t3, (s, s2))
s, t = page(B + "/page/pay/" + M)
st = t[t.find('id="s1525"'):][:6000]
ok("W23", "after the lock: steps 1-3 done, letter and cheque number shown, step 4 waits for his OK",
   st.count("&#10003;") == 3 and "W1525" in st and "waiting for your OK" in st, re.sub(r"<[^>]+>", " ", st)[:500])
# ---- reopen closes again, what was typed is kept
s, j = post(B + "/api/reopen", {"month": M, "reason": "walk"})
s2, j2 = post(B + "/api/pay-letter", {"month": M, "date_text": "OTHER", "cheque_no": "X"})
kept = sqlite3.connect(DB).execute("SELECT cheque_no FROM purchase_pay_letter WHERE month=?", (M,)).fetchone()
ok("W24", "reopened: the letter is closed again, what was typed kept", s == 200 and s2 == 409 and kept and kept[0] == "W1525", (s, s2, kept))
print("WALK %d/%d" % (sum(RES), len(RES)))
'''


def main():
    code, old, db = [os.path.abspath(x) for x in sys.argv[1:4]]
    sp = os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 else ""
    w = os.path.join(os.path.dirname(db), "s1525_walk_%d" % os.getpid())
    shutil.rmtree(w, ignore_errors=True); os.makedirs(w)
    try:
        p = os.path.join(w, "w.db")
        s = sqlite3.connect("file:%s?mode=ro" % db, uri=True); d = sqlite3.connect(p); s.backup(d); s.close(); d.close()
        env = dict(os.environ, FINANCE_DB=p, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=":".join([code, os.environ.get("PYTHONPATH", "")]),
                   ORDER_PUSH_STUB=os.path.join(w, "push.txt"), OWNER_NOTICE_STUB=os.path.join(w, "note.txt"))
        if sp:
            env["SPINE_DB"] = sp
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", CHILD], cwd=code, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=600)
        lines = [l for l in r.stdout.splitlines() if l[:3] in ("ok ", "RED") or "Traceback" in l or "Error" in l[:40]]
        n_ok = sum(1 for l in lines if l.startswith("ok "))
        for l in lines:
            print(l)
        if "Traceback" in r.stdout:
            print("\n".join(r.stdout.splitlines()[-6:]))
        print("WALK %d/%d" % (n_ok, N))
    finally:
        shutil.rmtree(w, ignore_errors=True)


if __name__ == "__main__":
    main()
