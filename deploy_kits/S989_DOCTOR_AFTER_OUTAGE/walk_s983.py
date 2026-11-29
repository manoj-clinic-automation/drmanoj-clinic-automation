#!/usr/bin/env python3
"""walk_s983.py <cert_doctor.py> <cert_land.py> <clinic_doctor.py> -- kit S983_CERT_DOCTOR (S548, 28-Nov-2026).
A made-up server in a temp folder: LiteSpeed's site list and vhost files, certificates made by openssl with chosen days,
a "web server" that serves <served>/<site>.pem and reloads its files on restart, acme.sh's folder, a stand-in for
CyberPanel's renew.py, the REAL cert_land.py (S974) and the kit's clinic_doctor.py with stand-ins for systemctl and curl.
Nothing on this machine outside the temp folder is read or written. Exit 0 = WALK OK, 1 = RED.
The control (cert_doctor.py that does not read what the site serves after a step) must go RED at B2 / C2 / D2."""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

CD, CLAND, DOC = [os.path.abspath(p) for p in sys.argv[1:4]]
PY = sys.executable
oks, fails = [], []
KEYS = {}


def ck(name, cond):
    (oks if cond else fails).append(name)
    print(("  ok   " if cond else "  FAIL ") + name)


def sh(args, **kw):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)


def gen(d, site, days, selfsigned=False):
    """A key + certificate for `site`, `days` long, signed by the made-up root's own CA (a browser-trusted one, here);
    selfsigned=True makes the kind CyberPanel writes when an issue fails (no browser accepts it)."""
    k, c, q, x = [os.path.join(d, n) for n in ("k.tmp", "c.tmp", "q.tmp", "x.tmp")]
    if selfsigned or not os.path.exists(os.path.join(d, "ca.pem")):
        r = sh(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout", k,
                "-out", c, "-days", str(days), "-subj", "/CN=" + site, "-addext", "subjectAltName=DNS:" + site])
    else:
        sh(["openssl", "req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout", k,
            "-out", q, "-subj", "/CN=" + site])
        open(x, "w").write("subjectAltName=DNS:%s\n" % site)
        r = sh(["openssl", "x509", "-req", "-in", q, "-CA", os.path.join(d, "ca.pem"), "-CAkey", os.path.join(d, "ca.key"),
                "-CAcreateserial", "-out", c, "-days", str(days), "-extfile", x])
        for f in (q, x):
            os.remove(f)
    assert r.returncode == 0, r.stdout
    kb, cb = open(k, "rb").read(), open(c, "rb").read()
    os.remove(k)
    os.remove(c)
    return kb, cb


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


def ist_epoch(hour):
    """An epoch within 12 h of now whose IST hour is `hour` (days on the made-up certificates stay true)."""
    now = time.time()
    base = dt.datetime.utcfromtimestamp(now) + dt.timedelta(hours=5, minutes=30)
    best = None
    for dd in (-1, 0, 1):
        t = base.replace(hour=hour, minute=41, second=0, microsecond=0) + dt.timedelta(days=dd)
        e = (t - dt.timedelta(hours=5, minutes=30) - dt.datetime(1970, 1, 1)).total_seconds()
        if best is None or abs(e - now) < abs(best - now):
            best = e
    return best


