"""walk_s1054.py -- S1054_NOID_XRAY_PHOTO (the parent S590, 01-Dec-2026). The real finance modules: argv[1] = the folder holding the
check_screens.py under test (put first on the path), argv[2] = the finance folder (records.py and the rest), argv[3] = a COPY of
finance.db (written: made-up parchis and pictures only, no real patient). Counts only. Last line: RESULT n/m GREEN|RED.
The control: pass the live (FROM) check_screens.py's folder as argv[1] -- it must go RED."""
import sys, os, shutil, sqlite3, datetime as dt
CS, FIN, DB = sys.argv[1:4]
sys.path.insert(0, FIN)
sys.path.insert(0, CS)
import check_screens as C                                # noqa: E402
import records as R                                      # noqa: E402
C._rec()
res = []


def chk(name, ok, extra=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ((" -- %s" % (extra,)) if extra and not ok else ""))


work = DB + ".s1054walk"
shutil.copyfile(DB, work)
con = sqlite3.connect(work)
con.row_factory = sqlite3.Row
R.ensure(con)
R.xray_ensure(con)
today = R._today()
yday = (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat()
tmrw = (dt.date.fromisoformat(today) + dt.timedelta(days=1)).isoformat()
base = con.execute("SELECT COALESCE(MAX(slip_no),0) FROM slip WHERE series='xp'").fetchone()[0] + 500
fake_id = "9" * 7                                        # a made-up clinic ID, built here (no number in the file)


def slip(no_id_name, day, cid="", n=[0]):
    n[0] += 1
    c = con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, no_id_name, name_seen, state, logged_at) "
                    "VALUES ('xp',?,?,?,?,?, 'ok', ?)", (base + n[0], day, cid, "" if cid else no_id_name, no_id_name if cid else "",
                                                       day + " 16:00:00"))
    con.execute("INSERT INTO slip_item(slip_id, kind, name) VALUES (?, 'xray', 'walk')", (c.lastrowid,))
    return c.lastrowid, base + n[0]


def pic(sid, name, day):
    con.execute("INSERT INTO xray_filing(src_id, orig_name, file_time, state, day, planned_at) VALUES (?,?,?, 'check', ?, ?)",
                (sid, name, day + " 16:08:00", day, day + " 16:10:00"))


def ans(key):
    r = con.execute("SELECT answer, note, answered_by FROM record_check WHERE key=?", (key,)).fetchone()
    return dict(r) if r else None


def film(sid, ids=()):
    con.execute("CREATE TABLE IF NOT EXISTS xray_filmdate (src_id TEXT PRIMARY KEY, dates TEXT NOT NULL DEFAULT '[]', ids TEXT NOT NULL "
                "DEFAULT '[]', how TEXT NOT NULL DEFAULT '', secs REAL NOT NULL DEFAULT 0, read_at TEXT NOT NULL DEFAULT '')")
    con.execute("INSERT OR REPLACE INTO xray_filmdate(src_id, dates, ids, read_at) VALUES (?, '[]', ?, ?)",
                (sid, "[%s]" % ",".join('"%s"' % x for x in ids), yday + " 17:00:00"))


