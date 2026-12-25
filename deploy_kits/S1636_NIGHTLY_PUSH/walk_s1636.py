#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1636.py -- the walk of kit S1636_NIGHTLY_PUSH (the parent, S779, 25-Dec-2026). Made-up reports, a made-up token, a loopback
server and a temporary database: nothing of the box or of his PC is read or written, the real server is never asked.

  python3 walk_s1636.py <folder holding doctor_core.py> <folder holding nightly_push.py> <folder holding pipeline_status.py + marg_gate.py>

Proves the PC half (the push goes through pipeline_status.py's own post() with the local token only, as source 'manojz-nightly'; no
token, a dead server, the off switch -- each said, exit 0, the token never printed) and the server half (check 'nightly': not judged
before 09:00 or before NIGHT_FROM; a missed night S2 while the PC posts, S3 while it is asleep; a red or missing core report S2, a
missing other one S3, a report not renewed S2, WARN nothing; run_all opens and closes; Blind without the table; its card name). On the
LIVE doctor_core.py the server part goes red."""
import contextlib
import datetime as dt
import http.server
import importlib.util
import io
import json
import os
import sqlite3
import sys
import tempfile
import threading

_A = (sys.argv[1:4] + ["-"] * 3)[:3]
DC_DIR, PC_DIR, MP_DIR = (os.path.abspath(x) if x != "-" else "-" for x in _A)     # '-' for the PC folders: the server half alone (the installer)
TMP = tempfile.mkdtemp(prefix="walk_s1636_")
DBP = os.path.join(TMP, "finance.db")
os.environ.update(DOCTOR_DB=DBP)
PASS, TOTAL = [0], [0]


def ck(label, ok, more=""):
    TOTAL[0] += 1
    PASS[0] += 1 if ok else 0
    print("  %s %s %s" % ("ok  " if ok else "FAIL", label, "" if ok else more))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ the PC half
body = {"source": "manojz-nightly", "reporter": "S1636.1", "reports": {
    "REBUILD_REPORT": {"missing": False, "when": "2026-12-26 03:12:01", "verdict": "REBUILT", "age_h": 0.1},
    "MAINTENANCE_REPORT": {"missing": False, "when": "2026-12-26 03:20:00", "verdict": "WARN", "age_h": 0.1},
    "CANON_SUMS": {"missing": False, "when": "2026-12-26 03:40:00", "verdict": "FAIL -- 2 not ok", "age_h": 0.1},
    "UNREAD_LISTS": {"missing": True}, "PC_STATE_BACKUP": {"missing": True}}}     # what the PC half sends from the made-up reports
if PC_DIR == "-" or MP_DIR == "-":
    print("THE PC HALF -- not walked here (the server half alone)")
else:
  print("THE PC HALF")
  os.environ["S1636_MARGPULL"] = MP_DIR
  NP = load(os.path.join(PC_DIR, "nightly_push.py"), "nightly_push_w")
  tools = os.path.join(TMP, "tools")
  os.makedirs(tools)
  for n, txt in (("REBUILD_REPORT_LATEST.txt", "when       : 2026-12-26 03:12:01\nVERDICT    : REBUILT\n"),
                 ("MAINTENANCE_REPORT_LATEST.txt", "when       : 2026-12-26 03:20:00\nVERDICT    : WARN\n"),
                 ("CANON_SUMS_LATEST.txt", "when       : 2026-12-26 03:40:00\nVERDICT    : FAIL -- 2 not ok\n")):
      with open(os.path.join(tools, n), "w") as fh:
          fh.write(txt)
  TOKEN = "-".join(["walk", "s1636", os.urandom(8).hex()])
  tokf = os.path.join(TMP, "token.txt")
  with open(tokf, "w") as fh:
      fh.write(TOKEN + "\n")
  GOT = []


  class H(http.server.BaseHTTPRequestHandler):
      def do_POST(self):
          b = self.rfile.read(int(self.headers.get("Content-Length") or 0))
          GOT.append((self.path, self.headers.get("X-Finance-Marg"), b))
          self.send_response(200)
          self.send_header("Content-Type", "application/json")
          self.end_headers()
          self.wfile.write(b'{"ok":true}')

      def log_message(self, *a):
          pass


  srv = http.server.HTTPServer(("127.0.0.1", 0), H)
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  url = "http://127.0.0.1:%d/finance/api/pipeline-status" % srv.server_port
  payload = NP.gather(tools, 2, "")
  words = NP.send(payload, url=url, token_file=tokf)
  ck("P01 sent through pipeline_status.post() to the pipeline-status address", words == "sent: HTTP 200" and GOT and GOT[0][0] == "/finance/api/pipeline-status", words)
  body = json.loads(GOT[0][2]) if GOT else {}
  ck("P02 the scoped token in X-Finance-Marg, read from the local file", GOT and GOT[0][1] == TOKEN)
  ck("P03 source manojz-nightly; five reports; FAIL, WARN, missing as read", body.get("source") == "manojz-nightly" and len(body.get("reports") or {}) == 5
     and body["reports"]["CANON_SUMS"]["verdict"].startswith("FAIL") and body["reports"]["UNREAD_LISTS"]["missing"] is True)
  ck("P04 the token is not in the words said", TOKEN not in words)
  ck("P05 no token in the local file: said, nothing sent", NP.send(payload, url=url, token_file=os.path.join(TMP, "none.txt")).startswith("no token") and len(GOT) == 1)
  buf = io.StringIO()
  dead = "http://127.0.0.1:9/finance/api/pipeline-status"
  import pipeline_status as PS                                         # the copy the walk was given (sys.path set by send())
  real_url = PS.DEF_URL
  PS.DEF_URL, keep = dead, PS.DEF_TOKEN
  PS.DEF_TOKEN = tokf
  with contextlib.redirect_stdout(buf):
      rc = NP.main(["--tools", tools, "--rc", "2", "--phase", ""])
  line = open(os.path.join(tools, "NIGHTLY_PUSH_LATEST.txt")).read()
  ck("P06 a dead server: 'not sent', exit 0, the line written, no token in it", rc == 0 and "not sent" in line and TOKEN not in line + buf.getvalue(), line)
  os.makedirs(os.path.join(tools, "_off"))
  open(os.path.join(tools, "_off", "S1636_PUSH_OFF"), "w").close()
  with contextlib.redirect_stdout(buf):
      rc = NP.main(["--tools", tools, "--rc", "x"])
  ck("P07 the off switch: said, nothing sent, exit 0", rc == 0 and "off" in open(os.path.join(tools, "NIGHTLY_PUSH_LATEST.txt")).read() and len(GOT) == 1)
  os.remove(os.path.join(tools, "_off", "S1636_PUSH_OFF"))
  PS.DEF_URL, PS.DEF_TOKEN = real_url, keep
  ck("P08 the real address is the clinic's own pipeline-status door", real_url.endswith("/finance/api/pipeline-status") and real_url.startswith("https://"))
  with contextlib.redirect_stdout(io.StringIO()):
      st_ok = NP.selftest() == 0
  ck("P09 its own self-test passes", st_ok)
  srv.shutdown()

# ------------------------------------------------------------------ the server half
print("THE SERVER HALF")
DC = load(os.path.join(DC_DIR, "doctor_core.py"), "doctor_core_w")
has = hasattr(DC, "check_nightly")
ck("S00 doctor_core has the check 'nightly' and runs it with the database", has and ("nightly", DC.check_nightly) in DC.CHECKS and "nightly" in DC.WITH_CON
   if has else False)
if not has:
    print("  (the rest of the server half needs check_nightly -- counted as red)")
    TOTAL[0] += 15
else:
    con = sqlite3.connect(DBP)
    con.execute("CREATE TABLE pipeline_status (id INTEGER PRIMARY KEY, received_at TEXT NOT NULL, source TEXT NOT NULL, payload_json TEXT NOT NULL)")

    def put(src, at, p=None):
        con.execute("INSERT INTO pipeline_status (received_at, source, payload_json) VALUES (?,?,?)", (at, src, json.dumps(p or {"source": src})))

    def good(**over):
        r = {k: {"missing": False, "when": "2026-12-26 03:20:00", "verdict": "OK", "age_h": 0.3} for k in
             ("REBUILD_REPORT", "MAINTENANCE_REPORT", "CANON_SUMS", "UNREAD_LISTS", "PC_STATE_BACKUP")}
        r.update(over)
        return {"source": "manojz-nightly", "reporter": "S1636.1", "reports": r}

    def T(s):
        return dt.datetime.fromisoformat(s)

    def keys(items):
        return {i["key"]: i["severity"] for i in items}

    def clear():
        con.execute("DELETE FROM pipeline_status")

    put("manojz", "2026-12-26T09:25:00")
    it, _ = DC.check_nightly(con, T("2026-12-26 08:59:00"))
    ck("S01 before 09:00 on the first day (and before NIGHT_FROM): no night judged", keys(it) == {}, keys(it))
    it, _ = DC.check_nightly(con, T("2026-12-26 09:30:00"))
    ck("S02 09:30, no push since 03:00, the PC posting: S2 'night'", keys(it) == {"night": "S2"} and "is on" in it[0]["evidence"], it)
    clear()
    put("manojz", "2026-12-26T01:00:00")
    it, _ = DC.check_nightly(con, T("2026-12-26 09:30:00"))
    ck("S03 the PC not posting since 01:00: S3 'night', said as asleep", keys(it) == {"night": "S3"} and "asleep" in it[0]["what"], it)
    put("manojz-nightly", "2026-12-26T03:15:00", good())
    put("manojz", "2026-12-26T09:25:00")
    it, src = DC.check_nightly(con, T("2026-12-26 09:30:00"))
    ck("S04 tonight's push, all OK: nothing; its time is the source", keys(it) == {} and src == "2026-12-26 03:15:00", (it, src))
    it, _ = DC.check_nightly(con, T("2026-12-27 08:00:00"))
    ck("S05 next day 08:00: last night not judged yet (due 03:00 of the day before)", keys(it) == {}, it)
    it, _ = DC.check_nightly(con, T("2026-12-27 09:05:00"))
    ck("S06 next day 09:05 with no new push: the night is missed", "night" in keys(it), it)
    put("manojz-nightly", "2026-12-27T03:14:00", good(CANON_SUMS={"missing": False, "when": "2026-12-27 03:40", "verdict": "FAIL -- 2 not ok 1234567", "age_h": 0.2},
                                                    MAINTENANCE_REPORT={"missing": False, "when": "x", "verdict": "WARN", "age_h": 0.5}))
    it, _ = DC.check_nightly(con, T("2026-12-27 09:05:00"))
    ck("S07 a FAIL core report: S2; WARN: nothing; no long number in the evidence", keys(it) == {"report CANON_SUMS": "S2"} and "1234567" not in it[0]["evidence"], it)
    put("manojz-nightly", "2026-12-27T03:20:00", good(MAINTENANCE_REPORT={"missing": True}, UNREAD_LISTS={"missing": True},
                                                    REBUILD_REPORT={"missing": False, "when": "2026-12-25 03:22", "verdict": "REBUILT", "age_h": 48.0},
                                                    PC_STATE_BACKUP={"missing": False, "when": "", "verdict": "(no VERDICT line)", "age_h": 1}))
    it, _ = DC.check_nightly(con, T("2026-12-27 09:05:00"))
    ck("S08 missing core S2 . missing other S3 . not renewed S2 . no VERDICT line S2",
       keys(it) == {"report MAINTENANCE_REPORT": "S2", "report UNREAD_LISTS": "S3", "report REBUILD_REPORT": "S2", "report PC_STATE_BACKUP": "S2"}, keys(it))
    clear()
    DC.ensure(con)
    put("manojz", "2026-12-27T09:00:00")
    os.environ["DOCTOR_NOW"] = "2026-12-27 09:10:00"
    DC.run_all(con, DC.now(), only=("nightly",))
    o = con.execute("SELECT key, severity, state FROM clinic_finding WHERE \"check\"='nightly'").fetchall()
    ck("S09 through run_all: one open S2 'night'", o == [("night", "S2", "open")], o)
    put("manojz-nightly", "2026-12-27T09:12:00", good())
    os.environ["DOCTOR_NOW"] = "2026-12-27 09:15:00"
    DC.run_all(con, DC.now(), only=("nightly",))
    o = con.execute("SELECT key, state FROM clinic_finding WHERE \"check\"='nightly'").fetchall()
    ck("S10 the catch-up run's push closes it (fixed, cleared by itself)", o == [("night", "fixed")], o)
    ck("S11 the check's own row says it ran", con.execute("SELECT ok FROM clinic_check WHERE \"check\"='nightly'").fetchone() == (1,))
    c2 = sqlite3.connect(os.path.join(TMP, "empty.db"))
    try:
        DC.check_nightly(c2, T("2026-12-27 09:15:00"))
        ok = False
    except DC.Blind:
        ok = True
    ck("S12 no pipeline_status table: the check is blind, never 'all clear'", ok)
    put("manojz-nightly", "2026-12-27T09:20:00", None)
    con.execute("UPDATE pipeline_status SET payload_json='{not json' WHERE id=(SELECT MAX(id) FROM pipeline_status)")
    try:
        DC.check_nightly(con, T("2026-12-27 09:25:00"))
        ok = False
    except DC.Blind:
        ok = True
    ck("S13 a push that cannot be read: blind", ok)
    ck("S14 the card names it", "nightly:'Your PC\\u2019s nightly'" in DC.JS)
    # the round trip: what the PC half sent is judged by the server half
    clear()
    put("manojz", "2026-12-26T09:25:00")
    put("manojz-nightly", "2026-12-26T03:15:00", body)
    it, _ = DC.check_nightly(con, T("2026-12-26 09:30:00"))
    ck("S15 the round trip: the walk's own push (CANON FAIL, two missing) judged", keys(it) == {"report CANON_SUMS": "S2", "report UNREAD_LISTS": "S3",
                                                                                                "report PC_STATE_BACKUP": "S3"}, keys(it))
    con.close()
print("RESULT walk_s1636 %d/%d" % (PASS[0], TOTAL[0]))
sys.exit(0 if PASS[0] == TOTAL[0] else 1)
