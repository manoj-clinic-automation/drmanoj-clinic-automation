#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1744.py -- S1744_SHARED_STAFF_PAY (the parent, S828, 30-Dec-2026). The register's real locked months on a COPY of its database ($REGDB), the real feed's
salary lines, the real Net profit page. $KITTO = the folder that holds salary_door.py; $FIN = the finance code. The live (S1741) files: the control."""
import importlib.util, os, sqlite3, sys
FIN, KITTO, REGDB = os.environ["FIN"], os.environ["KITTO"], os.environ["REGDB"]
DOOR = os.path.join(KITTO, "salary_door.py")
os.environ.update(FEED_REGISTER_DB=REGDB, FEED_REGISTER_DOOR=DOOR); sys.path.insert(0, FIN)
R, TOTAL = [], 10


def ok(n, c, why=""):
    R.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + str(why)[:300]))


sp = importlib.util.spec_from_file_location("door", DOOR); D = importlib.util.module_from_spec(sp); sp.loader.exec_module(D)
import expense_feed as F, group_revenue as G
con = sqlite3.connect(REGDB)
L = [r[0] for r in con.execute("SELECT ym FROM locked_run WHERE status='locked' ORDER BY ym")]
old = dict((m, D.month(con, m)) for m in L)
was = con.execute("SELECT COUNT(*), GROUP_CONCAT(name_key || unit || loan_private) FROM salary_unit").fetchone()[:]
D.seed(REGDB, lambda s: None); D.seed(REGDB, lambda s: None)
new = dict((m, D.month(con, m)) for m in L)
who = lambda d, n: [x for x in d["people"] if x["name"].lower().split()[0] == n]                                                         # noqa: E731
A, P = [m for m in L if who(old[m], "arjun")], [m for m in L if who(old[m], "pravesh")]
print("      locked months: %s; Arjun in %s; Pravesh in %s" % (" ".join(L), " ".join(A) or "none", " ".join(P) or "none"))
ok("W01 the locked months are read, Arjun and Pravesh in them", L and A and P, (L, A, P))
ok("W02 Pravesh is the lab's, Arjun shared, nobody left unplaced", all(who(new[m], "arjun")[0]["unit"] == "shared" for m in A) and all(who(new[m], "pravesh")[0]["unit"] == "lab" for m in P) and all(new[m]["units"]["unplaced"] == 0 for m in L), [new[m]["units"] for m in L])
ok("W03 no pay changed and none is lost: every month's total and people as before", all(old[m]["total_p"] == new[m]["total_p"] == sum(new[m]["units"].values()) and [(x["name"], x["base_p"]) for x in old[m]["people"]] == [(x["name"], x["base_p"]) for x in new[m]["people"]] for m in L), "")
ok("W04 everybody else stays where he was; placing twice changes nothing", all([(x["name"], x["unit"]) for x in old[m]["people"] if x["unit"] != "unplaced"] == [(x["name"], x["unit"]) for x in new[m]["people"] if x["name"].split()[0] not in ("Arjun", "Pravesh")] for m in L)
   and con.execute("SELECT COUNT(*) FROM salary_unit").fetchone()[0] in (was[0], was[0] + 1), was)
run = F.Run(None); S = dict((m, dict(((r["unit"], r["head"]), r) for r in F.s_salaries(run, m))) for m in L)
amt = lambda m, u, h="salaries": (S[m].get((u, h)) or {}).get("amount_p") or 0                                                            # noqa: E731
ok("W05 the feed: the three businesses' lines add up to the register's month, less what is Sanjeevni's own (it stands on its own page)", all(amt(m, "clinic") + amt(m, "lab") + amt(m, "sanjeevni", "salaries_shared") == new[m]["total_p"] - new[m]["units"]["sanjeevni"] for m in L), S)
t = lambda m: who(new[m], "arjun")[0]["base_p"]                                                                                           # noqa: E731
ok("W06 Arjun's pay in three equal parts, to the paisa", all(max(abs(3 * x - t(m)) for x in (amt(m, "clinic") - new[m]["units"]["clinic"], amt(m, "lab") - new[m]["units"]["lab"], amt(m, "sanjeevni", "salaries_shared"))) <= 2 for m in A) and A, "")
ok("W07 the note names him and says it is a third", A and all("(shared, a third)" in S[m][("clinic", "salaries")]["note"] and "Arjun" in S[m][("lab", "salaries")]["note"] and "Arjun" in S[m][("sanjeevni", "salaries_shared")]["note"] for m in A), S[A[0]] if A else "")
ok("W08 no 'not placed' line is left; a month without him has no shared line", all(("clinic", "salaries_unplaced") not in S[m] for m in L) and all((("sanjeevni", "salaries_shared") in S[m]) == (m in A) for m in L), "")
fm = lambda m, u: G.lines(u, dict((k, dict(r, ym=m, src="salaries")) for k, r in S[m].items()))                                             # noqa: E731
ok("W09 Net profit shows the line under Sanjeevni, and the lab's with Pravesh in it", A and any("Shared staff" in x["name"] and x["p"] == amt(A[0], "sanjeevni", "salaries_shared") for x in fm(A[0], "sanjeevni")) and "Pravesh" in fm(P[0], "lab")[0]["note"], "")
con.execute("DROP TABLE salary_shared") if con.execute("SELECT 1 FROM sqlite_master WHERE name='salary_shared'").fetchone() else None; con.commit()
z = D.month(con, A[0]) if A else {}
ok("W10 without the shared table he is 'unplaced', never guessed, and the page still opens", z.get("ok") and who(z, "arjun")[0]["unit"] == "unplaced" and "shared" in z["units"], z)
while len(R) < TOTAL: ok("not reached", False)
print("%d of %d green" % (sum(R), len(R)))
