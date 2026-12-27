#!/usr/bin/env python3
"""walk_s1695.py -- S1695's walk (the parent, S804). <aaj_seed.py dir> <clinic_money.py> <DUTY_MAP.json>  -> RESULT S1695 n/m"""
import sys, json, sqlite3, importlib.util, datetime as dt
ok = []
def t(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n)
spec = importlib.util.spec_from_file_location("aaj_seed_w", sys.argv[1] + "/aaj_seed.py"); S = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(S); t("aaj_seed loads", True)
except Exception as e:
    t("aaj_seed loads (%s)" % e, False); print("RESULT S1695 0/1"); sys.exit(1)
lines = {ln["id"]: ln for p in S.PEOPLE for ln in p["lines"]}
sh = lines.get("shavez.match_check", {})
t("Shavez's morning match line is on", sh.get("on") is True)
t("its words: kal ka din band kijiye", "kal ka din band" in sh.get("hi", ""))
t("reception's first-pass line stays off", lines.get("rec.match", {}).get("on") is False)
t("the line opens the day itself", S.ENGINE.get("shavez.match_check", {}).get("door") == "/finance/clinic/match/{since}")
cm = open(sys.argv[2], encoding="utf-8").read()
t("a closed day (one pass) sends him back to Aaj ka kaam", cm.count("location.href='/finance/aaj'") >= 2 and cm.count("&larr; Aaj ka kaam") >= 2)
t("the day's own arrows kept", "&lsaquo; %s</a>" in cm and "%s &rsaquo;</a>" in cm)
m = json.load(open(sys.argv[3], encoding="utf-8"))
D = {d["id"]: d for d in m["duties"]}
t("map v40", m.get("version") == 40)
q, q0 = D["shavez.match_check"]["due_sql"], D["alisha.match_first_pass"]["due_sql"]
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE clinic_day_revenue (business_date TEXT, head TEXT)")
db.execute("CREATE TABLE clinic_money_day (business_date TEXT PRIMARY KEY, status TEXT)")
y = (dt.date.today() - dt.timedelta(days=1)).isoformat(); td = dt.date.today().isoformat()
for d in ("2026-11-02", "2026-12-24", "2026-12-26", y, y, td):
    db.execute("INSERT INTO clinic_day_revenue VALUES (?, 'opd')", (d,))
n, since = db.execute(q).fetchone()
want = len({d for d in ("2026-12-26", y) if d >= "2026-12-26" and d <= y})
t("old days before 26-Dec never counted; today never counted; a day twice counted once (%s, %s)" % (n, since), n == want and since == "2026-12-26")
db.execute("INSERT INTO clinic_money_day VALUES ('2026-12-26','maker_done')")
t("a half-done day still counts", db.execute(q).fetchone()[0] == want)
db.execute("UPDATE clinic_money_day SET status='closed'")
db.execute("INSERT OR REPLACE INTO clinic_money_day VALUES (?, 'closed')", (y,))
t("closed days leave the line", db.execute(q).fetchone()[0] == 0)
t("reception's old first-pass duty reads nothing", db.execute(q0).fetchone()[0] == 0)
t("owner line names Shavez", "Shavez" in D["shavez.match_check"]["owner_line"])
print("RESULT S1695 %d/%d" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
