#!/usr/bin/python3
"""walk_s1550.py <new server files> <finance dir> <pc files> <database copy> -- S1550. Made-up keys and reports, a server of its own on this machine's
loopback, only on the copy. Prints counts only."""
import csv, io, json, os, sqlite3, subprocess, sys, tempfile, threading, time
NEW, FD, PC, DB = [os.path.abspath(a) for a in sys.argv[1:5]]
sys.dont_write_bytecode = True
W = tempfile.mkdtemp(); J = lambda *a: os.path.join(W, *a)
for d in ("dl", "arch", "drive", "none"): os.makedirs(J(d))
os.environ.update(CLINICAL_SEND_DOWNLOADS=J("dl"), CLINICAL_SEND_ARCHIVE=J("arch"), CLINICAL_SEND_DEST=J("drive"), CLINICAL_SEND_ALL_OFF=J("ALL_OFF"),
                  DOCTERZ_DIRECT_KEY=J("key"), RECEPTION_KEYS=J("keys.txt"), RECEPTION_JOB_DIR=J("jobs"), RECEPTION_BEAT=J("beat.json"), RECEPTION_JOB_KEYS=J("jk.txt"),
                  PHONE_DESK_DB=J("pd.db"), PHONE_REC_DB=J("pr.db"), FINANCE_DB=DB)
for p in (FD, NEW, PC): sys.path.insert(0, p)
import flask, logging
from werkzeug.serving import make_server
logging.getLogger("werkzeug").disabled = True
import reception_door as RD, docterz_pickup as DP
import docterz_clinical_send as S, docterz_direct as D
R = []
def t(n, ok): R.append(bool(ok)); print("  %s %s" % ("ok " if ok else "RED", n))
def con():
    c = sqlite3.connect(DB, timeout=20); c.row_factory = sqlite3.Row; return c
