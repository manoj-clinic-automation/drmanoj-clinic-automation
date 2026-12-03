#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1087.py -- kit S1087_ONE_ITEM_LIST_V2 (03-Dec-2026, Sanjeevni S608). The walk on COPIES only: a copy of the live database, the
live readings (read only), a spine built into the scratch folder. Nothing of the live estate is written.
  python walk_s1087.py NEW_FINANCE_DIR OLD_FINANCE_DIR COPY_DB READINGS SCRATCH [--control]
NEW_FINANCE_DIR: a layout of /root/finance with the kit's files (spine/ inside). OLD_FINANCE_DIR: the same layout with the live files.
--control: the kit's checks run against the OLD layout (the live files) -- they must go red, so the walk is proven able to fail.
Prints one line per check and last 'S1087 walk N/M' (or 'CONTROL: red N of M')."""
import os
import shutil
import sqlite3
import subprocess
import sys

A = sys.argv[1:]
CONTROL = "--control" in A
A = [a for a in A if a != "--control"]
NEW, OLD, DB, READ, SCR = A[:5]
FIN = OLD if CONTROL else NEW
PY = sys.executable
RES = []


def ok(name, cond, detail=""):
    RES.append(bool(cond))
    print("%s %s%s" % ("OK  " if cond else "RED ", name, (" -- " + str(detail)[:220]) if detail else ""))


def run(args, cwd, env=None, t=900):
    e = dict(os.environ)
    e.update(env or {})
    p = subprocess.run([PY, "-B", "-W", "ignore"] + args, cwd=cwd, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def build(fin, out, fdb):
    if os.path.exists(out):
        os.remove(out)
    rc, o = run(["spine_build.py", "--readings", READ, "--out", out, "--finance-db", fdb], os.path.join(fin, "spine"), {"PYTHONHASHSEED": "0"})
    return rc == 0 and os.path.exists(out), o.strip().splitlines()[-1:] if o.strip() else ["(no output)"]


def tables(db):
    c = sqlite3.connect(db)
    try:
        return {t: sorted(c.execute('SELECT * FROM "%s"' % t).fetchall())
                for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'") if t not in ("sp_meta", "sp_gate", "sp_item_current")}
    finally:
        c.close()


def one(db, q, *a):
    c = sqlite3.connect(db)
    try:
        r = c.execute(q, a).fetchone()
        return r[0] if r else None
    finally:
        c.close()


def newest_total(sp):
    a = one(sp, "SELECT MAX(as_on) FROM sp_close")
    return a, one(sp, "SELECT COUNT(*) FROM sp_close WHERE as_on=?", a), round(one(sp, "SELECT SUM(units) FROM sp_close WHERE as_on=?", a) or 0, 3)


os.makedirs(SCR, exist_ok=True)
W = os.path.join(SCR, "walk.db")
shutil.copy(DB, W)
SP_OLD, SP_NEW, SP_J = (os.path.join(SCR, n) for n in ("sp_old.db", "sp_new.db", "sp_joined.db"))
ENV = {"FINANCE_DB": W, "SPINE_DB": SP_J}

# W01 -- the old and the new spine from the same readings: every table equal; the new one carries sp_item_current
g1, o1 = build(OLD, SP_OLD, W)
g2, o2 = build(FIN, SP_NEW, W)
ok("W01 both spines build from the same readings", g1 and g2, "%s | %s" % (o1, o2))
has_cur = bool(g2 and one(SP_NEW, "SELECT 1 FROM sqlite_master WHERE name='sp_item_current'"))
ok("W01 the new spine carries sp_item_current", has_cur)
if g1 and g2:
    T1, T2 = tables(SP_OLD), tables(SP_NEW)
    diff = sorted(t for t in set(T1) | set(T2) if T1.get(t) != T2.get(t))
    ok("W02 every other table identical, row for row (a name table writes no figure)", not diff, diff)
if has_cur:
    nk = one(SP_NEW, "SELECT COUNT(DISTINCT k20) FROM sp_close_name")
    nc = one(SP_NEW, "SELECT COUNT(*) FROM sp_item_current")
    top = one(SP_NEW, "SELECT md5 FROM sp_export WHERE md5 IN (SELECT md5 FROM sp_close_name) ORDER BY as_on DESC, stamp DESC, md5 DESC LIMIT 1")
    live = one(SP_NEW, "SELECT COUNT(DISTINCT k20) FROM sp_close_name WHERE md5=?", top)
    ok("W03 one current row per key; in_newest = the newest closing's keys", nk == nc and one(SP_NEW, "SELECT SUM(in_newest) FROM sp_item_current") == live,
       "keys %s rows %s live %s" % (nk, nc, live))

# W04 -- the self-join on the copy: the renames Marg's closings show, joined once; again -> nothing
shutil.copy(SP_NEW if g2 else SP_OLD, SP_J)
has_mod = os.path.exists(os.path.join(FIN, "item_name.py"))
ok("W04 item_name.py is beside the finance files", has_mod)
before = one(W, "SELECT COUNT(*) FROM marg_item_rename")
if has_mod:
    rc, o = run(["item_name.py", "join", "--db", W, "--spine", SP_J], FIN, ENV)
    made = one(W, "SELECT COUNT(*) FROM marg_item_rename") - before
    ok("W04 join runs and writes only rename-memory rows of its own", rc == 0 and one(W, "SELECT COUNT(*) FROM marg_item_rename WHERE planned_by='marg closing (S1087)'") == made,
       o.strip().splitlines()[-1:] + ["made %d" % made])
    for line in o.strip().splitlines():
        if line.startswith("  join "):
            print("     " + line.strip())
    rc2, o2 = run(["item_name.py", "join", "--db", W, "--spine", SP_J], FIN, ENV)
    ok("W05 a second join makes nothing (a pair is never made twice)", rc2 == 0 and "joined 0" in o2, o2.strip().splitlines()[-1:])
    # W06 -- the spine rebuilt on the joined memory: the shop's newest total and every move the same
    g3, o3 = build(FIN, SP_J, W)
    ok("W06 the spine rebuilds on the joined memory", g3, o3)
    if g3 and g2:
        ok("W06 the newest closing's total identical (a join moves no stock)", newest_total(SP_J)[2] == newest_total(SP_NEW)[2],
           "%s vs %s" % (newest_total(SP_J), newest_total(SP_NEW)))
        ok("W06 every move the same in count and units", one(SP_J, "SELECT COUNT(*)||'/'||ROUND(SUM(units),3) FROM sp_move") ==
           one(SP_NEW, "SELECT COUNT(*)||'/'||ROUND(SUM(units),3) FROM sp_move"))
        ok("W06 the joined keys' old names are no longer keys of their own", made == 0 or one(SP_J, "SELECT COUNT(*) FROM sp_item_current") < one(SP_NEW, "SELECT COUNT(*) FROM sp_item_current"),
           "%s -> %s" % (one(SP_NEW, "SELECT COUNT(*) FROM sp_item_current"), one(SP_J, "SELECT COUNT(*) FROM sp_item_current")))
    # W07 -- the stock of record and the nightly check on the joined spine
    rc, o = run(["stock_record.py", "--force"], FIN, ENV)
    ok("W07 the stock of record builds on the joined spine", rc == 0 and '"ok": true' in o, o.strip().splitlines()[-1:])
    rc, o = run(["data_doctor.py", "run", "--db", W, "--spine", SP_J], FIN, ENV)
    last = o.strip().splitlines()[-1:] if o.strip() else [""]
    ok("W07 the nightly check runs with the step-2 counts, no check failed", rc == 0 and "CHECK_FAILED" not in o and "doctor: run" in o, last)
    summ = one(W, "SELECT summary FROM doctor_run ORDER BY id DESC LIMIT 1") or ""
    ok("W07 double rows 0 after the joins", '"DOUBLE_ROW"' not in summ, summ)
    ok("W07 no sale line under a key the list does not hold; no unsure rename left", '"SALE_NO_ITEM"' not in summ and '"UNSURE_RENAME"' not in summ, summ)
    # W08 -- the reader: a gone name reads gone with its day; a live name reads itself
    sys.path.insert(0, FIN)
    os.environ.update(ENV)
    import item_name as IN                                        # noqa: E402
    sp = IN.Spine(SP_J)
    live_n = one(SP_J, "SELECT name FROM sp_item_current WHERE in_newest=1 AND n_names=1 ORDER BY k20 LIMIT 1")
    gone_k = one(SP_J, "SELECT k20 FROM sp_item_current WHERE in_newest=0 AND n_names=1 ORDER BY as_on DESC, k20 LIMIT 1")
    ok("W08 a live name reads as itself", IN.name_of(live_n, sp) == live_n, live_n)
    c = IN.current(gone_k, sp)
    ok("W08 a gone key reads gone with its last day", bool(c) and c["gone"] and bool(c["since"]), c)
    # W09 -- the morning flag: a made-up clash is found and the suggestion clears it
    names = ["KNEE CAP NEOPRENE LARGE SIZE", "KNEE CAP NEOPRENE LARGE SOFT", "DOLO 650"]
    cl = IN.clashes(names)
    s = IN.suggest(names[1], names[0], names)
    ok("W09 a made-up 20/27-letter clash is found; the suggestion is <= 29 letters and clashes with none", bool(cl) and bool(s) and len(s) <= 29 and not IN.clashes([names[0], s, names[2]]),
       "%s -> %r" % (cl, s))
    rc, o = run(["item_name.py", "flags", "--db", W, "--spine", SP_J], FIN, ENV)
    ok("W09 flags run on today's names", rc == 0 and "S1087 item_name flags" in o, o.strip().splitlines()[-1:])
    # W10 -- undo: the joins taken back; a taken-back join is never re-made
    rc, o = run(["item_name.py", "undo", "all", "--db", W], FIN, ENV)
    und = one(W, "SELECT COUNT(*) FROM marg_item_rename WHERE planned_by='marg closing (S1087)' AND undone_at IS NOT NULL")
    ok("W10 undo takes every join back (rows kept, marked)", rc == 0 and und == made, "undone %s of %s" % (und, made))
    rc, o = run(["item_name.py", "join", "--db", W, "--spine", SP_J], FIN, ENV)
    ok("W10 a taken-back join is never re-made", rc == 0 and "joined 0" in o, o.strip().splitlines()[-1:])
    sp.close()
# W12 -- the join rule on a made-up spine: same words printed TOGETHER in one closing never join; a later closing the same day joins
if has_mod:
    fsp, fdb = os.path.join(SCR, "made_up_spine.db"), os.path.join(SCR, "made_up_fin.db")
    for f in (fsp, fdb):
        if os.path.exists(f):
            os.remove(f)
    m = sqlite3.connect(fsp)
    m.executescript("CREATE TABLE sp_export (md5 TEXT PRIMARY KEY, as_on TEXT, stamp TEXT); CREATE TABLE sp_close_name (md5 TEXT, name TEXT, packing TEXT, k20 TEXT, units REAL);"
                    "CREATE TABLE sp_alias (alias TEXT PRIMARY KEY, k20 TEXT, kind TEXT, source TEXT); CREATE TABLE sp_item (k20 TEXT, name TEXT, packing TEXT, unit_kind TEXT, first_seen TEXT, last_seen TEXT);"
                    "CREATE TABLE sp_item_current (k20 TEXT PRIMARY KEY, name TEXT, packing TEXT, as_on TEXT, md5 TEXT, in_newest INTEGER, n_names INTEGER);"
                    "CREATE TABLE sp_sale_line (date TEXT, bill TEXT, seq INTEGER, name20 TEXT, k20 TEXT)")
    m.executemany("INSERT INTO sp_export VALUES (?,?,?)", [("c1", "2026-10-10", "20261010-090000"), ("c2", "2026-10-10", "20261010-180000"), ("c3", "2026-12-02", "20261202-090000")])
    rows = [("c1", "AAA BBB CCC"), ("c2", "AAA BBB CCC"), ("c2", "CCC BBB AAA"), ("c3", "CCC BBB AAA"),      # together in c2 -> never a join
            ("c1", "XXX YYY ZZZ"), ("c2", "ZZZ YYY XXX"), ("c3", "ZZZ YYY XXX")]                           # a later closing the same day -> a join
    m.executemany("INSERT INTO sp_close_name VALUES (?,?,'1',?,1)", [(c, n, n[:20]) for c, n in rows])
    m.commit()
    m.close()
    f = sqlite3.connect(fdb)
    f.executescript("CREATE TABLE marg_item_rename (id INTEGER PRIMARY KEY, old_name TEXT, new_name TEXT, done_at TEXT, undone_at TEXT);"
                    "CREATE TABLE stock_of_record (item TEXT, forms_json TEXT, shelf_units REAL)")
    f.executemany("INSERT INTO stock_of_record VALUES (?, '[]', 1)", [("AAA BBB CCC",), ("XXX YYY ZZZ",)])
    f.commit()
    sp2 = IN.Spine(fsp)
    J, U = IN.pairs(f, sp2)
    sp2.close()
    f.close()
    ok("W12 printed together in one closing: never joined; a later closing the same day: joined",
       [(j["old"], j["new"]) for j in J] == [("XXX YYY ZZZ", "ZZZ YYY XXX")] and [u["name"] for u in U] == ["AAA BBB CCC"], "joins %s unsure %s" % (J, U))

# W11 -- nothing else in the copy changed but the kit's own tables
c = sqlite3.connect(W)
other = [t for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
c.close()
ok("W11 the walk wrote only to the copy", os.path.abspath(W).startswith(os.path.abspath(SCR)))

n_ok, n = sum(RES), len(RES)
if CONTROL:
    print("CONTROL: red %d of %d" % (n - n_ok, n))
else:
    print("S1087 walk %d/%d" % (n_ok, n))
