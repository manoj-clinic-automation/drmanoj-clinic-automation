#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1513.py <folder with the NEW lab files> <folder with the OLD lab files> <finance folder> <the lab folder> <scratch folder>
S1513_LAB_DISCHARGE_TEST_NAMES (NK Pathology, session 746, 20-Dec-2026; his photos of 12:06). lab_staff.test_words now writes a bill's tests by
name (lab_journey.tests_of). Old files beside new, each mounted whole on its own copy of <lab folder>/lab.db, one clock for both: every IPD's
discharge screen (as the lab staff and the owner) and Dr Bhawna's admission page (as her and the owner): (SAME) each page alike once the tests'
words are masked; (NEW) not one Labmate code left in the words on the new files, and every bill with tests named. Then mutants. Counts and digests
only, never a name. Last lines: MUTANTS red/n . WALK equal/cases."""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

CODE = re.compile(r"\bG\d\d(?:S\d\d)?(?:T\d\d)?\b")
MASK = (re.compile(r"(<div class='tl'><span>[^<]*? · )[^<]*(</span>)"), re.compile(r"(<span style='flex:1;font-weight:600'>)[^<]*(</span>)"))
STAMP = re.compile(r"\b\d{2}-\d{2}-\d{4}(?: \d{2}:\d{2})?\b|\b\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}(?::\d{2})?)?\b|\b\d{1,2}:\d{2}(?::\d{2})?(?: ?[ap]m)?\b")


def run(folder, fin, lab, out, fixed):
    tmp = os.path.dirname(out)
    tag = os.path.basename(out)
    db = os.path.join(tmp, tag + ".db")
    home = os.path.join(tmp, "home_" + tag)
    os.makedirs(os.path.join(home, "dth"), exist_ok=True)
    os.makedirs(os.path.join(home, "_on"), exist_ok=True)
    open(os.path.join(home, "_on", "BHAWNA_PAGES"), "w").close()                  # her pages are on, as on the box (lab_bhawna_pages.ON_FILE)
    a = sqlite3.connect("file:%s?mode=ro" % os.path.join(lab, "lab.db"), uri=True, timeout=30)
    b = sqlite3.connect(db)
    a.backup(b)
    a.close()
    if "booked" not in [r[1] for r in b.execute("PRAGMA table_info(bill_tests)")]:       # a made-up root: the reader's column, as walk_s1469 gives it
        b.execute("ALTER TABLE bill_tests ADD COLUMN booked TEXT")
        b.execute("UPDATE bill_tests SET booked=''")
        b.commit()
    b.close()
    fdb = os.environ.get("FIN_DB", os.path.join(fin, "finance.db"))
    os.environ.update(LAB_HOME=home, LAB_DB=db, LAB_DTH_DB=os.path.join(home, "dth", "lab.db"), FIN_DB=fdb, LAB_PUSH_STUB=os.path.join(home, "p.jsonl"),
                      LAB_DELTA_SPAWN="0", LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(lab, "masters", "masters_sources.json")))
    os.environ.setdefault("HOME_FRAME", "/root/portal/home_frame.py")
    sys.path.insert(0, fin)
    sys.path.insert(0, folder)
    f = sqlite3.connect("file:%s?mode=ro" % fdb, uri=True, timeout=10, check_same_thread=False)
    WHO = {"user": ""}
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
    sys.modules["finance_app"] = fa
    from flask import Flask
    import lab_door
    app = Flask("w1513")
    lab_door.init(app, lambda: f)
    import lab_journey as J
    F = dt.datetime.fromisoformat(fixed)
    J.now = lambda: F
    cl = app.test_client()
    c = J.con()
    try:
        ipds = c.execute("SELECT ipd_no, fy, COUNT(*) FROM bills WHERE cancelled=0 AND IFNULL(ipd_no,'')<>'' AND IFNULL(fy,'')<>'' GROUP BY ipd_no, fy"
                         " ORDER BY MAX(bill_date) DESC LIMIT 40").fetchall()
    finally:
        c.close()
    res, codes, bills, named, hers = {}, 0, 0, 0, {}
    for i, (ipd, fy, _n) in enumerate(ipds):
        for u, p in (("sukhveer", "/finance/lab/subah/discharge/ipd"), ("manoj", "/finance/lab/subah/discharge/ipd"),
                     ("bhawna", "/finance/lab/b/dth/patient"), ("manoj", "/finance/lab/b/dth/patient")):
            WHO["user"] = u
            try:
                r = cl.get("%s?ipd=%s&fy=%s" % (p, ipd, fy))
                h = r.get_data(as_text=True)
            except Exception as ex:                                        # noqa: BLE001
                res["same: IPD %d %s as %s" % (i, p, u)] = "raised %s" % type(ex).__name__
                continue
            ws = [x for M in MASK for x in [m.group(0)[len(m.group(1)):-len(m.group(2))] for m in M.finditer(h)]]
            if "/discharge/ipd" in p:
                ws = ws[:-1] if ws and ws[-1].startswith("<b") else ws
            codes += sum(len(CODE.findall(w)) for w in ws)
            bills += len(ws)
            named += sum(1 for w in ws if w.strip() and w.strip() != "—" and not CODE.fullmatch(w.strip()))
            if u == "bhawna":
                hers[(ipd, fy)] = h
            m = h
            for M in MASK:
                m = M.sub(lambda g: g.group(1) + "~" + g.group(2), m)
            res["same: IPD %d %s as %s" % (i, p, u)] = "%s %s" % (r.status_code, hashlib.md5(STAMP.sub("~", m).encode()).hexdigest()[:12])
    c = J.con()
    try:
        import lab_staff as LS
        import lab_discharge as D
        ans, same_w, cnt = LS.answers(c), 0, 0
        for ipd, fy, _n in ipds:
            for r in LS.ipd_bills(c, ans, ipd, fy):
                k = "%s:%s" % (r[0], r[1])
                w = D.billed_items(c, [k]).get(k)
                if w:
                    cnt += 1
                    same_w += 1 if LS.test_words(c, r[1], r[0], {}) == ", ".join(w) else 0
    finally:
        c.close()
    res["new: the screen words each bill as the discharge register does"] = "%s" % (same_w == cnt)
    c = J.con()
    try:
        import html as _h
        ok_h = 0
        for (ipd, fy), h in hers.items():
            sm = LS.summary(c, ipd, fy)
            ok_h += 1 if all(not b.get("short", "") or _h.escape(b["short"], quote=True).replace("&#x27;", "&#39;") in h for b in sm["bills"]) else 0
    finally:
        c.close()
    res["new: her admission page in the cards' short words"] = "%s" % (ok_h == len(hers))
    res["_reg"] = "%d of %d" % (same_w, cnt)
    res["new: no Labmate code in the tests' words"] = "%s" % (codes == 0)
    res["new: every bill's tests named"] = "%s" % (named == bills)
    res["_n"] = "%d IPDs, each on the discharge screen and her admission page, as two logins each; %d bill lines, %d codes in them" % (len(ipds), bills, codes)
    res["_codes"] = codes
    with open(out, "w") as fh:
        json.dump(res, fh, sort_keys=True)
    for p in (db, db + "-wal", db + "-shm"):
        try:
            os.remove(p)
        except OSError:
            pass


MUTANTS = (
    ("m1 the register's words not used", "        ws = D.billed_items(c, [k]).get(k) or []", "        ws = []", "lab_staff.py"),
    ("m2 a code left in", "        return \", \".join(ws)", "        return \", \".join(ws) + \", G99S01T01\"", "lab_staff.py"),
    ("m4 her page: the old patching", "        if b.get(\"short\"):                                                 # S1513", "        if False:                                                 # S1513", "lab_bhawna_more.py"),
    ("m3 the comment lines kept", " if r[0] and not r[0].startswith(\"G99\") and r[0] not in J.FEE]", " if r[0]]", "lab_staff.py"),
)


def one(folder, fin, lab, tmp, tag, fixed):
    out = os.path.join(tmp, tag)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--run", folder, fin, lab, out, fixed],
                       capture_output=True, text=True, timeout=1500, env=dict(os.environ, PYTHONHASHSEED="1513", TZ="Asia/Kolkata"))
    if not os.path.isfile(out):
        print("RED %s did not run: %s" % (tag, (p.stderr or p.stdout).strip()[-400:]))
        return None
    return json.load(open(out))


def judge(o, n):
    good, cases, reds = 0, 0, []
    for k in sorted(n):
        if k.startswith("_"):
            continue
        cases += 1
        ok = (o.get(k) == n[k]) if k.startswith("same") else (n[k] == "True")
        if ok:
            good += 1
        else:
            reds.append("%s: old %s | new %s" % (k, o.get(k), n[k]))
    return good, cases, reds


def main():
    if sys.argv[1:2] == ["--run"]:
        return run(*sys.argv[2:7])
    NEW, OLD, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:6])
    os.makedirs(TMP, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="w1513_", dir=TMP)
    os.chmod(tmp, 0o700)
    fixed = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(second=0, microsecond=0).isoformat()
    o, n = one(OLD, FIN, LAB, tmp, "old", fixed), one(NEW, FIN, LAB, tmp, "new", fixed)
    if o is None or n is None:
        print("WALK 0/1")
        return
    eq, cases, reds = judge(o, n)
    for r in reds:
        print("RED " + r)
    print("CODES on the old files %s, on the new %s; bills worded as the register: old %s, new %s" % (o.get("_codes"), n.get("_codes"), o.get("_reg"), n.get("_reg")))
    pick = os.environ.get("W1513_MUTANTS", "1")
    chosen = [m for m in MUTANTS if pick == "1" or m[0].split()[0] in pick.split(",")] if pick != "0" else []
    red, same = 0, []
    for tag, a, b, fn in chosen:
        src = open(os.path.join(NEW, fn), encoding="utf-8").read()
        if src.count(a) != 1:
            print("RED mutant %s: its anchor is not in the new file once" % tag)
            continue
        md = os.path.join(tmp, "dir_" + tag.split()[0])
        shutil.copytree(NEW, md, ignore=shutil.ignore_patterns("__pycache__", "*.db", "*.bak*"))
        open(os.path.join(md, fn), "w", encoding="utf-8").write(src.replace(a, b))
        m = one(md, FIN, LAB, tmp, tag.split()[0], fixed)
        if m is not None and judge(o, m)[0] < cases:
            red += 1
        else:
            same.append(tag.split()[0])
    if chosen:
        print("MUTANTS %d/%d red%s" % (red, len(chosen), "; equivalent on this data: " + ", ".join(same) if same else ""))
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d (%s)" % (eq, cases, n.get("_n")))


if __name__ == "__main__":
    main()
