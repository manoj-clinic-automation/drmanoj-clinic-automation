"""walk_s1032.py -- S1032_STUCK_SELF_SETTLE (S584, 01-Dec-2026). The real finance modules (argv[1], with the kit's records.py,
records_drive.py and xray_settle.py) on a COPY of the database (argv[2]); Drive served from stub files in argv[3] (made here).
Made-up pictures only; counts printed, never a patient name, number or ID. Last line: RESULT n/m GREEN|RED.
The control (the live records.py, before S1032) goes red at W01."""
import json, os, subprocess, sys, sqlite3
FIN, DBP, STUB = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(STUB, exist_ok=True)
NOW = "2026-12-01 12:00:00"
os.environ.update(RECORDS_DRIVE_STUB=STUB, RECORDS_NOW=NOW, XRAY_MAILBOX_STAMP=os.path.join(STUB, "mailbox.stamp"),
                  XS_STATE=os.path.join(STUB, "settle.state.json"), FINANCE_DB=DBP)
sys.path.insert(0, FIN)
import records as R                                      # noqa: E402
import xray_match as XM                                  # noqa: E402
ok = bad = 0


def t(name, cond, why=""):
    global ok, bad
    if cond:
        ok += 1; print("ok   %s" % name)
    else:
        bad += 1; print("FAIL %s %s" % (name, why))


def put(name, obj):
    with open(os.path.join(STUB, name), "w") as fh:
        json.dump(obj, fh)


con = sqlite3.connect(DBP); con.row_factory = sqlite3.Row
R.xray_ensure(con)
HAS = hasattr(R, "drive_meta")
try:
    import xray_settle as XS                             # noqa: E402
except Exception:                                        # noqa: BLE001
    XS = None
# a clean slate on the copy: no other planned filing, made-up folder ids
con.execute("UPDATE xray_filing SET state='gone' WHERE state IN ('planned','check')")
F = {"root_id": "walkroot000001", "xray_inbox_id": "walkinbox00001", "xray_test_id": "walktest000001",
     "xray_check_id": "walkcheck00001"}
