"""walk_s1769.py -- kit S1769_SPINE_RETURNS_KEPT (the parent S831, 31-Dec-2026, F-2557).

    python walk_s1769.py CODE_DIR READINGS FINANCE_DB SCRATCH

CODE_DIR holds the spine_build.py under test with its neighbours. READINGS is a COPY of the spine's evidence store, FINANCE_DB a copy
of finance.db. Nothing outside SCRATCH is written. The store is read as it stood at 09:40 on 31-Dec, so a later report changes nothing here.
  A  as it stood: the gate passes; both returns are held as RETURN; every purchase comes from the 09:37 list.
  B  a later item list WITHOUT the two returns' lines (made up from the 09:14 one): the returns are not kept, the gate passes.
  C  before the 09:37 list: the build passes; its digest is printed (old file = new file).
  D  A's stock, purchase lines and movements equal C's, row for row.
  E  the control that must stay RED: no older December list shows the returns -- nothing to keep, the gate stops the build.
"""
import copy
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys

ASOF = "20261231-094000"
NEWBW = "20261231-093745"
ITEM = "20261231-091423"
RET = [("ESSKAYAG", "9", "2026-12-02", -273700), ("SHIVAAZF", "39", "2026-12-06", -437800)]
INFO = "S1769, information"


def trimmed(src, dst, drop):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    n = 0
    for fn in os.listdir(src):
        if not fn.endswith(".json"):
            continue
        try:
            with open(os.path.join(src, fn), encoding="utf-8") as fh:
                r = json.load(fh)
        except (OSError, ValueError):
            continue
        if drop(r):
            n += 1
            continue
        shutil.copy2(os.path.join(src, fn), os.path.join(dst, fn))
    return n


def build(code, readings, findb, out_dir):
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    env = dict(os.environ, PYTHONHASHSEED="0", TZ="Asia/Kolkata")
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(code, "spine_build.py"), "--readings", readings,
                        "--out", os.path.join(out_dir, "spine.db"), "--finance-db", findb],
                       cwd=code, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
    try:
        with open(os.path.join(out_dir, "spine_state.json"), encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, ValueError):
        st = {}
    return p.returncode, st, p.stdout.decode("utf-8", "replace")


def digest(db):
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    h = hashlib.md5()
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        if t == "sp_meta":
            rows = con.execute("SELECT key, value FROM sp_meta WHERE key NOT IN ('built','readings') ORDER BY key").fetchall()
        elif t == "sp_gate":
            rows = [r for r in con.execute("SELECT name, blocking, ok FROM sp_gate ORDER BY n").fetchall() if INFO not in r[0]]
        else:
            rows = sorted(con.execute("SELECT * FROM %s" % t).fetchall(), key=repr)
        h.update(t.encode())
        h.update(repr(rows).encode())
    con.close()
    return h.hexdigest()


def rows(db, sql):
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    r = sorted(con.execute(sql).fetchall(), key=repr)
    con.close()
    return r


def stock_tables(db):
    out = {}
    for (t,) in rows(db, "SELECT name FROM sqlite_master WHERE type='table'"):
        if t in ("sp_meta", "sp_gate", "sp_export"):
            continue
        cols = [c[1] for c in rows(db, "PRAGMA table_info(%s)" % t) if c[1] not in ("source_md5",)]
        out[t] = rows(db, "SELECT %s FROM %s" % (",".join('"%s"' % c for c in cols), t))
    return out


