"""walk_s1539.py KIT_DIR PHONE_REC_DIR -- made-up logs; every number is made of pieces."""
import json, os, sqlite3, subprocess, sys, tempfile
K, P = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
R = tempfile.mkdtemp(); n = [0, 0]
def ok(b, w):
    n[0] += 1
    if not b: n[1] += 1; print("RED ", w)
A = "98" + "7650" + "4938"; B = "98" + "7650" + "1111"
for d in ("portal", "wa/call-hook/call_hook_logs", "ng", "arch"): os.makedirs(R + "/" + d)
import shutil; shutil.copy(P + "/phone_rec.py", R + "/portal")
open(R + "/ng/access.log", "w").write(
 '1.2.3.4 - - [21/Dec/2026:16:10:05 +0530] "POST /portal/console/staff/api/call HTTP/2.0" 409 77 "https://x.y/portal/console/staff?tab=calls" "Mozilla Linux Android Mobile Safari"\n'
 '1.2.3.4 - - [21/Dec/2026:10:41:00 +0000] "POST /portal/console/staff/api/call HTTP/2.0" 200 80 "https://x.y/portal/console/staff" "Mozilla Linux Android Mobile Safari"\n'
 '1.2.3.4 - - [20/Dec/2026:10:41:00 +0000] "POST /portal/console/staff/api/call HTTP/2.0" 200 80 "-" "old"\n'
 '5.6.7.8 - - [21/Dec/2026:16:09:00 +0530] "GET /portal/console/staff?x=1 HTTP/2.0" 200 9000 "-" "Mozilla Windows"\nrubbish /portal/\n')
j = R + "/j.sh"; open(j, "w").write('#!/bin/bash\necho "2026-12-21T16:11:02+05:30 h gunicorn[1]: [call_api] call ext=16 agent=Reception Mobile patient=...4938 http=200 accepted=True ref=CC1-2"\necho "2026-12-21T10:45:02+0000 h gunicorn[1]: Traceback %s"\n' % A); os.chmod(j, 0o755)
c = sqlite3.connect(R + "/portal/call_rules.db"); c.execute("CREATE TABLE calling (phone TEXT PRIMARY KEY, who TEXT, at TEXT)"); c.execute("INSERT INTO calling VALUES (?,?,?)", (A, "shivani", "2026-12-21 16:11:01")); c.commit()
ev = lambda cat, num, st: json.dumps(dict(at="2026-12-21T16:12:00+05:30", event_type="call.summary", body=dict(payload=dict(category=cat, status=st, client_ref_id="CC1", customer_number="+91" + num, legs=[dict(type="agent", result="answered", talk_duration=4)])))) + "\n"
open(R + "/wa/call-hook/call_hook_logs/2026-12-21.jsonl", "w").write(ev("obd", B, "missed") + ev("incoming", A, "missed") + ev("incoming", B, "bridged") + "not json\n")
E = dict(os.environ, ROOT=R, SPY=sys.executable, NGINX_LOGS=R + "/ng", JOURNAL_CMD=j, PHONE_REC_DB=R + "/portal/phone_rec.db", PORTAL_CALL_RULES_DB=R + "/portal/call_rules.db", RAW_DIR=R + "/wa/call-hook/call_hook_logs", WAIT_S="0.2", NAP="0.1", REC_ARCHIVE_DIR=R + "/arch", PHONE_REC_DIR=R + "/portal/pr")
I = K + "/install_S1539_CALL_TRACE.sh"
run = lambda *a: subprocess.run(["bash", I, *a], env=E, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100).stdout.decode()
ok("nothing done" in run(), "no store: nothing done")
subprocess.run([sys.executable, "-B", "-c", "import sys;sys.path.insert(0,%r);import phone_rec as Q;Q.init()" % (R + "/portal")], env=E)
c = sqlite3.connect(R + "/portal/phone_rec.db"); kv = lambda k: (c.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone() or [""])[0]
c.execute("UPDATE kv SET v='2026-12-22 00:00:00' WHERE k='start'")
c.execute("INSERT INTO leftout VALUES ('k1','2026-12-21 16:11:00')"); c.execute("INSERT INTO leftmy VALUES ('k1')"); c.execute("INSERT INTO leftout VALUES ('k2','2026-12-21 21:01:00')")
c.execute("INSERT INTO seen (key,fname,at) VALUES ('k3',?, '2026-12-21 16:20:00')", ("Call " + A + "_261221_162000.m4a",))
c.execute("INSERT INTO rec (key,at,who,num,bytes,secs,got_at,st,text,err) VALUES ('k4','2026-12-22 08:34:00','X','',1,33,'','fail','hello there','not read')"); c.commit()
o = run(); s = kv("md_note")
ok("DONE" in o and A not in o, "it ends well"); ok(kv("start") == "2026-12-21 00:00:00", "from 21-Dec")
for w, t in (("21 16:10:05 net1/phone /portal/console/staff/api/call -> 409", "a refused press"), ("21 16:11:00 net1/phone /portal/console/staff/api/call -> 200", "UTC turned to IST"), ("presses 2", "older ones out"), ("21 16 net", "a look at the page"),
             ("21 16:11:02 call ext=16 agent=Reception Mobile patient=...4938", "call-api"), ("shivani ..4938  <-- one of the three", "the mark"), ("obd call.summary missed", "an outgoing event"), ("incoming call.summary missed", "an event of one of the three"),
             ("'unread': 1", "a broken line counted"), ("21 16:11:00 a MyOperator call", "the recorder's MyOperator call"), ("21 21:01:00 left alone", "his own"), ("number ..4938 not here yet  <-- one of the three", "dialled outside"), ("at engines:", "the AI reading's fault said")):
    ok(w in s, t)
ok(A not in s and B not in s and "hello" not in s and "TRACE END" in s, "no whole number, no transcript"); ok(s.count("cannot be read") == 0, "every part read")
ok(sqlite3.connect(R + "/portal/call_rules.db").execute("SELECT COUNT(*) FROM calling").fetchone()[0] == 1, "the logs as they were")
run(); ok(kv("s1539_start") == "2026-12-22 00:00:00", "twice: the old start is not lost")
run("--undo"); ok(kv("start") == "2026-12-22 00:00:00" and kv("md_note") == "" and kv("s1539_start") == "", "undone")
shutil.rmtree(R + "/ng"); run(); ok("TRACE END" in kv("md_note"), "no web log: the rest still told")
print("WALK %s: %d checks, %d red" % ("RED" if n[1] else "GREEN", *n)); shutil.rmtree(R)
