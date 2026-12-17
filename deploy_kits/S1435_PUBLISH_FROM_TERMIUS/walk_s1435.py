#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1435.py <dir holding marg_door.py> <kit dir> [door] -- the real door, the real `publish` command and the real PC job talk to each other over
a made-up web address, with made-up git repositories and a made-up PUBLISH_ALL.  Touches nothing live; the old door must go red."""
import json, os, shutil, stat, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
code, kit = [os.path.abspath(x) for x in sys.argv[1:3]]
T = tempfile.mkdtemp(prefix="s1435_")
J = lambda *a: os.path.join(T, *a)                                # noqa: E731
ASK = J("ask")
os.environ.update(S1435_DIR=ASK, FINANCE_MARG_TOKEN="walk-key", S722_SEEN_FILE=J("seen722.json"))
os.makedirs(J("mi"))
open(J("mi", "marg_take.py"), "w").write("MAX_BYTES=1000\ndef counts(): return dict(total=7, verified=7, today=1)\n")
sys.path.insert(0, code)
sys.dont_write_bytecode = True
import marg_door as D                                             # noqa: E402
sys.path.insert(0, J("mi"))
from flask import Flask                                           # noqa: E402
from werkzeug.serving import make_server                          # noqa: E402
import logging                                                    # noqa: E402
logging.getLogger("werkzeug").setLevel(logging.ERROR)
app = Flask("walk")
app.register_blueprint(D.bp)
srv = make_server("127.0.0.1", 0, app, threaded=True)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d/finance/api/marg-file" % srv.server_port
res = []


def ck(name, fn):
    try:
        ok, why = bool(fn()), ""
    except Exception as e:                                        # noqa: BLE001
        ok, why = False, " (%s: %s)" % (e.__class__.__name__, str(e)[:120])
    res.append(ok)
    print("%s %s%s" % ("ok " if ok else "RED", name, why), flush=True)


def web(body=None, key="walk-key", agent=True, raw=None):
    r = urllib.request.Request(URL, data=raw if raw is not None else None if body is None else json.dumps(body).encode())
    r.add_header("X-Finance-Marg", key)
    if agent:
        r.add_header("X-Publish-Agent", "MANOJZ")
    r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=10) as z:
            return z.getcode(), json.loads(z.read())
    except urllib.error.HTTPError as e:
        return e.code, {}


def ask(age=0, pid="abc123"):
    os.makedirs(ASK, exist_ok=True)
    for f in os.listdir(ASK):
        os.remove(os.path.join(ASK, f))
    json.dump({"id": pid, "at": time.time() - age}, open(os.path.join(ASK, "ask.json"), "w"))


# ---------------------------------------------------------------- the door
ck("D1 nothing asked: NONE, and the PC is noted as seen", lambda: web()[1]["status"] == "NONE" and os.path.exists(os.path.join(ASK, "seen.json")))
ck("D2 a wrong key is refused", lambda: web(key="x")[0] == 401 and web({"id": "abc123", "phase": "claim"}, key="x")[0] == 401)
ck("D3 no web request can start a publish", lambda: web({"id": "abc123", "phase": "ask"})[0] == 400 and web({"id": "abc123", "phase": "claim"})[0] == 409 and web()[1]["status"] == "NONE")


def d4():
    ask()
    a = web()[1]
    c1, c2 = web({"id": "abc123", "phase": "claim"}), web({"id": "abc123", "phase": "claim"})
    return a["status"] == "ASKED" and a["id"] == "abc123" and c1[0] == 200 and c2[0] == 409 and web()[1]["status"] == "NONE"


ck("D4 asked: claimed once, never twice", d4)


def d5():
    ask(age=400)
    return web()[1]["status"] == "NONE" and web({"id": "abc123", "phase": "claim"})[0] == 409


ck("D5 an old ask is dead", d5)


def d6():
    ask()
    bad = web({"id": "abc123", "phase": "done", "ok": True, "head": "f" * 40})[0]
    web({"id": "abc123", "phase": "claim"})
    other = web({"id": "zzz", "phase": "done", "ok": True})[0]
    good = web({"id": "abc123", "phase": "done", "ok": True, "head": "f" * 60, "text": "x" * 20000})[0]
    d = json.load(open(os.path.join(ASK, "done.json")))
    return (bad, other, good) == (409, 409, 200) and d["ok"] is True and len(d["head"]) == 40 and len(d["text"]) == 8000


ck("D6 an ending is taken only for the claimed ask", d6)
ck("D7 rubbish is refused, the door stays up", lambda: web(raw=b"{{{")[0] == 400 and web({"id": "../x", "phase": "claim"})[0] == 400 and web()[0] == 200)
ck("D8 the medical PC's own call answers as before", lambda: web(agent=False)[1]["status"] == "READY" and web(agent=False)[1]["held"] == 7 and hasattr(D, "_s1435_publish"))

if sys.argv[3:] == ["door"]:                                      # the control (the old door) needs only these
    srv.shutdown(); shutil.rmtree(T, ignore_errors=True)
    print("WALK %d/%d" % (sum(res), len(res)))
    sys.exit(0 if all(res) else 1)
# ---------------------------------------------------------------- end to end
G = dict(os.environ, GIT_AUTHOR_NAME="w", GIT_AUTHOR_EMAIL="w@w", GIT_COMMITTER_NAME="w", GIT_COMMITTER_EMAIL="w@w", GIT_CONFIG_GLOBAL="/dev/null", HOME=T)


def git(d, *a):
    return subprocess.run(["git", "-C", d] + list(a), env=G, capture_output=True, text=True, check=True).stdout.strip()


subprocess.run(["git", "init", "-q", "--bare", "-b", "main", J("origin")], env=G, check=True)
subprocess.run(["git", "clone", "-q", J("origin"), J("pc")], env=G, check=True, capture_output=True)
git(J("pc"), "checkout", "-q", "-b", "main")
for n, body in (("S9001_WALK_KIT", "echo KIT RAN $(basename $(dirname $0)); touch %s; exit 0" % J("installed")), ("S9002_BAD_KIT", "echo no good; exit 7"),
                ("S9003_A", "true"), ("S9003_B", "true")):
    os.makedirs(J("pc", "deploy_kits", n))
    open(J("pc", "deploy_kits", n, "install_%s.sh" % n), "w").write("#!/bin/bash\n%s\n" % body)
git(J("pc"), "add", "-A"); git(J("pc"), "commit", "-qm", "one"); git(J("pc"), "push", "-q", "origin", "main")
subprocess.run(["git", "clone", "-q", J("origin"), J("vps")], env=G, check=True, capture_output=True)
BAT = J("pc", "PUBLISH_ALL.sh")


def bat(body):
    open(BAT, "w").write("#!/bin/bash\n" + body + "\n")
    os.chmod(BAT, 0o755)


GOOD = ('cd "$(dirname "$0")"; date +%s%N > f.txt; git add -A . && git commit -qm p && git push -q origin main || exit 1\n'
        'read -r x; echo; echo "  PUBLISHED AND VERIFIED - origin HEAD = $(git rev-parse HEAD | cut -c1-10)..."')
os.makedirs(J("off")); open(J("key.txt"), "w").write("walk-key\n"); os.makedirs(J("agent")); os.makedirs(J("ktmp")); os.makedirs(J("ilog"))
shutil.copy(os.path.join(kit, "pc", "publish_agent.py"), J("agent"))
AE = dict(G, S1435_BAT=BAT, S1435_TOKEN=J("key.txt"), S1435_OFF=J("off"), S1435_URL=URL, S1435_ROUND_S="8", S1435_EVERY_S="1")


def agent(**kw):
    return subprocess.Popen([sys.executable, "-B", J("agent", "publish_agent.py")], env=dict(AE, **kw), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def publish(*a, **kw):
    e = dict(G, S1435_DIR=ASK, S1435_REPO=J("vps"), S1435_LOG=J("publish.log"), S1435_KTMP=J("ktmp"), S1435_ILOG=J("ilog"), APY=sys.executable,
             S1435_WAIT_PC="6", S1435_WAIT_END="20", S1435_STEP="0.3")
    e.update(kw)
    p = subprocess.run(["bash", os.path.join(kit, "vps", "publish")] + list(a), env=e, capture_output=True, text=True, timeout=60)
    return p.returncode, p.stdout + p.stderr


def both(*a, **kw):
    g = agent(**kw)
    r = publish(*a)
    g.wait(30)
    return r


def e1():
    bat(GOOD)
    c, o = both()
    return c == 0 and "PUBLISHED AND VERIFIED" in o and git(J("vps"), "rev-parse", "HEAD") == git(J("pc"), "rev-parse", "HEAD") and not os.path.exists(J("installed"))


ck("E1 publish: the PC publishes, the server sees it on GitHub, nothing installed", e1)


def e2():
    c, o = both("S9001")
    return c == 0 and "KIT RAN kit_S9001_WALK_KIT" in o and "DONE: S9001_WALK_KIT" in o and os.path.exists(J("installed")) and "KIT RAN" in open(J("ilog", "S9001_install.log")).read() and not os.listdir(J("ktmp"))


ck("E2 publish S9001: published, then that kit installed, its log kept", e2)
ck("E3 'publish last' shows it again", lambda: "DONE: S9001_WALK_KIT" in publish("last")[1])


def e4():
    os.remove(J("installed"))
    bat('echo "!! REFUSING - the gate found something"; echo "line 12 98%s x"; echo "2026-12-17 09:40 was the day"; read -r x; exit 1' % "76543210")
    c, o = both("S9001")
    return c == 1 and "NOT PUBLISHED, nothing installed" in o and "the gate found something" in o and "****3210" in o and "98" + "76543210" not in o \
        and "2026-12-17 09:40" in o and not os.path.exists(J("installed"))


ck("E4 a refused publish: its reason on the phone (a number masked), nothing installed", e4)


def e5():
    bat('echo "PUBLISHED AND VERIFIED - origin HEAD = deadbeef00..."')
    c, o = both("S9001")
    return c == 1 and "could not see it on GitHub" in o and not os.path.exists(J("installed"))


ck("E5 the PC says published but GitHub has it not: not believed, nothing installed", e5)


def e6():
    n = git(J("pc"), "rev-parse", "HEAD")
    bat(GOOD)
    c, o = publish("S9001")
    late = agent(); late.wait(30)
    return c == 1 and "did not answer" in o and "NOTHING was published or installed" in o and git(J("pc"), "rev-parse", "HEAD") == n


ck("E6 the PC is off: said plainly, and the PC does not publish later by itself", e6)


def e7():
    c, o = both("S9002")
    return c == 7 and "S9002_BAD_KIT did not install (code 7)" in o


ck("E7 a kit that stops: said, with its code", e7)


def e8():
    c, o = both("S9003")
    c2, o2 = both("S9999")
    return c == 1 and "more than one kit" in o and "publish S9003_A" in o and c2 == 1 and "no kit S9999" in o2


ck("E8 two kits of one number, or none: nothing installed", e8)
ck("E9 a wrong word is refused before anything is asked", lambda: all(publish(x)[0] == 2 for x in ("S1;ls", "../x", "hello", "-x")) and publish("S9001", "S9002")[0] == 2)


def e10():
    open(J("off", "PUBLISH_OFF.txt"), "w").close()
    n = git(J("pc"), "rev-parse", "HEAD")
    c, o = both()
    os.remove(J("off", "PUBLISH_OFF.txt"))
    return c == 1 and git(J("pc"), "rev-parse", "HEAD") == n


ck("E10 the off switch on the PC stops it", e10)


def e11():
    n = int(git(J("pc"), "rev-list", "--count", "HEAD"))
    bat("sleep 1\n" + GOOD)
    g = [agent() for _ in range(3)]
    c, o = publish()
    [x.wait(30) for x in g]
    return c == 0 and int(git(J("pc"), "rev-list", "--count", "HEAD")) == n + 1


ck("E11 three runs of the PC job at once: one publish", e11)


def e12():
    bat("sleep 3\n" + GOOD)
    g = agent()
    r = {}
    t = threading.Thread(target=lambda: r.update(a=publish()))
    t.start(); time.sleep(1.5)
    b = publish()
    t.join(); g.wait(30)
    return b[0] == 1 and "already going on" in b[1] and r["a"][0] == 0


ck("E12 a second 'publish' while one is on: turned away, the first goes on", e12)


def e13():
    if os.path.exists(J("installed")):
        os.remove(J("installed"))
    bat("sleep 2\n" + GOOD)
    e = dict(G, S1435_DIR=ASK, S1435_REPO=J("vps"), S1435_LOG=J("publish.log"), S1435_KTMP=J("ktmp"), S1435_ILOG=J("ilog"), APY=sys.executable,
             S1435_WAIT_PC="6", S1435_WAIT_END="20", S1435_STEP="0.3")
    g = agent()
    p = subprocess.Popen(["bash", os.path.join(kit, "vps", "publish"), "S9001"], env=e, stdout=subprocess.DEVNULL, start_new_session=True)
    time.sleep(1.2)
    os.killpg(p.pid, 1)                                           # the phone loses the line
    p.wait(); g.wait(30)
    for _ in range(60):
        if "DONE" in open(J("publish.log")).read():
            break
        time.sleep(0.3)
    return os.path.exists(J("installed")) and "DONE: S9001_WALK_KIT" in publish("last")[1]


ck("E13 the phone loses the line: the publish and the install still finish", e13)


def e14():
    bat("sleep 30")
    c, o = both(S1435_LIMIT_S="1")
    return c == 1 and "was stopped" in o


ck("E14 a publish that hangs is stopped and said", e14)


def e15():
    bat(GOOD)
    n = git(J("pc"), "rev-parse", "HEAD")
    for f in os.listdir(ASK):
        if f != ".lock":
            os.remove(os.path.join(ASK, f))
    r = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, %r); import publish_agent as A; A.serve(A.token(), 'abc123')" % J("agent")],
                       env=AE, capture_output=True, text=True, timeout=30)
    return r.returncode == 0 and git(J("pc"), "rev-parse", "HEAD") == n and "not claimed" in open(J("agent", "publish_agent.log")).read()


ck("E15 an ask that was taken back in between: the PC runs nothing", e15)
ck("E16 the PC's log never holds the key", lambda: "walk-key" not in open(J("agent", "publish_agent.log")).read() and "published" in open(J("agent", "publish_agent.log")).read())
srv.shutdown()
shutil.rmtree(T, ignore_errors=True)
print("WALK %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
