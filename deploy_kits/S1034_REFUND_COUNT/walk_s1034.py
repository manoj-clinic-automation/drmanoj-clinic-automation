"""walk_s1034.py -- S1034_REFUND_COUNT (S584, 01-Dec-2026). The real finance modules (argv[1]) on a COPY of the database (argv[2]).
Counts and rupee totals only -- no patient name, number or ID is printed. The 30-Nov case is set on the copy's register row.
Last line: RESULT n/m GREEN|RED.  The control (the live day_check.py, before S1034) goes red at X01."""
import json, sys, sqlite3
sys.path.insert(0, sys.argv[1])
import day_check as D                                    # noqa: E402

con = sqlite3.connect(sys.argv[2]); con.row_factory = sqlite3.Row
DAY = "2026-11-30"
ok = bad = 0


def t(name, cond, why=""):
    global ok, bad
    if cond:
        ok += 1; print("ok   %s" % name)
    else:
        bad += 1; print("FAIL %s %s" % (name, why))


def setreg(cc, cu, xc, xu, pu, wapas, line=1):
    con.execute("DELETE FROM clinic_register_day WHERE business_date=?", (DAY,))
    con.execute("INSERT INTO clinic_register_day(business_date,cons_cash_p,cons_upi_p,xray_cash_p,xray_upi_p,proc_upi_p,"
                "refund_cash_p,refund_line,note) VALUES(?,?,?,?,?,?,?,?,'walk S1034')",
                (DAY, cc * 100, cu * 100, xc * 100, xu * 100, pu * 100, wapas * 100, line))


def run():
    r = D.check_day(con, DAY)
    tp = r.get("top") or {}
    return r, int(tp.get("left") or 0), [c["key"] for c in r.get("cards", [])]


has = hasattr(D, "_s1034_check_before")
# X01 -- 30-Nov as saved: boxes net of the Rs 600 refund, 'Cash wapas diye' Rs 600 -> matched, no card, one note
setreg(3600, 1800, 2400, 1000, 5500, 600)
r, left, keys = run()
t("X01 30-Nov as saved: matched, no card", has and left == 0 and not keys and r.get("s1034_net", {}).get("gap") == 60000,
  "left %d cards %d" % (left, len(keys)))
t("X02 the note says it, in English and Hindi", bool(r.get("notes")) and "taken out of them" in r["notes"][0][0]
  and "pehle hi ghata" in r["notes"][0][1])
t("X03 the refund line against the desk kept (wapas = desk = Rs 600)", (r.get("s999") or {}).get("wapas") == 60000
  and (r.get("s999") or {}).get("desk") == 60000)
t("X04 the thread flag is down after the call", not getattr(getattr(D, "_S1034_TL", None), "net", False))
# X05 -- the same day with the boxes written GROSS (+Rs 600 consultation cash): the gross reading matches by itself, S1034 not used
setreg(4200, 1800, 2400, 1000, 5500, 600)
r, left, keys = run()
t("X05 boxes gross: matched by the gross reading, S1034 not used", left == 0 and not keys and "s1034_net" not in r, "left %d" % left)
# X06 -- boxes net and NO refund line (a net day): as before, matched, no S1034 note
setreg(3600, 1800, 2400, 1000, 5500, 0, line=0)
r, left, keys = run()
t("X06 a net day without the refund line: matched, S1034 not used", left == 0 and not keys and "s1034_net" not in r, "left %d" % left)
# X07 -- the gap bigger than the refund line (Rs 500 more short): the gross reading stays, a card
setreg(3100, 1800, 2400, 1000, 5500, 600)
r, left, keys = run()
t("X07 gap Rs 1,100 > the refund line: gross reading kept, a card", left == -110000 and keys and "s1034_net" not in r, "left %d" % left)
# X08 -- gap within the refund line but the net reading does not balance (boxes +Rs 300): gross kept
setreg(3900, 1800, 2400, 1000, 5500, 600)
r, left, keys = run()
t("X08 gap Rs 300, net reading unbalanced: gross reading kept, a card", left == -30000 and keys and "s1034_net" not in r, "left %d" % left)
# X09 -- the refund line differs from the desk (Rs 1,200 written, desk Rs 600): gross kept with its refund-line card
setreg(3600, 1800, 2400, 1000, 5500, 1200)
r, left, keys = run()
t("X09 refund line != desk: gross reading kept", "s1034_net" not in r and any(k for k in keys), "cards %d" % len(keys))
# X10 -- a fault inside the net reading: the gross reading, the flag down
setreg(3600, 1800, 2400, 1000, 5500, 600)
if has:
    _keep = D._s999_reg
    def _s999_fault(con_, d_):                           # a fault on the net side only (the gross side is the original's own)
        if getattr(D._S1034_TL, "net", False):
            raise RuntimeError("walk fault")
        return _keep(con_, d_)
    D._s999_reg = _s999_fault
    try:
        r, left, keys = run()
    finally:
        D._s999_reg = _keep
    t("X10 a fault in the net reading: the gross reading as before, flag down", left == -60000 and "s1034_net" not in r
      and not D._S1034_TL.net, "left %d" % left)
else:
    t("X10 a fault in the net reading", False, "no S1034")
# X11 -- every other day: the new check_day == the body before S1034 (same top, same card keys, same notes)
if has:
    days = [x[0] for x in con.execute("SELECT business_date FROM clinic_register_day WHERE business_date<>? ORDER BY business_date DESC LIMIT 45", (DAY,))]
    same = diff = err = 0
    for d in days:
        try:
            a = D.check_day(con, d); b = D._s1034_check_before(con, d)
            ka = json.dumps([a.get("top"), [c["key"] for c in a.get("cards", [])], a.get("notes")], sort_keys=True, default=str)
            kb = json.dumps([b.get("top"), [c["key"] for c in b.get("cards", [])], b.get("notes")], sort_keys=True, default=str)
            same += ka == kb; diff += ka != kb
        except Exception:                                # noqa: BLE001
            err += 1
    print("     other days: %d same, %d different, %d errors" % (same, diff, err))
    t("X11 every other day unchanged", days and diff == 0 and err == 0, "%d/%d/%d" % (same, diff, err))
else:
    t("X11 every other day unchanged", False, "no S1034")
# X12 -- the page renders the day (English and Hindi), no fault
setreg(3600, 1800, 2400, 1000, 5500, 600)
try:
    r = D.check_day(con, DAY)
    h1 = D.cards_html(con, r, {"user": "walk", "role": "checker"}, True)
    h2 = D.cards_html(con, r, {"user": "walk", "role": "checker"}, False)
    t("X12 the page renders (English + Hindi), the note on it", "taken out of them" in h1 and "pehle hi ghata" in h2)
except Exception as e:                                   # noqa: BLE001
    t("X12 the page renders", False, type(e).__name__)
# X13 -- gap = the refund line = the desk, but the net reading does NOT balance (forced): the gross reading kept
setreg(3600, 1800, 2400, 1000, 5500, 600)
if has:
    _keep2 = D._s999_reg
    def _s999_still_gross(con_, d_):                     # the net side answers 'gross, no refund line': its gap stays
        if getattr(D._S1034_TL, "net", False):
            return True, 0
        return _keep2(con_, d_)
    D._s999_reg = _s999_still_gross
    try:
        r, left, keys = run()
    finally:
        D._s999_reg = _keep2
    t("X13 the net reading unbalanced: the gross reading kept, a card", left == -60000 and keys and "s1034_net" not in r
      and not D._S1034_TL.net, "left %d" % left)
else:
    t("X13 the net reading unbalanced", False, "no S1034")
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