RESTART = r'''import os, sys, shutil
root = sys.argv[1]
open(os.path.join(root, "calls.log"), "a").write("restart\n")
live = os.path.join(root, "live")
for s in os.listdir(live):
    f = os.path.join(live, s, "fullchain.pem")
    if os.path.isfile(f) and not os.path.exists(os.path.join(root, "dead_" + s)):
        shutil.copyfile(f, os.path.join(root, "served", s + ".pem"))
'''
RENEW = r'''import os, sys, json
root = sys.argv[1]
open(os.path.join(root, "calls.log"), "a").write("renew\n")
spec = json.load(open(os.path.join(root, "renew_spec.json")))
for site, how in spec.items():
    src = os.path.join(root, "fresh", site)
    if how == "acme":
        d = os.path.join(root, "acme", site + "_ecc")
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "fullchain.cer"), "wb").write(open(os.path.join(src, "c"), "rb").read())
        open(os.path.join(d, site + ".key"), "wb").write(open(os.path.join(src, "k"), "rb").read())
    elif how == "direct":
        open(os.path.join(root, "live", site, "fullchain.pem"), "wb").write(open(os.path.join(src, "c"), "rb").read())
        open(os.path.join(root, "live", site, "privkey.pem"), "wb").write(open(os.path.join(src, "k"), "rb").read())
'''
FAKE_SYSTEMCTL = '#!/bin/sh\ncase "$1" in show) echo loaded;; is-active) echo active;; is-enabled) echo enabled;; *) :;; esac\n'
FAKE_CURL = '#!/bin/sh\nprintf 200\n'


def make(spec, renew=None):
    """spec: site -> dict(file=days|None, served='file'|days|None, acme=days|None, vhssl=True, fresh=days)."""
    d = tempfile.mkdtemp(prefix="w983_")
    r = sh(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes",
            "-keyout", os.path.join(d, "ca.key"), "-out", os.path.join(d, "ca.pem"), "-days", "400", "-subj", "/CN=walk CA",
            "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign"])
    assert r.returncode == 0, r.stdout
    lsws = os.path.join(d, "lsws")
    conf = ["serverName made-up", ""]
    for s in list(spec) + ["retired.test"]:
        conf += ["virtualHost %s {" % s, "  vhRoot /home/%s" % s, "}"]      # S989: the real file's own spelling
    conf += ["virtualHost Example{", "  vhRoot /usr/local/lsws/Example", "}"]   # S989: LiteSpeed's sample host, as on the box
    put(os.path.join(lsws, "conf", "httpd_config.conf"), ("\n".join(conf) + "\n").encode())
    os.makedirs(os.path.join(d, "served"))
    for s, v in spec.items():
        live = os.path.join(d, "live", s)
        vh = ["docRoot $VH_ROOT/public_html", ""]
        if v.get("vhssl", True):
            vh += ["vhssl  {", "  keyFile                 %s/privkey.pem" % live, "  certFile                %s/fullchain.pem" % live,
                   "  certChain               1", "}"]
        put(os.path.join(lsws, "conf", "vhosts", s, "vhost.conf"), ("\n".join(vh) + "\n").encode())
        if v.get("file") is not None:
            k, c = gen(d, s, v["file"], selfsigned=v.get("selfsigned", False))
            put(os.path.join(live, "privkey.pem"), k)
            put(os.path.join(live, "fullchain.pem"), c)
            if v.get("served") == "file":
                put(os.path.join(d, "served", s + ".pem"), c)
        if isinstance(v.get("served"), int):
            put(os.path.join(d, "served", s + ".pem"), gen(d, v.get("served_name", s), v["served"])[1])
        if v.get("acme") is not None:
            k, c = gen(d, s, v["acme"])
            put(os.path.join(d, "acme", s + "_ecc", "fullchain.cer"), c)
            put(os.path.join(d, "acme", s + "_ecc", s + ".key"), k)
        if v.get("fresh") is not None:
            k, c = gen(d, s, v["fresh"])
            put(os.path.join(d, "fresh", s, "k"), k)
            put(os.path.join(d, "fresh", s, "c"), c)
    wa = os.path.join(d, "wa")
    os.makedirs(wa)
    shutil.copyfile(CLAND, os.path.join(wa, "cert_land.py"))
    rows = ",\n".join('    ("%s", True, "%s")' % (s, s) for s in spec) + ',\n    ("retired.test", False, "retired")'
    put(os.path.join(wa, "cert_watch.py"), ("SITES = [\n%s,\n]\n" % rows).encode())
    put(os.path.join(d, "restart.py"), RESTART.encode())
    put(os.path.join(d, "renew.py"), RENEW.encode())
    put(os.path.join(d, "renew_spec.json"), json.dumps(renew or {}).encode())
    for n, body in (("systemctl", FAKE_SYSTEMCTL), ("curl", FAKE_CURL)):
        put(os.path.join(d, "bin", n), body.encode())
        os.chmod(os.path.join(d, "bin", n), 0o755)
    os.makedirs(os.path.join(d, "_off"))
    put(os.path.join(d, "calls.log"), b"")
    return d


