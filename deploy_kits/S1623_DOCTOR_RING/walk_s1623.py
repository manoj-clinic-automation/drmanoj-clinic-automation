#!/usr/bin/env python3
"""walk_s1623.py -- S1623_DOCTOR_RING's walk on a made-up root (never the server, never his phone: the senders are stand-ins). Usage:
walk_s1623.py <dir holding the finance files to walk>. Proves: an open S1 rings ONCE, all in one message; S2 / S3 never ring; a
promotion to S1 and a thing that comes back ring again; the quiet hours wait for 06:30; a message nobody took leaves nothing marked and is
tried again; the phone first, ntfy only when no device took it; the off switch; an older table gains its column; no long number in a
message; the error watch keeps its own ping quiet while the doctor rings (and pings as before when the ring is off or the doctor is not
there). Prints PASS/FAIL lines and RESULT S1623 n/m. The control: the live files go red."""
import json
import os
import shutil
import sqlite3
import sys
import tempfile

D = os.path.abspath(sys.argv[1])
W = tempfile.mkdtemp(prefix="walk1623_")
N, OK = [0], [0]


def t(name, cond, why=""):
    N[0] += 1
    OK[0] += 1 if cond else 0
    print("%s %02d %s%s" % ("PASS" if cond else "FAIL", N[0], name, "" if cond else ("  -- " + str(why)[:220])))


def fin():
    print("RESULT S1623 %d/%d" % (OK[0], N[0]))
    shutil.rmtree(W, ignore_errors=True)
    sys.exit(0)


DB = os.path.join(W, "finance.db")
os.environ.update(DOCTOR_DB=DB, DOCTOR_RING_OFF=os.path.join(W, "RING_OFF"), TZ="Asia/Kolkata")
c0 = sqlite3.connect(DB)                                             # an S1621-shaped table, before this kit: no rung_at
c0.executescript("CREATE TABLE clinic_finding (id INTEGER PRIMARY KEY, \"check\" TEXT NOT NULL, key TEXT NOT NULL, first_seen TEXT NOT NULL, "
                 "last_seen TEXT NOT NULL, count INTEGER NOT NULL DEFAULT 1, severity TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'open', evidence TEXT NOT NULL DEFAULT '', "
                 "kit TEXT NOT NULL DEFAULT '', project TEXT NOT NULL DEFAULT 'parent', what TEXT NOT NULL DEFAULT '', need TEXT NOT NULL DEFAULT '', "
                 "note TEXT NOT NULL DEFAULT '', closed_at TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT '');"
                 "INSERT INTO clinic_finding (\"check\", key, first_seen, last_seen, severity, state, what) VALUES ('errors','old','2026-12-25 10:00:00','2026-12-25 10:00:00','S3','open','old');")
c0.commit()
c0.close()
sys.path.insert(0, D)
try:
    import doctor_core as dc
except Exception as ex:                                              # noqa: BLE001
    t("doctor_core.py imports", False, ex)
    fin()
if not hasattr(dc, "ring"):
    t("doctor_core.py carries the S1 rung", False, "no ring()")
    fin()
t("doctor_core.py carries the S1 rung", True)
con = sqlite3.connect(DB)
dc.ensure(con)
t("an older table gains rung_at, its rows kept", "rung_at" in [r[1] for r in con.execute("PRAGMA table_info(clinic_finding)")] and
  con.execute("SELECT COUNT(*) FROM clinic_finding").fetchone()[0] == 1)
SENT, NT = [], []
P = {"ok": 1, "nt": True, "boom": False}


def pusher(title, body):
    if P["boom"]:
        raise OSError("no network")
    SENT.append((title, body))
    return P["ok"]


def ntfy(title, body):
    NT.append((title, body))
    return P["nt"]


def T(s):
    return dc.dt.datetime.fromisoformat(s)


def it(key, sev, what="x", ev="e"):
    return dict(key=key, severity=sev, what=what, evidence=ev, project="parent", last="2026-12-26 09:00:00")


dc.reconcile(con, "crawl", [it("POST /a", "S1", "A save sends to an address that does not exist — /a", "patient 98765" + "43210 page"),
                            it("GET /b", "S2"), it("GET /c", "S3")], T("2026-12-26 09:00:00"))
con.commit()
r = dc.ring(con, T("2026-12-26 09:01:00"), pusher, ntfy)
t("an open S1 rings once, by phone", r == "rang 1 S1 by phone" and len(SENT) == 1 and not NT, (r, len(SENT), len(NT)))
t("the message names it in plain words and links the card", "A save sends to an address" in SENT[0][1] and dc.CARD_URL in SENT[0][1] and SENT[0][0] == "Clinic doctor: 1 urgent", SENT[0])
t("no long number ever reaches the message", "98765" + "43210" not in SENT[0][1])
r = dc.ring(con, T("2026-12-26 09:16:00"), pusher, ntfy)
t("the next run does not ring it again", r == "nothing to ring" and len(SENT) == 1, r)
t("S2 and S3 never ring", all(x["rung_at"] == "" for x in dc.rows(con, "severity IN ('S2','S3')")))
dc.reconcile(con, "crawl", [it("POST /a", "S1"), it("GET /b", "S1"), it("GET /c", "S3")], T("2026-12-26 10:00:00"))
con.commit()
r = dc.ring(con, T("2026-12-26 10:01:00"), pusher, ntfy)
t("a finding promoted to S1 rings (only it)", r == "rang 1 S1 by phone" and "Clinic doctor: 1 urgent" == SENT[-1][0], r)
dc.reconcile(con, "crawl", [it("GET /b", "S1"), it("GET /c", "S3")], T("2026-12-26 11:00:00"))
dc.reconcile(con, "crawl", [it("POST /a", "S1"), it("GET /b", "S1"), it("GET /c", "S3")], T("2026-12-26 23:10:00"))
con.commit()
n = len(SENT)
r = dc.ring(con, T("2026-12-26 23:11:00"), pusher, ntfy)
t("a thing that came back in the night waits: the quiet hours", "waiting for 06:30" in r and len(SENT) == n, r)
r = dc.ring(con, T("2026-12-27 06:20:00"), pusher, ntfy)
t("... still waiting at 06:20", "waiting" in r and len(SENT) == n, r)
r = dc.ring(con, T("2026-12-27 06:37:00"), pusher, ntfy)
t("... and rings at 06:37, the same row told again", r == "rang 1 S1 by phone" and len(SENT) == n + 1, r)
dc.reconcile(con, "crawl", [it("POST /a", "S1"), it("GET /b", "S1"), it("GET /c", "S3"), it("POST /d", "S1"), it("POST /e", "S1"), it("POST /f", "S1"),
                            it("POST /g", "S1"), it("POST /h", "S1")], T("2026-12-27 08:00:00"))
