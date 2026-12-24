#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_codes.py -- kit S1587_LAB_CODES (NK Pathology, session 761, 24-Dec-2026). NK PATHOLOGY'S FILE.

THE OWNER, 04:33 + 04:37 24-Dec-2026: "Such data should be the part of the server database ... why not structure the database and address the problem
there" -- "Yes, build it properly".

lab_masters.py (S1201) keeps every row of Labmate's master tables as raw JSON in lm_master. This file turns those rows into proper tables of lab.db,
rebuilt whole after every read of Labmate (lab_masters_now.py, the 2-hourly cron and the page's button), so they are in the nightly copy of lab.db:

  lm_code       (code, grp, sub, name, short, unit, rate, off, kind, nkey, asof)   every Labmate code: test, package, report part (G03S01) or group
  lm_pack       (pack, pos, member)                                                what each Labmate package holds, in Labmate's order
  lm_code_use   (code, bills_365, bills_all, last_bill, upto)                      NK's bills that carry the code (a test line or the booked package)
  lm_code_dup   (dkey, code, role, why, switch)                                    the same test under more than one code: one 'keep', the rest 'delete'
  lm_code_meta  (k, v)                                                             which copy, when built, counts

The same test under two codes: the same name once SERUM / LEVEL / TEST / REPORT and the punctuation are set aside, in the same kind of sample
(a urine, stool, CSF, fluid or semen line is never the same as a blood one); report parts with no rate of their own and imaging are left out;
two packages only when they hold the same tests (or one holds none); a short name (PCR, A1) only at the same rate; the glucometer sugar
lines (APART) stand apart; and the pairs named in SAME, whose names differ. The code kept: PREFER where it is in the set, else the one on most bills in the year, then on
most bills ever, then (a package) holding most tests, then in most packages, then the one with its unit, then the lowest code. NEVER_DELETE (the Screens' kidney and liver blocks) are kept before anything.

  /root/labdata/rvenv/bin/python3 -B lab_codes.py build    rebuild the tables from what lm_master holds now (counts printed)
  /root/labdata/rvenv/bin/python3 -B lab_codes.py report   counts only

Reads lm_master, lm_master_meta, bills (source labpc, not cancelled) and bill_tests. Never a name, number or result of a patient. Writes only its own
five tables, in one transaction. Labmate is never written.
"""
import datetime as dt
import fcntl
import json
import os
import re
import sqlite3
import sys

KIT = "S1587_LAB_CODES"
LAB_HOME = os.environ.get("LAB_HOME", "/root/labdata")
DB = os.environ.get("LAB_DB", os.path.join(LAB_HOME, "lab.db"))
LOCKF = os.path.join(LAB_HOME, ".masters.lock")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SOURCE = "labpc"
CODE_RE = re.compile(r"^G\d\dS\d\dT\d\d$")
SUB_RE = re.compile(r"^G\d\dS\d\d$")
GRP_RE = re.compile(r"^G\d\d$")
IMAGING = ("G10", "G15", "G16", "G18", "G19", "G22")                    # imaging templates of the software: not the lab's work
APART = ("G02S05",)                                                    # blood sugar by glucometer: the Ayushman bulk line, its own method
SAMPLE = ("G03", "G04", "G12", "G13", "G14", "G17", "G27")               # urine, stool, sputum, pleural fluid, clinical pathology, CSF, semen
SAME = (("G00S06T11", "G00S02T09", "KFT on its own"), ("G00S06T10", "G00S02T10", "LFT on its own"), ("G08S03T02", "G08S01T13", "CRP"),
        ("G08S02T13", "G08S01T14", "HBsAg"), ("G06S02T12", "G06S02T14", "free thyroid profile"), ("G06S01T37", "G01S01T36", "ferritin"),
        ("G06S01T06", "G06S01T36", "free testosterone"), ("G03S05T35", "G03S05T46", "24-hour urine cortisol"), ("G03S05T32", "G02S01T37", "creatinine clearance"))
PREFER = ("G06S02T04", "G07S01T01", "G06S01T37", "G01S01T29", "G06S02T10", "G06S01T16", "G06S01T30", "G06S01T06", "G06S01T42", "G06S01T41",
          "G06S01T43", "G06S01T52", "G08S01T71", "G08S01T99", "G08S01T39", "G08S01T18", "G08S01T62", "G05S01T53", "G01S03T22", "G01S03T23",
          "G01S05T07", "G03S05T25", "G03S05T47", "G03S05T35", "G03S05T32", "G00S06T11", "G00S06T10")
NEVER_DELETE = ("G00S02T13", "G00S02T14")                                # the kidney and liver blocks inside the Screens
SCHEMA = """
CREATE TABLE IF NOT EXISTS lm_code (code TEXT PRIMARY KEY, grp TEXT, sub TEXT, name TEXT, short TEXT, unit TEXT, rate REAL, off INTEGER, kind TEXT, nkey TEXT, asof TEXT);
CREATE TABLE IF NOT EXISTS lm_pack (pack TEXT NOT NULL, pos INTEGER NOT NULL, member TEXT, PRIMARY KEY (pack, pos));
CREATE TABLE IF NOT EXISTS lm_code_use (code TEXT PRIMARY KEY, bills_365 INTEGER, bills_all INTEGER, last_bill TEXT, upto TEXT);
CREATE TABLE IF NOT EXISTS lm_code_dup (dkey TEXT NOT NULL, code TEXT NOT NULL, role TEXT, why TEXT, switch TEXT, PRIMARY KEY (dkey, code));
CREATE TABLE IF NOT EXISTS lm_code_meta (k TEXT PRIMARY KEY, v TEXT);
"""


def now():
    return dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def nkey(name):
    """the key two names of one test share: SERUM / S. / LEVEL / TEST / REPORT / ESTIMATION and every mark left out"""
    s = (name or "").upper().replace("`", "'")
    s = re.sub(r"^\s*(SERUM\s+|S\s*\.\s*(?=[A-Z]{3})|S\s+(?=[A-Z]{3}))", "", s)
    s = re.sub(r"\b(LEVEL|TEST|REPORT|ESTIMATION)\b", " ", s)
    return re.sub(r"[^A-Z0-9]", "", s)


def _bills(n):
    return "%d bill%s in the year" % (n, "" if n == 1 else "s")


def _num(v):
    try:
        return float(str(v).replace(",", "").strip() or 0)
    except ValueError:
        return 0.0


def _yes(v):
    return str(v or "").strip().lower() in ("1", "true", "yes", "y", "-1")


def _low(r):
    return {str(k).lower(): ("" if v is None else str(v).strip()) for k, v in r.items()}


def connect(path=None):
    c = sqlite3.connect(path or DB, timeout=60)
    c.execute("PRAGMA busy_timeout=60000")
    c.executescript(SCHEMA)
    return c


def _has(c, t):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def read_master(c):
    """-> (codes {code: dict}, packs {pack: [members]}, asof)"""
    rows = c.execute("SELECT tbl, row FROM lm_master ORDER BY tbl, i").fetchall() if _has(c, "lm_master") else []
    meta = dict(c.execute("SELECT k, v FROM lm_master_meta")) if _has(c, "lm_master_meta") else {}
    codes, packs = {}, {}
    for tbl, raw in rows:
        try:
            r = _low(json.loads(raw))
        except (TypeError, ValueError):
            continue
        t = (tbl or "").lower()
        if t == "test":
            code = r.get("group", "") + r.get("subgroup", "") + r.get("tgrpcod", "")
            if not CODE_RE.match(code):
                continue
            codes[code] = {"code": code, "grp": code[:3], "sub": code[:6], "name": r.get("desc", ""), "short": r.get("shortname", ""),
                           "unit": r.get("meas", ""), "rate": _num(r.get("charge")), "off": 1 if _yes(r.get("testnotinuse")) else 0, "kind": "test"}
        elif t == "subgroup":
            sc = r.get("tgrpcod") or r.get("booked_code") or r.get("subgroup") or ""
            code = r.get("group", "") + sc if not SUB_RE.match(sc) else sc
            if SUB_RE.match(code) and code not in codes:
                codes[code] = {"code": code, "grp": code[:3], "sub": code, "name": r.get("desc", ""), "short": "", "unit": "", "rate": _num(r.get("charge")), "off": 0, "kind": "part"}
        elif t == "group":
            code = next((r[k] for k in ("booked_code", "gcode", "group", "code", "tgrpcod") if GRP_RE.match(r.get(k, ""))), "")
            if code and code not in codes:
                codes[code] = {"code": code, "grp": code, "sub": "", "name": r.get("desc", ""), "short": "", "unit": "", "rate": _num(r.get("charge")), "off": 0, "kind": "group"}
        elif t == "profile":
            pc = r.get("sub_code", "")
            if not CODE_RE.match(pc):
                continue
            ks = sorted((k for k in r if re.match(r"^test\d+$", k)), key=lambda k: int(k[4:]))
            packs[pc] = [r[k] for k in ks if r[k]]
    for pc in packs:
        if pc in codes:
            codes[pc]["kind"] = "package"
    for code, d in codes.items():
        if d["kind"] == "test" and d["grp"] == "G00":
            d["kind"] = "package"
        d["nkey"] = nkey(d["name"])
    return codes, packs, meta.get("asof") or ""


def read_use(c):
    """-> ({code: [bills 365, bills all, last bill date]}, newest bill date). One bill counts once for a code, whether as a line or as the package booked."""
    if not (_has(c, "bills") and _has(c, "bill_tests")):
        return {}, ""
    cols = [r[1] for r in c.execute("PRAGMA table_info(bill_tests)")]
    bk = "t.booked" if "booked" in cols else "''"
    q = ("SELECT t.code, %s, t.refno, substr(b.bill_date, 1, 10) FROM bill_tests t JOIN bills b ON b.source = t.source AND b.refno = t.refno "
         "WHERE t.source = ? AND lower(COALESCE(CAST(b.cancelled AS TEXT), '0')) NOT IN ('1', 'true', 'yes', 'y', '-1')") % bk
    seen, last, days = {}, {}, {}
    upto = ""
    for code, booked, ref, d in c.execute(q, (SOURCE,)):
        d = d or ""
        if d > upto:
            upto = d
        for k in {code or "", booked or ""}:
            if k:
                seen.setdefault(k, set()).add(ref)
                days.setdefault(k, {})[ref] = d
                if d > last.get(k, ""):
                    last[k] = d
    if not upto:
        return {}, ""
    y1 = (dt.date.fromisoformat(upto) - dt.timedelta(days=365)).isoformat()
    return {k: [sum(1 for d in days[k].values() if d > y1), len(v), last.get(k, "")] for k, v in seen.items()}, upto


def find_dups(codes, packs, use):
    """-> [(keep, [(code, role, why, switch)])] -- see the head of the file"""
    holders = {}
    for pc, ms in packs.items():
        for m in ms:
            holders.setdefault(m, []).append(pc)
    members = set(holders)

    def take(d):
        return (d["kind"] in ("test", "package") and d["grp"] not in IMAGING and d["sub"] not in APART and d["nkey"]
                and (d["rate"] > 0 or d["code"] in members or d["kind"] == "package"))

    def alike(a, b):
        """two codes of one name are one test -- but two packages only when they hold the same tests (or one holds none), and a short name
        (PCR, A1) only at the same rate"""
        x, y = codes[a], codes[b]
        if x["kind"] == "package" or y["kind"] == "package":
            ma, mb = set(packs.get(a) or ()), set(packs.get(b) or ())
            if ma and mb and ma != mb:
                return False
        return len(x["nkey"]) >= 4 or x["rate"] == y["rate"]

    parent = {}

    def root(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x

    def join(a, b):
        ra, rb = root(a), root(b)
        if ra != rb:
            parent[rb] = ra
    by = {}
    for code, d in codes.items():
        if take(d):
            by.setdefault((d["nkey"], d["grp"] if d["grp"] in SAMPLE else "blood"), []).append(code)
    for xs in by.values():
        for i, a in enumerate(xs):
            for b in xs[i + 1:]:
                if alike(a, b):
                    join(a, b)
    for a, b, _w in SAME:
        if a in codes and b in codes:
            join(a, b)
    sets = {}
    for x in list(parent) + [k for k in parent.values()]:
        sets.setdefault(root(x), set()).add(x)
    out = []
    for s in sets.values():
        if len(s) < 2:
            continue
        u = lambda k: use.get(k, [0, 0, ""])                                # noqa: E731
        pref = [k for k in NEVER_DELETE if k in s] + [k for k in PREFER if k in s]
        order = sorted(s, key=lambda k: (-u(k)[0], -u(k)[1], -len(packs.get(k) or ()), -len(holders.get(k, ())), 0 if codes[k]["unit"] else 1, k))
        keep = pref[0] if pref else order[0]
        rest = [k for k in order if k != keep]
        if keep in NEVER_DELETE:
            kw = "Kept: one of the Screens' own blocks"
        elif pref:
            kw = "Kept: the right group and name" + (", " + _bills(u(keep)[0]) if u(keep)[0] else "")
        elif u(keep)[0]:
            kw = "Kept: used most, " + _bills(u(keep)[0])
        elif u(keep)[1]:
            kw = "Kept: none used in the year; this one has old bills"
        else:
            kw = "Kept: none used" + ("; this one has its unit" if codes[keep]["unit"] else "")
        lines = [(keep, "keep", kw, "")]
        for k in rest:
            if k in NEVER_DELETE:
                lines.append((k, "keep", "Kept: one of the Screens' own blocks", ""))
                continue
            n365, nall, lb = u(k)
            w = _bills(n365) if n365 else ("last used %s" % lb if lb else "never used")
            if codes[k]["off"]:
                w += "; already marked not in use"
            sw = ", ".join("%s %s" % (p, codes.get(p, {}).get("name", "")) for p in sorted(set(holders.get(k, ()))) if p not in s)
            lines.append((k, "delete", w, sw))
        if any(r == "delete" for _k, r, _w, _s in lines):
            out.append((keep, lines))
    return sorted(out, key=lambda x: (codes[x[0]]["name"].upper(), x[0]))


def build(db=None, path=None):
    """rebuild the five tables from what lab.db holds now -> {ok, codes, packs, used, dups, deletes, asof, upto}"""
    c = connect(db or path)
    try:
        codes, packs, asof = read_master(c)
        if not codes:
            return {"ok": False, "why": "no Labmate test list in lm_master"}
        use, upto = read_use(c)
        dups = find_dups(codes, packs, use)
        img = [d for d in codes.values() if d["grp"] in IMAGING and d["kind"] == "test"]
        meta = {"kit": KIT, "asof": asof, "built_at": now(), "upto": upto, "codes": str(len(codes)), "tests": str(sum(1 for d in codes.values() if d["kind"] == "test")),
                "packages": str(len(packs)), "used_365": str(sum(1 for k, v in use.items() if k in codes and v[0])), "dups": str(len(dups)),
                "deletes": str(sum(1 for _k, ls in dups for x in ls if x[1] == "delete")), "imaging": str(len(img)),
                "imaging_used": str(sum(1 for d in img if use.get(d["code"], [0])[0])), "imaging_on": str(sum(1 for d in img if not d["off"]))}
        c.execute("BEGIN IMMEDIATE")
        for t in ("lm_code", "lm_pack", "lm_code_use", "lm_code_dup", "lm_code_meta"):
            c.execute("DELETE FROM %s" % t)
        c.executemany("INSERT INTO lm_code VALUES (?,?,?,?,?,?,?,?,?,?,?)", [(d["code"], d["grp"], d["sub"], d["name"], d["short"], d["unit"], d["rate"], d["off"], d["kind"], d["nkey"], asof)
                                                                          for d in sorted(codes.values(), key=lambda d: d["code"])])
        c.executemany("INSERT INTO lm_pack VALUES (?,?,?)", [(p, i + 1, m) for p, ms in sorted(packs.items()) for i, m in enumerate(ms)])
        c.executemany("INSERT INTO lm_code_use VALUES (?,?,?,?,?)", [(k, v[0], v[1], v[2], upto) for k, v in sorted(use.items())])
        c.executemany("INSERT INTO lm_code_dup VALUES (?,?,?,?,?)", [(keep, k, r, w, s) for keep, ls in dups for k, r, w, s in ls])
        c.executemany("INSERT INTO lm_code_meta VALUES (?,?)", sorted(meta.items()))
        c.execute("COMMIT")
        return {"ok": True, "codes": len(codes), "packs": len(packs), "used": int(meta["used_365"]), "dups": len(dups), "deletes": int(meta["deletes"]), "asof": asof, "upto": upto}
    except Exception:
        if c.in_transaction:
            c.execute("ROLLBACK")
        raise
    finally:
        c.close()


def report(db=None):
    c = connect(db)
    try:
        m = dict(c.execute("SELECT k, v FROM lm_code_meta"))
        if not m:
            print("lab_codes: not built yet")
            return 1
        print("lab_codes: Labmate copy as of %s, built %s; bills to %s" % (m.get("asof"), m.get("built_at"), m.get("upto")))
        print("  codes %s (tests %s) . packages %s . used in the year %s . same test twice %s (codes to delete %s) . imaging %s (used %s, still on %s)" % tuple(
            m.get(k, "?") for k in ("codes", "tests", "packages", "used_365", "dups", "deletes", "imaging", "imaging_used", "imaging_on")))
        return 0
    finally:
        c.close()


def main(argv):
    if len(argv) > 1 and argv[1] == "report":
        return report()
    if len(argv) > 1 and argv[1] == "build":
        lk = open(LOCKF, "a")
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("%s lab_codes: a read of Labmate is running; it builds the tables itself" % now())
            return 0
        try:
            r = build()
        finally:
            lk.close()
        if not r["ok"]:
            print("%s lab_codes: NOT built -- %s" % (now(), r["why"]))
            return 1
        print("%s lab_codes: copy as of %s: codes %d . packages %d . used in the year %d . same test twice %d (codes to delete %d)" % (
            now(), r["asof"], r["codes"], r["packs"], r["used"], r["dups"], r["deletes"]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
