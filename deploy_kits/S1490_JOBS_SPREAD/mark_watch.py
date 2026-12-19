#!/usr/bin/env python3
"""mark_watch.py -- S1479_PAGES_FIRST, S1490_JOBS_SPREAD (the parent, S738, 19-Dec-2026: the whole ten minutes, --span 585). What the box does at each ten-minute mark, when about 35 jobs start in
the same second: who uses the processor, who holds finance.db's write lock and how long, how long the finance app takes to answer. Reads /proc and one
health address; opens no database, writes one file, touches no job. Ends by itself (--until, --marks).

    python3 mark_watch.py [--until 'YYYY-MM-DD HH:MM'] [--marks N] [--span 32] [--now] [--out FILE]

Only a program's own name is kept (the .py file, or the app a web server runs) -- never its arguments. Read: /finance/freshness?marks=1 (the owner)."""
import argparse
import collections
import datetime as dt
import json
import os
import threading
import time
import urllib.request

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
OUT = os.environ.get("MARK_WATCH_OUT", "/root/finance/mark_watch.json")
URL = os.environ.get("MARK_WATCH_URL", "http://127.0.0.1:8106/finance/healthz")
PROC = os.environ.get("MARK_WATCH_PROC", "/proc")
KEEP = 160
WRITER = range(0x40000000, 0x40000002)                              # SQLite's PENDING and RESERVED bytes: the one who writes
HZ = os.sysconf("SC_CLK_TCK")


def now():
    return dt.datetime.now(IST)


def name_of(args, comm):
    """The program's own name from its argument list; nothing after it."""
    a = [x for x in args if x]
    for i, x in enumerate(a[:8]):
        b = os.path.basename(x)
        if b == "gunicorn":
            app = next((z for z in reversed(a) if ":" in z and "/" not in z and not z[0].isdigit() and "." not in z), "")
            return "web:" + (app.split(":")[0] or "?")
        if b.endswith((".py", ".sh")):
            return b
        if x == "-c":
            break
    return (comm or "?")[:24]


def procs():
    """{pid: (start, ticks)} for every process now."""
    out = {}
    for p in os.listdir(PROC):
        if p.isdigit():
            try:
                with open(PROC + "/" + p + "/stat") as fh:
                    f = fh.read().rsplit(")", 1)[1].split()
                out[int(p)] = (f[19], int(f[11]) + int(f[12]))
            except (OSError, IndexError, ValueError):
                pass
    return out


def who(pid):
    try:
        with open("%s/%d/cmdline" % (PROC, pid), "rb") as fh:
            a = fh.read().decode("utf-8", "replace").split("\0")
        with open("%s/%d/comm" % (PROC, pid)) as fh:
            c = fh.read().strip()
        with open("%s/%d/cgroup" % (PROC, pid)) as fh:
            g = fh.read().strip().split("\n")[-1].split("::")[-1]
    except OSError:
        return None
    return name_of(a, c), "/".join(g.strip("/").split("/")[:2])


def writers(inode):
    """The pids that hold a write lock on the database's writer bytes, from /proc/locks."""
    out = set()
    try:
        with open(PROC + "/locks") as fh:
            for ln in fh:
                f = ln.split()
                if len(f) >= 8 and f[1] != "->" and f[3] == "WRITE" and f[5].rsplit(":", 1)[-1] == inode and f[6].isdigit():
                    a, b = int(f[6]), (1 << 62 if f[7] == "EOF" else int(f[7]))
                    if any(a <= w <= b for w in WRITER):
                        out.add(int(f[4]))
    except (OSError, ValueError):
        pass
    return out


def busy():
    with open(PROC + "/stat") as fh:
        t = [l.split() for l in fh]
    c = [int(x) for x in t[0][1:]]
    r = next((int(x[1]) for x in t if x[0] == "procs_running"), 0)
    return sum(c), c[3] + c[4], r, (c[7] if len(c) > 7 else 0)


