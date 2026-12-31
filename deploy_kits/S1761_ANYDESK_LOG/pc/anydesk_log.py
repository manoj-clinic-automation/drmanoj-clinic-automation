#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""anydesk_log.py -- S1761_ANYDESK_LOG (Sanjeevni session 830, 31-Dec-2026; D1782).  Runs ON THE MEDICAL PC, a daemon thread of marg_watch.

The owner's word: a log of every AnyDesk session on this PC, kept by itself.  AnyDesk writes its own record (connection_trace.txt, ad_svc.trace,
ad.trace).  Once a minute this reads what is new in those files, keeps only the lines about a session (who asked, who was let in, when it ended),
puts them in D:\SendToClinic\_anydesk\lines.jsonl and hands them to the clinic server, which makes the log.  It judges nothing here.

* It only READS AnyDesk's files.  It cannot start, stop, allow or refuse a session.  No screen, no keys, no clipboard, no file names.
* The server is asked first whether it takes these lines (its "are you there?" answer says anydesk); until it does, they wait here.
* A fault in here is swallowed: capture and the pusher never depend on it.  Off: D:\SendToClinic\_off\ANYDESK_LOG_OFF.txt.

    python.exe anydesk_log.py --once        one pass, nothing sent, and what was found
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "S1761"
OUT = os.path.join(HERE, "_anydesk")
OFFDIR = os.path.join(HERE, "_off")
EVERY = 60
FIRST_TAIL = 4 * 1024 * 1024          # the first reading of a trace: its last 4 MB
PASS_BYTES = 4 * 1024 * 1024          # and never more than this in one pass
PER_POST = 200
POSTS = 5
KEEP_BYTES = 6 * 1024 * 1024
KEEP = re.compile(r"Incoming session|Accept request|Accepting|Session (?:stopped|closed|ended|started|start)|session (?:stopped|closed|ended|started|start)"
                  r"|connection quit|closed remotely|Client-ID|Remote OS|Remote version|Logged in from|External address|authenticat|permission profile"
                  r"|app\.(?:backend_session|session|local_session|prepare_task|service)\b", re.I)
DROP = re.compile(r"clipbo|text offer|Sending .*permissions|file ?name|\.(?:pdf|xlsx?|jpe?g|png|docx?|txt)\b", re.I)


def base_folders():
    out = [os.path.join(os.environ.get("ProgramData") or r"C:\ProgramData", "AnyDesk")]
    out += sorted(glob.glob(os.path.join(os.environ.get("SystemDrive", "C:") + os.sep, "Users", "*", "AppData", "Roaming", "AnyDesk")))
    if os.environ.get("APPDATA"):
        out.append(os.path.join(os.environ["APPDATA"], "AnyDesk"))
    seen, res = set(), []
    for b in out:
        k = os.path.normcase(b)
        if k not in seen:
            seen.add(k)
            res += [b] + sorted(p for p in glob.glob(os.path.join(b, "ad_*")) if os.path.isdir(p))
    return res


def files(folders=None):
    out = []
    for b in folders if folders is not None else base_folders():
        for n in ("connection_trace.txt", "ad_svc.trace", "ad.trace"):
            p = os.path.join(b, n)
            if os.path.isfile(p):
                out.append(p)
        out += [p for p in sorted(glob.glob(os.path.join(b, "*.trace"))) if os.path.basename(p) not in ("ad_svc.trace", "ad.trace")]
    return out


def _json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _save(path, d):
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh)
    os.replace(tmp, path)


def _text(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    if raw[:400].count(b"\x00") > 20:
        return raw.decode("utf-16-le", "replace")
    return raw.decode("utf-8-sig", "replace")


def _kind(path):
    n = os.path.basename(path).lower()
    return "conn" if n == "connection_trace.txt" else ("svc" if n.endswith("svc.trace") else "ad")


def read_new(path, st):
    """[lines about a session that were not read before]; st (this file's own state) is moved on."""
    size = os.path.getsize(path)
    if _kind(path) == "conn":                                   # small, one line a connection: read whole, the count remembered
        with open(path, "rb") as fh:
            raw = fh.read(2 * 1024 * 1024)
        rows = [x.strip() for x in _text(raw).replace("\x00", "").splitlines() if x.strip()]
        n = st.get("n", 0)
        head = hashlib.md5(rows[0].encode("utf-8", "replace")).hexdigest() if rows else ""
        if n > len(rows) or (st.get("head") and st["head"] != head):
            n = 0
        st.update(n=len(rows), head=head, size=size)
        return rows[n:]
    pos = st.get("pos")
    if pos is None:
        pos = max(0, size - FIRST_TAIL)
        st["cut"] = pos > 0
    elif size < pos:                                            # AnyDesk began the file again
        pos = 0
    with open(path, "rb") as fh:
        fh.seek(pos)
        raw = fh.read(PASS_BYTES)
    end = raw.rfind(b"\n")
    if end < 0:
        return []
    st.update(pos=pos + end + 1, size=size)
    rows = [x.strip() for x in raw[:end].decode("utf-8", "replace").splitlines()]
    if st.pop("cut", False):
        rows = rows[1:]
    return [x[:400] for x in rows if KEEP.search(x) and not DROP.search(x)]


def running():
    """How many AnyDesk programs run (a session adds one); None when it cannot be asked."""
    if os.name != "nt":
        return None
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AnyDesk.exe", "/FO", "CSV", "/NH"], capture_output=True, timeout=20,
                           creationflags=0x08000000)
        return r.stdout.decode("ascii", "replace").lower().count('"anydesk.exe"')
    except Exception:                                          # noqa: BLE001
        return None


