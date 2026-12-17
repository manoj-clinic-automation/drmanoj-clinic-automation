#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
publish_agent.py -- S1435 (17-Dec-2026).  The owner publishes from his phone.

He types `publish` on the clinic server (Termius).  This small job, on manojz, asks the server every 20 seconds whether he did.  When he did, it
runs HIS publish, unchanged:
    D:\\dr-manoj-git\\drmanoj-clinic-automation\\PUBLISH_ALL.bat
and tells the server how it ended.  It starts nothing by itself, takes no other order, and runs no other program.  The double-click still works.

Started every minute by the Windows task "ClinicPublishFromPhone"; each run looks for just under a minute, without a window.
OFF: a file PUBLISH_OFF.txt (or ALL_OFF.txt) in D:\\Downloads\\margsync\\_off\\
LOG: publish_agent.log beside this file.  The key is read from its file and never printed, logged or sent anywhere but the clinic server.

    python -B publish_agent.py            one round (what the task runs)
    python -B publish_agent.py --check    is the server's door there?  publishes nothing
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
E = os.environ.get
BAT = E("S1435_BAT", r"D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat")
TOKEN_FILE = E("S1435_TOKEN", r"D:\Downloads\margsync\SendToClinic\token.txt")
OFF_DIR = E("S1435_OFF", r"D:\Downloads\margsync\_off")
URL = E("S1435_URL", "https://followup.dr-manoj.in/finance/api/marg-file")
LOG = os.path.join(HERE, "publish_agent.log")
LOCK = os.path.join(HERE, "publish_agent.lock")
ROUND_S = int(E("S1435_ROUND_S", "55"))
EVERY_S = int(E("S1435_EVERY_S", "20"))
LIMIT_S = int(E("S1435_LIMIT_S", "600"))                          # a publish that takes longer is stopped and said to have failed
DONE_WORDS = "PUBLISHED AND VERIFIED"


def log(msg):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 400000:
            os.replace(LOG, LOG + ".old")
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write("%s  %s\n" % (dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg))
    except OSError:
        pass


def is_off():
    return any(os.path.exists(os.path.join(OFF_DIR, f)) for f in ("ALL_OFF.txt", "PUBLISH_OFF.txt"))


def token():
    try:
        with open(TOKEN_FILE, encoding="utf-8-sig", errors="replace") as fh:
            for ln in fh:
                if ln.strip():
                    return ln.strip()
    except OSError:
        pass
    return ""


def call(tok, body=None, timeout=15):
    """-> (http code, dict).  Never raises."""
    req = urllib.request.Request(URL, data=None if body is None else json.dumps(body).encode("utf-8"))
    req.add_header("X-Finance-Marg", tok)
    req.add_header("X-Publish-Agent", "MANOJZ")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code, raw = r.getcode(), r.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, b""
    except Exception:                                             # noqa: BLE001 -- offline: the next round asks again
        return 0, {}
    try:
        d = json.loads(raw.decode("utf-8"))
        return code, d if isinstance(d, dict) else {}
    except ValueError:
        return code, {}


def clean(text):
    """What goes to the phone: the end of the publish's own words; a long number keeps its last four digits only."""
    text = "\n".join(x.rstrip() for x in text.replace("\r", "").split("\n") if x.strip())
    text = re.sub(r"(?<![0-9A-Za-z])(?!20\d\d-\d\d-\d\d)\+?\d[\d -]{8,}\d(?![0-9A-Za-z])",
                  lambda m: "****" + re.sub(r"\D", "", m.group(0))[-4:] if len(re.sub(r"\D", "", m.group(0))) >= 10 else m.group(0), text)
    return text[-3500:]


def run_publish():
    """-> (ok, head, text).  PUBLISH_ALL.bat exactly as a double-click runs it; its `pause` lines get an empty keyboard and pass."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")   # a sign-in box nobody sees would hang it: it fails and says so
    cmd = [BAT] if os.name != "nt" else ["cmd", "/d", "/c", BAT]
    flags = 0x08000000 if os.name == "nt" else 0                  # CREATE_NO_WINDOW
    out = os.path.join(HERE, "publish_last_output.txt")
    try:
        with open(out, "wb") as fh:
            p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT, cwd=os.path.dirname(BAT), env=env,
                                 creationflags=flags)
            try:
                p.wait(timeout=LIMIT_S)
            except subprocess.TimeoutExpired:
                if os.name == "nt":
                    subprocess.call(["taskkill", "/f", "/t", "/pid", str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    creationflags=flags)
                else:
                    p.kill()
                p.wait()
                return False, "", "The publish did not finish in %d minutes and was stopped." % (LIMIT_S // 60)
        with open(out, "rb") as fh:
            text = fh.read().decode("utf-8", "replace")
    except OSError as e:
        return False, "", "PUBLISH_ALL.bat could not be started on the PC: %s" % e.__class__.__name__
    m = re.search(r"%s - origin HEAD = ([0-9a-f]{7,40})" % DONE_WORDS, text)
    return bool(m), m.group(1) if m else "", clean(text)


def one_at_a_time():
    """An open handle on a lock file: a second run while a publish is on goes home.  The system lets go of it if this job dies."""
    fh = open(LOCK, "a+")
    try:
        if os.name == "nt":
            import msvcrt                                         # noqa: PLC0415
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl                                          # noqa: PLC0415
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return fh


def serve(tok, pid):
    code, d = call(tok, {"id": pid, "phase": "claim"})
    if code != 200 or d.get("status") != "CLAIMED":
        log("ask %s: not claimed (%s %s) -- nothing run" % (pid[:8], code, d.get("status") or ""))
        return
    log("ask %s: claimed; PUBLISH_ALL.bat started" % pid[:8])
    ok, head, text = run_publish()
    log("ask %s: %s %s" % (pid[:8], "published" if ok else "NOT published", head))
    for wait in (0, 3, 10, 20, 30):                               # the ending matters: he is waiting for it
        time.sleep(wait)
        code, d = call(tok, {"id": pid, "phase": "done", "ok": ok, "head": head, "text": text})
        if code in (200, 409):
            return
    log("ask %s: the ending could not be told to the server (%s)" % (pid[:8], code))


def main(argv):
    if "--check" in argv:
        tok = token()
        if not tok:
            print("NO KEY: %s is missing or empty." % TOKEN_FILE)
            return 1
        code, d = call(tok)
        if code == 200 and d.get("status") in ("NONE", "ASKED"):
            print("THE SERVER ANSWERS: ready.")
            return 0
        print("THE SERVER'S SIDE IS NOT THERE YET (%s). It comes with the server line; nothing more to do on this PC." % (code or "no connection"))
        return 0 if code == 200 else 1
    if is_off():
        return 0
    lk = one_at_a_time()
    if lk is None:
        return 0
    tok = token()
    if not tok:
        log("no key in %s" % TOKEN_FILE)
        return 1
    end = time.time() + ROUND_S
    said = False
    while True:
        code, d = call(tok)
        if code == 200 and d.get("status") == "ASKED" and d.get("id") and not is_off():
            serve(tok, str(d["id"]))
            return 0
        if code == 401 and not said:
            said = True
            log("the server refused the key (401)")
        if time.time() + EVERY_S > end:
            return 0
        time.sleep(EVERY_S)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
