"""walk_s984.py -- kit S984_DARPAN_CARD_KAL (F-1767). READ-ONLY on a COPY of the database.
   python3 -B walk_s984.py <finance dir under test> <db copy>
Darpan's card (/finance/darpan/api/card) against Kal ka hisaab (darpan_kal.compute_day) on the real days
of the copy (the live shape): the card's net cash = Kal's expected cash on EVERY day; its UPI = Kal's online
figure; on a bank day the bill-matched + UPI-on-a-cash-bill + UPI-with-no-bill parts add up to the bank's
total; the owner's entries and the +/- line carried; every other card field the same as the card computed
before S984 (old_net_cash_p = the old formula); a failing Kal leaves the old figures. Prints counts only.
The control: on the FROM files the card differs from Kal on at least one day (C1 red)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != HERE]   # F-1756: never import from the kit folder
TGT, DBP = sys.argv[1], sys.argv[2]
sys.path.insert(0, TGT)
import sqlite3                                                       # noqa: E402
import flask                                                         # noqa: E402
import darpan_app as A                                               # noqa: E402
import darpan_kal as K                                               # noqa: E402

def con():
    c = sqlite3.connect("file:%s?mode=ro" % DBP, uri=True); c.row_factory = sqlite3.Row; return c
A._db = con
A._require = lambda *a, **k: ("manoj", None)
A.ensure_schema = lambda c: None                                     # read-only copy
APP = flask.Flask("walk_s984")
def card(iso):
    with APP.test_request_context("/finance/darpan/api/card?date=" + iso):
        r = A.api_card()
        r = r[0] if isinstance(r, tuple) else r
        return r.get_json()
P = F = 0
def ok(tag, cond, note=""):
    global P, F
    if cond: P += 1; print("PASS  %s" % tag)
    else: F += 1; print("FAIL  %s %s" % (tag, note))

c = con()
days = [r[0] for r in c.execute("SELECT business_date FROM day_entry WHERE unit='medical' "
                                "ORDER BY business_date DESC LIMIT 45")]
ok("A1 the copy holds days", len(days) >= 10, "(%d)" % len(days))
ok("A2 the card is S984", getattr(A, "KIT_S984", "") == "S984_DARPAN_CARD_KAL")
same = diff = bank = parts_ok = owner_days = owner_ok = 0; first_bad = ""
fields_ok = True
lines_ok = True
for iso in days:
    k = K.compute_day(c, iso)
    if k.get("expected_p") is None: continue
    j = card(iso); U = j["upi"]
    if j["net_cash_p"] == k["expected_p"] and U["total_p"] == k["online_p"]: same += 1
    else:
        diff += 1; first_bad = first_bad or iso
    if U.get("source") == "bank":
        bank += 1
        t = c.execute("SELECT COALESCE(SUM(amount_p),0) FROM upi_txn WHERE unit='medical' AND txn_date=?", (iso,)).fetchone()[0]
        orph = c.execute("SELECT COALESCE(SUM(t.amount_p),0) FROM upi_txn t WHERE t.unit='medical' AND t.txn_date=? AND NOT EXISTS "
                         "(SELECT 1 FROM upi_match m WHERE m.unit='medical' AND m.business_date=? AND m.rrn=t.rrn "
                         "AND m.status IN ('agreed','cash','bank_orphan'))", (iso, iso)).fetchone()[0]
        if (U["total_p"] == t and U["matched_p"] + U["on_cash_p"] + U["no_bill_p"] + U["rest_p"] == U["total_p"]
                and U["rest_p"] >= 0 and U["rest_p"] == orph): parts_ok += 1
    adds = lambda j, U: (j["sale"]["day_sale_p"] - U["total_p"] - j["categories"]["home"]["total_p"]            # noqa: E731
                         - j["categories"]["procedure"]["total_p"] - j["categories"]["stock"]["net_p"] + U["adjust_p"] - U["owner_p"])
    lines_ok = lines_ok and (not U.get("kal_ok") or adds(j, U) == j["net_cash_p"])
    if k.get("owner_p"):
        owner_days += 1; owner_ok += int(U.get("owner_p") == k["owner_p"])
    if U.get("kal_ok"):
        old = (j["sale"]["day_sale_p"] - U["matched_p"] - j["categories"]["home"]["total_p"]
               - j["categories"]["procedure"]["total_p"] - j["categories"]["stock"]["net_p"])
        fields_ok = fields_ok and old == U.get("old_net_cash_p")
ok("C1 the card's net cash and UPI = Kal ka hisaab on every day", diff == 0, "(%d same, %d differ, first %s)" % (same, diff, first_bad))
ok("C2 every bank day: the bank's whole total, its three parts add up", bank > 0 and parts_ok == bank, "(%d of %d)" % (parts_ok, bank))
ok("C3 the owner's day entries carried", owner_ok == owner_days, "(%d of %d)" % (owner_ok, owner_days))
ok("C4 the old formula kept beside it (old_net_cash_p)", fields_ok)
ok("C5 the card's shown lines add up to its net cash on every day", lines_ok)
# F -- a CHANGED copy (review S2): a STOCK bill + its credit note, a home credit note, the owner's two kinds, a day with
# no bank statement, answered 'cash' rows -- the card still = Kal and its lines still add up
import shutil, tempfile                                              # noqa: E402
tmpd = tempfile.mkdtemp(prefix="walk_s984_"); mp = os.path.join(tmpd, "m.db"); shutil.copyfile(DBP, mp)
m = sqlite3.connect(mp)
d1, d2, d3 = days[0], days[1], days[2]
e1 = m.execute("SELECT id FROM day_entry WHERE unit='medical' AND business_date=?", (d1,)).fetchone()[0]
try:
    import stock_adj as S                                            # noqa: E402
    m.execute("INSERT INTO day_noncash_bill (day_entry_id, unit, bill_date, head, head_text, bill_no, amount_p) VALUES (?,?,?,?,?,?,?)",
              (e1, "medical", d1, S.HEAD, S.MARK, "WALK1", 50000))
    m.execute("INSERT INTO cash_adjustment (day_entry_id, amount_p, reason, source, status) VALUES (?,?,?,?,?)",
              (e1, 20000, S.ADJ_WORD + " WALK1: walk", "manual", "approved"))
except Exception:                                                    # noqa: BLE001
    pass
m.execute("INSERT INTO cash_adjustment (day_entry_id, amount_p, reason, source, status) VALUES (?,?,?,?,?)", (e1, 7000, "CN on home bill walk", "manual", "approved"))
m.execute("INSERT INTO owner_day_entry (unit, business_date, kind, amount_p, party, entered_by, entered_at) VALUES ('medical',?,'taken_out',30000,'dr_manoj','walk','x')", (d1,))
m.execute("INSERT INTO owner_day_entry (unit, business_date, kind, amount_p, party, entered_by, entered_at) VALUES ('medical',?,'other_account',11000,'dr_manoj','walk','x')", (d2,))
m.execute("DELETE FROM upi_statement WHERE unit='medical' AND statement_date=?", (d2,))
m.execute("UPDATE upi_match SET resolved='was_upi', resolved_at='x' WHERE unit='medical' AND business_date=? AND status='cash'", (d3,))
m.commit(); m.close()
DBP_SAVE = DBP; DBP = mp; cm = con(); fok = 0
for iso in (d1, d2, d3):
    k = K.compute_day(cm, iso); j = card(iso); U = j["upi"]
    fok += int(k.get("expected_p") is not None and j["net_cash_p"] == k["expected_p"] and U.get("kal_ok") and adds(j, U) == j["net_cash_p"]
               and U["rest_p"] >= 0)
j1 = card(d1)["upi"]
ok("F1 a changed copy: three days = Kal, lines add up", fok == 3, "(%d of 3)" % fok)
ok("F2 the changed day carries the owner's entry and the +/- line", j1.get("owner_p", 0) >= 30000 and j1.get("adjust_p", 0) != 0)
DBP = DBP_SAVE; shutil.rmtree(tmpd, ignore_errors=True)
# D -- Kal fails: the card's old figures stand, and it still answers
real = K.compute_day
K.compute_day = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk: Kal down"))
try:
    j = card(days[0]); U = j["upi"]
    ok("D1 Kal down: the card still answers with its old figures", j.get("ok") and U.get("kal_ok") is False
       and j["net_cash_p"] == U.get("old_net_cash_p") and U["total_p"] == U["matched_p"])
finally:
    K.compute_day = real
# E -- the page
h = open(os.path.join(TGT, "darpan_card.html"), encoding="utf-8").read()
ok("E1 the page names the parts", all(w in h for w in ("S984", "cash bill par UPI aaya", "UPI aaya, koi bill nahi mila",
                                                     "Dr sahab ki entry", "Kal ka hisaab jaisa hi")))
ok("E2 the page keeps the STOCK words and the bills list", "STOCK bill (batch badla)" in h and "bill se mile" in h)
import re, shutil, subprocess, tempfile                               # noqa: E402
if shutil.which("node"):                                              # F-1755: skipped where node is absent
    js = "\n".join(re.findall(r"<script>(.*?)</script>", h, re.S))
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as t: t.write(js)
    rc = subprocess.run(["node", "--check", t.name], capture_output=True).returncode; os.unlink(t.name)
    ok("E3 the page's script parses (node)", rc == 0)
print("WALK %d/%d" % (P, P + F))