def once(folders=None, out=None, procs=running):
    """One reading: the number of new lines kept."""
    out = out or OUT
    os.makedirs(out, exist_ok=True)
    sp, lp = os.path.join(out, "state.json"), os.path.join(out, "lines.jsonl")
    s = _json(sp, {})
    s.setdefault("files", {})
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    off = -(time.altzone if time.localtime().tm_isdst > 0 else time.timezone) // 60
    new, where = [], []
    fl = files(folders)
    for p in fl:
        st = s["files"].setdefault(p, {})
        first = not st
        try:
            rows = read_new(p, st)
            where.append("%s  %d bytes, %d new" % (p, st.get("size", 0), len(rows)))
        except OSError as ex:
            where.append("%s  cannot be read: %s" % (p, ex.__class__.__name__))
            continue
        for x in rows:
            new.append(dict(src=_kind(p), seen="" if first else now, off=off, text=x))   # seen: only a line that came while this was watching
    n = procs()
    if n is not None and n != s.get("procs"):
        new.append(dict(src="proc", seen=now, off=off, text="%s AnyDesk programs %s -> %s" % (now, s.get("procs"), n)))
        s["procs"] = n
    if new:
        if os.path.exists(lp) and os.path.getsize(lp) > KEEP_BYTES and s.get("sent", 0) >= s.get("n", 0):
            os.replace(lp, os.path.join(out, "lines_%s.jsonl" % time.strftime("%Y%m%d%H%M%S")))
            s["base"] = s.get("n", 0)                           # what stands in the older files
        with open(lp, "a", encoding="utf-8") as fh:
            for r in new:
                s["n"] = s.get("n", 0) + 1
                r["n"] = s["n"]
                fh.write(json.dumps(r, ensure_ascii=True) + "\n")
    _save(sp, s)
    with open(os.path.join(out, "where.txt"), "w", encoding="utf-8") as fh:
        fh.write("AnyDesk log %s, read %s\n%s\nlines kept %d, sent %d\n" % (VERSION, now, "\n".join(where) or "no AnyDesk record found on this PC",
                                                                         s.get("n", 0), s.get("sent", 0)))
    return len(new)


def send(out=None, probe=None, post=None):
    """The lines the server has not had, in order; it moves on only when the server says NOTED."""
    out = out or OUT
    sp, lp = os.path.join(out, "state.json"), os.path.join(out, "lines.jsonl")
    s = _json(sp, {})
    if s.get("sent", 0) >= s.get("n", 0):
        return 0
    code, ans = (probe or _probe)()
    if code != 200 or not ans.get("anydesk"):
        return 0
    with open(lp, "r", encoding="utf-8") as fh:
        rows = [json.loads(x) for x in fh if x.strip()]
    rows = [r for r in rows if r["n"] > s.get("sent", 0)]
    took = 0
    for i in range(0, min(len(rows), PER_POST * POSTS), PER_POST):
        part = rows[i:i + PER_POST]
        code, ans = (post or _post)({"pc": "MEDICAL", "version": VERSION, "lines": part})
        if code != 200 or ans.get("status") != "NOTED":
            break
        s["sent"] = part[-1]["n"]
        took += len(part)
        _save(sp, s)
    return took


def _probe():
    import marg_push as MP
    return MP.probe()


def _post(d):
    import urllib.error
    import urllib.request
    import marg_push as MP
    tok = MP.token()
    if not tok:
        return 0, {}
    q = urllib.request.Request(MP.URL, data=json.dumps(d).encode("ascii"), method="POST")
    q.add_header("Content-Type", "application/json")
    q.add_header("X-Finance-Marg", tok)
    q.add_header("X-Marg-Note", "anydesk")
    try:
        with urllib.request.urlopen(q, timeout=60, context=MP._ctx()) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception:                                          # noqa: BLE001
        return 0, {}


def loop(out=None):
    say = out or (lambda m: None)
    say("  anydesk : the session log is on (%s), every %ds" % (VERSION, EVERY))
    told = None
    while True:
        why = None
        try:
            if not os.path.exists(os.path.join(OFFDIR, "ANYDESK_LOG_OFF.txt")):
                once()
                if not os.path.exists(os.path.join(OFFDIR, "ALL_OFF.txt")):
                    send()
        except Exception as e:                                 # noqa: BLE001 -- never a capture fault
            why = "%s: %s" % (e.__class__.__name__, str(e)[:120])
        if why != told:
            say("  anydesk : %s" % (why or "reading again"))
            told = why
        time.sleep(EVERY)


if __name__ == "__main__":
    print("%d new line(s)" % once())
    print(open(os.path.join(OUT, "where.txt"), encoding="utf-8").read())
    sys.exit(0)
