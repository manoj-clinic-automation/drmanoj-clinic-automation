#!/usr/bin/env python3
"""walk_s989.py <clinic_doctor.py> <cert_doctor.py> <cert_land.py> -- kit S989_DOCTOR_AFTER_OUTAGE (S551, 29-Nov-2026).
Part A: clinic-doctor's new section 3a (the web server's own certificate feature, LiteSpeed 'autoSSL') on S578's made-up server
(fake systemctl and curl) with a made-up LiteSpeed file in a temp folder -- never the box's own file.
Part B: cert_doctor reads the site list in the box's own spelling ('virtualHost x {', 'virtualHost Example{'), says a site
with no certificate, and calls an empty list a fault. Exit 0 = all green. Counts and words only."""
import json, os, subprocess, sys, tempfile, textwrap, time
DOC, CD, CLAND = [os.path.abspath(p) for p in sys.argv[1:4]]
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s578.py")).read()
pre = src[:src.index("\nR = []\n")]                       # S578's made-up server: fake systemctl/curl, run(), base_state()
g = {"__file__": os.path.join(HERE, "walk_s578.py")}
sys.argv = [sys.argv[0], DOC]
exec(compile(pre, "walk_s578_prelude", "exec"), g)
run, base_state, make_dir = g["run"], g["base_state"], g["make_dir"]
R = []
def check(n, c):
    R.append(bool(c)); print(("GREEN " if c else "RED   ") + n)

CONF = "serverName  x\nuser nobody\nadminEmails root@localhost\nautoSSL                   %s\nacmeEmail  a@b.invalid\n\nvirtualHost a.test {\n  vhRoot /h\n}\n"
def setup(val, d=None):
    d = d or make_dir()
    p = os.path.join(d, "httpd_config.conf")
    if val is not None:
        open(p, "w").write(CONF % val); os.chmod(p, 0o640)
    return d, p
def baks(d):
    return [f for f in os.listdir(d) if f.startswith("httpd_config.conf.bak_doctor_")]

# A1 by hand, on: written back to 0, one backup holding the old bytes, every other byte unchanged, NOTHING restarted
d, p = setup("1")
r = run(base_state(), (), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A1 by hand, feature on: written to 0, one backup of the old bytes, every other line unchanged, nothing restarted",
      open(p).read() == CONF % "0" and len(baks(d)) == 1 and open(os.path.join(d, baks(d)[0])).read() == CONF % "1" and r["rest"] == [])
check("A2 ... said, ALL GOOD with the note, the status names it", "switched off (backup" in r["out"] and "ALL GOOD." in r["out"]
      and r["status"].get("autossl") == "0" and "the web server's own certificate feature was switched off" in (r["status"].get("notes") or []))
check("A3 ... the file keeps its mode, no temp file left", oct(os.stat(p).st_mode & 0o777) == "0o640" and not os.path.exists(p + ".s989tmp"))
# A4 CRLF and two lines: both written, CRLF kept
d, p = setup(None)
open(p, "wb").write(b"user nobody\r\nautoSSL 1\r\nx 1\r\n  autossl   1  \r\n")
r = run(base_state(), (), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A4 two autoSSL lines with CRLF: both written to 0, the CRLF and every other byte kept",
      open(p, "rb").read() == b"user nobody\r\nautoSSL 0\r\nx 1\r\n  autossl   0  \r\n")
# A5 check only
d, p = setup("1")
r = run(base_state(), ("--check",), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A5 --check, feature on: told, nothing written, nothing restarted", open(p).read() == CONF % "1" and not baks(d) and r["rest"] == []
      and "ON     the web server's own certificate feature" in r["out"])
# A6 --auto: written, ONE phone line; on again within 6 h: written again, no second phone line; after 6 h: phone again
d, p = setup("1")
r = run(base_state(), ("--auto",), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A6 --auto, feature on: written to 0, nothing restarted, ONE phone line", open(p).read() == CONF % "0" and r["rest"] == []
      and len([x for x in r["push"] if "certificate feature" in x["title"]]) == 1)
open(p, "w").write(CONF % "1")
st = json.load(open(os.path.join(d, "doctor_state.json")))
r2 = run(base_state(), ("--auto",), {"DOCTOR_LSWS_CONF": p, "DOCTOR_EPOCH": str(g["T0"] + 1800)}, d=d, doctor_state=st)
check("A7 --auto within 6 hours, on again: written again, no phone line", open(p).read() == CONF % "0" and r2["rest"] == []
      and not [x for x in r2["push"] if "certificate feature" in x["title"]])
open(p, "w").write(CONF % "1")
st = json.load(open(os.path.join(d, "doctor_state.json")))
r3 = run(base_state(), ("--auto",), {"DOCTOR_LSWS_CONF": p, "DOCTOR_EPOCH": str(g["T0"] + 7 * 3600)}, d=d, doctor_state=st)
check("A8 --auto after 6 hours, on again: written, one phone line", open(p).read() == CONF % "0"
      and len([x for x in r3["push"] if "certificate feature" in x["title"]]) == 1)
