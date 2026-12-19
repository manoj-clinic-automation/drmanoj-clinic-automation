#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1492.py OLD_DIR NEW_DIR TELECALLER.py [FINANCE_DB_COPY LIVE_CODE_DIR] -- S1492_NOTICES_FOLD.

A  owner_notice.py: the old file and the new one run the same made-up day on a made-up database -- every message, its link, the database after it, the log line,
   what was asked of the other modules and every SQL statement, in order: equal. 31 cases.
B  the same two files beside the live modules on a COPY of finance.db: what each would say at ten moments of two days -- equal. (With the last two arguments.)
C  a telecaller's number: out of the front-desk figures and of the old console's net missed; a patient with such a number stays; the old files keep it (control).
Every name and number is made up. Nothing is sent: OWNER_NOTICE_STUB. Last line: RESULT S1492 n/m."""
import datetime as dt
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import types

ME = os.path.abspath(__file__)
KEYS = ("hand:2031-05-01", "purchase_in:a:b", "purchase_half:a", "summaries:2031-04:2031-05-02", "bill:x9", "bill:batch:2031", "ask:7", "amir_visit:2031-05-03:e",
        "amir_visit:2031-05-03", "pair:2031-05-01", "medical_off:1", "test:1", "handy", "billed", "stoplift:4")


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    sys.modules[name] = m
    s.loader.exec_module(m)
    return m


def case(code, work, spec):
    """One case in its own process: what the file did, as JSON."""
    log = []
    stub, off = os.path.join(work, "stub"), os.path.join(work, "off")
    os.makedirs(off)
    os.environ.update(OWNER_NOTICE_STUB=stub, FINANCE_OFF_DIR=off, OWNER_NOTICE_LOCK=os.path.join(work, "lock"), SHARED_LIB_DIR=os.path.join(work, "shared"))
    O = load("owner_notice", os.path.join(code, "owner_notice.py"))
    now = dt.datetime.fromisoformat(spec.get("now", "2031-05-16T10:45:00")).replace(tzinfo=O.IST)
    O.now_ist = lambda: now
    bad = set(spec.get("bad", ()))

    def say(who, ret):
        def f(*a, **k):
            log.append([who, [str(x) for x in a if not isinstance(x, sqlite3.Connection)]])
            if who in spec.get("writes", ()):
                a[0].execute("UPDATE setting SET note=? WHERE key='owner_notice.on'", (who,))
            if who in bad:
                raise ValueError(who)
            return ret(*a) if callable(ret) else ret
        return f
    SR = types.ModuleType("scan_register")
    SR.s750_summary_scans, SR._s755_ended_months = say("SR.scans", None if "noscans" in bad else {}), say("SR.months", ["2031-03", "2031-04"])
    SR.s755_awaited = say("SR.awaited", lambda c, m: [dict(name="WALK  ONE"), dict(name="walk two")] if m == "2031-04" else [dict(name="solo")] if spec.get("two") else [])
    SR.month_name = lambda m: "Month " + m
    SR.s756_queue, SR.s756_withdraw_all = say("SR.queue", {"queued": 2}), say("SR.withdraw", 1)
    BW = types.ModuleType("marg_billwatch")
    n_bill = spec.get("bills", 2)
    BW.tellable = say("BW.tellable", [dict(fkey="k%d" % i, kind=("gone", "late", "alt")[i % 3], line="Bill %d." % i, judged_at="2031-05-16 10:0%d:00" % i) for i in range(n_bill)])
    BW.ask_messages = say("BW.ask", [dict(key=("ask:%d" % i), title="Answer %d" % i, body="b") for i in range(spec.get("asks", 2))])
    BW.refresh, BW.judge, BW.rpt_tick = say("BW.refresh", None), say("BW.judge", None), say("BW.rpt", None)
    AV = types.ModuleType("amir_visit")
    AV.tick = say("AV.tick", [dict(key=k, kind="amir_visit", title="Visit", body="v") for k in spec.get("visits", ["amir_visit:2031-05-16"])])
    H = types.ModuleType("marg_hand_change")
    H.refresh = say("H.refresh", None)
    for m in (SR, BW, AV, H):
        sys.modules[m.__name__] = m
    O._status = say("status", lambda *a, **k: {"s": 1})
    for p in ("pair", "valuation", "amir", "purchase_in", "sheets", "lists", "phone", "hand", "medical"):
        setattr(O, "_part_" + p, say("part." + p, [dict(key=("same:1" if p in spec.get("same", ()) else "%s:1" % p), kind=p, title=p.title(), body="x")]))
    db = os.path.join(work, "f.db")
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)") if not spec.get("nosetting") else None
    O.ensure(con)
    for k, v in spec.get("set", {}).items():
        con.execute("UPDATE setting SET value=? WHERE key=?", (v, k))
    for k, kind, at in spec.get("rows", ()):
        con.execute("INSERT INTO owner_notice (key, kind, title, body, made_at, sent_at) VALUES (?,?,?,?,?,?)", (k, kind, "t", "b", at, at))
    con.commit()
    for f in spec.get("off", ()):
        open(os.path.join(off, f), "w").close()
    con.set_trace_callback(lambda q: log.append(["sql", q]))
    arg = None if spec.get("arg") == "none" else now.replace(tzinfo=None) if spec.get("arg") == "naive" else now
    out = dict(collect=None, ticks=[])
    if not spec.get("off"):
        out["collect"] = O.collect(con, now)
    for _ in range(2):
        out["ticks"].append(O.tick(con, arg))
    con.set_trace_callback(None)
    out["rows"] = [list(r) for r in con.execute("SELECT key, kind, title, body, made_at, sent_at, how, tries FROM owner_notice ORDER BY id")]
    out["stub"] = open(stub, encoding="utf-8").read() if os.path.exists(stub) else ""
    pay = []
    for k in KEYS:
        p = O._payload(k, "T ✓", "B")
        assert isinstance(p.pop("ts"), int)
        pay.append([[a, p[a]] for a in p])
    out["payload"], out["log"] = pay, log
    print("OUT " + json.dumps(out, ensure_ascii=False, sort_keys=True, default=str))


def live(code, db, at):
    """B: what this file would say on the copy of the live database, beside the live modules."""
    os.environ["ORDER_PUSH_STUB"] = os.path.join(os.path.dirname(db), "push_stub")          # amir_visit's own pushes go into a file: no phone is ever reached
    os.environ["OWNER_NOTICE_STUB"] = os.path.join(os.path.dirname(db), "notice_stub")
    sys.path[:0] = [code]
    import owner_notice as O
    import order_rules
    order_rules._push = lambda *a, **k: (0, 0)                             # and once more, at the road itself
    con = sqlite3.connect(db, timeout=30)
    con.row_factory = sqlite3.Row
    out = []
    for a in at:
        m, e = O.collect(con, dt.datetime.fromisoformat(a).replace(tzinfo=O.IST))
        out.append([m, e])
        con.rollback()
    print("OUT " + json.dumps(out, ensure_ascii=False, sort_keys=True, default=str))


if len(sys.argv) > 2 and sys.argv[1] == "--case":
    case(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]))
    sys.exit(0)
if len(sys.argv) > 2 and sys.argv[1] == "--live":
    live(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]))
    sys.exit(0)

OLD, NEW, TELE = [os.path.abspath(x) for x in sys.argv[1:4]]
LIVE = sys.argv[4:6]
T = tempfile.mkdtemp(prefix="s1492_")
ok = n = 0


def ck(name, good, why=""):
    global ok, n
    n += 1
    ok += bool(good)
    if not good or "-v" in sys.argv:
        print("%s %d %s%s" % ("ok  " if good else "FAIL", n, name, "" if good else " -- " + str(why)[:260]))


def child(*a):
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", ME] + list(a), capture_output=True, text=True, env=dict(os.environ, TZ="Asia/Kolkata", PYTHONHASHSEED="0"))
    o = [l[4:] for l in p.stdout.split("\n") if l.startswith("OUT ")]
    return json.loads(o[-1]) if o else {"died": p.stderr[-400:]}


def differ(a, b):
    if a == b:
        return ""
    if not (isinstance(a, dict) and isinstance(b, dict)):
        return "the answers differ"
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            x, y = a.get(k), b.get(k)
            if isinstance(x, list) and isinstance(y, list):
                i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
                return "%s[%d]: %s | %s" % (k, i, str(x[i:i + 1])[:110], str(y[i:i + 1])[:110])
            return "%s: %s | %s" % (k, str(x)[:110], str(y)[:110])


ON = {"billchange.on": "on"}
CASES = [("an ordinary morning", {}), ("before the summaries' hour", {"now": "2031-05-16T09:05:00"}), ("before 8: no bill, no answer", {"now": "2031-05-16T07:30:00"}),
         ("after 21:00", {"now": "2031-05-16T21:10:00"}), ("at 20:59", {"now": "2031-05-16T20:59:00"}), ("two months awaited", {"two": 1}),
         ("five bills: one message", {"bills": 5}), ("seven bills", {"bills": 7}), ("no bill, no answer", {"bills": 0, "asks": 0}), ("nine answers: six a day", {"asks": 9}),
         ("six bill messages already today", {"rows": [["bill:z%d" % i, "bill", "2031-05-16 09:0%d:00" % i] for i in range(6)]}),
         ("a batch covers what was judged", {"bills": 5, "rows": [["bill:batch:2031-05-16 10:02:00", "bill", "2031-05-15 10:05:00"]]}),
         ("four answers already today", {"rows": [["ask:z%d" % i, "ask", "2031-05-16 09:00:00"] for i in range(5)]}),
         ("the summaries said today", {"rows": [["summaries:2031-04:2031-05-16", "summaries", "2031-05-16 10:30:00"]]}),
         ("the same key twice", {"same": ["pair", "hand"], "visits": ["same:1", "amir_visit:2031-05-16", "amir_visit:2031-05-16"]}),
         ("the summaries fail", {"bad": ["SR.months"]}), ("the scans unread", {"bad": ["noscans"]}), ("the bills fail", {"bad": ["BW.tellable"]}), ("the answers fail", {"bad": ["BW.ask"]}),
         ("the visit fails", {"bad": ["AV.tick"]}), ("all the riders and two parts fail", {"bad": ["SR.months", "BW.tellable", "BW.ask", "AV.tick", "part.hand", "status"]}),
         ("a rider leaves a write open", {"writes": ["SR.months"]}), ("the bills leave a write open", {"writes": ["BW.tellable"]}),
         ("the visit writes, then fails", {"writes": ["AV.tick"], "bad": ["AV.tick"]}), ("the Marg watch writes, then fails", {"writes": ["BW.rpt", "BW.judge"], "bad": ["BW.rpt", "BW.judge"]}),
         ("the report asks fail", {"bad": ["BW.rpt"]}), ("the Marg watch fails", {"bad": ["BW.refresh"]}), ("the dealer reminder fails", {"bad": ["SR.queue", "BW.judge"]}),
         ("ALL_OFF", {"off": ["ALL_OFF"]}), ("owner_notice.on is off, no time given", {"set": {"owner_notice.on": "off"}, "arg": "none"}), ("a time without its zone", {"arg": "naive"})]
for i, (name, spec) in enumerate(CASES):
    r = []
    for side, d in (("o", OLD), ("n", NEW)):
        w = os.path.join(T, "%s%d" % (side, i))
        os.makedirs(os.path.join(w, "shared"))
        r.append(child("--case", d, w, json.dumps(spec)))
    s = [json.loads(json.dumps(x).replace(os.path.join(T, "%s%d" % (c, i)), "W")) for c, x in zip("on", r)]
    ck("A " + name, s[0] == s[1] and "died" not in s[0] and len(s[0]["log"]) > 1, differ(s[0], s[1]) or s[0].get("died") or "nothing ran")
    if i == 0:
        kinds = {x[1] for x in s[1].get("rows", [])}
        ck("A every rider spoke on the ordinary morning", {"summaries", "bill", "ask", "amir_visit", "hand"} <= kinds, kinds)
src = open(os.path.join(NEW, "owner_notice.py"), encoding="utf-8").read()
ck("A each is written once", all(src.count("\ndef %s(" % f) == 1 for f in ("collect", "_payload", "_tick", "_pass", "tick")) and "_before_s" not in src, "a layer is left")

if LIVE:
    day = dt.datetime.now().replace(microsecond=0)
    at = [(day.replace(hour=h, minute=m, second=0) - dt.timedelta(days=b)).isoformat() for b in (0, 1) for h, m in ((9, 5), (10, 45), (14, 0), (20, 5), (21, 30))]
    r = []
    for side, d in (("lo", OLD), ("ln", NEW)):
        c = os.path.join(T, side)
        shutil.copytree(LIVE[1], c, symlinks=True)
        shutil.copyfile(os.path.join(d, "owner_notice.py"), os.path.join(c, "owner_notice.py"))
        f = os.path.join(T, side + ".db")
        shutil.copyfile(LIVE[0], f)
        os.environ["FINANCE_DB"] = f
        r.append(child("--live", c, f, json.dumps(at)))
        os.remove(f)
    ck("B on a copy of the live database, ten moments: the same messages and the same faults", r[0] == r[1] and isinstance(r[0], list) and len(r[0]) == 10,
       next((str(x)[:120] + " | " + str(y)[:120] for x, y in zip(r[0], r[1]) if x != y), "") if isinstance(r[0], list) and isinstance(r[1], list) else (r[0], r[1]))
    if isinstance(r[1], list):
        print("   B: %d messages at the ten moments; parts that failed: %s" % (sum(len(x[0]) for x in r[1]), sorted({e for x in r[1] for e in x[1]}) or "none"))

# ------------------------------------------------------------------------------------------------------------ C
TE, PT, PA = "12" + "0" * 5 + "101", "12" + "0" * 5 + "102", "9" + "0" * 8 + "1"      # a telecaller . a patient with such a number . an ordinary caller
os.makedirs(os.path.join(T, "portal"))
shutil.copyfile(TELE, os.path.join(T, "portal", "telecaller.py"))


def console(d, tele):
    os.environ["PC_TELECALLER"] = tele
    M = load("pc_" + os.path.basename(d) + str(len(tele)), os.path.join(d, "portal_console.py"))
    c = sqlite3.connect(":memory:")
    M.create_schema(c)
    cols = [r[1] for r in c.execute("PRAGMA table_info(calls)")]
    for i, ph in enumerate((TE, PT, PA)):
        row = dict(phone10=ph, direction="In", answered=0, status="missed", ended_at_ist="2031-05-16 10:0%d:00" % i, captured_at_ist="", join_key="")
        c.execute("INSERT INTO calls (%s) VALUES (%s)" % (",".join(k for k in row if k in cols), ",".join("?" for k in row if k in cols)), [v for k, v in row.items() if k in cols])
    M.load_patients(c, [dict(mobile=PT, patient_name="WALK", clinic_id="1")])
    M.build_conversations(c)
    return {r[0] for r in c.execute("SELECT phone10 FROM conversations WHERE net_missed_open=1")}, c.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]


tp = os.path.join(T, "portal", "telecaller.py")
ck("C net missed: the telecaller out, the patient and the ordinary caller in; every conversation still there", console(NEW, tp) == ({PT, PA}, 3), console(NEW, tp))
ck("C the old file counted him (control)", console(OLD, tp)[0] == {TE, PT, PA}, console(OLD, tp))
ck("C no rule file: as before", console(NEW, "/none")[0] == {TE, PT, PA}, console(NEW, "/none"))


def desk(d, cc):
    os.environ["PATIENTS_CALLS_CONSOLE"] = cc
    M = load("p2_" + os.path.basename(d) + str(len(cc)), os.path.join(d, "patients_part2.py"))
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("CREATE TABLE calls (id INTEGER PRIMARY KEY, client_ref_id TEXT, direction TEXT, answered INTEGER, total_duration TEXT, customer_talk_duration TEXT, "
                    "customer_ring_duration TEXT, ended_at_ist TEXT, phone10 TEXT, join_key TEXT); CREATE TABLE verdicts (id INTEGER, join_key TEXT, ai_outcome TEXT);"
                    "CREATE TABLE patients (phone10 TEXT, clinic_id TEXT);")
    for ph, di in ((TE, "In"), (TE, "Out"), (PT, "In"), (PA, "In")):
        c.execute("INSERT INTO calls (direction, answered, ended_at_ist, phone10, join_key, client_ref_id) VALUES (?,0,'2031-05-16 10:00:00',?,'','')", (di, ph))
    c.execute("INSERT INTO patients VALUES (?, '1')", (PT,))
    CC = types.SimpleNamespace(phone_of=lambda r: r["phone10"], call_start=lambda e, j, t: dt.datetime.fromisoformat(e))
    known, _ = M.known_phones(c)
    a = [c, CC, "2031-05-01", "2031-05-31"]
    return sorted(x["phone"] for x in (M.load_calls(*a, known) if d == NEW else M.load_calls(*a)))


cc = os.path.join(T, "portal", "calls_console.py")
ck("C the front desk's figures: the telecaller's calls out, the patient's and the ordinary caller's in", desk(NEW, cc) == sorted((PT, PA)), desk(NEW, cc))
ck("C the old file counted them (control)", desk(OLD, cc) == sorted((TE, TE, PT, PA)), desk(OLD, cc))
ck("C no rule file: as before", desk(NEW, "/none/x.py") == sorted((TE, TE, PT, PA)), desk(NEW, "/none/x.py"))
shutil.rmtree(T, ignore_errors=True)
print("RESULT S1492 %d/%d" % (ok, n))