def main():
    code, store0, findb, scr = sys.argv[1:5]
    os.makedirs(scr, exist_ok=True)
    fails = 0

    def verdict(c, ok, why):
        nonlocal fails
        print("%s %s  %s" % ("PASS" if ok else "FAIL", c, why[:400]))
        fails += 0 if ok else 1

    st_ = lambda r: str(r.get("stamp", ""))
    store = os.path.join(scr, "asof")
    trimmed(store0, store, lambda r: st_(r) >= ASOF)
    DB = lambda c: os.path.join(scr, "out" + c, "spine.db")
    RSQL = "SELECT supkey, bill, date, amount_p FROM sp_purchase_bill WHERE direction='RETURN' AND date LIKE '2026-12-%'"
    # A
    rc, st, _ = build(code, store, findb, os.path.join(scr, "outA"))
    okA = rc == 0 and st.get("passed") is True and os.path.exists(DB("A"))
    if okA:
        md = [r[0] for r in rows(DB("A"), "SELECT md5 FROM sp_export WHERE stamp='%s' AND family='PURCHASE_BILLWISE'" % NEWBW)]
        src = {r[0] for r in rows(DB("A"), "SELECT DISTINCT source_md5 FROM sp_purchase_bill WHERE direction='PURCHASE' AND date LIKE '2026-12-%'")}
        got = rows(DB("A"), RSQL)
        verdict("A", got == RET and len(md) == 1 and src == set(md), "gate %s; December's returns %s; purchases from %d list(s)" % (st.get("gate"), got, len(src)))
    else:
        verdict("A", False, "gate %s, failed %s" % (st.get("gate"), st.get("failed")))
    # B
    rb = os.path.join(scr, "readB")
    trimmed(store, rb, lambda r: False)
    it = None
    for fn in os.listdir(rb):
        with open(os.path.join(rb, fn), encoding="utf-8") as fh:
            r = json.load(fh)
        if r.get("family") == "PURCHASE_ITEMWISE" and st_(r) == ITEM:
            it = r
    if it:
        n = copy.deepcopy(it)
        n["data"]["lines"] = [l for l in n["data"]["lines"] if (l["supplier"][:7], l["bill"]) not in (("ESS KAY", "9"), ("SHIVAAZ", "39"))]
        n.update(md5="b" * 32, stamp="20261231-093900", ok=True, failed=[], name="MADE_UP__20261231-093900.XLS")
        n["checks"] = [[c[0], True, ""] for c in n["checks"]]
        with open(os.path.join(rb, "b" * 32 + ".json"), "w", encoding="utf-8") as fh:
            json.dump(n, fh)
    rc, st, _ = build(code, rb, findb, os.path.join(scr, "outB"))
    okB = rc == 0 and st.get("passed") is True and os.path.exists(DB("B"))
    got = rows(DB("B"), RSQL) if okB else None
    verdict("B", bool(it) and len(it["data"]["lines"]) - len(n["data"]["lines"]) == 2 and got == [], "a later item list without them: gate %s, returns held %s" % (st.get("gate"), got))
    # C
    rcd = os.path.join(scr, "readC")
    k = trimmed(store, rcd, lambda r: r.get("family") == "PURCHASE_BILLWISE" and st_(r) == NEWBW)
    rc, st, _ = build(code, rcd, findb, os.path.join(scr, "outC"))
    okC = rc == 0 and st.get("passed") is True and k == 1 and os.path.exists(DB("C"))
    print("DIGEST_C %s" % (digest(DB("C")) if okC else "-"))
    verdict("C", okC, "before the 09:37 list (%d removed): gate %s" % (k, st.get("gate")))
    # D
    why, ok = "no build to compare", False
    if okA and okC:
        a, c = stock_tables(DB("A")), stock_tables(DB("C"))
        bad = [t for t in a if a[t] != c.get(t)]
        ok, why = not bad and len(a) > 8 and sorted(a) == sorted(c), "%d tables compared, differing: %s" % (len(a), bad)
    verdict("D", ok, why)
    # E
    re_ = os.path.join(scr, "readE")
    k = trimmed(store, re_, lambda r: r.get("family") == "PURCHASE_BILLWISE" and st_(r) != NEWBW
                and any(b["direction"] == "RETURN" and b["date"][:7] == "2026-12" for b in r["data"]["bills"]))
    rc, st, _ = build(code, re_, findb, os.path.join(scr, "outE"))
    verdict("E", k >= 1 and rc == 3 and st.get("passed") is False, "control: %d older list(s) with the returns removed: gate %s" % (k, st.get("gate")))
    print("FAILS %d" % fails)


if __name__ == "__main__":
    main()
