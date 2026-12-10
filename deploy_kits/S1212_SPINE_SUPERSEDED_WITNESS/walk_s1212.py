"""walk_s1212.py -- kit S1212_SPINE_SUPERSEDED_WITNESS (Sanjeevni S670, 10-Dec-2026, F-2105).

    python walk_s1212.py CODE_DIR READINGS FINANCE_DB SCRATCH [CASES]

CODE_DIR holds the spine_build.py under test with its neighbours (marg_read.py, spine_read.py, spine_rules.json, ...).
READINGS is a COPY of the spine's evidence store (never the live folder: case B and C build from trimmed copies of it).
FINANCE_DB is a copy of finance.db (spine_build opens it read-only). Nothing outside SCRATCH is written.

The cases (CASES = any of ABCDE, default all):
  A  the store as it is: the build passes its gate (every blocking line ok).
  B  the control that must stay red: the store without November's item exports taken from 10-Dec 09:35 on -- the 09-Dec 20:37
     November item export is then the AUTHORITY for November, it still prints return 11, it fails its witness -- the gate must
     stay RED on the witness line (a refused export that is still the authority blocks, exactly as before).
  C  the store as it was before 10-Dec 09:35 (every reading stamped from 20261210-093500 on removed): the build passes, and its
     content digest is printed (DIGEST_C) so the installer compares the old file with the new -- they must be equal.
  D  the oracle on A's spine: L.K. Drug House's purchase return 8660 of 25-Nov is in sp_purchase_bill as a RETURN, and no
     L.K. bill 11 is there.
  E  A's witness line names, as information, the superseded export(s) it no longer counts (the 09-Dec 20:37 November one).
The clock: spine_build reads the time only to stamp 'built' and the state file; the digest leaves both out (F-2066).
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys

WIT = "every purchase line export passes its own witness"
CUT = "20261210-093500"
NOV_IW = "PURCHASE_ITEMWISE_DEFAULT__2026-11-01_to_2026-11-30__"
OLD_NOV = "20261209-203706"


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


def wit_line(log):
    for ln in log.splitlines():
        if WIT in ln:
            return ln
    return ""


def digest(db):
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    h = hashlib.md5()
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        if t == "sp_meta":
            rows = con.execute("SELECT key, value FROM sp_meta WHERE key NOT IN ('built','readings') ORDER BY key").fetchall()
        elif t == "sp_gate":
            rows = con.execute("SELECT n, name, blocking, ok FROM sp_gate ORDER BY n").fetchall()
        else:
            rows = sorted(con.execute("SELECT * FROM %s" % t).fetchall(), key=repr)
        h.update(t.encode())
        h.update(repr(rows).encode())
    con.close()
    return h.hexdigest()


def main():
    code, store, findb, scr = sys.argv[1:5]
    cases = sys.argv[5] if len(sys.argv) > 5 else "ABCDE"
    os.makedirs(scr, exist_ok=True)
    fails = 0
    res = {}

    def verdict(c, ok, why):
        nonlocal fails
        print("%s %s  %s" % ("PASS" if ok else "FAIL", c, why[:400]))
        if not ok:
            fails += 1

    a_out = os.path.join(scr, "outA")
    if set(cases) & set("ADE"):
        rc, st, log = build(code, store, findb, a_out)
        res["A"] = (rc, st, log)
    if "A" in cases:
        rc, st, log = res["A"]
        verdict("A", st.get("passed") is True and rc == 0, "the store as it is: gate %s, exit %s, failed %s" % (
            st.get("gate"), rc, st.get("failed")))
    if "B" in cases:
        rb = os.path.join(scr, "readB")
        n = trimmed(store, rb, lambda r: str(r.get("name", "")).startswith(NOV_IW) and str(r.get("stamp", "")) >= CUT)
        rc, st, log = build(code, rb, findb, os.path.join(scr, "outB"))
        wl = wit_line(log)
        verdict("B", n >= 1 and st.get("passed") is False and any(WIT in f for f in st.get("failed") or []),
                "control: %d newer November item export(s) removed; the 09-Dec one is the authority -> gate %s, witness line %s" % (
                    n, st.get("gate"), "RED" if any(WIT in f for f in st.get("failed") or []) else "not red"))
        shutil.rmtree(rb, ignore_errors=True)
    if "C" in cases:
        rcd = os.path.join(scr, "readC")
        n = trimmed(store, rcd, lambda r: str(r.get("stamp", "")) >= CUT)
        oc = os.path.join(scr, "outC")
        rc, st, log = build(code, rcd, findb, oc)
        ok = st.get("passed") is True and os.path.exists(os.path.join(oc, "spine.db"))
        d = digest(os.path.join(oc, "spine.db")) if ok else "-"
        print("DIGEST_C %s" % d)
        verdict("C", ok and n >= 1, "the store before 10-Dec 09:35 (%d readings removed): gate %s" % (n, st.get("gate")))
        shutil.rmtree(rcd, ignore_errors=True)
    if "D" in cases:
        db = os.path.join(a_out, "spine.db")
        ok, why = False, "no spine built in A"
        if res.get("A") and res["A"][1].get("passed") and os.path.exists(db):
            con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
            r8660 = con.execute("SELECT direction, amount_p FROM sp_purchase_bill WHERE supplier LIKE 'L.K. DRUG%' AND bill='8660' "
                                "AND date='2026-11-25'").fetchall()
            r11 = con.execute("SELECT date FROM sp_purchase_bill WHERE supplier LIKE 'L.K. DRUG%' AND bill='11'").fetchall()
            con.close()
            ok = r8660 == [("RETURN", -11600)] and not r11
            why = "L.K. 8660 of 25-Nov: %s; L.K. bill 11: %s" % (r8660, r11)
        verdict("D", ok, why)
    if "E" in cases:
        wl = ""
        db = os.path.join(a_out, "spine.db")
        if os.path.exists(db):                                  # the gate's full detail is in sp_gate (the printed log cuts it)
            con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
            row = con.execute("SELECT detail FROM sp_gate WHERE name LIKE ?", (WIT + "%",)).fetchone()
            con.close()
            wl = (row or [""])[0] or ""
        tail = wl.split("information, S1212):", 1)[1] if "information, S1212):" in wl else ""
        verdict("E", OLD_NOV in tail, "the witness line names the superseded 09-Dec November export as information: %s" % (
            "yes" if OLD_NOV in tail else "no"))
    shutil.rmtree(a_out, ignore_errors=True)
    print("FAILS %d" % fails)


if __name__ == "__main__":
    main()
