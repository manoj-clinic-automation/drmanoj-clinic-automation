#!/usr/bin/env python3
"""walk_s1419.py <old processor> <new processor> <old calls_staff> <new calls_staff> <live portal dir> <wa dir> -- made-up patients only, a frozen clock,
no live store. 'RESULT S1419 n/12'."""
import os, re, shutil, sqlite3, sys, tempfile, textwrap
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1405 as W

def cap(path, rows, reins=()):
    """The engine's own cap block, lifted from the file and run on made-up rows -> the kept Followup_IDs, in order."""
    import pandas as pd
    s = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    i = s.index("    try:\n        if combined is not None and len(combined):\n            _w = combined.copy()"); j = s.index("        pass  # any cap/split hiccup", i)
    ns = dict(pd=pd, combined=pd.DataFrame(rows, columns=["Followup_ID", "Followup_Status", "Days_Overdue", "Call_Attempts"]), visits=None, reinstate_note={f: "x" for f in reins},
              hard_to_reach_records=[], DAILY_CALL_CAP=120, STRIKE_LIMIT=3, parse_date=lambda v: None, clean_diag=str, print=lambda *a: ns.setdefault("said", []).append(a[0]))
    code = textwrap.dedent(s[i:j] + "        pass\n").replace("except Exception:\n    pass\n", "except Exception:\n    raise\n"); exec(code, ns)
    return list(ns["combined"]["Followup_ID"]), ns.get("said", [])

def build(T, proc=True):
    W.build(T); c = sqlite3.connect(T + "/finance.db")
    if proc:
        c.execute("ALTER TABLE patient_visit ADD COLUMN had_procedure TEXT"); c.execute("DELETE FROM patient_visit WHERE substr(visit_date,1,10) >= '2026-12-12'")
        # clinic IDs 1000+n = number 5 000 00n. 15-Dec: five procedures (one back today, one rung today and answered, one tried once, one untried, one ID nobody knows), one plain visit
        for cid, d, h in (("1501", "2026-12-15", "Y"), ("1502.0", "2026-12-15", "Y"), ("1503", "2026-12-15", "Y"), ("1504", "2026-12-15", "Y"), ("99999", "2026-12-15", "Y"), ("1505", "2026-12-15", ""), ("1506", "2026-12-12", "Y"), ("1503", "2026-12-16", ""), ("1507", "2026-12-16", "Y")):
            c.execute("INSERT INTO patient_visit (visit_date,clinic_id,mobile_fp,had_procedure) VALUES (?,?,'',?)", (d, cid, h))
    c.commit(); c.close(); c = sqlite3.connect(T + "/console.db")
    for n in (501, 502, 503, 504, 505, 506, 507):
        c.execute("DELETE FROM calls WHERE ended_at_ist >= '2026-12-15' AND (phone10=? OR client_ref_id LIKE ?)", ("5%09d" % n, "5%09d%%" % n)); c.execute("DELETE FROM fu_all WHERE phone10=?", ("5%09d" % n,))
    c.execute("INSERT INTO fu_all VALUES ('dup','Probable Dropout','Made Up 501','5000000501','Knee','2026-11-20','')")
    for p, a, h in (("5000000502", 1, "10:00"), ("5000000504", 0, "09:15")):
        c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,customer_talk_duration,customer_ring_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (p + "_p", "p" + p, "sp" + p, "obd", "bridged" if a else "missed", "Out", a, "40", "20" if a else "0", "15", "", "2026-12-16T%s:00+05:30" % h, p, p + "_1" if a else ""))
    c.commit(); c.close(); ib = sqlite3.connect(T + "/inbox.db"); ib.execute("DELETE FROM msgs WHERE substr(phone,3) BETWEEN '5000000501' AND '5000000507'"); ib.commit(); ib.close()