def mark(span, at):
    """One mark: `span` seconds watched."""
    try:
        inode = str(os.stat(DB).st_ino)
    except OSError:
        inode = "-"
    first, last, names = {}, {}, {}
    hold, longest, since = collections.Counter(), {}, {}
    runmax, health, stop = 0, [], threading.Event()
    long_ = span > 60                                               # S1490: the whole ten minutes, looked at less often
    mins, runs, run32 = {}, [], 0

    def ask():
        while not stop.is_set():
            t = time.time()
            try:
                urllib.request.urlopen(URL, timeout=60).read()
                health.append(time.time() - t)
                m_ = int((t - t0) // 60)
                mins[m_] = max(mins.get(m_, 0), round(health[-1], 2))
            except Exception:                                       # noqa: BLE001 -- a refusal is a figure too
                health.append(-1.0)
            stop.wait(1.0 if long_ else 0.5)
    th = threading.Thread(target=ask, daemon=True)
    b0, t0, nextp = busy(), time.time(), 0.0
    th.start()
    while time.time() - t0 < span:
        t = time.time()
        held = writers(inode)
        for p in held:
            if p not in names:
                names[p] = who(p) or ("?", "?")
            since.setdefault(p, t)
            longest[p] = max(longest.get(p, 0), t - since[p])
            hold[p] += 1
        for p in [x for x in since if x not in held]:
            del since[p]
        if t >= nextp:
            nextp = t + (0.5 if long_ else 0.2)
            for p, (s, k) in procs().items():
                key = (p, s)
                if key not in first:
                    w = who(p)
                    if w is None:
                        continue
                    first[key] = k if t - t0 < 0.5 else 0           # one that started inside the watch is counted from its birth
                    names[p] = w
                elif names.get(p, ("",))[0] in ("sh", "bash", "flock", "env", "cron", "crond", "timeout", "nice", "?"):
                    names[p] = who(p) or names[p]                   # the shell has become the program
                last[key] = k
            r_ = busy()[2]
            runmax = max(runmax, r_)
            runs.append(r_)
            run32 = max(run32, r_ if t - t0 < 32 else 0)
        time.sleep(max(0.0, (0.1 if long_ else 0.03) - (time.time() - t)))
    b1 = busy()
    stop.set()
    th.join(2)
    cpu, grp = collections.Counter(), {}
    for (p, s), k in last.items():
        d = (k - first[(p, s)]) / float(HZ)
        if d > 0.02:
            n, g = names.get(p, ("?", "?"))
            cpu[n] += d
            grp[n] = g
    tot = max(1, b1[0] - b0[0])
    lk = {}
    for p, v in longest.items():
        n = names.get(p, ("?", ""))[0]
        lk[n] = max(lk.get(n, 0), v)
    good = [h for h in health if h >= 0]
    return dict(at=at.strftime("%d-%m %H:%M"), span=round(span), run32=run32, run_avg=round(sum(runs) / float(len(runs) or 1), 1),
                busy_pct=round(100.0 * sum(1 for x in runs if x >= 8) / (len(runs) or 1), 1), health_min=[mins.get(i, 0) for i in range(int(span // 60) + 1)], health_n=len(good), cpu_pct=round(100.0 * (1 - (b1[1] - b0[1]) / float(tot))), steal_pct=round(100.0 * (b1[3] - b0[3]) / tot, 1), running_max=runmax,
                health_max=round(max(good), 2) if good else None, health_slow=sum(1 for h in good if h > 1), health_bad=sum(1 for h in health if h < 0),
                cpu=[[n, round(v, 1), grp.get(n, "")] for n, v in cpu.most_common(14)],
                locks=[[n, round(v, 2)] for n, v in sorted(lk.items(), key=lambda x: -x[1])[:10] if v >= 0.05])


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def keep(path, m):
    d = load(path)
    d["marks"] = (d.get("marks") or [])[-(KEEP - 1):] + [m]
    d["written"] = now().strftime("%d-%m-%Y %H:%M:%S")
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="")
    ap.add_argument("--marks", type=int, default=0)
    ap.add_argument("--span", type=float, default=32)
    ap.add_argument("--now", action="store_true")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    end = dt.datetime.strptime(a.until, "%Y-%m-%d %H:%M").replace(tzinfo=IST) if a.until else None
    n = 0
    while True:
        t = now()
        nxt = t if a.now else (t.replace(second=0, microsecond=0) + dt.timedelta(minutes=10 - t.minute % 10))
        if (end and nxt > end) or (not end and not a.marks):
            return 0
        time.sleep(max(0.0, (nxt - now()).total_seconds() - (0 if a.now else 2)))
        try:
            keep(a.out, mark(a.span, nxt))
        except Exception as ex:                                     # noqa: BLE001 -- one mark lost, the next is watched
            print("mark_watch: %r" % (ex,), flush=True)
            time.sleep(1)
        n += 1
        if a.marks and n >= a.marks:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
