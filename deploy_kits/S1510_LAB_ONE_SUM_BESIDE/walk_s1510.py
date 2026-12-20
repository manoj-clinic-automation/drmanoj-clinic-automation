#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1510.py <folder with the NEW lab files> <folder with the OLD lab files> <finance folder> <the lab folder> <scratch folder>
S1510_LAB_ONE_SUM_BESIDE (NK Pathology, session 746, 20-Dec-2026; D1568 step 2). Old files beside new, each mounted whole on its own copy of
<lab folder>/lab.db: (SAME) reception's, the statement's, the balances', Dr Bhawna's and the lab's pages as five logins, before and after one
discount is marked on the copy, and every lab push the 2-minute job would send at 18:59 and 19:05 other than the new one -- alike; (NEW, on the new
files) the one-sum door: him and Dr Bhawna only, lab numbers and amounts only, its pending discounts equal the Balances page's list, its rows each a
real difference, its dates checked, a mark taken off its pending; reception's reminder: from 7 pm only, once a day, only while today has money
not entered, and sent through the job itself. Then mutants of the new files. Prints digests and counts only, never a name.
Last lines: MUTANTS red/n . WALK equal/cases."""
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

AGE = re.compile(r'"age_s":\s*\d+')
STAMP = re.compile(r"\b\d{2}-\d{2}-\d{4}(?: \d{2}:\d{2})?\b|\b\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}(?::\d{2})?)?\b|\b\d{1,2}:\d{2}(?::\d{2})?(?: ?[ap]m)?\b")
PAGES = ("/finance/lab/r", "/finance/lab/r/pay", "/finance/lab/statement", "/finance/lab/b/balances", "/finance/lab/b", "/finance/lab/b/api/home",
         "/finance/lab/pending", "/finance/lab/api/staff_home", "/finance/lab/api/reception_card", "/finance/lab/balances")
LOGINS = ("manoj", "bhawna", "shivani", "sukhveer", "")
DOOR = "/finance/lab/b/api/one_sum"


def run(folder, fin, lab, out, fixed):
    tmp = os.path.dirname(out)
    tag = os.path.basename(out)
    db = os.path.join(tmp, tag + ".db")
    home = os.path.join(tmp, "home_" + tag)
    os.makedirs(os.path.join(home, "dth"), exist_ok=True)
    a = sqlite3.connect("file:%s?mode=ro" % os.path.join(lab, "lab.db"), uri=True, timeout=30)
    b = sqlite3.connect(db)
    a.backup(b)
    a.close()
    b.close()
    fdb = os.environ.get("FIN_DB", os.path.join(fin, "finance.db"))
    stub = os.path.join(home, "pushes.jsonl")
    os.environ.update(LAB_HOME=home, LAB_DB=db, LAB_DTH_DB=os.path.join(home, "dth", "lab.db"), FIN_DB=fdb, LAB_PUSH_STUB=stub, LAB_DELTA_SPAWN="0",
                      LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(lab, "masters", "masters_sources.json")))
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
    app = Flask("w1510")
    lab_door.init(app, lambda: f)
    import lab_journey as J
    F = dt.datetime.fromisoformat(fixed)
    J.now = lambda: F                                                      # one clock for both sides: a page that counts minutes late reads alike
    import lab_disc as LD
    import lab_staff_push as SP
    cl = app.test_client()
    res = {}
    t = J.today()
    n19, n18 = dt.datetime.fromisoformat(t + "T19:05:00"), dt.datetime.fromisoformat(t + "T18:59:00")

    def dig(r):
        body = r.get_data()
        if (r.mimetype or "").startswith(("text/", "application/json")):
            body = AGE.sub('"age_s": ~', STAMP.sub("~", body.decode("utf-8", "replace"))).encode("utf-8")     # the reception card says how old its 60-second cache is
        return "%s %s" % (r.status_code, hashlib.md5(body).hexdigest()[:12])

    def pages(when):
        for u in LOGINS:
            WHO["user"] = u
            for p in PAGES:
                try:
                    res["same %s: %s as %s" % (when, p, u or "nobody")] = dig(cl.get(p))
                except Exception as ex:                                    # noqa: BLE001
                    res["same %s: %s as %s" % (when, p, u or "nobody")] = "raised %s" % type(ex).__name__

    def pushes(when, now):
        c = J.con()
        try:
            SP.ensure(c)
            w = SP.wanted(c, now)
        finally:
            c.close()
        res["same %s: pushes but reception's reminder" % when] = hashlib.md5(json.dumps(sorted(STAMP.sub("~", json.dumps([k, u, p.get("title"), p.get("body"), p.get("url")], ensure_ascii=False))
                                                                                       for k, u, p in w if not k.startswith("recpay|"))).encode()).hexdigest()[:12]
        return [k for k, _u, _p in w if k.startswith("recpay|")]

    pages("before")
    rec18 = pushes("18:59", n18)
    rec19 = pushes("19:05", n19)
    c = J.con()
    try:
        since = LD.SUM_FROM if hasattr(LD, "SUM_FROM") else "2026-12-01"
        wait = [x for x in LD.waiting(c) if (x["st"].get("day") or "") >= since]
        unent = [LD.unentered(c, d) for d in J.items(c, t)]
    finally:
        c.close()
    unent = [x for x in unent if x > 0.5]
    # ---- the one-sum door (the new files only have it)
    st = {}
    for u in LOGINS:
        WHO["user"] = u
        st[u or "nobody"] = cl.get(DOOR).status_code
    res["new door: who may"] = " ".join("%s %s" % (k, st[k]) for k in sorted(st))
    WHO["user"] = "manoj"
    j = cl.get(DOOR).get_json(silent=True) or {}
    rows = [r for d in j.get("days") or [] for r in d.get("rows") or []]
    res["new door: answers"] = "%s" % (j.get("ok") is True and int(j.get("bills") or 0) > 0)
    res["new door: no name in it"] = "keys %s" % ",".join(sorted(set(k for r in rows for k in r))) if rows else "keys none"
    pend = round(sum((d.get("new") or {}).get("pend", 0) for d in j.get("days") or []), 2)
    res["new door: pending as the Balances list"] = "%s" % (abs(pend - round(sum(x["st"]["pend"] for x in wait), 2)) < 0.5)
    res["new door: as many rows as discounts waiting, or more"] = "%s" % (int(j.get("differ") or 0) >= len(wait))
    ok_rows = all(abs(r["old"]["paid"] - (r["new"]["paid"] - r["new"]["fee"])) > 0.5 or abs(r["old"]["disc"] - r["new"]["disc"]) > 0.5
                  or abs(r["old"]["due"] - (r["new"]["bal"] + r["new"]["pend"])) > 0.5 for r in rows)
    c = J.con()
    try:
        import lab_correct as LC
        LC.keep(c)
        fx = set()
        for x in LC.rows(c):
            amt = [sum(float(v.replace(",", "")) for v in re.findall(r"₹([\d,]+(?:\.\d+)?)", str(x[k] or ""))) for k in ("ours", "lab")]
            if x["kind"] == "pay" and not x["gone_at"] and abs(amt[0] - amt[1]) > 0.5:      # cash beside UPI alone: no amount changes
                r_ = c.execute("SELECT srlno, bill_date FROM bills WHERE source||'|'||refno=? AND source=? AND cancelled=0", (x["bkey"], J.MACHINE)).fetchone()
                if r_ and (r_[1] or "")[:10] >= since:                     # the door goes by the bill's day; the correction's own day is its last payment's
                    fx.add(((r_[1] or "")[:10], J.norm_num(r_[0])))
    finally:
        c.close()
    have = set((d["day"], r["lab_no"]) for d in j.get("days") or [] for r in d.get("rows") or [])
    res["new door: every payment amount 'Correct in Labmate' lists is a row"] = "%s" % (fx <= have)
    res["_fx"] = len(fx)
    res["new door: every row a real difference, with its why"] = "%s" % (ok_rows and all(r.get("why") for r in rows))
    res["new door: a bad date"] = "%s %s" % (cl.get(DOOR + "?from=x").status_code, cl.get(DOOR + "?from=%s&to=2026-12-01" % t).status_code)
    one = cl.get(DOOR + "?from=%s&to=%s" % (t, t)).get_json(silent=True) or {}
    res["new door: one day"] = "%s" % all(d["day"] == t for d in one.get("days") or [])
    # ---- reception's reminder
    res["new reminder: 18:59 none, 19:05 to reception while today has money not entered"] = "%s" % (
        not rec18 and bool(rec19) == bool(unent) and (not rec19 or set(k.split("|")[2] for k in rec19) == set(SP.rec_logins())))
    c = J.con()
    try:
        SP.ensure(c)
        if not c.execute("SELECT 1 FROM lab_staff_sent").fetchone():
            c.execute("INSERT INTO lab_staff_sent (pkey, who, at, sent, failed) VALUES ('seed','walk',?,0,0)", (J.stamp(),))
            c.commit()
    finally:
        c.close()
    open(stub, "w").close()
    SP.tick(lab_path=db, now=n19)
    sent1 = [json.loads(x) for x in open(stub, encoding="utf-8") if x.strip()]
    SP.tick(lab_path=db, now=n19)
    sent2 = [json.loads(x) for x in open(stub, encoding="utf-8") if x.strip()]
    mine = [x for x in sent1 if x["payload"].get("tag") == "lab-recpay"]
    c = J.con()
    try:
        again = SP.unentered(c, n19) if hasattr(SP, "unentered") else ["old"]
    finally:
        c.close()
    res["new reminder: not worked out again once told"] = "%s" % (not again or not mine)
    res["new reminder: through the job, once"] = "%s" % (bool(mine) == bool(unent) and len([x for x in sent2 if x["payload"].get("tag") == "lab-recpay"]) == len(mine))
    # ---- a discount marked: the door takes it off its pending; the pages alike again
    if wait:
        x = wait[0]
        WHO["user"] = "bhawna"
        r = cl.post("/finance/lab/b/disc/do", json={"a": "mark", "bk": x["bkey"], "amt": "%g" % x["st"]["pend"], "open": x["st"]["pend"] + x["st"]["bal"]})
        res["same: the mark"] = "%s" % r.status_code
        WHO["user"] = "manoj"
        j2 = cl.get(DOOR).get_json(silent=True) or {}
        p2 = round(sum((d.get("new") or {}).get("pend", 0) for d in j2.get("days") or []), 2)
        res["new door: a mark takes it off pending"] = "%s" % (abs(pend - p2 - x["st"]["pend"]) < 0.5)
        pages("after the mark")
    res["_n"] = "%d pages as five logins twice, the pushes, the door (%s bills, %s rows), the reminder (%d today not entered)" % (
        len(PAGES), j.get("bills"), j.get("differ"), len(unent))
    with open(out, "w") as fh:
        json.dump(res, fh, sort_keys=True)
    for p in (db, db + "-wal", db + "-shm"):
        try:
            os.remove(p)
        except OSError:
            pass


WANT = {"new door: who may": "bhawna 200 manoj 200 nobody 403 shivani 403 sukhveer 403", "new door: no name in it": ("keys lab_no,new,old,why", "keys none"),
        "new door: a bad date": "400 400"}
MUTANTS = (
    ("m1 the door: who may", 'if not W.may_desk(LS.user()):\n        return jsonify(ok=False, error="This is for Dr Bhawna and Dr Manoj."), 403\n    if not on():\n        return jsonify(ok=False, error="The discount rule is off',
     'if W.may_desk(LS.user()):\n        return jsonify(ok=False, error="This is for Dr Bhawna and Dr Manoj."), 403\n    if not on():\n        return jsonify(ok=False, error="The discount rule is off', "lab_disc.py"),
    ("m2 the door: Labmate's payment not read", 'old = {"paid": round(S["lab"], 2)', 'old = {"paid": round(S["paid"] - S["fee"], 2)', "lab_disc.py"),
    ("m3 the door: pending not counted", '"pend": round(S["pend"], 2), "bal"', '"pend": 0.0, "bal"', "lab_disc.py"),
    ("m4 the reminder: from 6 pm", "REC_REMIND = 19 ", "REC_REMIND = 18 ", "lab_staff_push.py"),
    ("m5 the reminder: told twice", '        return []                                                          # told already today', '        pass', "lab_staff_push.py"),
    ("m6 the reminder: never", "    got = [x for x in got if x > 0.5]\n", "    got = []\n", "lab_staff_push.py"),
    ("m7 the door: a name in it", '{"lab_no": J.norm_num(srl), "old"', '{"lab_no": J.norm_num(srl), "name": "x", "old"', "lab_disc.py"),
)


def one(folder, fin, lab, tmp, tag, fixed):
    out = os.path.join(tmp, tag)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--run", folder, fin, lab, out, fixed],
                       capture_output=True, text=True, timeout=1500, env=dict(os.environ, PYTHONHASHSEED="1510", TZ="Asia/Kolkata"))
    if not os.path.isfile(out):
        print("RED %s did not run: %s" % (tag, (p.stderr or p.stdout).strip()[-400:]))
        return None
    return json.load(open(out))


def judge(o, n):
    """(good, cases, reds): the SAME cases alike old beside new; the NEW cases as they must be on the new files."""
    good, cases, reds = 0, 0, []
    for k in sorted(n):
        if k.startswith("_"):
            continue
        cases += 1
        if k.startswith("same"):
            ok = o.get(k) == n[k]
        else:
            w = WANT.get(k, "True")
            ok = n[k] in (w if isinstance(w, tuple) else (w,))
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
    tmp = tempfile.mkdtemp(prefix="w1510_", dir=TMP)
    os.chmod(tmp, 0o700)
    fixed = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(second=0, microsecond=0).isoformat()
    o, n = one(OLD, FIN, LAB, tmp, "old", fixed), one(NEW, FIN, LAB, tmp, "new", fixed)
    if o is None or n is None:
        print("WALK 0/1")
        return
    eq, cases, reds = judge(o, n)
    for r in reds:
        print("RED " + r)
    pick = os.environ.get("W1510_MUTANTS", "1")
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