N = None


def env_for(d, off=0, extra=None):
    e = dict(os.environ)
    e.update({
        "CERT_DOCTOR_WA": os.path.join(d, "wa"), "CERT_DOCTOR_STATE": os.path.join(d, "cd_state.json"),
        "CERT_DOCTOR_LOG": os.path.join(d, "cd.log"), "CERT_DOCTOR_LOCK": os.path.join(d, "cd.lock"),
        "CERT_DOCTOR_OFF": os.path.join(d, "_off", "CERT_DOCTOR_OFF"),
        "CERT_DOCTOR_BUILD_LOCK": os.path.join(d, "build.lock"), "CERT_DOCTOR_ALERT_ENV": os.path.join(d, "no.env"),
        "CERT_DOCTOR_PUSH_LOG": os.path.join(d, "pushes.jsonl"), "CERT_DOCTOR_SERVED_DIR": os.path.join(d, "served"),
        "CERT_DOCTOR_EPOCH": str(N + off * 3600), "CERT_DOCTOR_RENEW": "%s %s %s" % (PY, os.path.join(d, "renew.py"), d),
        "CERT_DOCTOR_RENEW_LOG": os.path.join(d, "renew.log"), "CERT_DOCTOR_CAFILE": os.path.join(d, "ca.pem"),
        "CERT_DOCTOR_LAND": "%s -B %s" % (PY, os.path.join(d, "wa", "cert_land.py")),
        "CERT_LAND_LSWS": os.path.join(d, "lsws"), "CERT_LAND_ACME": os.path.join(d, "acme"),
        "CERT_LAND_STATE": os.path.join(d, "cl_state.json"), "CERT_LAND_WATCH_DIR": os.path.join(d, "wa"),
        "CERT_LAND_RESTART": "%s %s %s" % (PY, os.path.join(d, "restart.py"), d), "CERT_LAND_SERVED_FROM_FILE": "1",
        "CERT_LAND_WAIT": "0", "CERT_LAND_TRIES": "1", "TZ": "UTC"})
    if extra:
        e.update(extra)
    return e


def cd(d, mode, off=0, extra=None):
    r = sh([PY, "-B", CD, "--" + mode], env=env_for(d, off, extra), timeout=120)
    return r.returncode, r.stdout.decode("utf-8", "replace")


def calls(d):
    return open(os.path.join(d, "calls.log")).read().split()