con.commit()
P["ok"] = 0
r = dc.ring(con, T("2026-12-27 08:01:00"), pusher, ntfy)
t("no device took it: ntfy instead, all five in ONE message", r == "rang 5 S1 by ntfy" and len(NT) == 1 and NT[0][0] == "Clinic doctor: 5 urgent"
  and "and 1 more" in NT[0][1], (r, NT[-1] if NT else None))
dc.reconcile(con, "crawl", [it("POST /a", "S1"), it("GET /b", "S1"), it("GET /c", "S3"), it("POST /i", "S1")], T("2026-12-27 09:00:00"))
con.commit()
P["boom"], P["nt"] = True, False
r = dc.ring(con, T("2026-12-27 09:01:00"), pusher, ntfy)
t("nobody took it: nothing marked, it says so", "NOT told" in r and dc.rows(con, "key='POST /i'")[0]["rung_at"] == "", r)
P["boom"], P["ok"] = False, 1
r = dc.ring(con, T("2026-12-27 09:16:00"), pusher, ntfy)
t("... and the next run tells it", r == "rang 1 S1 by phone", r)
open(os.environ["DOCTOR_RING_OFF"], "w").close()
dc.reconcile(con, "crawl", [it("POST /j", "S1")], T("2026-12-27 10:00:00"))
con.commit()
n = len(SENT)
t("the off switch: no ring", dc.ring(con, T("2026-12-27 10:01:00"), pusher, ntfy) == "ring off" and len(SENT) == n)
os.remove(os.environ["DOCTOR_RING_OFF"])
t("the log keeps every ring", con.execute("SELECT COUNT(*) FROM clinic_finding_log WHERE act='rang'").fetchone()[0] >= 9)
t("the card still reads (rung_at in it)", dc.card(con, T("2026-12-27 10:05:00"))["ok"] and "rung_at" in dc.card(con)["open"][0])
t("the morning line still reads on a read-only connection", dc.line(sqlite3.connect("file:%s?mode=ro" % DB, uri=True)).startswith("Doctor: "))

# the error watch: its own ping stays quiet while the doctor rings
ew = os.path.join(D, "error_watch.py")
if not os.path.exists(ew):
    t("error_watch.py is in the walked folder", False)
    fin()
src = open(ew, encoding="utf-8").read()
H = os.path.join(W, "fin")
os.makedirs(os.path.join(H, "_off"))
shutil.copy(ew, H)
os.environ["ERROR_WATCH_STATE"] = os.path.join(W, "ew.json")
json.dump(dict(seen=[], causes_seen=[]), open(os.environ["ERROR_WATCH_STATE"], "w"))
sys.path.insert(0, H)
import importlib.util                                                # noqa: E402
spec = importlib.util.spec_from_file_location("ew_walk", os.path.join(H, "error_watch.py"))
ewm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ewm)
ewm.scan = lambda days: dict(rows=[dict(method="POST", page="/finance/x", status="405", count=2, last="2026-12-27 10:00:00", words="w", why="")],
                             causes_other=[], files=[], journals={})
TOLD = []


def nt(title, body):
    TOLD.append(title)
    return "ntfy sent"


st = ewm.nightly(ntfy=nt)
t("no doctor beside it: the error watch pings as before", TOLD and st["told"] == "ntfy sent", st.get("told"))
open(os.path.join(H, "doctor_core.py"), "w").write("# made-up\n")
json.dump(dict(seen=[], causes_seen=[]), open(os.environ["ERROR_WATCH_STATE"], "w"))
TOLD.clear()
st = ewm.nightly(ntfy=nt)
t("the doctor beside it: no second ping, it says why", not TOLD and "doctor rings" in st["told"] and st["new"] == 1, (TOLD, st.get("told"), st.get("new")))
open(os.path.join(H, "_off", "S1623_RING_OFF"), "w").close()
json.dump(dict(seen=[], causes_seen=[]), open(os.environ["ERROR_WATCH_STATE"], "w"))
TOLD.clear()
st = ewm.nightly(ntfy=nt)
t("the ring switched off: the error watch pings again", TOLD and st["told"] == "ntfy sent", st.get("told"))
t("error_watch.py keeps its S1616/S1618/S1620 body (one block changed)", src.count("def nightly(") == 1 and "S1618_CAUSE_READER" in src and src.count("S1623") == 3)
con.close()
fin()