for k, v in F.items():
    con.execute("INSERT INTO record_setting(key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
DAY = "2026-11-24"
PATH_IDS = ("walkxray000001", "walkmonth00001", "walkday0000001")
put("folders_walkroot000001.json", [{"id": "walkxray000001", "name": "X-ray"}, {"id": "walkblood00001", "name": "Blood"}])
put("folders_walkxray000001.json", [{"id": "walkmonth00001", "name": "Nov 2026"}])
put("folders_walkmonth00001.json", [{"id": "walkday0000001", "name": "24-Nov"}])
put("folders_walkinbox00001.json", [{"id": "walkfiled00001", "name": "_filed"}])
put("folders_walkfiled00001.json", [{"id": "walkfd30nov001", "name": "30-Nov"}, {"id": "walkdups000001", "name": "duplicates"}])
for f in ("folders_walktest000001.json", "folders_walkday0000001.json"):
    put(f, [])
FD = "walkfd30nov001"
PICS = {   # src id: (its meta: a parent folder / '404' / 'trash', its md5, its planned name's tag)
    "walkpicfiled01": (FD, "md5a1", "a"),
    "walkpicgone001": ("404", "", "b"),
    "walkpicbin0001": ("trash", "md5c1", "c"),
    "walkpicinbox01": ("walkinbox00001", "md5d1", "d"),
    "walkpiccheck01": ("walkcheck00001", "md5e1", "e"),
    "walkpicfnc0001": (FD, "md5f1", "f"),
    "walkpicelse001": ("walkelsewhere1", "md5g1", "g"),
    "walkpicknown01": ("walkinbox00001", "md5h1", "h"),
    "walkpicsame001": (FD, "md5s1", "s"),
    "walkpicsame002": (FD, "md5s2", "s"),
    "walkpicwrong01": (FD, "md5w1", "w"),
    "walkpicgone002": ("404", "", "x"),
    "walkpicgone003": ("404", "", "y"),
}
COPIES = [  # (tag, copy id, md5, already some record's file?)
    ("a", "walkcopya00001", "md5a1", False), ("h", "walkcopyh00001", "md5h1", True),
    ("s", "walkcopys00002", "md5s2", False), ("s", "walkcopys00001", "md5s1", False),
    ("w", "walkcopyw00001", "md5w9", False), ("x", "walkcopyx00001", "", False),
    ("y", "walkcopyy00001", "", False), ("y", "walkcopyy00002", "", False)]
nm = lambda tag: "%s · 7 · Walk %s · X-ray 1.jpg" % (DAY, tag)
for i, (sid, (par, md5, tag)) in enumerate(sorted(PICS.items())):
    con.execute("INSERT OR REPLACE INTO xray_filing(src_id, orig_name, action, clinic_id, day, new_name, state, verdict, planned_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)", (sid, "walk_%d.jpg" % i, "file", "7%d" % i, DAY, nm(tag), "planned", "walk", "2026-11-28 10:00:00"))
    con.execute("CREATE TABLE IF NOT EXISTS xray_replan (src_id TEXT PRIMARY KEY, replanned_at TEXT NOT NULL, planned_before TEXT NOT NULL DEFAULT '')")
    con.execute("INSERT OR REPLACE INTO xray_replan(src_id, replanned_at, planned_before) VALUES (?,?,?)", (sid, "2026-11-29 10:00:00", "x"))
    if par == "trash":
        put("meta_%s.json" % sid, {"id": sid, "parents": ["walkinbox00001"], "trashed": True, "md5Checksum": md5})
    elif par != "404":
        put("meta_%s.json" % sid, {"id": sid, "parents": [par], "trashed": False, "md5Checksum": md5})
day_files = []
for tag, cid_, md5, rec in COPIES:
    day_files.append({"id": cid_, "name": nm(tag), "md5Checksum": md5})
    if rec:
        con.execute("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, mime, bytes, source, source_ref, note, added_by, "
                    "added_at) VALUES ('7','xray',?,?,?, 'image/jpeg', 0, 'manual', '', 'walk', 'walk', ?)", (DAY, cid_, nm(tag), NOW))
put("list_walkday0000001.json", day_files)
con.commit()
stuck0 = XM.filing_rows(con, NOW)[2]
print("     made-up stuck filings: %d" % len(stuck0))
t("W00 the thirteen made-up filings are stuck (xray_match's own rule)", len(stuck0) == 13, str(len(stuck0)))

# W01 the run settles each
c = XS.run(con, now=NOW) if (XS and HAS) else {}
oc = R.s1032_outcomes(con) if HAS else {}
want = {"walkpicfiled01": "filed", "walkpicgone001": "nowhere", "walkpicbin0001": "nowhere", "walkpicinbox01": "inbox",
        "walkpiccheck01": "check", "walkpicfnc0001": "filed_nocopy", "walkpicelse001": "elsewhere", "walkpicknown01": "inbox",
        "walkpicsame001": "filed", "walkpicsame002": "filed", "walkpicwrong01": "filed_nocopy", "walkpicgone002": "filed",
        "walkpicgone003": "ambiguous"}
got = {k: oc.get(k, ("?",))[0] for k in want}
t("W01 each stuck filing has its outcome", got == want, " ".join("%s=%s" % (k[7:], v) for k, v in sorted(got.items()) if want[k] != v))
def filed_to(sid):
    r = con.execute("SELECT drive_id FROM record_file WHERE source='xray_inbox' AND source_ref=? AND state='ok'", (sid,)).fetchall()
    return [x[0] for x in r]
st = con.execute("SELECT state FROM xray_filing WHERE src_id='walkpicfiled01'").fetchone()
t("W02 the copy found is filed through xray_done (one record_file, the row done)", filed_to("walkpicfiled01") == ["walkcopya00001"]
  and st and st[0] == "done")
t("W03 a copy already another record's file is never taken", oc.get("walkpicknown01", ("",))[0] == "inbox")
t("W04 two pictures with ONE planned name: each filed to its own copy, by its md5", filed_to("walkpicsame001") == ["walkcopys00001"]
  and filed_to("walkpicsame002") == ["walkcopys00002"], "%s %s" % (filed_to("walkpicsame001"), filed_to("walkpicsame002")))
t("W04b a same-named copy with another md5 is not taken", not filed_to("walkpicwrong01"))
t("W04c the picture gone, ONE file of its name: filed; TWO: the owner's 'ambiguous' (never a guess, never Shavez)", filed_to("walkpicgone002") == ["walkcopyx00001"]
  and not filed_to("walkpicgone003"))
stuck1 = {x["src_id"] for x in XM.filing_rows(con, NOW)[2]}
t("W05 the four filed leave the stuck list; the nine others stay", stuck1 == set(k for k, v in want.items() if v != "filed"), str(len(stuck1)))
# W06 the items: Shavez sees only 'nowhere', with step 4 alone; the owner sees all; reception none
U_REC, U_SHV, U_DOC = {"user": "reception", "roles": ["maker"]}, {"user": "shavez", "roles": ["maker"]}, {"user": "manoj", "roles": ["checker"]}
items = [i for i in R.check_items(con) if i.get("kind") == "xray_stuck" and i["key"][3:] in want] if HAS else []
shv = [i for i in R._floor_items(con, U_SHV, items)]
doc = [i for i in R._floor_items(con, U_DOC, items)]
rec = [i for i in R._floor_items(con, U_REC, items)]
t("W06 Shavez: only the two 'nowhere' pictures", sorted(i["key"][3:] for i in shv) == ["walkpicbin0001", "walkpicgone001"], str(len(shv)))
t("W07 the owner: all nine still stuck; reception: none", len(doc) == 9 and not rec, "%d %d" % (len(doc), len(rec)))
h_now = R._old_item_html(shv[0]) if shv else ""
h_own = R._old_item_html(next(i for i in doc if i.get("s1032") == "inbox")) if doc else ""
t("W08 'nowhere' carries step 4 alone (no S1031 four steps)", "kahin nahi hai" in h_now and R.S1031_STEPS not in h_now if HAS else False)
t("W09 the owner's item says what the system found, no Shavez steps", "filing run is not running" in h_own and R.S1031_STEPS not in h_own if HAS else False)
t("W10 the item's words say it (Hindi on the list, English for the console)", shv and "kahin nahi mili" in shv[0]["hi"] and "not found anywhere" in shv[0]["en"])
# W11 a second run at once looks again only at nothing final (inbox / nowhere ... wait RECHECK_HOURS)
c2 = XS.run(con, now=NOW) if (XS and HAS) else {"_looked": -1}
t("W11 a second run at once looks at none of them again", c2.get("_looked") == 0, str(c2.get("_looked")))
# W12 a NEW stuck spell (re-planned again after the outcome was found, and stuck again a day later): the old outcome is not used --
# 'nowhere' does not reach Shavez until the picture is looked at again, which the next run does at once
NOW2 = "2026-12-03 12:00:00"
con.execute("UPDATE xray_replan SET replanned_at='2026-12-02 10:00:00' WHERE src_id='walkpicgone001'"); con.commit()
os.environ["RECORDS_NOW"] = NOW2
try:
    it12 = [i for i in R.check_items(con) if i["key"] == "xs:walkpicgone001"] if HAS else []
    shv12 = R._floor_items(con, U_SHV, it12) if it12 else [1]
    c12 = XS.run(con, now=NOW2) if (XS and HAS) else {}
    it12b = [i for i in R.check_items(con) if i["key"] == "xs:walkpicgone001"] if HAS else []
finally:
    os.environ["RECORDS_NOW"] = NOW
t("W12 a new stuck spell: the old outcome unused (owner only); looked at again at once, then Shavez's", bool(it12) and
  it12[0].get("s1032") == "" and not shv12 and c12.get("_looked", 0) >= 1 and bool(it12b) and it12b[0].get("s1032") == "nowhere",
  "%s %s" % (c12.get("_looked"), it12b and it12b[0].get("s1032")))
con.execute("UPDATE xray_replan SET replanned_at='2026-11-29 10:00:00' WHERE src_id='walkpicgone001'")
con.execute("UPDATE xray_settle SET checked_at=? WHERE src_id='walkpicgone001'", (NOW,)); con.commit()
# W13 Drive unreadable: 'error', the owner only, looked at again on the next run
con.execute("DELETE FROM xray_settle WHERE src_id='walkpicelse001'"); con.commit()
if HAS and XS:
    keep = R.drive_folders
    R.drive_folders = lambda fid: (None, "Drive said 503")
    try:
        XS.run(con, now=NOW)
    finally:
        R.drive_folders = keep
    o13 = R.s1032_outcomes(con).get("walkpicelse001", ("",))[0]
    c13 = XS.run(con, now=NOW)
    o13b = R.s1032_outcomes(con).get("walkpicelse001", ("",))[0]
else:
    o13, c13, o13b = "", {}, ""
t("W13 Drive unreadable: 'error'; the next run looks again ('elsewhere')", o13 == "error" and c13.get("_looked") == 1 and o13b == "elsewhere",
  "%s %s %s" % (o13, c13.get("_looked"), o13b))
# W14 not yet looked at: the owner only
con.execute("DELETE FROM xray_settle WHERE src_id='walkpicbin0001'"); con.commit()
it14 = [i for i in R.check_items(con) if i["key"] == "xs:walkpicbin0001"] if HAS else []
t("W14 not yet looked at: the owner's ('being checked'), not Shavez's", it14 and it14[0].get("s1032") == "" and
  not R._floor_items(con, U_SHV, it14) and R._floor_items(con, U_DOC, it14))
# W15 --dry writes nothing
before = con.execute("SELECT COUNT(*), COALESCE(MAX(checked_at),'') FROM xray_settle").fetchone()
cd = XS.run(con, dry=True, now="2026-12-01 18:00:00") if (XS and HAS) else {}
after = con.execute("SELECT COUNT(*), COALESCE(MAX(checked_at),'') FROM xray_settle").fetchone()
t("W15 --dry: looks, writes nothing", cd.get("_looked", 0) >= 1 and tuple(before) == tuple(after))
# W16 the filing run's plan call writes the mailbox stamp
sp = os.environ["XRAY_MAILBOX_STAMP"]
if os.path.exists(sp):
    os.remove(sp)
for f in ("list_walkinbox00001.json", "list_walktest000001.json", "list_walkcheck00001.json"):
    put(f, [])
try:
    R.xray_actions(con)
    t("W16 the plan call writes xray_mailbox.stamp", os.path.exists(sp) and open(sp).read().startswith("2026-12-01"))
except Exception as ex:                                  # noqa: BLE001
    t("W16 the plan call writes xray_mailbox.stamp", False, type(ex).__name__)
# W17 records_drive.py: the two new commands, read only, by the stub
hs = os.path.join(STUB, "helper"); os.makedirs(hs, exist_ok=True)
json.dump([{"id": "walksub000001", "name": "X-ray"}], open(os.path.join(hs, "folders_walkroot000001.json"), "w"))
json.dump({"id": "walkpicgone001", "parents": []}, open(os.path.join(hs, "meta_walkpicgone001.json"), "w"))
env = dict(os.environ, RECORDS_HELPER_STUB=hs)
def helper(*a):
    p = subprocess.run([sys.executable, "-B", os.path.join(FIN, "records_drive.py")] + list(a), capture_output=True, env=env, timeout=60)
    return p.returncode, p.stdout.decode(), p.stderr.decode()
r1, r2, r3 = helper("folders", "walkroot000001"), helper("meta", "walkpicgone001"), helper("meta", "walkpicnone001")
t("W17 records_drive.py folders / meta answer; a missing file is 404", r1[0] == 0 and "X-ray" in r1[1] and r2[0] == 0 and
  r3[0] == 2 and "404" in r3[2], "%s %s %s" % (r1[0], r2[0], r3[0]))
r4 = helper("upload", "walkroot000001")
t("W18 records_drive.py still refuses any other command", r4[0] == 2 and "usage" in r4[2])
# W19 the health leg
try:
    legs = json.load(open(os.path.join(FIN, "freshness_legs.json")))["legs"]
    lg = [x for x in legs if x.get("name") == "x-ray filing run (mailbox)"]
    l2 = [x for x in legs if x.get("name") == "x-ray stuck-filing check"]
    t("W19 freshness_legs.json: 52 legs, the mailbox leg and the settle leg", len(legs) == 52 and bool(lg) and bool(l2) and
      lg[0]["target"] == "/root/finance/xray_mailbox.stamp" and lg[0]["kind"] == "file_mtime" and
      l2[0]["target"] == "/root/finance/xray_settle.state.json" and l2[0]["field"] == "last_ok_iso")
except Exception as ex:                                  # noqa: BLE001
    t("W19 freshness_legs.json", False, type(ex).__name__)
# W20 the CLI: counts only (no ID, no name), state written
if XS:
    p = subprocess.run([sys.executable, "-B", os.path.join(FIN, "xray_settle.py"), "--run"], capture_output=True, env=os.environ, timeout=120)
    out = p.stdout.decode()
    t("W20 xray_settle.py --run: exit 0, counts only, state written", p.returncode == 0 and "S1032 xray_settle" in out and
      "walk" not in out.lower() and " · " not in out and os.path.exists(os.environ["XS_STATE"]), out.strip()[-120:])
else:
    t("W20 xray_settle.py", False, "absent")
# W21 Drive not readable at all: the run is recorded FAILED (the health leg goes red), exit 1
if XS and HAS:
    con.execute("DELETE FROM xray_settle WHERE src_id IN ('walkpicinbox01','walkpicelse001')"); con.commit()
    keep = R.drive_meta
    R.drive_meta = lambda fid: (None, "Drive said 503")
    try:
        rc = XS.main(["--run"])
    finally:
        R.drive_meta = keep
    stj = json.load(open(os.environ["XS_STATE"]))
    t("W21 every Drive read failed: exit 1 and last_fail_iso newer than last_ok_iso", rc == 1 and
      str(stj.get("last_fail_iso", "")) >= str(stj.get("last_ok_iso", "")), "%s" % rc)
else:
    t("W21 every Drive read failed", False, "absent")
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
