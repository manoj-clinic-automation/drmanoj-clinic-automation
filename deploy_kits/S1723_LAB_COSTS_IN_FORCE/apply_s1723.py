#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_s1723.py <folder of the lab files> apply | undo | show -- the costs the purchase bills prove, put in force (his word, 29-Dec-2026 20:37).

Only where the pack's number of tests is certain: written on the pack, a card, a tube, or a VIDAS box (60, the maker's own list). Never a bottle in ml.
A row lab_answer m_cost per test, with the bill as its note and the cost it replaces in `old`; via = 'S1723'. A cost he has typed is never touched. The figure the
bills give at that moment must be the one listed here, else nothing is written. undo marks these rows 'undone': the cost before is in force again."""
import sys

VIA = "S1723"
# test: (cost before, cost from the bill, its source, the EM200's cost follows -- not a test of the biochemistry machine)
PLAN = {
    "lm:G08S02T19": (None, 14.0, "Bill 2560, 30 Oct: ₹14 a card.", 1),
    "lm:G06S01T54": (None, 185.84, "Bill 2560, 30 Oct: ₹4,646 for 25 tests.", 1),
    "lm:G08S03T03": (None, 29.0, "Bill 1860, 31 Aug: ₹580 for 20 tests.", 1),
    "lm:G01S01T12": (5, 6.5, "Prachi bill, 10 Dec: ₹650 for 100 tubes.", 1),
    "lm:G01S03T18": (200, 94.48, "Bill 2560, 30 Oct: ₹2,362 for 25 tests.", 0),
    "lm:G06S02T03": (75.5, 49.88, "Bill 1673, 12 Oct: ₹2,993 with GST for 60 tests (VIDAS).", 1),
    "x:t4": (48, 49.88, "Bill 1226, 24 Aug: ₹2,993 with GST for 60 tests (VIDAS).", 1),
    "lm:G06S02T10": (123.5, 99.76, "T4 and TSH added, from bills 1226 and 1673.", 1),
    "vitamin d": (224, 283.5, "Bill 1992, 23 Nov: ₹17,010 with GST for 60 tests (VIDAS).", 1),
    "lm:G07S01T01": (221, 210.01, "Bill 1673, 12 Oct: ₹12,600 with GST for 60 tests (VIDAS).", 1),
    "lm:G08S01T93": (85, 23.5, "Bill 1037, 29 Jun: ₹23.50 a card.", 1),
    "hiv aids": (85, 22.5, "Bill 1442, 30 Jul: ₹22.50 a card.", 1),
    "vdrl": (15, 3.56, "Bill 1860, 31 Aug: ₹178 for 50 tests (RPR).", 1),
    "lm:G08S02T23": (125, 22.5, "Bill 2560, 30 Oct: ₹225 for 10 cards.", 1),
}
FREE = "free thyroid profile"                                              # FT4 is on no bill: its cost stays 75.50, the TSH in it follows


def undone(c):
    n = c.execute("UPDATE lab_answer SET status='undone' WHERE kind='m_cost' AND via=? AND status IS NULL", (VIA,)).rowcount
    c.commit()
    return n


def put(c, M, T, plan=None, who="claude"):
    """-> (rows written, tests written, tests left alone as he typed them). ValueError: nothing written"""
    plan = PLAN if plan is None else plan
    c.execute("BEGIN IMMEDIATE")
    try:
        L = M.master(c)
        best = T.bills(L["ans"])[0]
        todo, mine = [], []
        for i, (old, new, note, em) in plan.items():
            t = L["by"][i]["cost"]
            if t["now_by"] or t["em_by"]:
                mine.append(i)
                continue
            if t["now"] != old:
                raise ValueError("%s: the cost in force is %s, not %s" % (i, t["now"], old))
            if i not in best or abs(best[i]["cost"] - new) > .011:
                raise ValueError("%s: the bills say %s, not %s" % (i, (best.get(i) or {}).get("cost"), new))
            todo.append((i, new, note, em))
        f = L["by"][FREE]["cost"]
        tsh = next((x[1] for x in todo if x[0] == "lm:G06S02T03"), None)
        if tsh is not None and not f["now_by"]:
            todo.append((FREE, round(L["by"]["x:ft4"]["cost"]["now"] + tsh, 2), "FT4 and TSH added: FT4 from your June 2026 sheet, TSH from bill 1673.", 1))
        n = 0
        for i, new, note, em in todo:
            t = L["by"][i]["cost"]
            for md in ("now", "em") if em else ("now",):
                M._put(c, "m_cost", i, md, ("%.2f" % new).rstrip("0").rstrip("."), None if t[md] is None else str(t[md]), who, note, VIA)
                n += 1
        c.commit()
        return n, [x[0] for x in todo], mine
    except Exception:
        c.rollback()
        raise


def show(c, M, V):
    L, S = M.master(c), V.state(c)
    r = [0.0, 0.0]
    for t in S["tests"]:
        for k, md in enumerate(("now", "em")):
            r[k] += V.reag(S, t, S["months"], md)[0]
    print("REAGENTS since April: semi-automatic %d . with the EM200 %d . tests without a cost %d" % (
        round(r[0]), round(r[1]), sum(1 for t in S["tests"] if not t.get("st") and V.reag(S, t, S["months"], "now")[1])))
    for p in sorted(L["packs"], key=lambda p: p["name"].lower()):
        if p["on"]:
            s, no, _a = M.cost(p["tests"], L["by"])
            print("PACK %s | %.2f | price %s | without a cost %d" % (p["name"], s, p["price"], len(no)))


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    sys.dont_write_bytecode = True
    import lab_master as M
    import lab_masters_page as P
    import lab_test_costs as T
    import lab_volumes as V
    what = sys.argv[2]
    con = P.con_ro() if what == "show" else P.con_rw()
    if what == "show":
        show(con, M, V)
    elif what == "undo":
        print("UNDONE %d rows" % undone(con))
    else:
        try:
            a, b, d = put(con, M, T)
        except ValueError as ex:
            print("STOP %s" % ex)
            sys.exit(1)
        print("APPLIED %d rows, %d tests; left as he typed them: %s" % (a, len(b), ", ".join(d) or "none"))
    con.close()