def pushes(d):
    p = os.path.join(d, "pushes.jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def state(d):
    p = os.path.join(d, "cd_state.json")
    return json.load(open(p)) if os.path.exists(p) else None


def site_row(st, s):
    return [r for r in (st or {}).get("sites", []) if r["site"] == s][0]


DIRS = []
N = ist_epoch(23)                                   # tonight (or last night) at 23:41 IST: every run is placed from it


def new(spec, renew=None):
    d = make(spec, renew)
    DIRS.append(d)
    return d


# A . all fine: nothing done, nothing said, the leg green, no log line; the retired site and a site with no certificate
d = new({"a.test": {"file": 80, "served": "file"}, "n.test": {"vhssl": False}})
rc, out = cd(d, "auto")
st = state(d)
ck("A1 all fine: exit 0, nothing restarted or renewed", rc == 0 and calls(d) == [])
ck("A2 all fine: no phone line, no log line", pushes(d) == [] and not os.path.exists(os.path.join(d, "cd.log")))
ck("A3 all fine: the state says ok (last_ok_iso set, no fail)", bool(st and st.get("last_ok_iso")) and not st.get("last_fail_iso"))
ck("A4 the sites are the web server's own list, less the one cert_watch does not watch",
   [r["site"] for r in st["sites"]] == ["a.test", "n.test"])
ck("A5 a site with no certificate set is named so and never acted on", site_row(st, "n.test")["state"] == "no certificate set")
ck("A6 the served days are read (80 days, give or take one)", site_row(st, "a.test")["served_days"] in (78, 79, 80))

# B . the file already holds a newer certificate than the one served: one restart fixes it
d = new({"b.test": {"file": 80, "served": 8}})
rc, out = cd(d, "auto")
st = state(d)
ck("B1 served older than the file: ONE web-server restart, no renewal", calls(d) == ["restart"])
ck("B2 after the restart, what the site serves is read again and it is FIXED", st and st.get("fixed") == ["b.test"])
ck("B3 one phone line: renewed by itself, with the days", len(pushes(d)) == 1 and "renewed by itself" in pushes(d)[0]["title"]
   and re.search(r"b\.test had [0-9]+ days", pushes(d)[0]["body"]) is not None)
ck("B4 the leg stays green after a fix", bool(st.get("last_ok_iso")) and not st.get("last_fail_iso"))
d = new({"bs.test": {"file": 80, "served": 8, "selfsigned": True}})
rc, out = cd(d, "auto")
st = state(d)
ck("B5 a newer SELF-SIGNED file (CyberPanel's fallback) is never put live: no restart, still due",
   "restart" not in calls(d) and st.get("fixed") == [] and st.get("failed") == ["bs.test"])
d = new({"bw.test": {"file": 80, "served": 70, "served_name": "other.test"}})
rc, out = cd(d, "auto")
st = state(d)
ck("B6 a site served another name's certificate: named 'wrong name', nothing done", calls(d) == []
   and site_row(st, "bw.test")["state"] == "wrong name")

# C . the file is old, acme.sh holds a renewed pair: cert_land (the real S974 file) lands it
d = new({"c.test": {"file": 8, "served": "file", "acme": 85}})
rc, out = cd(d, "auto")
st = state(d)
ck("C1 a renewed pair in acme.sh's folder: landed by cert_land, no renewal asked", "renew" not in calls(d) and "restart" in calls(d))
ck("C2 FIXED -- what the site serves is the landed certificate", st and st.get("fixed") == ["c.test"]
   and site_row(st, "c.test")["served_days"] >= 83)

# D . nothing renewed anywhere: CyberPanel's renewal is asked, then landed (both roads it may take)
d = new({"d.test": {"file": 8, "served": "file", "fresh": 89}, "e.test": {"file": 7, "served": "file", "fresh": 88}},
        renew={"d.test": "acme", "e.test": "direct"})
rc, out = cd(d, "auto")
st = state(d)
ck("D1 renewal asked ONCE for both sites", calls(d).count("renew") == 1)
ck("D2 both FIXED (one landed by cert_land from acme.sh, one written in place by CyberPanel and reloaded)",
   st and sorted(st.get("fixed") or []) == ["d.test", "e.test"])
ck("D3 one phone line names both", len(pushes(d)) == 1 and "d.test" in pushes(d)[0]["body"] and "e.test" in pushes(d)[0]["body"])

# E . nothing works: every step tried once this night; one red line; not tried again the same night; the leg red
d = new({"f.test": {"file": 8, "served": "file"}})
rc, out = cd(d, "auto")
st = state(d)
p1 = pushes(d)
ck("E1 nothing works: renewal asked once, the run says not fixed (exit 1)", calls(d).count("renew") == 1 and rc == 1)
ck("E2 one HIGH phone line: could NOT renew itself, with the days", len(p1) == 1 and p1[0]["priority"] == "high"
   and "NOT renew" in p1[0]["title"] and re.search(r"f\.test has [0-9]+ days", p1[0]["body"]) is not None)
ck("E3 the leg is red (last_fail_iso newer than last_ok_iso)", st.get("last_fail_iso") and st.get("last_fail_iso") > (st.get("last_ok_iso") or ""))
rc2, _ = cd(d, "auto", off=2)                        # 01:41 the same night
ck("E4 the same night again: no step repeated, no second phone line", calls(d).count("renew") == 1 and len(pushes(d)) == 1)
rc3, _ = cd(d, "auto", off=13)                       # 12:41 the next day: still the same night's failure
st3 = state(d)
ck("E5 the next day: nothing done in clinic hours, the leg still red", calls(d).count("renew") == 1 and
   st3.get("failed") == ["f.test"] and st3.get("last_fail_iso") > (st3.get("last_ok_iso") or ""))
ck("E6 a log line for each run with something wrong", len(open(os.path.join(d, "cd.log")).read().splitlines()) == 3)
d2 = d
e = env_for(d2, 24)                                  # the next night
r = sh([PY, "-B", CD, "--auto"], env=e, timeout=120)
ck("E7 the next night: tried again (once), told again (once)", calls(d2).count("renew") == 2 and len(pushes(d2)) == 2)
d = new({"p.test": {"file": 8, "served": "file"}, "q.test": {"file": 80, "served": "file"}})
cd(d, "auto")
put(os.path.join(d, "served", "q.test.pem"), gen(d, "q.test", 9)[1])          # later that night q.test falls to 9 days
put(os.path.join(d, "live", "q.test", "fullchain.pem"), open(os.path.join(d, "served", "q.test.pem"), "rb").read())
rc, out = cd(d, "auto", off=1)
st = state(d)
ck("E8 a second site due later the same night gets its OWN steps (not 'failed' on the first site's tries)",
   calls(d).count("renew") == 2 and st.get("failed") == ["p.test", "q.test"])

# F . a due site in clinic hours: waits for the night, says nothing, the leg green
d = new({"g.test": {"file": 8, "served": "file", "acme": 85}})
rc, out = cd(d, "auto", off=12)
st = state(d)
ck("F1 clinic hours: nothing restarted, landed or renewed", calls(d) == [] and pushes(d) == [])
ck("F2 the site waits for tonight; the leg is not red for waiting", st.get("waiting") == ["g.test"] and not st.get("last_fail_iso"))
rc, out = cd(d, "now", off=12)
st = state(d)
ck("F3 by hand (clinic-doctor) it acts at once, in clinic hours too", st.get("fixed") == ["g.test"] and "restart" in calls(d))

# G . the switches: OFF and an install running stop the hourly run; --look changes nothing
d = new({"h.test": {"file": 80, "served": 8}})
open(os.path.join(d, "_off", "CERT_DOCTOR_OFF"), "w").close()
rc, out = cd(d, "auto")
ck("G1 the OFF switch: nothing done, nothing written", calls(d) == [] and state(d) is None)
os.remove(os.path.join(d, "_off", "CERT_DOCTOR_OFF"))
open(os.path.join(d, "build.lock"), "w").close()
rc, out = cd(d, "auto")
ck("G2 an install running: nothing done, nothing written", calls(d) == [] and state(d) is None)
os.remove(os.path.join(d, "build.lock"))
rc, out = cd(d, "look")
ck("G3 --look: shows the due site, restarts nothing, writes nothing", "DUE" in out and "h.test" in out and calls(d) == []
   and state(d) is None and not os.path.exists(os.path.join(d, "cd.log")))
ck("G4 no key or certificate text is printed", "BEGIN" not in out and "PRIVATE" not in out)
d = new({"v.test": {"file": 80, "served": "file"}, "w.test": {"file": 80, "served": "file", "selfsigned": True}})
rc, out = cd(d, "look")
ck("G5 --look proves each OK site's file: the good one passes, a self-signed one is named (file checks failed 1)",
   "file checks failed 1" in out and "w.test" in out and "does not pass the browser check" in out
   and "v.test                     " in out.split("w.test")[0])

# H . a site that does not answer is not acted on (the web server's own check owns it); a crash turns the leg red
d = new({"i.test": {"file": 8, "served": None}})
rc, out = cd(d, "auto")
st = state(d)
ck("H1 no answer: nothing done, named 'no answer'", calls(d) == [] and site_row(st, "i.test")["state"] == "no answer")
ck("H3 no site answered at all: the leg red", bool(st.get("last_fail_iso")) and st["last_fail_iso"] >= (st.get("last_ok_iso") or ""))
d = new({"j.test": {"file": 80, "served": "file"}})
os.remove(os.path.join(d, "wa", "cert_land.py"))
rc, out = cd(d, "auto")
st = state(d)
ck("H2 the job itself fails: exit 2, the leg red", rc == 2 and st and st.get("last_fail_iso"))

# I . clinic-doctor (the kit's file): section 4 by hand, read-only with --check, the hourly result carried by --auto
d = new({"k.test": {"file": 8, "served": "file", "acme": 85}, "l.test": {"file": 70, "served": "file"}})
de = env_for(d, 12)
de.update({"DOCTOR_LSWS_CONF": os.path.join(d, "no_httpd_config.conf"), "DOCTOR_CERT": CD, "DOCTOR_CERT_STATE": os.path.join(d, "cd_state.json"),
           "DOCTOR_SYSTEMCTL": os.path.join(d, "bin", "systemctl"), "DOCTOR_CURL": os.path.join(d, "bin", "curl"),
           "DOCTOR_LOG": os.path.join(d, "doctor.log"), "DOCTOR_LOCK": os.path.join(d, "doctor.lock"),
           "DOCTOR_RING_ENV": os.path.join(d, "none"), "DOCTOR_WAIT": "0", "DOCTOR_TRIES": "1",
           "DOCTOR_STATE": os.path.join(d, "doctor_state.json"), "DOCTOR_STATUS": os.path.join(d, "doctor_status.json"),
           "DOCTOR_AUTO_OFF": os.path.join(d, "_off", "DOCTOR_AUTO_OFF"), "DOCTOR_BUILD_LOCK": os.path.join(d, "build.lock"),
           "DOCTOR_ALERT_ENV": os.path.join(d, "none"), "DOCTOR_PUSH_LOG": os.path.join(d, "doctor_push.jsonl"),
           "DOCTOR_UPTIME": "86400", "DOCTOR_DISK_USED": "20"})
r = sh([PY, "-B", DOC, "--check"], env=de, timeout=120)
o = r.stdout.decode()
ck("I1 clinic-doctor --check: section 4 lists the due site, changes nothing", "4. The certificates" in o and "k.test" in o
   and calls(d) == [] and state(d) is None)
r = sh([PY, "-B", DOC], env=de, timeout=120)
o = r.stdout.decode()
dst = json.load(open(os.path.join(d, "doctor_status.json")))
ck("I2 clinic-doctor by hand: renews the due site at once and says so", "FIXED -- now" in o and state(d).get("fixed") == ["k.test"]
   and "was renewed" in o)
ck("I3 its status file carries the certificates", (dst.get("certs") or {}).get("fixed") == ["k.test"])
n_calls = len(calls(d))
r = sh([PY, "-B", DOC, "--auto"], env=de, timeout=120)
dst = json.load(open(os.path.join(d, "doctor_status.json")))
ck("I4 clinic-doctor --auto: touches no certificate, carries the hourly run's result", len(calls(d)) == n_calls
   and "certs" in dst and isinstance(dst["certs"], dict) and "due" in dst["certs"])
de2 = dict(de, DOCTOR_CERT=os.path.join(d, "no_such_file.py"))
r = sh([PY, "-B", DOC], env=de2, timeout=120)
ck("I5 with no certificate section installed, clinic-doctor runs as before (no section 4)",
   r.returncode == 0 and "4. The certificates" not in r.stdout.decode())

for x in DIRS:
    shutil.rmtree(x, ignore_errors=True)
print("WALK OK %d/%d" % (len(oks), len(oks) + len(fails)) if not fails else "WALK RED %d of %d failed" % (len(fails), len(oks) + len(fails)))
sys.exit(0 if not fails else 1)
