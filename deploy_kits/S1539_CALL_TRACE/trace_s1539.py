#!/usr/bin/env python3
"""trace_s1539.py -- S1539 (the parent, S754, 22-Dec-2026). READ-ONLY look at what the server wrote down about the calls placed from the portal since DAY.
Every number is cut to its last four digits. No name, no key, no transcript. Prints, and returns the same lines."""
import collections, datetime as dt, glob, gzip, json, os, re, sqlite3, subprocess, sys
R = os.environ.get("ROOT", "/root")
NG = os.environ.get("NGINX_LOGS", "/var/log/nginx")
DAY = os.environ.get("TRACE_DAY", "2026-12-21")
THREE = ("4938", "8863", "5390")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
OUT = []


def say(*a):
    s = re.sub(r"\d{10,}", lambda m: ".." + m.group(0)[-4:], " ".join(str(x) for x in a))
    OUT.append(s)
    print(s)


def part(name, fn):
    say("== " + name)
    try:
        fn()
    except Exception as ex:                          # noqa: BLE001 -- one part that cannot be read never hides the others
        say("   cannot be read: %s %s" % (type(ex).__name__, str(ex)[:120]))


def ro(p):
    c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    return c


def opened(p):
    return gzip.open(p, "rt", errors="replace") if p.endswith(".gz") else open(p, errors="replace")


LINE = re.compile(r'^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+)[^"]*" (\d+) (\S+)(?: "([^"]*)" "([^"]*)")?')


def web():
    """Every press of a Call button, and every look at the call page, as the web server wrote it."""
    ips, press, looks, n = {}, [], collections.Counter(), 0
    lo = dt.datetime.strptime(DAY, "%Y-%m-%d").replace(tzinfo=IST)
    files = [f for f in glob.glob(NG + "/*access*") if os.path.getmtime(f) >= lo.timestamp()]
    for f in files:
        for ln in opened(f):
            if "/portal/" not in ln and "/finance/" not in ln:
                continue
            m = LINE.match(ln)
            if not m:
                continue
            n += 1
            ip, ts, how, path, st, size, ref, ua = m.groups()
            path = path.split("?")[0]
            press_ = how == "POST" and re.search(r"/call$|/ring$|ivr", path)
            look = how == "GET" and path == "/portal/console/staff"
            if not (press_ or look):
                continue
            t = dt.datetime.strptime(ts, "%d/%b/%Y:%H:%M:%S %z").astimezone(IST)
            if t < lo:
                continue
            who = "%s/%s" % (ips.setdefault(ip, "net%d" % (len(ips) + 1)), "phone" if "Mobile" in (ua or "") else "pc")
            if press_:
                press.append((t, who, path, st, size, re.sub(r"^https?://[^/]+", "", (ref or "").split("?")[0])))
            else:
                looks[(t.strftime("%d %H"), who)] += 1
    say("   files %d, lines %d, presses %d" % (len(files), n, len(press)))
    for t, who, path, st, size, ref in sorted(press):
        say("   %s %s %s -> %s, %s bytes, from %s" % (t.strftime("%d %H:%M:%S"), who, path, st, size, ref))
    say("   the call page opened (day hour, from, times): " + ", ".join("%s %s x%d" % (a, b, c) for (a, b), c in sorted(looks.items())))


def journal(unit, pat):
    cmd = (os.environ["JOURNAL_CMD"].split() if os.environ.get("JOURNAL_CMD") else ["journalctl", "--no-pager", "-o", "short-iso", "--since", DAY + " 00:00:00"]) + ["-u", unit]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    return [x for x in p.stdout.decode("utf-8", "replace").splitlines() if re.search(pat, x)]


def stamp(x):
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)([+-]\d\d):?(\d\d)", x)
    if not m:
        return x[:19]
    return dt.datetime.strptime(m.group(1) + m.group(2) + m.group(3), "%Y-%m-%dT%H:%M:%S%z").astimezone(IST).strftime("%d %H:%M:%S")


def api():
    ls = journal("call-api", r"\[call_api\]")
    say("   lines %d" % len(ls))
    for x in ls:
        say("   %s %s" % (stamp(x), x.split("[call_api]", 1)[1].strip()[:200]))


def faults():
    for u in ("clinic-portal", "call-hook"):
        ls = journal(u, r"Traceback|Error|timeout|TIMEOUT|failed|S1448 calling")
        say("   %s: %d lines" % (u, len(ls)))
        for x in ls[-12:]:
            say("     %s %s" % (stamp(x), re.sub(r"^\S+ \S+ [^:]+: ", "", x)[:150]))