A, a_no = slip("Zorawar Qwertyji", yday)                 # W01: the certain case (the photo's day is over, the film read)
pic("S1054WALK_A", "zorawar qwertyji.jpg", yday); film("S1054WALK_A")
slip("Yusufan Testwala", yday)                           # W04: two no-ID parchis of the same name
slip("Yusufan Testwala", (dt.date.fromisoformat(yday) - dt.timedelta(days=1)).isoformat())
pic("S1054WALK_B", "yusufan testwala.jpg", yday); film("S1054WALK_B")
slip("Mehrunisa Walkcase", yday)                         # W05: an ID patient that day with a name like it
slip("Mehrunisa Walkcase", yday, cid=fake_id)
pic("S1054WALK_C", "mehrunisa walkcase.jpg", yday); film("S1054WALK_C")
slip("Qasimbhai Walktest", yday)                         # W03 (F-1909): a number in the picture's name
pic("S1054WALK_D", "qasimbhai walktest 12.jpg", yday); film("S1054WALK_D")
slip("Baby Of Walkuntala", yday)                         # W06: a child's name
pic("S1054WALK_E", "baby of walkuntala.jpg", yday); film("S1054WALK_E")
slip("Hargovind Laterday", today)                        # W07: the parchi after the picture's day
pic("S1054WALK_F", "hargovind laterday.jpg", yday); film("S1054WALK_F")
slip("Saraswati Ruleg", yday)                            # W15: marked 'not in Docterz' by a person, no tap yet: keeps who marked it
pic("S1054WALK_G", "saraswati ruleg.jpg", yday); film("S1054WALK_G")
C._write(con, "xf:S1054WALK_G", "xray_file", "", "no_docterz", "", {"user": "walkperson"})
pic("S1054WALK_H", "nobodyhere walkname.jpg", today)     # W13: an ordinary picture -- the old answers as before
pic("S1054WALK_J", "nobodytoo walkname.jpg", today)      # W12: a P row from no parchi of those days
slip("Kanhaiyalal Unread", yday)                         # W17: the film not read yet -- wait
pic("S1054WALK_K", "kanhaiyalal unread.jpg", yday)
slip("Rukmanibai Todayonly", today)                      # W18: the picture's day not over -- wait
pic("S1054WALK_L", "rukmanibai todayonly.jpg", today); film("S1054WALK_L")
slip("Phoolwatiji Groupcase", yday)                      # W19 (MUST 1): a sister picture with a number -- the group never by itself
pic("S1054WALK_M", "phoolwatiji groupcase.jpg", yday); film("S1054WALK_M")
pic("S1054WALK_N", "phoolwatiji groupcase 55.jpg", yday); film("S1054WALK_N")
slip("Gendalal Registered", yday)                        # W20: a registered patient of that name -- never by itself
con.execute("INSERT INTO patient_ref(clinic_id, name) VALUES (?, ?)", ("8" * 7, "Gendalal Registered"))
pic("S1054WALK_P", "gendalal registered.jpg", yday); film("S1054WALK_P")
slip("Tulsidevi Filmid", yday)                           # W21: the film prints a known patient's ID -- never by itself
con.execute("INSERT INTO patient_ref(clinic_id, name) VALUES (?, ?)", ("7" * 6, "Someone Elsewalk"))
pic("S1054WALK_Q", "tulsidevi filmid.jpg", yday); film("S1054WALK_Q", ["7" * 6])
con.commit()

n = C.s787_auto(con)
a = ans("xf:S1054WALK_A") or {}
p = ans("pg:S1054WALK_A") or {}
chk("W01 the certain case closes itself: not in Docterz + 'slip made -- parchi N', by system S1054",
    a.get("answer") == "no_docterz" and ("parchi %s" % a_no) in (a.get("note") or "") and p.get("answer") == "explained"
    and ("parchi %s" % a_no) in (p.get("note") or "") and "S1054" in (a.get("answered_by") or ""), (a, p, n))
staff = {r["src_id"] for r in C._parked(con)}
strip = {r["src_id"] for g in C._unplaced(con, R._answers(con)) for r in g}
gap = {i["sid"] for i in C.pgap_items(con)}
chk("W02 it leaves Check karein, the date strip's 'dikkat' and the owner's 'Not in Docterz' list", not ({"S1054WALK_A"} & (staff | strip | gap)),
    (sorted(staff & {"S1054WALK_A"}), sorted(strip & {"S1054WALK_A"}), sorted(gap & {"S1054WALK_A"})))
chk("W03 a number in the picture's name: never by itself (F-1909)", ans("xf:S1054WALK_D") is None)
chk("W04 two no-ID parchis of the name: never by itself", ans("xf:S1054WALK_B") is None)
c5 = ans("xf:S1054WALK_C") or {}
chk("W05 an ID patient of that day with a name like it: never by S1054 (the earlier rules decide, as before)",
    "S1054" not in (c5.get("answered_by") or "") and ans("pg:S1054WALK_C") is None, c5)
chk("W06 a child's name: never by itself", ans("xf:S1054WALK_E") is None)
chk("W07 a parchi after the picture's day: never by itself", ans("xf:S1054WALK_F") is None)
g = ans("pg:S1054WALK_G") or {}
g0 = ans("xf:S1054WALK_G") or {}
chk("W15 marked 'not in Docterz' by a person, no tap: closed on its parchi, the person's answer kept", g.get("answer") == "explained"
    and "parchi" in (g.get("note") or "") and g0.get("answered_by") == "walkperson", (g, g0))