DP.subprocess = type("N", (), {"Popen": staticmethod(lambda *a, **k: None), "run": staticmethod(lambda *a, **k: type("r", (), dict(returncode=0, stdout="", stderr=""))()), "DEVNULL": -3})
app = flask.Flask("w")
import inspect
RD._db = con
app.register_blueprint(RD.bp)
srv = make_server("127.0.0.1", 0, app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
D.SERVER = "http://127.0.0.1:%d" % srv.server_port
mine, rec, stranger = (os.urandom(32) for _ in range(3))
keyf = lambda k: open(J("key"), "w").write(k.hex() + "\n")
open(J("keys.txt"), "w").write("%s  reception-pc\n%s  manojz-report (made up)\n" % (D.ed_public(rec).hex(), D.ed_public(mine).hex()))
keyf(mine)
got = []; took = DP.take
DP.take = lambda c, f, b: (got.append(dict(f)), ("consultation", "2031-01-05", 2, "current", ""))[1]
def csvb(head, *rows):
    b = io.StringIO(); w = csv.writer(b); w.writerow(head); w.writerows(rows); return b.getvalue().encode()
CONS = ["Consultation Date", "Patient UID", "Mode Of Payment", "Amount"]
def cons(day="05-01-2031", n=2, tag="x"): return csvb(CONS, *[[day, "T%s%d" % (tag, i), "Cash", "1"] for i in range(n)])
def put(name, raw, age=0):
    p = J("dl", name); open(p, "wb").write(raw); s = time.time() - age; os.utime(p, (s, s)); return p
RD.docterz = None
ident = DP.identify
DP.identify = lambda b: ("followup" if b"Appointment ID" in b else "clinical" if b"Diagnosis" in b else "consultation" if b"Mode Of Payment" in b else "unknown", "2031-01-05", 2, "")
put("old.csv", cons(tag="old"), 7200)
json.dump({"have": {}}, open(J("arch", "_server_fetch_state.json"), "w"))
st, seen, wait = D.load(), {}, {}
L = lambda now=None: D.look(st, seen, wait, now)
t("the key signs as the door checks", RD.ed_verify(D.ed_public(mine), b"m", D.ed_sign(mine, b"m")))
t("nothing to do: nothing sent, an old file is not looked at", L() == 0 and L() == 0 and not got)
p = put("consultation report (1).csv", cons(tag="a")); a = L(); b = L()
t("a new report: seen at one look, sent at the next", (a, b, len(got)) == (0, 1, 1))
t("kept as his PC's", got and got[0]["id"].startswith("manojz:") and "_manojz_" in got[0]["name"])
t("once only", L() == 0 and len(got) == 1)
put("copy.csv", cons(tag="a")); L(); L(); t("the same report saved again: not sent again", len(got) == 1)
p = J("dl", "slow.csv"); raw = cons(tag="slow"); open(p, "wb").write(raw[:20]); L(); open(p, "wb").write(raw); os.utime(p, (time.time() + 1, time.time() + 1)); n = len(got); L(); m = len(got); L()
t("a file still being written waits until it stands still", (m - n, len(got) - n) == (0, 1))
put("consultation_report_2031-01-05_reception_ab12cd.csv", cons(tag="r")); n = len(got); L(); L(); t("a file the server fetch brought is never sent back (its name)", len(got) == n)
import hashlib
x = cons(tag="f"); json.dump({"have": {hashlib.md5(x).hexdigest(): 1}}, open(J("arch", "_server_fetch_state.json"), "w")); put("f.csv", x); L(); L(); t("nor by its content", len(got) == n)
put("bank.csv", csvb(["Date", "Amount"], ["1", "2"])); put("two.csv", csvb(CONS, ["05-01-2031", "T", "Cash", "1"], ["06-01-2031", "T", "Cash", "1"])); put("e.csv", csvb(CONS)); L(); L()
t("another CSV, a report of two days, an empty one: not sent", len(got) == n)
put("fu.csv", csvb(["Appointment ID", "Mobile No", "Follow Up Date"], ["1", "x", "05-01-2031"])); put("cl.csv", csvb(list(S.NEED), ["05-01-2031", "T", "a", "b"])); L(); L()
t("a follow-up log and a clinical report go too", len(got) == n + 2)
keyf(stranger); put("s.csv", cons(tag="s")); n = len(got); L(); t0 = time.time(); L(t0); L(t0 + 5)
t("a key the server does not know: refused, tried later, not at every look", len(got) == n and list(wait.values())[0][0] == 1)
keyf(mine); L(t0 + 20); t("the key accepted: it goes at the next try", len(got) == n + 1 and not wait)
good = D.SERVER; D.SERVER = "http://127.0.0.1:9"; put("d.csv", cons(tag="d")); L(); t0 = time.time(); L(t0); t("server not reachable: kept", len(wait) == 1 and len(got) == n + 1)
S.one_pass(time.time() + 300); t("Drive takes the same file meanwhile", any("consultation_report" in f for f in os.listdir(J("drive"))))
D.SERVER = good; L(t0 + 16); t("and it goes when the server is back", len(got) == n + 2 and not wait)
D.SERVER = "http://127.0.0.1:9"; put("g.csv", cons(tag="g")); L(); t0 = time.time(); L(t0); L(t0 + D.GIVE_UP + 1); D.SERVER = good; L(t0 + D.GIVE_UP + 9999)
t("six hours without the server: left to Drive", len(got) == n + 2 and any(v["as"] == "LEFT TO DRIVE" for v in st["done"].values()))
def sig(kind, path, key, body=b"{}"):
    ts = int(time.time()); s = D.ed_sign(key, D.message(kind, ts, "", "", body))
    return app.test_client().post(path, data=body, headers={"X-Rx-Time": str(ts), "X-Rx-Sig": s.hex(), "X-Rx-Name": "", "X-Rx-Mtime": ""})
r1 = sig("heartbeat", "/finance/api/reception/heartbeat", mine).status_code; r2 = sig("jobs-next", "/finance/api/reception/jobs/next", mine).status_code
r3 = sig("heartbeat", "/finance/api/reception/heartbeat", rec).status_code; r4 = sig("jobs-next", "/finance/api/reception/jobs/next", rec).status_code
t("his PC's key: no heartbeat, no job; reception's: both as before", (r1, r2) == (401, 401) and r3 == 200 and r4 == 200)
body = cons(tag="z"); ts = int(time.time()); s_ = D.ed_sign(rec, D.message("report", ts, "a.csv", "1", body))
r = app.test_client().post("/finance/api/reception/report", data=body, headers={"X-Rx-Time": str(ts), "X-Rx-Sig": s_.hex(), "X-Rx-Name": "a.csv", "X-Rx-Mtime": "1"})
t("reception's own report: as before", r.status_code == 200 and got[-1]["id"].startswith("reception:"))
t("no name, number or key in the log or the state", not any(k in (open(D.LOG).read() if os.path.exists(D.LOG) else "") + open(D.STATE).read() for k in ("Tx", "Ta0", mine.hex(), "Cash")))
env = dict(os.environ, DOCTERZ_DIRECT_SERVER=good); P = [sys.executable, "-B", "-c", "import sys;sys.path.insert(0,%r);import docterz_direct as D;print(D.ensure())" % PC]
def ens(): return subprocess.run(P, env=env, capture_output=True, text=True).stdout.strip()
a = ens(); time.sleep(2.5); b = ens(); t("started when it is not running, once", (a, b) == ("started", "running"))
n = len(got); t0 = time.time(); put("live.csv", cons(tag="live"))
while len(got) == n and time.time() - t0 < 12: time.sleep(0.2)
t("the running watcher: sent within 8 seconds of saving", len(got) == n + 1 and time.time() - t0 < 8)
open(D.OFF, "w").write("x"); time.sleep(4); os.remove(D.OFF); lk = D.hold(); t("the off file ends it", lk is not None); lk and lk.close()
S.main(); time.sleep(2.5); lk = D.hold(); t("the pickup's own pass starts it again", lk is None); lk and lk.close()
open(D.OFF, "w").write("x"); time.sleep(3)
# the pages' words
import pc_kits as PK, evening_check as EC, docterz_door as DD
os.path.exists(J("pd.db")) and os.remove(J("pd.db"))
w0 = PK._s1550_reception()
c = sqlite3.connect(J("pd.db")); c.executescript("CREATE TABLE device(id,set_at,removed_at);INSERT INTO device VALUES('a','2026-12-22 08:01:00','')"); c.close()
c = sqlite3.connect(J("pr.db")); c.executescript("CREATE TABLE kv(k,v);INSERT INTO kv VALUES('md_seen','2026-12-22 17:20:00')"); c.close()
t("the phone's card says what the server knows, or that it knows nothing", "22-Dec 08:01" in PK._s1550_reception() and "22-Dec 17:20" in PK._s1550_reception() and "no phone is set up" in w0)
t("the card names both macros and today's steps", PK.PHONE_BY_ID["receptionmobile"]["macros"] == ["Sanjeevni Whatsapp", "Clinic phone"] and {"signin", "record", "clinicphone"} <= {k for k, _w in PK.PHONE_BY_ID["receptionmobile"]["person"]})
src = lambda f: open(os.path.join(NEW, f), encoding="utf-8").read()
t("the three pages name the road", '"your PC" if src.startswith("manojz:")' in src("docterz_door.py") and '("reception:", "manojz:")' in src("evening_check.py") and '"straight from your PC"' in src("owner_console.py"))
srv.shutdown()
import shutil; shutil.rmtree(W, ignore_errors=True)
print("WALK %d/%d" % (sum(R), len(R)))