def walk(po, pn, co, cn, por, wa):
    R = []
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:500]))
    os.environ["S1400_WA_DIR"] = wa; T = tempfile.mkdtemp(prefix="s1419w_"); T2 = tempfile.mkdtemp(prefix="s1419x_")
    try:
        win = [("w%d" % i, "Grace Period" if i % 2 else "Actionable Missed Follow-Up", 2 + i % 8, 0) for i in range(80)]
        dr = [("d%d" % a, "Probable Dropout", a, 0) for a in range(60, 10, -1)] + [("e175", "Expired Unresolved", 175, 0), ("blank", "Probable Dropout", "", 0), ("str", "Probable Dropout", 12, 3)]
        rows = win + dr; a, _ = cap(po, rows, ("e175",)); b, said = cap(pn, rows, ("e175",)); D = lambda x: [i for i in x if i[0] != "w"]
        ok("01 the spare places: the newest first (11 to 49 days late); the old file gave the oldest", D(b) == ["e175"] + ["d%d" % i for i in range(11, 50)] and D(a)[1] == "d60" and "d11" not in a, (D(b)[:4], D(b)[-2:], D(a)[:3]))
        ok("02 every nearer follow-up keeps its place and order, the list is 120", [i for i in b if i[0] == "w"] == [i for i in a if i[0] == "w"] == [w[0] for w in win] and len(a) == len(b) == 120)
        ok("03 a patient sent back to staff is never pushed off, though he is the oldest", "e175" in b and cap(pn, rows)[0].count("e175") == 0)
        ok("04 no days written = last; three unanswered tries stay off; the count line is said", "blank" not in b and "str" not in b and said and said[0].startswith("CALL CAP: kept 120 of 132"), said)
        ok("05 under the cap nothing is left out; over it on near ones alone, no place for the old", cap(pn, rows[:100])[0] == [r[0] for r in rows[:100]] == cap(po, rows[:100])[0] and cap(pn, [("w%d" % i, "Due Today", 0, 0) for i in range(130)] + dr)[0] == ["w%d" % i for i in range(120)])
        build(T); o, n = W.run(por, co, T, wa), W.run(por, cn, T, wa); L = W.run(por, cn, T, wa, "late"); U = ("shivani", "alisha", "reception")
        S = n["groups shavez"]; P = [g for g in S if g["k"] == "proc"]; rs = [r for _h, x in P[0]["subs"] for r in x] if P else []
        ok("06 Shavez: yesterday's procedures, first of the follow-ups, open, with their figures", P and P[0]["name"] == "Procedures — yesterday" and S.index(P[0]) == [g["k"] for g in S].index("g0") - 1 and not P[0]["fold"] and P[0]["fig"] == [1, 2, 4], P and (P[0]["name"], P[0]["fig"], [g["k"] for g in S]))
        ok("07 who is on it: the untried, the one tried once, the ID without a number -- not the one reached, not the one back today, no other day's", sorted(r["cid"] for r in rs) == ["1501", "1504", "99999"] and {r["cid"]: bool(r.get("tries")) for r in rs}["1504"] and [r["due"] for r in rs] == ["2026-12-15"] * 3, [(r["cid"], r.get("tries")) for r in rs])
        allr = lambda g: [(r["phone"] or r["name"]) for z in g for _h, x in z["subs"] for r in x]
        ok("08 every call on his page once, morning and evening; a procedure patient with an old follow-up too", allr(S).count("5000000501") == 1 and not [g for g in o["groups shavez"] if g["k"] == "proc"] and W.good(n, "shavez") and W.good(L, "shavez"))
        h = W.panel(n["page shavez"][2], "calls"); z = [r for r in rs if r["cid"] == "99999"][0] if rs else {}
        ok("09 drawn: the group, its Call buttons; no number -> said, no button", "Procedures — yesterday" in h and h.count('class="bcall"') == sum(1 for g in S for _h, x in g["subs"] for r in x[:150] if r["phone"]) and "no mobile on the list" in z.get("say", ""), z.get("say"))
        strip = lambda a: re.sub(r"updated \d\d:\d\d", "", a)
        ok("10 the other logins: lists, groups and pages byte for byte as before; Shavez's other rows too", all(o["api " + u][1] == n["api " + u][1] and o["groups " + u] == n["groups " + u] and strip(o["page " + u][2]) == strip(n["page " + u][2]) for u in U)
           and [x for x in allr(o["groups shavez"]) if x != "5000000501"] == [x for x in allr([g for g in S if g["k"] != "proc"])])
        build(T2, proc=False); q = W.run(por, cn, T2, wa); g = [x for x in q["groups shavez"] if x["k"] == "proc"]
        ok("11 the visits cannot be read: said on his page, never an empty list; nothing on the others'", g and g[0]["n"] == 0 and "could not be read" in g[0]["warn"] and "could not be read" in W.panel(q["page shavez"][2], "calls") and not [x for x in q["groups alisha"] if x["k"] == "proc"])
        src = open(cn, encoding="utf-8").read(); m1 = src.replace('if not k or k in back:', 'if not k:'); m2 = src.replace("if evening and rr[\"band\"] == \"grace\":", "if evening and CC.fu_band(age) == \"grace\":"); r1 = W.run(por, [m1], T, wa)
        pm = open(pn, encoding="utf-8").read().replace("ascending=[True, True]", "ascending=[True, False]"); open(T + "/pm.py", "w", encoding="utf-8").write(pm)
        ok("12 controls: the one back today kept, the oldest first again -> both seen", m1 != src and m2 != src and "1503" in [r["cid"] for g in r1["groups shavez"] if g["k"] == "proc" for _h, x in g["subs"] for r in x] and D(cap(T + "/pm.py", rows, ("e175",))[0])[1:3] == ["blank", "d60"])
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True); shutil.rmtree(T2, ignore_errors=True)
    print("RESULT S1419 %d/12" % sum(R))

if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:7]])
