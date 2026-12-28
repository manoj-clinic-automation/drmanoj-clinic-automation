#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""speed_probe.py -- S1702_SPEED_REACH_PAGES (the parent, S804, 28-Dec-2026; D8 g, F-2227: the slowness, dated after 28-Dec; his 'yes' 07:27).

Every 5 minutes from 08:00 to 20:55 (cron) the box opens seven of the
pages people use most, AS THE OWNER (a 120-second cookie it signs itself, as the login walk does; GET only, pages that do not write on
open), through its own web server, and keeps how long each took: /root/finance/logs/speed_probe.json -- today's and yesterday's runs, and
one summary line a day (loads, median, slow over 2 s, very slow over 5 s, the worst page). The doctor's 'speed' check reads it; the 08:00
health mail prints yesterday's line. Seconds and page addresses only -- never a page's content.
    python3 speed_probe.py            one run (cron)          python3 speed_probe.py --print     today's summary, read only
Off: /root/finance/_off/S1702_SPEED_OFF."""
import datetime as dt
import importlib.util
import json
import os
import statistics
import sys
import time

KIT = "S1702_SPEED_REACH_PAGES"
E = os.environ.get
PORTAL = E("SPEED_PORTAL_DIR") or "/root/portal"
OUT = E("SPEED_OUT") or "/root/finance/logs/speed_probe.json"
OFF = E("SPEED_OFF") or "/root/finance/_off/S1702_SPEED_OFF"
PAGES = ("/portal/", "/portal/console", "/finance/console", "/finance/aaj", "/finance/clinic/day", "/finance/lab/b/you", "/finance/healthz")
# (each answers the owner 200 with no redirect and is not one that writes on open -- the walk's census and learned list, 28-Dec)
SLOW, VSLOW = 2.0, 5.0
HOURS = (8, 21)
AGENT = "clinic-doctor-speed/1"


def now():
    v = E("SPEED_NOW", "")
    return dt.datetime.fromisoformat(v) if v else (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load():
    try:
        with open(OUT, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(d):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = "%s.%d.tmp" % (OUT, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False)
    os.replace(tmp, OUT)


def summary(runs):
    xs = [(p, s) for r in runs for p, s, _c in r.get("rows") or [] if isinstance(s, (int, float))]
    if not xs:
        return dict(n=0)
    secs = [s for _p, s in xs]
    worst = max(xs, key=lambda x: x[1])
    return dict(n=len(secs), median=round(statistics.median(secs), 2), slow=sum(1 for s in secs if s > SLOW), vslow=sum(1 for s in secs if s > VSLOW),
                worst=[worst[0], round(worst[1], 2)], runs=len(runs))


def timed(get, path, cookie):
    t0 = time.time()
    try:
        code, _loc, _body = get(path, cookie)
    except Exception:                                                  # noqa: BLE001 -- a page that did not answer is the slowest of all
        return round(time.time() - t0, 2), 0
    return round(time.time() - t0, 2), int(code)


def run(t=None, getter=None, cookie=None):
    t = t or now()
    if not (HOURS[0] <= t.hour < HOURS[1]):
        return None
    if getter is None:
        lw = _module("_s1702_walk", os.path.join(PORTAL, "login_walk.py"))
        sso = _module("_s1702_sso", os.path.join(PORTAL, "clinic_sso.py"))
        st = lw.store()
        u = st["users"].get(lw.OWNER) or {}
        cookie = sso.make_token(lw.OWNER, u.get("role") or "doctor", int(st.get("epoch", 1)), lw.secret(), ttl=lw.TTL)
        g = lw.get

        def getter(p, c):
            return g(p, c)
    rows = []
    for p in PAGES:
        s, c = timed(getter, p, cookie)
        rows.append([p, s, c])
    d = load()
    day = t.date().isoformat()
    runs = d.get("runs") or {}
    runs = {k: v for k, v in runs.items() if k >= (t.date() - dt.timedelta(days=1)).isoformat()}
    runs.setdefault(day, []).append(dict(at=t.isoformat(sep=" "), rows=rows))
    days = d.get("days") or {}
    days[day] = summary(runs[day])
    days = dict(sorted(days.items())[-30:])
    save(dict(kit=KIT, at=t.isoformat(sep=" "), slow_s=SLOW, very_slow_s=VSLOW, runs=runs, days=days))
    return rows


def main(argv):
    if argv[:1] == ["--print"]:
        d = load()
        print(json.dumps((d.get("days") or {}).get(now().date().isoformat(), {}), indent=1))
        return 0
    if os.path.exists(OFF):
        print("%s off (%s)" % (KIT, OFF))
        return 0
    rows = run()
    if rows is None:
        return 0
    print("%s %s %s" % (now().strftime("%H:%M"), KIT, " ".join("%s=%s%s" % (p, s, "" if c == 200 else "(%s)" % c) for p, s, c in rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
