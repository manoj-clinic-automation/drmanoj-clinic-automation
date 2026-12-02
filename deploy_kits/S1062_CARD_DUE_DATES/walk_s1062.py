"""walk_s1062.py -- S1062_CARD_DUE_DATES: the real packs.py (new) beside the live one (old) on a COPY of the database.
usage: python walk_s1062.py <finance dir holding the NEW packs.py> <database copy> [<finance dir holding the OLD packs.py>]
Prints PASS/FAIL lines and 'RESULT a/b GREEN|RED'. Counts and card words only -- no patient data is read."""
import importlib.util, os, shutil, sqlite3, sys, tempfile
NEW, DBSRC = sys.argv[1], sys.argv[2]
OLD = sys.argv[3] if len(sys.argv) > 3 else NEW
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print("%s %s%s" % ("PASS" if cond else "FAIL", name, ("  -- " + str(info)[:240]) if (info and not cond) else ""))
def load(d, name):
    sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location(name, os.path.join(d, "packs.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); sys.path.remove(d); return m
tmp = tempfile.mkdtemp(prefix="w1062_"); db = os.path.join(tmp, "w.db"); shutil.copy(DBSRC, db)
os.environ["PACKS_TODAY"] = "2026-12-02"
N = load(NEW, "packs_new"); O = load(OLD, "packs_old")
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
# the scene held still whatever day the walk runs (the copy only): no card statement dated after 30-Nov, and HDFC's November one
# not come -- the case the owner asked about on 02-Dec (a later arrival must not turn the walk red; F-1906 family)
_cards = [r[0] for r in con.execute("SELECT id FROM stmt_slot WHERE kind='card'")]
con.execute("DELETE FROM stmt_file WHERE slot_id IN (%s) AND period_to>'2026-11-30'" % ",".join(str(x) for x in _cards or [0]))
con.execute("DELETE FROM stmt_file WHERE slot_id=(SELECT id FROM stmt_slot WHERE key='card_hdfc_regalia') AND period_to BETWEEN '2026-11-01' AND '2026-11-30'")
con.commit()
def card(m, month, key):
    for c in m.cells(con, month):
        if c["slot"] == key:
            return c, m._s866_card_why(con, c, month)
    return None, (None, None)
try:
    c, (st, why) = card(N, "2026-11", "card_hdfc_regalia")
    ok("W01 HDFC November not come: dated 15-Nov, here by 17-Nov, 15 days late", st == "missing" and "15-Nov-2026" in (why or "") and "17-Nov-2026" in why and "15 days late" in why, why)
    c, (st, why) = card(N, "2026-11", "card_icici_amazon")
    ok("W02 Amazon Pay November ready: its date + dated the 12th, here by the 15th", st == "ready" and "12-Nov-2026" in why and "dated the 12th of each month, usually here by the 15th" in why, why)
    c, (st, why) = card(N, "2026-11", "card_icici_coral")
    ok("W03 Coral November ready: dated the 2nd, here by the 4th", st == "ready" and "dated the 2nd of each month, usually here by the 4th" in why, why)
    c, (st, why) = card(N, "2026-12", "card_icici_coral")
    ok("W04 Coral December on 02-Dec: not due yet, 02-Dec / 04-Dec, no 'late'", st == "missing" and why.startswith("not due yet") and "02-Dec-2026" in why and "04-Dec-2026" in why and "late" not in why, why)
    os.environ["PACKS_TODAY"] = "2026-12-05"
    c, (st, why) = card(N, "2026-12", "card_icici_coral")
    ok("W05 Coral December on 05-Dec: 1 day late", "1 day late" in why and "1 days" not in why, why)
    os.environ["PACKS_TODAY"] = "2026-12-02"
    sid = {r["key"]: r["id"] for r in con.execute("SELECT key, id FROM stmt_slot")}
    got = {k: N.s1062_schedule(con, sid[k])[:2] for k in ("card_hdfc_regalia", "card_icici_amazon", "card_icici_coral")}
    ok("W06 learned: HDFC 15th +2, Amazon 12th +3, Coral 2nd +2", got == {"card_hdfc_regalia": (15, 2), "card_icici_amazon": (12, 3), "card_icici_coral": (2, 2)}, got)
    # made-up cards (the copy only): two statements -> no words; three dated the 30th, came 3 days later -> 'usually here 3 days later'
    con.execute("INSERT INTO stmt_slot (key, bank, holder_label, kind, ident_words, sanjeevni, sort) VALUES ('w1062_two','X','Walk card two (card)','card','WALKTWO',0,900)")
    con.execute("INSERT INTO stmt_slot (key, bank, holder_label, kind, ident_words, sanjeevni, sort) VALUES ('w1062_thirty','X','Walk card thirty (card)','card','WALKTHIRTY',0,901)")
    s2 = con.execute("SELECT id FROM stmt_slot WHERE key='w1062_two'").fetchone()[0]; s3 = con.execute("SELECT id FROM stmt_slot WHERE key='w1062_thirty'").fetchone()[0]
    for i, (sl, pt, fa) in enumerate([(s2, "2026-09-20", "2026-09-22T05:40:00"), (s2, "2026-10-20", "2026-10-22T05:40:00"),
                                      (s3, "2026-08-30", "2026-09-02T05:40:00"), (s3, "2026-09-30", "2026-10-03T05:40:00"), (s3, "2026-10-30", "2026-11-02T05:40:00"),
                                      (s3, "2026-11-30", "2026-12-03T05:40:00")]):
        con.execute("INSERT INTO stmt_file (drive_id, name, folder, subfolder, slot_id, period_from, period_to, read_status, fetched_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?)", ("w1062_%d" % i, "walk_%d.pdf" % i, "decrypted", "Walk", sl, pt, pt, "read", fa))
    con.commit()
    ok("W07 a card with two statements: no schedule, S866's words unchanged", N.s1062_schedule(con, s2) is None)
    c, (st, why) = card(N, "2026-10", "w1062_two"); c2, (st2, why2) = card(O, "2026-10", "w1062_two")
    ok("W07b ... and its row reads exactly as before", (st, why) == (st2, why2), (why, why2))
    c, (st, why) = card(N, "2026-11", "w1062_thirty")
    ok("W08 dated the 30th, here 3 days later (the next month) -- said as days, not a date of the same month", st == "ready" and "dated the 30th of each month, usually here 3 days later" in why, why)
    e = N.s1062_expected("2026-02", 30, 3)
    ok("W09 a month shorter than the day: 28-Feb, here 03-Mar", (str(e[0]), str(e[1])) == ("2026-02-28", "2026-03-03"), e)
    ok("W10 ordinals", [N._s1062_nth(x) for x in (1, 2, 3, 4, 11, 12, 13, 21, 22, 23, 30, 31)] == ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "23rd", "30th", "31st"])
    real = N.s1062_schedule
    def boom(*a, **k):
        raise RuntimeError("walk fault")
    N.s1062_schedule = boom
    c, (st, why) = card(N, "2026-11", "card_hdfc_regalia"); c2, (st2, why2) = card(O, "2026-11", "card_hdfc_regalia")
    ok("W11 a fault inside: S866's words unchanged, never raises", (st, why) == (st2, why2), (why, why2))
    N.s1062_schedule = real
    bad = []
    for month in ("2026-10", "2026-11"):
        rn, _ = N.pack_rows(con, month, light=True); ro, _ = O.pack_rows(con, month, light=True)
        if [(r["key"], r["status"], r["title"]) for r in rn] != [(r["key"], r["status"], r["title"]) for r in ro]:
            bad.append("%s keys/status/titles differ" % month)
        for a, b in zip(rn, ro):
            if not a["key"].startswith("card:") and a["why"] != b["why"]:
                bad.append("%s %s why changed" % (month, a["key"]))
            if a["key"].startswith("card:") and not (a["why"].startswith(b["why"]) or "has not come" in a["why"]):
                bad.append("%s %s why lost S866's words" % (month, a["key"]))
    ok("W12 every row of Oct + Nov: same keys, statuses, titles; non-card words byte-equal; card words grow only", not bad, bad)
    rn, _ = N.pack_rows(con, "2026-11", light=True)
    h = [r for r in rn if r["key"] == "card:card_hdfc_regalia"]
    ok("W13 the HDFC row on the pack (what the page shows) carries the late words", h and "15 days late" in h[0]["why"], h and h[0]["why"])
    cn = [(x["slot"], x["state"]) for x in N.cells(con, "2026-11")]; co = [(x["slot"], x["state"]) for x in O.cells(con, "2026-11")]
    ok("W14 the shelf's cells keep their states", cn == co)
except Exception as ex:                                  # noqa: BLE001
    ok("W99 the walk ran to its end", False, repr(ex))
finally:
    con.close(); shutil.rmtree(tmp, ignore_errors=True)
print("RESULT %d/%d %s" % (sum(res), len(res), "GREEN" if all(res) else "RED"))