# A9 off: nothing; A10 no file: nothing
d, p = setup("0")
r = run(base_state(), (), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A9 feature off: nothing written, nothing restarted, ALL GOOD", open(p).read() == CONF % "0" and not baks(d) and r["rest"] == [] and "ALL GOOD." in r["out"])
d, p = setup(None)
r = run(base_state(), (), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A10 no LiteSpeed file: section unchanged, ALL GOOD", not os.path.exists(p) and r["rest"] == [] and "ALL GOOD." in r["out"])
# A12 cannot write (the temp name is taken by a folder -- fails for root too): said, the file unchanged, the run finishes
d, p = setup("1"); os.makedirs(p + ".s989tmp")
r = run(base_state(), (), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A12 the file cannot be written: said 'could NOT', unchanged, nothing restarted, the run finishes", open(p).read() == CONF % "1"
      and "could NOT switch it off" in r["out"] and os.path.isdir(p + ".s989tmp") and r["rest"] == [] and "Traceback" not in r["out"])
# A13 a byte that is not UTF-8 in the file: no crash, written
d, p = setup(None); open(p, "wb").write(b"# caf\xe9\nautoSSL 1\n")
r = run(base_state(), (), {"DOCTOR_LSWS_CONF": p}, d=d, )
check("A13 a non-UTF-8 byte in the file: no crash, written, the byte kept", open(p, "rb").read() == b"# caf\xe9\nautoSSL 0\n" and "Traceback" not in r["out"])
# A11 a web restart now waits up to WEB_WAIT: with WAIT 1 and WEB_WAIT 3 it tries 3 times, not TRIES (2)
s = base_state(); s["units"]["lshttpd"]["fix_on_restart"] = False; s["front_ok"] = False
d, p = setup(None)
t0 = time.time(); r = run(s, (), {"DOCTOR_LSWS_CONF": p, "DOCTOR_WAIT": "1", "DOCTOR_WEB_WAIT": "3"}, d=d)
fronts = len([c for c in r["calls"] if c.startswith("curl https://followup.dr-manoj.in/finance/healthz")])
check("A11 after a web server restart the doctor looks again for up to WEB_WAIT (3 looks, not TRIES=2)", fronts == 1 + 3)

# A14 something keeps setting it on: the backups stay at five, one per distinct content
d, p = setup("1")
for i in range(8):
    open(p, "w").write((CONF % "1") + "# %d\n" % (i % 2))
    run(base_state(), (), {"DOCTOR_LSWS_CONF": p, "DOCTOR_EPOCH": str(g["T0"] + i)}, d=d); time.sleep(1.05)
check("A14 set on again and again: at most five backups kept", 1 <= len(baks(d)) <= 5)
d, p = setup("1")
run(base_state(), (), {"DOCTOR_LSWS_CONF": p}, d=d); open(p, "w").write(CONF % "1"); time.sleep(1.05)
run(base_state(), (), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A15 the same old bytes twice: one backup, not two", len(baks(d)) == 1)
# A16 --auto cannot switch it off: one HIGH phone line
d, p = setup("1"); os.makedirs(p + ".s989tmp")
r = run(base_state(), ("--auto",), {"DOCTOR_LSWS_CONF": p}, d=d)
check("A16 --auto cannot switch it off: one phone line saying so", len([x for x in r["push"] if "could NOT be switched off" in x["title"]]) == 1)

# ---------------------------------------------------------------- part B: cert_doctor's site list
import importlib.util
def load_cd():
    spec = importlib.util.spec_from_file_location("cd_s989", CD); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
tmp = tempfile.mkdtemp(prefix="walk989_")
lsws = os.path.join(tmp, "lsws"); os.makedirs(os.path.join(lsws, "conf"))
os.makedirs(os.path.join(tmp, "wa"))
import shutil
shutil.copy(CLAND, os.path.join(tmp, "wa", "cert_land.py"))
open(os.path.join(tmp, "wa", "cert_watch.py"), "w").write('SITES = [("old.test", False, "retired"), ("a.test", True, "")]\n')
open(os.path.join(lsws, "conf", "httpd_config.conf"), "w").write(
    "virtualHost Example{\n vhRoot x\n}\nvirtualHost a.test {\n}\n  VirtualHost b.test{\n}\nvirtualhost c.test {\n}\nvirtualHost old.test {\n}\n# virtualHost d.test {\n")
os.environ.update({"CERT_DOCTOR_LAND": "/bin/false", "CERT_DOCTOR_RENEW": "/bin/false", "CERT_LAND_RESTART": "/bin/false",
                   "CERT_DOCTOR_WA": os.path.join(tmp, "wa"), "CERT_LAND_LSWS": lsws, "CERT_DOCTOR_STATE": os.path.join(tmp, "st.json"),
                   "CERT_DOCTOR_LOG": os.path.join(tmp, "cd.log"), "CERT_DOCTOR_LOCK": os.path.join(tmp, "cd.lock"),
                   "CERT_DOCTOR_PUSH_LOG": os.path.join(tmp, "push.jsonl"), "CERT_DOCTOR_SERVED_DIR": os.path.join(tmp, "served"),
                   "CERT_DOCTOR_OFF": os.path.join(tmp, "off"), "CERT_DOCTOR_BUILD_LOCK": os.path.join(tmp, "bl")})
m = load_cd()
names = m.vhosts()
check("B1 the box's spelling is read: a, b, c (any case, brace touching), Example and the retired site left out, a comment ignored",
      names == ["a.test", "b.test", "c.test"])
out = []
res = m.run("look", say=out.append)
check("B2 a site with no certificate set is SAID, not silent", sum(1 for l in out if "no certificate set" in l) == 3)
open(os.path.join(lsws, "conf", "httpd_config.conf"), "w").write("serverName x\n")
out = []; res = m.run("now", say=out.append)
st = json.load(open(os.path.join(tmp, "st.json")))
check("B3 an empty site list is a fault: said, and the health leg's last_fail set", res.get("no_sites") and any("no site could be read" in l for l in out)
      and "no site read from the web server's list" in " ".join(st.get("last_fail") or []))
shutil.rmtree(tmp, ignore_errors=True)
n = sum(R); print("WALK S989: %d/%d, %d FAIL" % (n, len(R), len(R) - n)); sys.exit(0 if n == len(R) else 1)