chk("W17 the film not read yet: never by itself (it waits)", ans("xf:S1054WALK_K") is None)
chk("W18 the picture's day not over: never by itself (it waits)", ans("xf:S1054WALK_L") is None)
chk("W19 a sister picture with a number: the group never by itself", ans("xf:S1054WALK_M") is None and ans("xf:S1054WALK_N") is None)
chk("W20 a registered patient of that name: never by S1054", "S1054" not in ((ans("xf:S1054WALK_P") or {}).get("answered_by") or "")
    and ans("pg:S1054WALK_P") is None)
chk("W21 the film prints a known patient's ID: never by S1054", "S1054" not in ((ans("xf:S1054WALK_Q") or {}).get("answered_by") or "")
    and ans("pg:S1054WALK_Q") is None)

row = next(r for r in C._parked(con) if r["src_id"] == "S1054WALK_B")
pl = C.pick_list(con, row, {})
tops = [x for x in pl if x.get("slip") and x.get("top")]
chk("W08 not certain: the card lists both no-ID parchis on top, 'Parchi N · ID nahi', id P<slip id>",
    len(tops) == 2 and all(x["top"] and x["id"].startswith("P") and "ID nahi" in x["slip"] and "Naam milta hai" in x["tag"] for x in tops)
    and pl[0].get("slip") and pl[1].get("slip"), [(x.get("id", "")[:1], x.get("top")) for x in pl[:3]])
far = next((x for x in pl if x.get("slip")), None) or {"id": "P0"}
code, d = C.answer(con, {"user": "walk"}, {"key": "xf:S1054WALK_B", "a": "id_fixed", "new_id": far["id"], "check": 1})
chk("W09 the tap's check names the parchi and writes nothing", code == 200 and d.get("check") and "ID nahi" in d.get("slip", "")
    and ans("xf:S1054WALK_B") is None, (code, d))
code, d = C.answer(con, {"user": "walk"}, {"key": "xf:S1054WALK_B", "a": "id_fixed", "new_id": far["id"]})
b = ans("xf:S1054WALK_B") or {}
chk("W10 'Haan, daalein' links it, by the person", code == 200 and b.get("answer") == "no_docterz" and b.get("answered_by") == "walk"
    and (ans("pg:S1054WALK_B") or {}).get("answer") == "explained", (code, d, b))
code, d = C.answer(con, {"user": "walk"}, {"key": "xf:S1054WALK_B", "a": "id_fixed", "new_id": far["id"]})
chk("W11 a second tap: already done, nothing new", code == 409, (code, d))
code, d = C.answer(con, {"user": "walk"}, {"key": "xf:S1054WALK_J", "a": "id_fixed", "new_id": "P%d" % (A + 999999)})
chk("W12 a 'P' row that is no parchi of those days: refused, nothing written, never taken as a clinic ID",
    code == 400 and ans("xf:S1054WALK_J") is None and ans("pg:S1054WALK_J") is None, (code, d))
code, d = C.answer(con, {"user": "walk"}, {"key": "xf:S1054WALK_H", "a": "not_xray"})
chk("W13 every other answer as before ('Yeh X-ray nahi hai')", code == 200 and (ans("xf:S1054WALK_H") or {}).get("answer") == "not_xray", (code, d))
chk("W14 the cards read 'Parchi N · ID nahi' (staff and owner pages)",
    C.STAFF_PAGE.count("p.slip?esc(p.slip)") == 1 and C.STAFF_PAGE.count("CF.slip?esc(CF.slip)") == 1 and
    C.STAFF_PAGE.count("nox:p.nox,slip:p.slip}") == 1 and C.OWNER_PAGE.count("p.slip?esc(p.slip)") == 1 and
    C.OWNER_PAGE.count("CF.slip?esc(CF.slip)") == 1)
pic("S1054WALK_A2", "zorawar qwertyji.jpg", yday); film("S1054WALK_A2")   # W22: a later photo of a parchi already linked
con.commit()
n2 = C.s787_auto(con)
chk("W22 a later photo for a parchi that already holds one: never by itself (a person decides)", ans("xf:S1054WALK_A2") is None)
chk("W16 a second plan changes nothing already settled", n2 == 0 and ans("xf:S1054WALK_D") is None, n2)
con.close()
os.remove(work)
print("RESULT %d/%d %s" % (sum(res), len(res), "GREEN" if all(res) else "RED"))
