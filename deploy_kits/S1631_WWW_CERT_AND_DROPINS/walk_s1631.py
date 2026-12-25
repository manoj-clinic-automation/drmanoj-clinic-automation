#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1631.py -- the walk of kit S1631_WWW_CERT_AND_DROPINS (the parent, S777, 25-Dec-2026). Everything on made-up files in
temporary folders; nothing of the box is read or written, no message is sent, no certificate is issued.

  python3 walk_s1631.py <folder holding callback_clock.py, job_marks.py, clinic_state_backup.py, www_cert.py, presence.py>

Prints one line per check and RESULT <name> <passed>/<total>. On the LIVE files (the control) it must go red: the live
callback_clock.py does not add the reception staff, the live job_marks.py judges a new line from the marks' start, the live
clinic_state_backup.py takes no drop-in, and www_cert.py is not there.
"""
import datetime as dt
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

SRC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
TMP = tempfile.mkdtemp(prefix="walk_s1631_")
PASS, TOTAL = [0], [0]


def ck(label, ok, more=""):
    TOTAL[0] += 1
    if ok:
        PASS[0] += 1
        print("  ok   %s" % label)
    else:
        print("  FAIL %s %s" % (label, more))


def load(name, path, env=None):
    for k, v in (env or {}).items():
        os.environ[k] = v
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location(name + "_w%d" % TOTAL[0], path)
    m = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(m)
    except Exception as ex:                              # noqa: BLE001
        print("  (could not load %s: %s)" % (name, ex))
        return None
    return m


# =================================================================================== A. 'reception' is people too
print("A  callback_clock.send: a message for 'reception' also reaches the reception staff at the clinic now")
pdir = os.path.join(TMP, "portal")
os.makedirs(os.path.join(pdir, "_off"))
for f in ("presence.py",):
    if os.path.isfile(os.path.join(SRC, f)):
        shutil.copy(os.path.join(SRC, f), pdir)
punch = os.path.join(TMP, "punches.csv")
with open(os.path.join(pdir, "calls_console.py"), "w") as fh:
    fh.write('''import datetime as _dt, os
_CFG = None
PUNCH_CSV_DEFAULT = %r
STAFF_MASTER_DEFAULT = "/nonexistent"
def _cfg_path(key, default):
    return os.environ.get(key) or default
def load_duty(master, punch, days):
    return {"shivani": {"uid": "11", "name": "Shivani"}, "alisha": {"uid": "12", "name": "Alisha"},
            "shavez": {"uid": "13", "name": "Shavez"}}, None, True
def duty_window(ent, d, p_in):
    day = _dt.date.fromisoformat(d)
    s = {"Shivani": (8, 0, 16, 0), "Alisha": (11, 0, 20, 0), "Shavez": (9, 0, 20, 30)}[ent["name"]]
    a = _dt.datetime.combine(day, _dt.time(s[0], s[1])); b = _dt.datetime.combine(day, _dt.time(s[2], s[3]))
    return (max(a, p_in), b) if p_in < b else None
def roster_window(ent, d):
    return duty_window(ent, d, _dt.datetime.combine(_dt.date.fromisoformat(d), _dt.time(0, 0)))
''' % punch)
day = "2026-12-24"
with open(punch, "w") as fh:
    fh.write("user_id,datetime,io_mode,verify_mode,received_at\n")
    fh.write("11,%s 08:10:00,0,1,x\n11,%s 16:05:00,0,1,x\n" % (day, day))   # Shivani in and out
    fh.write("12,%s 11:05:00,0,1,x\n" % day)                              # Alisha in, not out
env = {"RING_PORTAL_DIR": pdir, "S1631_OFF": os.path.join(pdir, "_off", "S1631"), "SR_DB_PATH": "/nonexistent",
       "PRESENCE_SILENCE_STATE": "/nonexistent", "PORTAL_STAFF_NTFY_URL": ""}
CB = load("callback_clock", os.path.join(SRC, "callback_clock.py"), env)
got = []


def pusher(w, payload):
    got.append(w)
    return 1, 0


if CB is None:
    ck("callback_clock.py loads", False)
else:
    CB.SUBS_OF = lambda u: [1]
    have = hasattr(CB, "with_reception_people")
    ck("the reception-people road is there", have)
    if hasattr(CB, "PEOPLE_NOW"):
        CB.PEOPLE_NOW = lambda keys, now: (["alisha"], "at the clinic")
    got.clear(); CB.send(pusher, ["shavez", "reception"], "t", "b", "/u", "tag")
    ck("Alisha at the clinic: shavez, reception AND alisha are sent to", got == ["shavez", "reception", "alisha"], repr(got))
    if hasattr(CB, "PEOPLE_NOW"):
        CB.PEOPLE_NOW = lambda keys, now: ([], "at the clinic")
    got.clear(); CB.send(pusher, ["shavez", "reception"], "t", "b", "/u", "tag")
    ck("nobody at the clinic: shavez and reception only", got == ["shavez", "reception"], repr(got))
    if hasattr(CB, "PEOPLE_NOW"):
        CB.PEOPLE_NOW = lambda keys, now: (["shivani", "alisha"], "at the clinic")
    got.clear(); CB.send(pusher, ["shavez"], "t", "b", "/u", "tag")
    ck("a message not for reception: unchanged", got == ["shavez"], repr(got))
    got.clear(); CB.send(pusher, ["reception", "alisha"], "t", "b", "/u", "tag")
    ck("a login already in the list is not sent twice", got == ["reception", "alisha", "shivani"], repr(got))
    open(env["S1631_OFF"], "w").close()
    got.clear(); CB.send(pusher, ["reception"], "t", "b", "/u", "tag")
    ck("the off file: reception alone, as before", got == ["reception"], repr(got))
    os.remove(env["S1631_OFF"])

    def boom(keys, now):
        raise RuntimeError("x")
    if hasattr(CB, "PEOPLE_NOW"):
        CB.PEOPLE_NOW = boom
    got.clear(); CB.send(pusher, ["reception"], "t", "b", "/u", "tag")
    ck("a fault in the duty read: the message still goes, as it came", got == ["reception"], repr(got))
    # the real duty read, through presence.py and a made-up roster: 21:00 -- Shivani punched out, Alisha in (past her shift)
    if hasattr(CB, "PEOPLE_NOW"):
        CB.PEOPLE_NOW = None
    if hasattr(CB, "_people_now"):
        here, why = CB._people_now(["shivani", "alisha"], dt.datetime(2026, 12, 24, 21, 0))
        ck("the real read at 21:00: Alisha (in, not out) is at the clinic; Shivani (out at 16:05) is not",
           here == ["alisha"] and why == "at the clinic", repr((here, why)))
        here, why = CB._people_now(["shivani", "alisha"], dt.datetime(2026, 12, 24, 12, 0))
        ck("the real read at 12:00: both", here == ["shivani", "alisha"], repr((here, why)))
        os.rename(punch, punch + ".gone")
        here, why = CB._people_now(["shivani", "alisha"], dt.datetime(2026, 12, 24, 21, 0))
        ck("the punches unreadable: both (the clock's own rule)", here == ["shivani", "alisha"] and why == "duty not known", repr((here, why)))
        os.rename(punch + ".gone", punch)
    else:
        for _ in range(3):
            ck("the real duty read", False)
    # ntfy: a reception person with no device is in the one ntfy line
    sent_nt = []
    CB.NTFY_POST = lambda url, t, b, c: sent_nt.append(b) or True
    CB.SUBS_OF = lambda u: [] if u == "alisha" else [1]
    if hasattr(CB, "PEOPLE_NOW"):
        CB.PEOPLE_NOW = lambda keys, now: (["alisha"], "at the clinic")
    os.environ["PORTAL_STAFF_NTFY_URL"] = "https://ntfy.invalid/x"
    got.clear(); r = CB.send(pusher, ["reception"], "t", "b", "/u", "tag")
    os.environ["PORTAL_STAFF_NTFY_URL"] = ""
    ck("the ntfy fallback names alisha when her phone has no device", bool(sent_nt) and "(alisha)" in sent_nt[0] and r[2] == 1, repr((sent_nt, r)))

# =================================================================================== B. a new cron line judged from when it came
print("B  job_marks.judge: a cron line is judged only from when it first stood in the crontab")
JM = load("job_marks", os.path.join(SRC, "job_marks.py"))
pul = os.path.join(TMP, "pulse")
os.makedirs(pul)


def rseen():
    try:
        return json.load(open(os.path.join(pul, ".seen.json")))
    except Exception:                                    # noqa: BLE001
        return {}


def epoch_ist(t):
    return int((t - dt.timedelta(hours=5, minutes=30) - dt.datetime(1970, 1, 1)).total_seconds())


since = dt.datetime(2026, 12, 25, 19, 57)
with open(os.path.join(pul, ".since"), "w") as fh:
    fh.write("%d\n" % epoch_ist(since))
OLD = "*/10 * * * * cd /root/finance && python3 a_job.py >> x.log 2>&1 ; /root/finance/pulse_mark.sh a_job.py $?\n"
NEW = "12 * * * * cd /root/finance && python3 doctor_probe.py --sites >> y.log 2>&1 ; /root/finance/pulse_mark.sh doctor_probe.py $?\n"
if JM is None:
    ck("job_marks.py loads", False)
else:
    def keys(items):
        return sorted(i["key"] for i in items)
    t1 = dt.datetime(2026, 12, 25, 20, 40)
    with open(os.path.join(pul, "a_job.py"), "w") as fh:          # a_job ran at 20:30, fine
        fh.write("%d 0 %d 0\n" % (epoch_ist(dt.datetime(2026, 12, 25, 20, 31)), epoch_ist(dt.datetime(2026, 12, 25, 20, 31))))
    # 1: no record yet -- every line is as old as the marks (unchanged behaviour): doctor_probe's 20:12 slot is judged
    items, jobs = JM.judge(OLD + NEW, t1, pulse_dir=pul, procs=[], systemd=[])
    ck("no record file: as before -- a line with no run since its 20:12 slot is missed", keys(items) == ["doctor_probe.py"], repr(keys(items)))
    seen = None
    try:
        seen = rseen()
    except Exception:                                    # noqa: BLE001
        pass
    ck("the record is written: both lines as old as the marks (0)", bool(seen) and seen.get("doctor_probe.py") == 0
       and seen.get("a_job.py") == 0, repr(seen))
    # 2: the line came at 20:25 (what the installer writes for S1627's two lines) -> its 20:12 slot is not its own: waiting
    if seen is not None:
        seen["doctor_probe.py"] = epoch_ist(dt.datetime(2026, 12, 25, 20, 25))
        json.dump(seen, open(os.path.join(pul, ".seen.json"), "w"))
    items, jobs = JM.judge(OLD + NEW, t1, pulse_dir=pul, procs=[], systemd=[])
    st = {j["key"]: j["state"] for j in jobs}
    ck("the line came at 20:25: its 20:12 slot is not judged (waiting), no finding", keys(items) == [] and st.get("doctor_probe.py") == "waiting",
       repr((keys(items), st)))
    t2 = dt.datetime(2026, 12, 25, 21, 40)
    with open(os.path.join(pul, "a_job.py"), "w") as fh:
        fh.write("%d 0 %d 0\n" % (epoch_ist(dt.datetime(2026, 12, 25, 21, 31)), epoch_ist(dt.datetime(2026, 12, 25, 21, 31))))
    items, jobs = JM.judge(OLD + NEW, t2, pulse_dir=pul, procs=[], systemd=[])
    ev = [i["evidence"] for i in items if i["key"] == "doctor_probe.py"]
    ck("its own 21:12 slot with no run IS missed, said 'since the line came'", keys(items) == ["doctor_probe.py"] and ev
       and "since the line came" in ev[0], repr(ev))
    with open(os.path.join(pul, "doctor_probe.py"), "w") as fh:
        fh.write("%d 0 %d 0\n" % (epoch_ist(dt.datetime(2026, 12, 25, 21, 13)), epoch_ist(dt.datetime(2026, 12, 25, 21, 13))))
    items, jobs = JM.judge(OLD + NEW, t2, pulse_dir=pul, procs=[], systemd=[])
    ck("a run after its slot: no finding", keys(items) == [], repr(keys(items)))
    # 3: a line added later (the record exists without it) is stamped with the moment it is first seen
    LATER = "5 * * * * cd /root/finance && python3 later.py ; /root/finance/pulse_mark.sh later.py $?\n"
    items, jobs = JM.judge(OLD + NEW + LATER, t2, pulse_dir=pul, procs=[], systemd=[])
    seen = rseen()
    st = {j["key"]: j["state"] for j in jobs}
    ck("a line first seen now is stamped now and waits for its own slot", seen.get("later.py") == epoch_ist(t2)
       and st.get("later.py") == "waiting" and "later.py" not in keys(items), repr((seen.get("later.py"), st)))
    items, jobs = JM.judge(OLD + NEW + LATER, dt.datetime(2026, 12, 25, 23, 0), pulse_dir=pul, procs=[], systemd=[])
    ck("... and is missed once its own 22:05 slot passes with no run", "later.py" in keys(items), repr(keys(items)))
    # 4: a line taken out leaves the record (put back later, it is new again)
    JM.judge(OLD + NEW, dt.datetime(2026, 12, 25, 23, 1), pulse_dir=pul, procs=[], systemd=[])
    seen = rseen()
    ck("a line taken out leaves the record", "later.py" not in seen and "doctor_probe.py" in seen, repr(sorted(seen)))
    with open(os.path.join(pul, "later.py"), "w") as fh:          # it ran before it was taken out: it has a mark
        fh.write("%d 0 %d 0\n" % (epoch_ist(dt.datetime(2026, 12, 25, 22, 6)), epoch_ist(dt.datetime(2026, 12, 25, 22, 6))))
    JM.judge(OLD + NEW + LATER, dt.datetime(2026, 12, 25, 23, 2), pulse_dir=pul, procs=[], systemd=[])
    seen = rseen()
    ck("a line put back that has left a mark before is not new (as old as the marks)", seen.get("later.py") == 0, repr(seen.get("later.py")))
    # 5: a folder it cannot write: judged all the same, nothing raised
    ro = os.path.join(TMP, "pulse_ro")
    shutil.copytree(pul, ro)
    os.remove(os.path.join(ro, ".seen.json"))
    os.chmod(ro, 0o555)
    try:
        items, jobs = JM.judge(OLD + NEW, t2, pulse_dir=ro, procs=[], systemd=[])
        ck("a folder it cannot write: judged, nothing raised", len(jobs) == 2)
    except Exception as ex:                              # noqa: BLE001
        ck("a folder it cannot write: judged, nothing raised", False, repr(ex))
    os.chmod(ro, 0o755)

# =================================================================================== C. the drop-ins in the encrypted backup
print("C  clinic_state_backup: every systemd drop-in, found at run time, goes into the bundle's shape")
SB = load("clinic_state_backup", os.path.join(SRC, "clinic_state_backup.py"))
sysd = os.path.join(TMP, "systemd")
for d, f, body in (("clinic-finance.service.d", "s1479.conf", "[Service]\nCPUWeight=500\n"),
                   ("crond.service.d", "s1479.conf", "[Service]\nCPUWeight=20\n"),
                   ("user.slice.d", "s1479.conf", "[Slice]\nCPUWeight=20\n"),
                   ("clinic-watchdog.service.d", "s578-doctor-first.conf", "[Service]\nX=1\n"),
                   ("fitlog.service.d", "o.conf", "[Service]\n"),
                   ("wa-send-api.service.d", "token.conf", "[Service]\n"),
                   ("wa-send-api.service.d", "notes.txt", "x\n")):
    os.makedirs(os.path.join(sysd, d), exist_ok=True)
    with open(os.path.join(sysd, d, f), "w") as fh:
        fh.write(body)
with open(os.path.join(sysd, "clinic-finance.service"), "w") as fh:
    fh.write("[Unit]\n")
if SB is None:
    ck("clinic_state_backup.py loads", False)
else:
    SB.CRONTAB_CMD = ["true"]
    SB.SRC_FILES, SB.SRC_DIRS, SB.SRC_TREES = [], [], []
    dest = os.path.join(TMP, "bundle")
    conf = {"SYSTEMD_DIR": sysd, "VHOST_DIR": os.path.join(TMP, "novhosts")}
    try:
        g = SB.gather(conf, dest)
        err = ""
    except BaseException as ex:                          # noqa: BLE001 -- die() exits
        g, err = None, repr(ex)
    ck("the gather runs", g is not None, err)
    base = os.path.join(dest, "shape", "systemd", "dropins")
    want = ["clinic-finance.service.d/s1479.conf", "clinic-watchdog.service.d/s578-doctor-first.conf",
            "crond.service.d/s1479.conf", "user.slice.d/s1479.conf"]
    have = sorted(os.path.relpath(os.path.join(r, f), base) for r, _d, fs in os.walk(base) for f in fs) if os.path.isdir(base) else []
    ck("the four clinic drop-ins are in the shape, each under its own unit (three s1479.conf, no collision)", have == want, repr(have))
    ck("the personal cluster's, a secret-named and a non-.conf file are not", not any(x.startswith(("fitlog", "wa-send-api")) for x in have))
    inv = ""
    try:
        inv = open(os.path.join(dest, "INVENTORY.txt")).read()
    except OSError:
        pass
    ck("the inventory lists them (the restore drill compares the bundle with it)",
       inv.count("shape/systemd/dropins/") == 4 and "user.slice.d/s1479.conf" in inv)
    same = bool(have) and open(os.path.join(base, "crond.service.d", "s1479.conf")).read() == "[Service]\nCPUWeight=20\n"
    ck("byte for byte", same)
    ck("the unit file itself is still taken", os.path.isfile(os.path.join(dest, "shape", "systemd", "clinic-finance.service")))
    shutil.rmtree(sysd)
    dest2 = os.path.join(TMP, "bundle2")
    try:
        g2 = SB.gather({"SYSTEMD_DIR": sysd, "VHOST_DIR": os.path.join(TMP, "novhosts")}, dest2)
        ck("no drop-ins at all (none left on the box): the night still runs", g2 is not None)
    except BaseException as ex:                          # noqa: BLE001
        ck("no drop-ins at all (none left on the box): the night still runs", False, repr(ex))

# =================================================================================== D. the www certificate
print("D  www_cert.py: the website's certificate re-issued with www, and put back when the issue fails")
WC = os.path.join(SRC, "www_cert.py")
if not os.path.isfile(WC):
    for _ in range(9):
        ck("www_cert.py is there", False)
else:
    r = subprocess.run([sys.executable, "-B", WC, "--selftest"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    ck("its self-test", r.returncode == 0 and b"SELFTEST OK" in r.stdout, r.stdout.decode()[-200:])
    W = os.path.join(TMP, "wc")
    os.makedirs(W)

    def mkcert(name, sans):
        k, c = os.path.join(W, name + ".key"), os.path.join(W, name + ".pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                        "-keyout", k, "-out", c, "-days", "80", "-subj", "/CN=drmanojagarwal.com",
                        "-addext", "subjectAltName=" + ",".join("DNS:" + s for s in sans)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return c
    one = mkcert("one", ["drmanojagarwal.com"])
    both = mkcert("both", ["drmanojagarwal.com", "www.drmanojagarwal.com"])
    served = os.path.join(W, "served")

    def serve(pem):
        os.makedirs(served, exist_ok=True)
        for h in ("drmanojagarwal.com", "www.drmanojagarwal.com"):
            shutil.copy(pem, os.path.join(served, h + ".pem"))
    acme_home = os.path.join(W, "acme")
    adir = os.path.join(acme_home, "drmanojagarwal.com_ecc")
    webroot = os.path.join(W, "public_html")

    def fresh_acme(api="https://acme-v02.api.letsencrypt.org/directory"):
        shutil.rmtree(acme_home, ignore_errors=True)
        os.makedirs(adir)
        os.makedirs(webroot, exist_ok=True)
        with open(os.path.join(adir, "drmanojagarwal.com.conf"), "w") as fh:
            fh.write("Le_Domain='drmanojagarwal.com'\nLe_Alt='no'\nLe_Webroot='%s'\nLe_Keylength='ec-256'\nLe_API='%s'\n" % (webroot, api))
        with open(os.path.join(adir, "fullchain.cer"), "w") as fh:
            fh.write("old chain\n")
    calls = os.path.join(W, "acme_called")
    stub_ok = os.path.join(W, "acme_ok.sh")
    stub_bad = os.path.join(W, "acme_bad.sh")
    land = os.path.join(W, "land.sh")
    probe_yes = os.path.join(W, "probe_yes.sh")
    probe_no = os.path.join(W, "probe_no.sh")
    open(stub_ok, "w").write("#!/bin/sh\necho \"$@\" >> %s\necho new > %s/fullchain.cer\nexit 0\n" % (calls, adir))
    open(stub_bad, "w").write("#!/bin/sh\necho \"$@\" >> %s\necho \"Le_Alt='www.drmanojagarwal.com'\" >> %s/drmanojagarwal.com.conf\n"
                              "echo broken > %s/fullchain.cer\necho 'Verify error: Invalid response'\nexit 1\n" % (calls, adir, adir))
    open(land, "w").write("#!/bin/sh\ncp %s %s/drmanojagarwal.com.pem\ncp %s %s/www.drmanojagarwal.com.pem\necho landed\n"
                          % (both, served, both, served))
    open(probe_yes, "w").write("#!/bin/sh\ncat \"$2\"\n")
    open(probe_no, "w").write("#!/bin/sh\necho '<html>another site</html>'\n")
    for s in (stub_ok, stub_bad, land, probe_yes, probe_no):
        os.chmod(s, 0o755)
    base_env = dict(os.environ, WWW_CERT_ACME_HOME=acme_home, WWW_CERT_SERVED_DIR=served, WWW_CERT_BAK=os.path.join(W, "bak"),
                    WWW_CERT_LAND=land, WWW_CERT_WAIT="0", WWW_CERT_LSWS=os.path.join(W, "lsws"))

    def go(acme, probe, mode="--fix"):
        if os.path.exists(calls):
            os.remove(calls)
        e = dict(base_env, WWW_CERT_ACME=acme, WWW_CERT_PROBE=probe)
        p = subprocess.run([sys.executable, "-B", WC, mode], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    def sums():
        out = {}
        for rr, _d, fs in os.walk(adir):
            for f in fs:
                out[f] = open(os.path.join(rr, f)).read()
        return out
    # 1 the issue fails: acme.sh's folder put back exactly; exit 1
    fresh_acme(); serve(one); before = sums()
    rc, out = go(stub_bad, probe_yes)
    ck("the issue fails: exit 1, said, and acme.sh's folder put back exactly (the nightly renewal keeps the old names)",
       rc == 1 and sums() == before and "put back as it was: yes" in out, out[-300:])
    ck("... and the www test file is gone from the web folder", not os.listdir(webroot), repr(os.listdir(webroot)))
    # 2 www does not reach the website: stopped before anything, no copy taken, acme.sh never called
    fresh_acme(); serve(one); before = sums()
    rc, out = go(stub_ok, probe_no)
    ck("www does not reach the website: STOPPED, nothing issued, nothing changed", rc == 3 and not os.path.exists(calls)
       and sums() == before and not os.listdir(webroot), out[-300:])
    # 3 the good road: issued for both names against production with the same key length, landed, www answers as itself
    fresh_acme(); serve(one)
    rc, out = go(stub_ok, probe_yes)
    argv = open(calls).read() if os.path.exists(calls) else ""
    ck("the good road: issued for both names, production, ec-256, the web folder", "-d drmanojagarwal.com -d www.drmanojagarwal.com" in argv
       and "--server letsencrypt" in argv and "--keylength ec-256" in argv and ("-w " + webroot) in argv, argv)
    ck("... landed, and both names answer with their own certificate: exit 0", rc == 0 and "DONE" in out, out[-300:])
    ck("... a copy of acme.sh's folder kept, 0600", any(f.endswith(".tgz") and (os.stat(os.path.join(W, "bak", f)).st_mode & 0o077) == 0
                                                       for f in os.listdir(os.path.join(W, "bak"))))
    # 4 already right: nothing done
    rc, out = go(stub_ok, probe_yes)
    ck("already right: nothing to do, acme.sh not called", rc == 0 and "nothing to do" in out and not os.path.exists(calls), out[-200:])
    # 5 a STAGING record, 6 no record: stopped
    fresh_acme("https://acme-staging-v02.api.letsencrypt.org/directory"); serve(one)
    rc, out = go(stub_ok, probe_yes)
    ck("a STAGING record: stopped, nothing issued", rc == 3 and "STAGING" in out and not os.path.exists(calls), out[-200:])
    shutil.rmtree(acme_home); serve(one)
    rc, out = go(stub_ok, probe_yes)
    ck("no acme.sh record: stopped, nothing issued", rc == 3 and not os.path.exists(calls), out[-200:])
    rc, out = go(stub_ok, probe_yes, "--look")
    ck("--look prints no key or certificate text", rc == 0 and "BEGIN" not in out and "PRIVATE" not in out, out[-200:])

shutil.rmtree(TMP, ignore_errors=True)
print("RESULT walk_s1631 %d/%d" % (PASS[0], TOTAL[0]))
