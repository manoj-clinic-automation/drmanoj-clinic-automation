#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1504.py <folder with the NEW lab files> <folder with the OLD lab files> <the lab folder> <scratch folder>
S1504_LAB_JOURNEY_FOLD (NK Pathology, session 744, 20-Dec-2026). lab_journey.py folded: old beside new, each on its own copy of
<lab folder>/lab.db, the clock frozen alike, every folded function asked the same things -- con (a fresh file and the copy),
tat_rules, day_bills / items / day_check (both leads) for 21 days, _origin on made-up rows, _given and bal_of on every bill of 60
days, ledger, backlog, three payments taken on the copy, and the two-minute tick (the rows it writes). Then ten mutants of the new
file, one folded part taken out each: each answers differently somewhere, or is named equivalent on this data. Prints case
names, counts and digests only -- never a name or a number from the data. Last lines: MUTANTS red/n . WALK equal/cases."""
import datetime as dt
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def run(folder, lab, out, fixed):
    tmp = os.path.dirname(out)
    db = os.path.join(tmp, os.path.basename(out) + ".db")
    a = sqlite3.connect("file:%s?mode=ro" % os.path.join(lab, "lab.db"), uri=True, timeout=30)
    b = sqlite3.connect(db)
    a.backup(b)
    a.close()
    b.close()
    os.environ.update(LAB_HOME=tmp, LAB_DB=db, LAB_PUSH_STUB=os.path.join(tmp, "p.jsonl"), LAB_DISC_SINCE="off",
                      LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(lab, "masters", "masters_sources.json")))
    sys.path.insert(0, folder)
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {}
    sys.modules["finance_app"] = fa
    import lab_journey as J
    F = dt.datetime.fromisoformat(fixed)
    J.now = lambda: F
    res = {}

    def put(case, fn):
        try:
            v = fn()
            res[case] = hashlib.md5(json.dumps(v, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()
        except Exception as ex:                                            # noqa: BLE001
            res[case] = "raised %s %s" % (type(ex).__name__, str(ex)[:80])

    fresh = os.path.join(tmp, os.path.basename(out) + ".fresh.db")
    open(fresh, "w").close()

    def schema(p):
        c = J.con(p)
        r = sorted(c.execute("SELECT type, name, sql FROM sqlite_master").fetchall(), key=str)
        c.close()
        return r
    put("con fresh", lambda: schema(fresh))
    put("con copy", lambda: schema(db))
    c = J.con()
    put("tat_rules", lambda: (sorted(J.tat_rules(c)[0].items()), sorted(J.tat_rules(c)[1])))
    put("tat_rules again (its caches)", lambda: (sorted(J.tat_rules(c)[0].items()), sorted(J.tat_rules(c)[1])))
    D0 = F.date()
    days = [(D0 - dt.timedelta(days=k)).isoformat() for k in range(0, 21)]

    def clean(its):
        return [{k: v for k, v in d.items() if k not in ("events",)} for d in its]
    for d in days:
        put("day_bills " + d, lambda: J.day_bills(c, d))
        put("items " + d, lambda: clean(J.items(c, d)))
        put("day_check " + d, lambda: [J.day_check(c, d)[0], [{k: v for k, v in r.items() if k != "item"} for r in J.day_check(c, d)[1]], J.day_check(c, d)[2]])
    lead0 = J.lead
    J.lead = lambda *a: "reception"
    for d in days[:4]:
        put("day_check reception leads " + d, lambda: [J.day_check(c, d)[0], [{k: v for k, v in r.items() if k != "item"} for r in J.day_check(c, d)[1]]])
    J.lead = lead0
    B = {"source": "labpc", "refno": "X1"}
    combos = []
    for s in (None, {"kind": "lab", "slip_no": "8250"}, {"kind": "lab", "slip_no": None}, {"kind": "dth_ipd", "slip_no": None}):
        for req in (None, "", "7550", "9999"):
            for co in ("1 NKP", "AYUSHMAN", "TPA X", "DTH OPD", "", None):
                for rb in ("DR A K BHATIA", "Dr Mehta", "DR ANJU", "RENUKA", "DR X", None):
                    combos.append((s, dict(B, req=req, company=co, refby=rb)))
    combos.append((None, None))
    put("_origin %d made-up rows" % len(combos), lambda: [J._origin(c, s, b) for s, b in combos])
    since = (D0 - dt.timedelta(days=60)).isoformat()
    keys = [r[0] for r in c.execute("SELECT source || '|' || refno FROM bills WHERE bill_date>=? ORDER BY bill_date, refno", (since,))]
    put("_given %d bills" % len(keys), lambda: [J._given(c, k) for k in keys] + [J._given(c, None)])
    put("bal_of %d bills" % len(keys), lambda: [J.bal_of(c, k) for k in keys])
    put("ledger", lambda: J.ledger(c))
    put("backlog", lambda: {k: (clean(v) if k == "reports" else v) for k, v in J.backlog(c).items()})
    L = J.ledger(c)
    opens = [r["bkey"] for r in L["open"] if r["due"] > 2][:3]

    def takes():
        out_ = []
        for i, k in enumerate(opens):
            try:
                out_.append(J.bal_take(c, "walk", k, cash=1, staff=None if i else "Vikki", paid_on=None, final=bool(i)))
            except Exception as ex:                                        # noqa: BLE001
                out_.append("raised %s" % ex)
        try:
            J.bal_take(c, "walk", opens[0] if opens else "x|y", cash=999999)
        except Exception as ex:                                            # noqa: BLE001
            out_.append("raised %s" % ex)
        out_.append(c.execute("SELECT bkey, kind, cash, upi, staff, who, at, paid_on, from_who, ref FROM lab_bal WHERE who='walk' ORDER BY id").fetchall())
        out_.append(c.execute("SELECT staff, amount, kind, at FROM staff_balance WHERE who='walk' ORDER BY id").fetchall())
        return out_
    put("bal_take on %d open lines" % len(opens), takes)
    c.close()

    def tick():
        said = J.tick()
        c2 = J.con()
        r = [c2.execute("SELECT %s FROM %s ORDER BY 1" % ("*" if t != "lab_alert" else "akey, sample_id, bkey, level, to_whom, text, at", t)).fetchall()
             for t in J.OWN_TABLES if J.has(c2, t)]
        c2.close()
        return [said, r]
    put("tick", tick)
    res["_n_keys"] = str(len(keys))
    with open(out, "w") as fh:
        json.dump(res, fh, sort_keys=True)
    for p in (db, fresh, db + "-wal", db + "-shm"):                         # one copy of the lab's data at a time in the scratch
        try:
            os.remove(p)
        except OSError:
            pass


MUTANTS = (
    ("m1 con: S1334's table", "    for s in SCHEMA_S1334:                                                 # was S1334: the balance ledger's table\n        c.execute(s)\n", ""),
    ("m2 tat_rules: S1303's SRL rows", "    if extra and not extra <= set(srl):\n        srl = set(srl) | extra\n", ""),
    ("m3 tat_rules: S1295's codes", "    rows = tat_codes(c)                                                    # was S1295", "    rows = []  # "),
    ("m4 tat_rules: S1427's finder", "        rows = _finder_rows(c)\n    except Exception:", "        rows = ()\n    except Exception:"),
    ("m5 day_bills: S1309's referring doctor", "                b[\"refby\"] = refs.get((b[\"source\"], b[\"refno\"]))", "                b[\"refby\"] = None"),
    ("m6 _origin: S1309's centre", "        if s is None and not b.get(\"req\"):    ", "        if False and s is None and not b.get(\"req\"):    "),
    ("m7 _item: S1336's backlog", "                d[\"backlog_given\"] = True", "                d[\"backlog_given\"] = False"),
    ("m8 day_check: S1309's lead", "    if lead() != \"labmate\":    ", "    if True or lead() != \"labmate\":    "),
    ("m9 _given: S1336's 'with us again'", "        return None if with_us_again(events_for(c, m[0] if m else None, bk)) else g", "        return g"),
    ("m10 _bal_row: S1336's closing", "    if r[\"state\"] == \"taken\":\n        r[\"state\"] = \"closed\"", "    if False:\n        r[\"state\"] = \"closed\""),
)


def one(folder, lab, tmp, tag, fixed):
    out = os.path.join(tmp, tag)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--run", folder, lab, out, fixed],
                       capture_output=True, text=True, timeout=900, env=dict(os.environ, PYTHONHASHSEED="1504"))
    if not os.path.isfile(out):
        print("RED %s did not run: %s" % (tag, (p.stderr or p.stdout).strip()[-400:]))
        return None
    return json.load(open(out))


def main():
    if sys.argv[1:2] == ["--run"]:
        return run(*sys.argv[2:6])
    NEW, OLD, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:5])
    os.makedirs(TMP, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="w1504_", dir=TMP)
    os.chmod(tmp, 0o700)
    n0 = dt.datetime.now(IST)
    fixed = n0.replace(hour=16, minute=5, second=0, microsecond=0).isoformat()
    o, n = one(OLD, LAB, tmp, "old", fixed), one(NEW, LAB, tmp, "new", fixed)
    if o is None or n is None:
        print("WALK 0/1")
        return
    eq = 0
    cases = [k for k in o if not k.startswith("_")]
    for k in cases:
        if o[k] == n.get(k):
            eq += 1
        else:
            print("RED %s: old %s | new %s" % (k, o[k][:60], str(n.get(k))[:60]))
    raised = [k for k in cases if o[k].startswith("raised")]
    if raised:
        print("NOTE the old file raises on: %s" % ", ".join(raised[:6]))
    src = open(os.path.join(NEW, "lab_journey.py"), encoding="utf-8").read()
    red, same = 0, []
    pick = os.environ.get("W1504_MUTANTS", "1")                            # 1 = all ten; 0 = none; or m1,m4,...
    chosen = [m for m in MUTANTS if pick == "1" or m[0].split()[0] in pick.split(",")] if pick != "0" else []
    if chosen:
        for tag, a, b in chosen:
            if src.count(a) != 1:
                print("RED mutant %s: its anchor is not in the new file once" % tag)
                continue
            md = os.path.join(tmp, "dir_" + tag.split()[0])
            shutil.copytree(NEW, md, ignore=shutil.ignore_patterns("__pycache__", "*.db", "*.bak*"))
            open(os.path.join(md, "lab_journey.py"), "w", encoding="utf-8").write(src.replace(a, b))
            m = one(md, LAB, tmp, tag.split()[0], fixed)
            if m is not None and any(o[k] != m.get(k) for k in cases):
                red += 1
            else:
                same.append(tag.split()[0])
        print("MUTANTS %d/%d red%s" % (red, len(chosen), "; equivalent on this data: " + ", ".join(same) if same else ""))
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d (%s bills of 60 days, 21 days)" % (eq, len(cases), o.get("_n_keys")))


if __name__ == "__main__":
    main()