def marks():
    for r in ro(os.environ.get("PORTAL_CALL_RULES_DB", R + "/portal/call_rules.db")).execute("SELECT phone, who, at FROM calling WHERE at>=? ORDER BY at", (DAY,)):
        say("   %s %s ..%s%s" % (r["at"][8:], r["who"], r["phone"][-4:], "  <-- one of the three" if r["phone"][-4:] in THREE else ""))


def hook():
    """MyOperator's own words to the server: every event of an outgoing call, and every event that names one of the three."""
    for d in (0, 1):
        day = (dt.date.fromisoformat(DAY) + dt.timedelta(days=d)).isoformat()
        for f in glob.glob(os.environ.get("RAW_DIR", R + "/wa/call-hook/call_hook_logs") + "/%s.jsonl" % day):
            kinds = collections.Counter()
            for ln in open(f, errors="replace"):
                try:
                    j = json.loads(ln)
                    b = j.get("body") or {}
                    p = b.get("payload") if isinstance(b.get("payload"), dict) else b
                except Exception:                    # noqa: BLE001
                    kinds["unread"] += 1
                    continue
                cat = str(p.get("category") or "").lower()
                kinds["%s %s" % (cat or "?", j.get("event_type"))] += 1
                three = sorted(x for x in THREE if re.search(r"\d{6}%s\b" % x, ln))
                if cat != "incoming" or three:
                    legs = " ".join("%s:%s:%ss" % (l.get("type"), l.get("result"), l.get("talk_duration")) for l in (p.get("legs") or []) if isinstance(l, dict))
                    say("   %s %s %s %s %s ref=%s %s%s" % (day[8:], str(j.get("at"))[11:19], cat, j.get("event_type"), p.get("status"), str(p.get("client_ref_id") or "")[:14], legs, " <-- " + ",".join(three) if three else ""))
            say("   %s: %s" % (day, dict(kinds)))


def phone():
    c = ro(os.environ.get("PHONE_REC_DB", R + "/portal/phone_rec.db"))
    say("   from %s, list read %s" % tuple((c.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone() or [""])[0] for k in ("start", "md_list")))
    my = {r[0] for r in c.execute("SELECT key FROM leftmy")}
    for r in c.execute("SELECT key, at FROM leftout WHERE at>=? ORDER BY at", (DAY,)):
        say("   %s %s" % (r["at"][8:], "a MyOperator call" if r["key"] in my else "left alone (his, Dr Bhawna's or a number he added)"))
    for r in c.execute("SELECT key, fname, at FROM seen WHERE at>=? ORDER BY at", (DAY,)):
        n = re.search(r"(\d{4})_\d{6}_\d{6}", r["fname"])
        q = c.execute("SELECT st, secs, err FROM rec WHERE key=?", (r["key"],)).fetchone()
        say("   %s dialled or taken outside MyOperator, %s %s%s" % (r["at"][8:], "number .." + n.group(1) if n else "a saved contact", tuple(q) if q else "not here yet",
                                                                    "  <-- one of the three" if n and n.group(1) in THREE else ""))


def reading():
    """Why the 8:34 call was not read by the AI."""
    c = ro(os.environ.get("PHONE_REC_DB", R + "/portal/phone_rec.db"))
    r = c.execute("SELECT text, secs, st, err FROM rec WHERE text<>'' ORDER BY at DESC LIMIT 1").fetchone()
    if not r:
        return say("   no transcript yet")
    say("   it stands at: %s %s" % (r["st"], r["err"]))
    sys.path.insert(0, R + "/portal")
    import phone_rec as Q
    step = "engines"
    try:
        _h, judge = Q._engines()
        step = "judge"
        a = judge(r["text"], r["secs"])
        step = "answer"
        say("   the judge answered: %s, keys %s" % (type(a).__name__, sorted(a) if isinstance(a, dict) else len(str(a))))
        Q.read_ai(a)
        say("   and it was read")
    except BaseException as ex:                      # noqa: BLE001
        say("   at %s: %s: %s" % (step, type(ex).__name__, re.sub(r"[\u0900-\u097f]+", "~", str(ex))[:400]))


def main():
    say("TRACE S1539 from %s, run %s" % (DAY, dt.datetime.now(IST).strftime("%d %H:%M:%S")))
    part("1. Call pressed (web server)", web)
    part("2. Calls asked of MyOperator", api)
    part("3. Who pressed, for whom (last press of each number)", marks)
    part("4. What MyOperator told the server", hook)
    part("5. The reception phone's own recorder", phone)
    part("6. Faults written by the two services", faults)
    part("7. The AI reading", reading)
    say("TRACE END")
    return "\n".join(OUT)


if __name__ == "__main__":
    main()
