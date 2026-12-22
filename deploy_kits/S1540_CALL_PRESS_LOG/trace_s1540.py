#!/usr/bin/env python3
"""trace_s1540.py -- S1540 (the parent, S754, 22-Dec-2026). READ-ONLY: every press of a Call button since DAY, taken or refused, by the web server's own log (S1539 looked for it in the wrong place).
Every number is cut to its last four digits. No name, no key, no transcript. Prints, and returns the same lines."""
import collections, datetime as dt, glob, gzip, os, re, sys
WHERE = (os.environ.get("WEB_LOGS") or "/usr/local/lsws/logs:/usr/local/lsws/*/logs:/usr/local/lsws/*/*/logs:/home/*/logs:/var/log/nginx:/var/log/apache2:/var/log/httpd").split(":")
DAY = os.environ.get("TRACE_DAY", "2026-12-21")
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


def opened(p):
    return gzip.open(p, "rt", errors="replace") if p.endswith(".gz") else open(p, errors="replace")


LINE = re.compile(r'^"?(?:\S+ )?(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+)[^"]*" (\d+) (\S+)(?: "([^"]*)" "([^"]*)")?')


def web():
    """Every press of a Call button, and every look at the call page, as the web server wrote it."""
    ips, press, looks, n = {}, [], collections.Counter(), 0
    lo = dt.datetime.strptime(DAY, "%Y-%m-%d").replace(tzinfo=IST)
    files = sorted({f for w in WHERE for f in glob.glob(w + "/*access*") if os.path.isfile(f) and os.path.getmtime(f) >= lo.timestamp()})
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


def main():
    say("TRACE S1540 from %s, run %s" % (DAY, dt.datetime.now(IST).strftime("%d %H:%M:%S")))
    part("Call pressed (web server)", web)
    say("TRACE END")
    return "\n".join(OUT)


if __name__ == "__main__":
    main()
