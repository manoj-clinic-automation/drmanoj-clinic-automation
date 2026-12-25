#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
www_cert.py  --  the website's certificate carries its www name too
Dr. Manoj Agarwal Clinic . Bareilly . kit S1631_WWW_CERT_AND_DROPINS (the parent, S777, 25-Dec-2026) . F-2435

WHY
  25-Dec-2026 20:25: the doctor's new 'sites' check (S1627) found https://www.drmanojagarwal.com/ answering with a certificate for
  another name (browsers warn). DNS is right: www is a CNAME of drmanojagarwal.com, which points at this server. The certificate
  was issued for drmanojagarwal.com alone, so the www name was never in it.

WHAT IT DOES (--fix; run once by the kit's installer)
  LOOK   the certificate the site serves for the bare name and for www (asked the way a browser asks, on this box); acme.sh's own
         record of the site (its domains, key length, which Let's Encrypt server, the web folder) -- never a key.
  STOP   (nothing changed) when: www is already in the served certificate; acme.sh has no record of the site; the record points at
         Let's Encrypt STAGING (S236); the web folder is not there; or a test file put in the web folder cannot be read back
         through www on this box's own web server (the www name does not reach the website -- issuing would only fail).
  ISSUE  acme.sh's folder for the site is copied aside first (a tar, 0600); then acme.sh issues ONE certificate for both names
         against Let's Encrypt PRODUCTION, the same key length, the same web folder. If the issue fails, the folder is put back
         exactly as it was (so the nightly renewal keeps renewing the old, working certificate) and nothing else is touched.
  LAND   cert_land.py (S974) is run -- its own guards (newer, fresh, key matches, right name, not staging), its backups, its one
         web-server restart and its read-back. Then www is asked again: the served certificate must carry www and be in date.
  Afterwards the nightly renewal renews both names by itself (acme.sh keeps the names it issued with).

  python3 www_cert.py --look        the look only: nothing written, nothing issued
  python3 www_cert.py --fix         look, then issue and land if needed (the installer's step)
  python3 www_cert.py --selftest    the pure parts, on made-up files
Exit: 0 done / nothing needed . 3 stopped (nothing changed, the reason printed) . 1 tried and failed (put back; the reason printed).
No key or certificate text is ever printed -- names, days and verdicts only. Stdlib only.
"""
import datetime as dt
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

KIT = "S1631_WWW_CERT_AND_DROPINS"
VERSION = "1.0"
E = os.environ.get
SITE = E("WWW_CERT_SITE", "drmanojagarwal.com")
ACME_HOME = E("WWW_CERT_ACME_HOME", "/root/.acme.sh")
ACME = E("WWW_CERT_ACME", os.path.join(ACME_HOME, "acme.sh"))
LSWS = E("WWW_CERT_LSWS", "/usr/local/lsws")
WA = E("WWW_CERT_WA", "/root/wa")
LAND = E("WWW_CERT_LAND", "/usr/bin/flock -w 120 /root/wa/cert_land.lock /root/wa/venv/bin/python3 -B /root/wa/cert_land.py")
BAK_DIR = E("WWW_CERT_BAK", "/root/deploy")
SERVED_HOST = E("WWW_CERT_HOST", "127.0.0.1")
OPENSSL = E("WWW_CERT_OPENSSL", "openssl")
CURL = E("WWW_CERT_CURL", "curl")
SERVED_DIR = E("WWW_CERT_SERVED_DIR")            # walk only: "served" = <dir>/<name>.pem
PROBE_CMD = E("WWW_CERT_PROBE")                  # walk only: a command that prints what the probe url answers
ISSUE_TIMEOUT = int(E("WWW_CERT_ISSUE_TIMEOUT", "600"))
LAND_TIMEOUT = int(E("WWW_CERT_LAND_TIMEOUT", "300"))
STAGING_WORDS = ("staging", "fake le", "pretend", "happy hacker")
OK, STOPPED, FAILED = 0, 3, 1


def say(*a):
    print(" ".join(str(x) for x in a), flush=True)


def run(args, data=None, timeout=30):
    try:
        p = subprocess.run(args, input=data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        return p.returncode, p.stdout or b""
    except (OSError, subprocess.SubprocessError) as ex:
        return 127, str(ex).encode()


def www():
    return "www." + SITE


# ---------------------------------------------------------------- what a browser is served
def served_pem(name):
    if SERVED_DIR:
        p = os.path.join(SERVED_DIR, name + ".pem")
        return open(p, "rb").read() if os.path.isfile(p) else None
    rc, out = run([OPENSSL, "s_client", "-servername", name, "-connect", SERVED_HOST + ":443"], data=b"", timeout=20)
    t = out.decode("utf-8", "replace")
    a, b = t.find("-----BEGIN CERTIFICATE-----"), t.find("-----END CERTIFICATE-----")
    if a < 0 or b < 0:
        return None
    return t[a:b + len("-----END CERTIFICATE-----")].encode() + b"\n"


def cert_info(pem):
    """-> {names, end (UTC datetime), issuer} or None. Read through openssl; nothing printed."""
    if not pem:
        return None
    rc, out = run([OPENSSL, "x509", "-noout", "-enddate", "-issuer", "-ext", "subjectAltName"], data=pem)
    if rc != 0:
        rc, out = run([OPENSSL, "x509", "-noout", "-enddate", "-issuer", "-text"], data=pem)
        if rc != 0:
            return None
    return parse_x509(out.decode("utf-8", "replace"))


def parse_x509(text):
    names, end, issuer = [], None, ""
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("notAfter="):
            try:
                end = dt.datetime.strptime(s[len("notAfter="):].replace(" GMT", "").strip(), "%b %d %H:%M:%S %Y")
            except ValueError:
                end = None
        elif s.startswith("issuer="):
            issuer = s[len("issuer="):].strip()
        elif "DNS:" in s:
            for part in s.split(","):
                part = part.strip()
                if part.startswith("DNS:"):
                    names.append(part[4:].strip().lower())
    return {"names": names, "end": end, "issuer": issuer}


def covers(names, host):
    host = host.lower()
    for n in names or ():
        n = n.lower()
        if n == host or (n.startswith("*.") and host.count(".") == n.count(".") and host.endswith(n[1:])):
            return True
    return False


def days_left(end, now=None):
    if end is None:
        return None
    return (end - (now or dt.datetime.utcnow())).total_seconds() / 86400.0


# ---------------------------------------------------------------- acme.sh's own record of the site
def acme_dir():
    for d in (os.path.join(ACME_HOME, SITE + "_ecc"), os.path.join(ACME_HOME, SITE)):
        if os.path.isfile(os.path.join(d, SITE + ".conf")):
            return d
    return None


def read_conf(path):
    out = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
                    v = v[1:-1]
                out[k.strip()] = v
    except OSError:
        return None
    return out


def conf_facts(conf):
    """The parts that matter, from acme.sh's <site>.conf. No secret is in these keys."""
    alt = [x.strip().lower() for x in (conf.get("Le_Alt") or "").split(",") if x.strip() and x.strip() != "no"]
    api = conf.get("Le_API") or ""
    return {"domain": (conf.get("Le_Domain") or "").lower(), "alt": alt, "keylength": conf.get("Le_Keylength") or "",
            "webroot": conf.get("Le_Webroot") or "", "api": api,
            "staging": any(w in api.lower() for w in ("staging", "stg")) or "acme-staging" in api.lower()}


def vh_root():
    conf = os.path.join(LSWS, "conf", "httpd_config.conf")
    inside = False
    try:
        with open(conf, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                f = line.split()
                if len(f) >= 2 and f[0].lower() == "virtualhost":
                    inside = (f[1] == SITE)
                elif inside and len(f) >= 2 and f[0].lower() == "vhroot":
                    return f[1].rstrip("/")
    except OSError:
        pass
    return "/home/" + SITE


def web_folder(facts):
    for cand in (facts.get("webroot"), os.path.join(vh_root(), "public_html")):
        if cand and cand.lower() not in ("dns", "no", "standalone") and not cand.startswith("dns_") and os.path.isdir(cand):
            return cand
    return None


# ---------------------------------------------------------------- does www reach the website?
def probe_www(folder):
    """A test file in the web folder, read back through www on this box's own web server (http, redirects followed)."""
    tok = "s1631-" + os.urandom(8).hex()
    wk = os.path.join(folder, ".well-known")
    d = os.path.join(wk, "acme-challenge")
    made_wk, made_d = not os.path.isdir(wk), not os.path.isdir(d)
    path = os.path.join(d, tok)
    try:
        os.makedirs(d, exist_ok=True)
        with open(path, "w") as fh:
            fh.write(tok)
        os.chmod(path, 0o644)
        url = "http://%s/.well-known/acme-challenge/%s" % (www(), tok)
        if PROBE_CMD:
            rc, out = run(PROBE_CMD.split() + [url, path])
        else:
            rc, out = run([CURL, "-s", "-L", "-k", "--max-redirs", "3", "-m", "15",
                           "--resolve", "%s:80:%s" % (www(), SERVED_HOST), "--resolve", "%s:443:%s" % (www(), SERVED_HOST), url],
                          timeout=25)
        return out.decode("utf-8", "replace").strip() == tok
    except OSError:
        return False
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
        for made, p in ((made_d, d), (made_wk, wk)):           # only what this probe made, and only if empty
            if made:
                try:
                    os.rmdir(p)
                except OSError:
                    pass


# ---------------------------------------------------------------- the look
def look(now=None):
    r = {"site": SITE}
    for host in (SITE, www()):
        ci = cert_info(served_pem(host))
        r[host] = {"names_ok": bool(ci and covers(ci["names"], host)), "days": days_left(ci["end"], now) if ci else None,
                   "has_www": bool(ci and covers(ci["names"], www())), "read": ci is not None}
    d = acme_dir()
    r["acme_dir"] = d
    if d:
        conf = read_conf(os.path.join(d, SITE + ".conf"))
        r["facts"] = conf_facts(conf) if conf is not None else None
    else:
        r["facts"] = None
    return r


def words(r):
    a, w = r[SITE], r[www()]
    f = r.get("facts") or {}
    return ("%s serves %s (%s days)%s . %s serves %s . acme.sh record: %s" % (
        SITE, "its own name" if a["names_ok"] else ("nothing readable" if not a["read"] else "ANOTHER name"),
        ("%.0f" % a["days"]) if a["days"] is not None else "?", " with www" if a["has_www"] else " without www",
        www(), "its own name" if w["names_ok"] else ("nothing readable" if not w["read"] else "ANOTHER name"),
        ("names %s, key %s, %s" % (",".join([f.get("domain", "")] + f.get("alt", [])), f.get("keylength") or "default",
                                  "STAGING" if f.get("staging") else "production")) if f else "none"))


def decide(r):
    """-> (what, why). what: 'done' | 'stop' | 'issue'."""
    if r[www()]["names_ok"] and r[www()]["days"] is not None and r[www()]["days"] > 0:
        return "done", "www already carries its own name"
    if not r.get("acme_dir") or not r.get("facts"):
        return "stop", "acme.sh has no record of %s -- not issued here" % SITE
    f = r["facts"]
    if f["staging"]:
        return "stop", "acme.sh's record of %s points at Let's Encrypt STAGING -- not issued here (S236)" % SITE
    if f["domain"] and f["domain"] != SITE:
        return "stop", "acme.sh's record names %s, not %s" % (f["domain"], SITE)
    return "issue", "www is not in the certificate"


# ---------------------------------------------------------------- acting
def backup_dir(d, stamp):
    os.makedirs(BAK_DIR, exist_ok=True)
    p = os.path.join(BAK_DIR, "s1631_acme_%s_%s.tgz" % (os.path.basename(d), stamp))
    old = os.umask(0o077)
    try:
        with tarfile.open(p, "w:gz") as tf:
            tf.add(d, arcname=os.path.basename(d))
    finally:
        os.umask(old)
    os.chmod(p, 0o600)
    return p


def restore_dir(d, tgz):
    """The folder exactly as the tar holds it (the old one moved aside first, removed only after the tar is out)."""
    parent = os.path.dirname(d)
    aside = d + ".s1631_failed_" + time.strftime("%Y%m%d%H%M%S")
    if os.path.exists(d):
        os.rename(d, aside)
    try:
        with tarfile.open(tgz, "r:gz") as tf:
            for m in tf.getmembers():
                if m.name.startswith("/") or ".." in m.name.split("/") or not (m.isfile() or m.isdir()):
                    raise RuntimeError("the backup holds an unexpected member")
            tf.extractall(parent)
    except Exception:
        if os.path.exists(aside) and not os.path.exists(d):
            os.rename(aside, d)
        raise
    shutil.rmtree(aside, ignore_errors=True)


def tree_sums(d):
    import hashlib
    out = {}
    for root, _ds, fs in os.walk(d):
        for f in fs:
            p = os.path.join(root, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, d)] = hashlib.md5(fh.read()).hexdigest()
    return out


def issue_cmd(folder, facts):
    cmd = [ACME, "--issue", "-d", SITE, "-d", www(), "-w", folder, "--server", "letsencrypt", "--force"]
    kl = (facts.get("keylength") or "").strip()
    if kl and kl.lower() not in ("no", "none"):
        cmd += ["--keylength", kl]
    return cmd


def fix(now=None):
    r = look(now)
    say("   look:", words(r))
    what, why = decide(r)
    if what == "done":
        say("   nothing to do:", why)
        return OK
    if what == "stop":
        say("   STOPPED (nothing changed):", why)
        return STOPPED
    folder = web_folder(r["facts"])
    if not folder:
        say("   STOPPED (nothing changed): the website's web folder is not there")
        return STOPPED
    if not probe_www(folder):
        say("   STOPPED (nothing changed): a test file in the website's folder cannot be read through %s on this server --"
            " the www name does not reach the website here, so Let's Encrypt could not check it" % www())
        return STOPPED
    say("   www reaches the website: a test file read back through it")
    d = r["acme_dir"]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    before = tree_sums(d)
    tgz = backup_dir(d, stamp)
    say("   acme.sh's folder copied aside:", tgz)
    rc, out = run(issue_cmd(folder, r["facts"]), timeout=ISSUE_TIMEOUT)
    if rc != 0:
        tail = [x for x in out.decode("utf-8", "replace").splitlines() if x.strip()][-3:]
        say("   !! acme.sh's issue failed (exit %d)%s" % (rc, (": " + " | ".join(x.strip()[-120:] for x in tail)) if tail else ""))
        try:
            restore_dir(d, tgz)
        except Exception as ex:                          # noqa: BLE001
            say("   !! acme.sh's folder could NOT be put back (%s) -- the copy is %s. Tell Claude." % (type(ex).__name__, tgz))
            return FAILED
        ok = tree_sums(d) == before
        say("   acme.sh's folder put back as it was:", "yes" if ok else "NO -- tell Claude")
        return FAILED
    say("   issued: one certificate for %s and %s" % (SITE, www()))
    rc, out = run(LAND.split(), timeout=LAND_TIMEOUT)
    tail = [x for x in out.decode("utf-8", "replace").splitlines() if x.strip()][-2:]
    say("   cert_land: exit %d%s" % (rc, (" . " + " | ".join(x.strip()[-160:] for x in tail)) if tail else ""))
    for _i in range(4):
        r2 = look(now)
        if r2[www()]["names_ok"] and r2[SITE]["names_ok"]:
            break
        time.sleep(float(E("WWW_CERT_WAIT", "8")))
    say("   after:", words(r2))
    if r2[www()]["names_ok"] and r2[SITE]["names_ok"] and (r2[www()]["days"] or 0) > 30:
        say("   DONE: %s and %s both answer with their own certificate" % (SITE, www()))
        return OK
    say("   !! after the landing %s does not serve the new certificate -- cert_land put its files back if it could; tell Claude" % www())
    return FAILED


# ---------------------------------------------------------------- the self-test
def selftest():
    bad = [0]
    n = [0]

    def ck(label, got, want):
        n[0] += 1
        if got != want:
            bad[0] += 1
            print("  FAIL %s: %r != %r" % (label, got, want))
    x = parse_x509("notAfter=Mar  5 10:00:00 2027 GMT\nissuer=C = US, O = Let's Encrypt, CN = E6\n"
                   "X509v3 Subject Alternative Name: \n    DNS:drmanojagarwal.com, DNS:www.drmanojagarwal.com\n")
    ck("names read", x["names"], ["drmanojagarwal.com", "www.drmanojagarwal.com"])
    ck("end read", x["end"], dt.datetime(2027, 3, 5, 10, 0, 0))
    ck("www covered", covers(x["names"], "www.drmanojagarwal.com"), True)
    ck("other not covered", covers(["drmanojagarwal.com"], "www.drmanojagarwal.com"), False)
    ck("wildcard one level", covers(["*.drmanojagarwal.com"], "www.drmanojagarwal.com"), True)
    ck("wildcard not two levels", covers(["*.drmanojagarwal.com"], "a.b.drmanojagarwal.com"), False)
    f = conf_facts({"Le_Domain": "drmanojagarwal.com", "Le_Alt": "no", "Le_Keylength": "ec-256",
                    "Le_API": "https://acme-v02.api.letsencrypt.org/directory", "Le_Webroot": "/home/x/public_html"})
    ck("facts alt none", f["alt"], [])
    ck("facts production", f["staging"], False)
    ck("facts staging seen", conf_facts({"Le_API": "https://acme-staging-v02.api.letsencrypt.org/directory"})["staging"], True)
    base = {SITE: {"names_ok": True, "days": 80, "has_www": False, "read": True},
            www(): {"names_ok": False, "days": 80, "has_www": False, "read": True}, "acme_dir": "/x", "facts": f}
    ck("decide issue", decide(base)[0], "issue")
    ck("decide done", decide(dict(base, **{www(): {"names_ok": True, "days": 80, "has_www": True, "read": True}}))[0], "done")
    ck("decide stop no record", decide(dict(base, acme_dir=None))[0], "stop")
    ck("decide stop staging", decide(dict(base, facts=dict(f, staging=True)))[0], "stop")
    c = issue_cmd("/w", f)
    ck("issue cmd keylength kept", c[-3:], ["--force", "--keylength", "ec-256"])
    ck("issue cmd both names", (c[c.index("-d") + 1], c[c.index("-d", c.index("-d") + 1) + 1]), (SITE, www()))
    ck("issue cmd server", c[c.index("--server") + 1], "letsencrypt")
    print("SELFTEST %s %d/%d" % ("OK" if not bad[0] else "FAIL", n[0] - bad[0], n[0]))
    return 0 if not bad[0] else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--look" in argv:
        r = look()
        say("WWW_CERT look:", words(r), "| decide:", "%s (%s)" % decide(r))
        return OK
    if "--fix" in argv:
        say("WWW_CERT %s %s --fix %s IST" % (KIT, VERSION, (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).strftime("%d-%b %H:%M")))
        return fix()
    print(__doc__.split("\n\n")[-1])
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
