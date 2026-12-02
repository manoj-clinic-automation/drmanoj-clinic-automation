# walk_s1082.py -- kit S1082_SCAN_NAME_DOSE: the walk on a COPY of finance.db (never the live file).
#   python3 walk_s1082.py <finance dir> <copy.db> [--control]      (--control: the live order_track.py -- W01, W07 must go red)
import os, sqlite3, sys
FD, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
CONTROL = "--control" in sys.argv
sys.path.insert(0, FD)
import order_track as OT                                          # noqa: E402
res = []


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok  " if cond else "RED ") + code + " " + what)


con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
con.execute("DELETE FROM setting WHERE key='order.scan_dose_pair'"); con.commit()
SN = "S1082 TEST DEALER"
m = lambda items, reads: OT.match_lines(con, SN, items, reads)       # noqa: E731
h = m(["DOLONEX 2 ML INJ", "S1082 OTHER TAB"], [("DOLONEX INJ", "B-1"), ("S1082 OTHER TAB", "B-1")])
ok("W01", h.get("DOLONEX 2 ML INJ") == ("DOLONEX INJ", "B-1") and h.get("S1082 OTHER TAB") == ("S1082 OTHER TAB", "B-1"),
   "the B-0379 case: 'DOLONEX INJ' on the bill pairs 'DOLONEX 2 ML INJ'; the exact pair as before (%s)" % dict(h))
h = m(["DOLONEX 2 ML INJ", "DOLONEX 1 ML INJ"], [("DOLONEX INJ", "B-1")])
ok("W02", not h, "two DOLONEX strengths on the order, one bare bill line: no guess (%s)" % dict(h))
h = m(["DOLONEX 2 ML INJ"], [("DOLONEX INJ", "B-1"), ("DOLONEX INJ", "B-2")])
ok("W03", not h, "one item, two bare bill lines: no guess (%s)" % dict(h))
h = m(["DOLONEX 2 ML INJ"], [("DOLONEX 1 ML INJ", "B-1")])
ok("W04", not h, "a different strength printed on the bill is never the item (%s)" % dict(h))
cases = [(["DOLO 650 PLUS"], [("DOLO", "B")]), (["ZERODOL SP"], [("ZERODOL", "B")]), (["MOX 500 CAP"], [("MOX TAB", "B")]),
         (["NUCOXIA 90"], [("NUCOXIA 60", "B")]), (["DOLONEX 2 ML INJ"], [("DOLONEX GEL", "B")])]
OLD = OT._s1082_match_before if hasattr(OT, "_s1082_match_before") else OT.match_lines
bad = [c[0][0] for c in cases if m(*c) != OLD(con, SN, *c)]
ok("W05", not bad, "no new pair across a variant (PLUS, SP), a form (CAP/TAB, GEL), another strength (%s)" % bad)
same = [(["PATOPAN DSR", "TYRO BR"], [("PATOPAN DSR TAB", "x"), ("TYRO-BR", "x")]), (["CROCAL", "TRAMAVIN P"], [("CROCAL TAB", "x")]),
        (["ZYLORIC"], [("ZYLORIC 100 TAB 1*10TAB", "x")]), (["XQ10"], [("XQ-10 TAB", "x")])]
diff = [s[0] for s in same if OLD(con, SN, *s) != m(*s)]
ok("W06", not diff, "every pair the old rule makes is made the same (%s)" % diff)
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.scan_dose_pair', '0')"); con.commit()
h = m(["DOLONEX 2 ML INJ"], [("DOLONEX INJ", "B-1")])
con.execute("DELETE FROM setting WHERE key='order.scan_dose_pair'"); con.commit()
h2 = m(["DOLONEX 2 ML INJ"], [("DOLONEX INJ", "B-1")])
ok("W07", not h and h2, "switch order.scan_dose_pair = 0: exactly as before; back on: the pair (%s / %s)" % (dict(h), dict(h2)))
con.close()
n_ok = sum(1 for _, v in res if v)
if CONTROL:
    red = len(res) - n_ok
    print("CONTROL: %d/%d went red as they must" % (red, len(res)) if red else "CONTROL: nothing went red -- the walk proves nothing")
else:
    print("S1082 walk %d/%d" % (n_ok, len(res)))
