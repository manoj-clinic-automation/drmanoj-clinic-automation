"""walk_s1053.py -- S1053_DUTY_XRAY_ONLY (the parent S590, 01-Dec-2026; F-1907). READ-ONLY on everything but its own COPY.
argv: MAP_TO MAP_FROM AAJ_SEED DB_COPY. Runs the duty map's SQL on a copy of finance.db; a made-up X-ray slip (no real patient).
Counts only. Last line: RESULT n/m GREEN|RED. The control: pass the FROM map as MAP_TO -- it must go RED."""
import json, sqlite3, sys, shutil, os, datetime, importlib.util
TO, FROM, SEED, DB = sys.argv[1:5]
res = []
def chk(name, ok, extra=""):
    res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + name + ((" -- %s" % (extra,)) if extra and not ok else ""))
a = json.load(open(FROM, encoding="utf-8")); b = json.load(open(TO, encoding="utf-8"))
da = {x["id"]: x for x in a["duties"]}; db = {x["id"]: x for x in b["duties"]}
chk("W01 the map is v28 (S1053_DUTY_XRAY_ONLY)", b.get("version") == 28 and b.get("kit") == "S1053_DUTY_XRAY_ONLY")
chg = sorted(k for k in set(da) | set(db) if da.get(k) != db.get(k))
chk("W02 only alisha.xray_photo changed; its SQL reads 'xray_only' once", chg == ["alisha.xray_photo"] and db["alisha.xray_photo"]["due_sql"].count("'xray_only'") == 1, chg)
work = DB + ".walk"; shutil.copyfile(DB, work)
con = sqlite3.connect(work)
con.execute("CREATE TABLE IF NOT EXISTS xray_day_state (day TEXT NOT NULL, clinic_id TEXT NOT NULL, state TEXT NOT NULL, photo_id INTEGER, at TEXT NOT NULL, PRIMARY KEY (day, clinic_id))")
sp = importlib.util.spec_from_file_location("aaj_seed_s1053walk", SEED); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
allsql = {k: v["due_sql"] for k, v in db.items()}
fit = all(allsql.get(k, "").count(v[0]) == 1 for k, v in M.REWRITE.items())
runf = True
for k, v in M.REWRITE.items():
    try: con.execute(allsql[k].replace(v[0], v[1].replace("{floor}", "2026-10-01"))).fetchone()
    except Exception: runf = False
bad = []
for k, sql in allsql.items():
    if not sql: continue
    try: con.execute(sql).fetchone()
    except Exception as e: bad.append(k)
chk("W03 aaj_seed.REWRITE's pieces fit the new map exactly once, the floored SQL runs, every duty's SQL runs on the copy (F-1024)", fit and runf and not bad, bad[:3])
def n(m): return tuple(con.execute(m["alisha.xray_photo"]["due_sql"]).fetchone())
chk("W04 same: on the real copy the line reads as before (no 'xray_only' answer yet)", n(db) == n(da), (n(db), n(da)))
base = n(db)[0]
day = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
cid = "WALKXRAY"
no = (con.execute("SELECT COALESCE(MAX(slip_no),0)+1 FROM slip WHERE series='xp'").fetchone()[0])
cur = con.execute("INSERT INTO slip (series, slip_no, day, clinic_id, state, logged_at) VALUES ('xp', ?, ?, ?, 'ok', ?)", (no, day, cid, day + " 10:00:00"))
con.execute("INSERT INTO slip_item (slip_id, kind, name) VALUES (?, 'xray', 'walk')", (cur.lastrowid,))
chk("W05 a made-up X-ray slip day 3 days back, no photo: counted (+1)", n(db)[0] == base + 1, (n(db), base))
key = "xm:%s:%s" % (day, cid)
con.execute("INSERT INTO record_check (key, kind, clinic_id, answer, answered_by, answered_at) VALUES (?, 'xray_missing', ?, 'xray_only', 'walk', ?)", (key, cid, day + " 12:00:00"))
chk("W06 answered 'Sirf X-ray' (xray_only): no longer counted", n(db)[0] == base, (n(db), base))
chk("W07 the old map still counts it (what F-1907 was)", n(da)[0] == base + 1, n(da))
con.execute("UPDATE record_check SET answer='not_done' WHERE key=?", (key,))
chk("W08 answered 'not done': not counted, as before", n(db)[0] == base and n(da)[0] == base, (n(db), n(da)))
con.execute("UPDATE record_check SET answer='asked' WHERE key=?", (key,))
chk("W09 an 'asked' check (no answer yet): still counted", n(db)[0] == base + 1, n(db))
con.close(); os.remove(work)
print("RESULT %d/%d %s" % (sum(res), len(res), "GREEN" if all(res) else "RED"))
