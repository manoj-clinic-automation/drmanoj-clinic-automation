"""walk_s1035.py -- S1035_XRAY_BACKLOG (S584, 01-Dec-2026). The real finance modules (argv[1]) on a COPY of the database (argv[2]);
the kit's s1035_backlog.py (argv[3]) applied and undone on that copy; audit file in argv[4]. Counts only -- no patient name, number
or ID printed. Last line: RESULT n/m GREEN|RED. The control (the live records.py / slip_log.py, before S1035) goes red at X01."""
import json, os, sys, sqlite3, importlib.util
FIN, DBP, TOOL, TMP = sys.argv[1:5]
os.makedirs(TMP, exist_ok=True)
NOW = os.environ.get("S1035_WALK_NOW", "2026-12-01 10:00:00")
os.environ.update(RECORDS_NOW=NOW, SLIP_NOW=NOW, FINANCE_DB=DBP, FINANCE_DIR=FIN, S1035_AUDIT=os.path.join(TMP, "audit.json"))
sys.path.insert(0, FIN)
import records as R                                      # noqa: E402
import slip_log as L                                     # noqa: E402
sp = importlib.util.spec_from_file_location("s1035_backlog", TOOL); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
CUT = B.CUT
ok = bad = 0


def t(name, cond, why=""):
    global ok, bad
    if cond:
        ok += 1; print("ok   %s" % name)
    else:
        bad += 1; print("FAIL %s %s" % (name, why))


con = sqlite3.connect(DBP); con.row_factory = sqlite3.Row
R.ensure(con)
con.execute("DELETE FROM record_setting WHERE key='xray_chase_from'"); con.commit()
U_REC, U_SHV, U_DOC = {"user": "reception", "roles": ["maker"]}, {"user": "shavez", "roles": ["maker"]}, {"user": "manoj", "roles": ["checker"]}


def look():
    ck = R.check_items(con)
    xm = [i for i in ck if i.get("kind") == "xray_missing"]
    f = lambda u: [i for i in R._floor_items(con, u, ck) if i.get("kind") == "xray_missing"]
    pend = L.xray_pending(con)
    return dict(keys=sorted(i["key"] for i in ck), xm=xm, doc=f(U_DOC), shv=f(U_SHV), rec=f(U_REC), pend=pend,
                pend_keys=sorted(o["key"] for o in pend))


b0 = look()
old0 = [i for i in b0["xm"] if i["day"] < CUT]
new0 = [i for i in b0["xm"] if i["day"] >= CUT]
pold0 = [o for o in b0["pend"] if o["day"] < CUT]
print("     before: X-ray missing %d (before the cut-off %d) . Report baaki %d (before %d) . Shavez %d" % (
    len(b0["xm"]), len(old0), len(b0["pend"]), len(pold0), len(b0["shv"])))
t("X00 the copy has X-rays with no photo before the cut-off (something to close)", len(old0) > 0 and len(pold0) > 0, "%d %d" % (len(old0), len(pold0)))
rc = B.main(["--apply"])
a1 = look()
t("X01 applied: no X-ray with no photo before the cut-off on any list (Check karein, the doctors, Report baaki)", hasattr(R, "s1035_chase_from")
  and rc == 0 and not [i for i in a1["xm"] if i["day"] < CUT] and not [i for i in a1["doc"] if i["day"] < CUT]
  and not [o for o in a1["pend"] if o["day"] < CUT], "rc %s" % rc)
t("X02 from the cut-off: the same items as before, nothing else changed", sorted(i["key"] for i in a1["xm"]) == sorted(i["key"] for i in new0)
  and set(a1["keys"]) == set(b0["keys"]) - {i["key"] for i in old0}
  and a1["pend_keys"] == sorted(o["key"] for o in b0["pend"] if o["day"] >= CUT))
t("X03 Shavez: every X-ray with no photo from the cut-off, whatever its age", sorted(i["key"] for i in a1["shv"]) == sorted(i["key"] for i in a1["xm"])
  and len(a1["shv"]) >= len([i for i in b0["shv"] if i["day"] >= CUT]), "%d %d" % (len(a1["shv"]), len(a1["xm"])))
older30 = [i for i in a1["shv"] if R._age(i["day"]) > 30]
print("     Shavez now: %d (older than 30 days: %d)" % (len(a1["shv"]), len(older30)))
t("X04 reception still has no X-ray-missing item on Check karein", not a1["rec"])
au = json.load(open(os.environ["S1035_AUDIT"]))
t("X05 the audit file: every key closed, the value before (absent), the sweep's count", sorted(au.get("closed_keys", [])) == sorted(i["key"] for i in old0)
  and au.get("setting_before") is None and au.get("value") == CUT and "sweep_free_photos" in au)
t("X06 applied twice: 'already applied', nothing changed", B.main(["--apply"]) == 0 and look()["keys"] == a1["keys"])
rc = B.main(["--undo"])
u1 = look()
t("X07 undone: every list exactly as before", rc == 0 and u1["keys"] == b0["keys"] and u1["pend_keys"] == b0["pend_keys"]
  and sorted(i["key"] for i in u1["shv"]) == sorted(i["key"] for i in b0["shv"])
  and con.execute("SELECT COUNT(*) FROM record_setting WHERE key='xray_chase_from'").fetchone()[0] == 0)
con.execute("INSERT INTO record_setting(key, value, set_at) VALUES ('xray_chase_from','not-a-day','x')"); con.commit()
t("X08 a setting that is not a day: lists as before", look()["keys"] == b0["keys"])
con.execute("DELETE FROM record_setting WHERE key='xray_chase_from'"); con.commit()
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
