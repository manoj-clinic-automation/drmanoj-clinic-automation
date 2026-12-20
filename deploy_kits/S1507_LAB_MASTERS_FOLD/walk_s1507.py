#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1507.py <folder with the NEW lab files> <folder with the OLD lab files> <finance folder> <the lab folder> <scratch folder>
S1507_LAB_MASTERS_FOLD (NK Pathology, session 746, 20-Dec-2026). lab_masters_page.py folded: old beside new, each mounted whole on its
own copy of <lab folder>/lab.db: the masters page on its tabs and prints, the rates and packages pages, as four logins; then EVERY
action of the masters door (/finance/lab/masters/api, through lab_master's wrapper as on the box) in one fixed order -- each kit's
actions, their refusals, the bulk rules and their undo, the whole-group tap -- every answer alike and, at the end, every row written
alike (times and batch stamps masked). So that every road is walked whatever the day's data, the copy (never the live file) gets alike
on both sides: three made-up Labmate MKA profiles, a billed test the lab does not do (NOT_DONE), two camp-sheet sets to verify, six packages no longer confirmed, and one website price
moved so a row is left to decide with the card equal to Labmate. Then mutants of the new file, one kit's part taken out each. Prints
digests only.
Last lines: MUTANTS red/n . WALK equal/cases."""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

STAMP = re.compile(r"\b\d{2}-\d{2}-\d{4}(?: \d{2}:\d{2})?\b|\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b"
                   r"|\b\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}(?::\d{2})?)?\b|\b\d{14,20}\b")       # the clock each side wrote at, masked alike
GETS = ["/finance/lab/masters?tab=rates&show=" + s for s in ("left", "differs", "decided", "profiles", "dups", "all")] + [
    "/finance/lab/masters?tab=packages", "/finance/lab/masters?tab=times", "/finance/lab/masters?tab=outputs",
    "/finance/lab/masters?print=estimate", "/finance/lab/masters?print=vendor", "/finance/lab/masters?print=engineer",
    "/finance/lab/masters?print=verify", "/finance/lab/masters?tab=xyz", "/finance/lab/rates", "/finance/lab/rates?old=1",
    "/finance/lab/packages", "/finance/lab/packages?v=more", "/finance/lab/packages?old=1", "/finance/lab/tests"]
API = "/finance/lab/masters/api"


def seed(db):
    """The made-up rows on the copy (both sides alike) -- see the docstring."""
    c = sqlite3.connect(db)
    mi = c.execute("SELECT COALESCE(MAX(i), 0) FROM lm_master WHERE tbl='TEST'").fetchone()[0]
    pi = c.execute("SELECT COALESCE(MAX(i), 0) FROM lm_master WHERE tbl='profile'").fetchone()[0]
    for k, (t, name, charge, off) in enumerate((("T77", "WALK MADEUP PROFILE", "777", "False"), ("T78", "WALK MADEUP OLD PROFILE", "555", "True"),
                                                ("T79", "WALK MADEUP SECOND PROFILE", "999", "False"))):
        c.execute("INSERT INTO lm_master (tbl, i, row) VALUES ('TEST', ?, ?)", (mi + 1 + k, json.dumps(
            {"Charge": charge, "Reptday": "0", "TestNotInUse": off, "Tgrpcod": t, "Desc": name, "group": "G00", "subgroup": "S06",
             "booked_code": "G00S06" + t})))
        c.execute("INSERT INTO lm_master (tbl, i, row) VALUES ('profile', ?, ?)", (pi + 1 + k, json.dumps(
            {"Sub_code": "G00S06" + t, "Test1": "G01S01T13", "Test2": "G02S01T04"})))
    c.execute("INSERT INTO lm_master (tbl, i, row) VALUES ('TEST', ?, ?)", (mi + 10, json.dumps(
        {"Charge": "100", "Reptday": "0", "TestNotInUse": "False", "Tgrpcod": "T52", "Desc": "WALK NOT DONE HERE", "group": "G15",
         "subgroup": "S01", "booked_code": ""})))
    b0 = c.execute("SELECT source, refno FROM bills WHERE cancelled = 0 ORDER BY bill_date DESC LIMIT 1").fetchone()
    if b0:
        c.execute("INSERT OR IGNORE INTO bill_tests (source, refno, code, reported, asof) VALUES (?, ?, 'G15S01T52', '', '2026-12-18')", b0)
    for k in ("RAM", "VBHP"):
        c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) VALUES ('m_mka', ?, 'all', ?, NULL,"
                  " 'S1297 from the walk', '2026-12-01 10:00:00', 'S1297', NULL, 'seed: the walk')",
                  (k, json.dumps({"tests": ["COMPLETE HAEMOGRAM", "ESR (WGN)"], "rate": 1300.0})))
    for (rid,) in c.execute("SELECT MAX(id) FROM lab_answer WHERE kind='m_pkg' AND field='all' AND status IS NULL GROUP BY key"
                            " ORDER BY MAX(id) LIMIT 6").fetchall():
        c.execute("UPDATE lab_answer SET status='undone' WHERE id=?", (rid,))
    c.commit()
    c.close()


def run(folder, fin, lab, out):
    tmp = os.path.dirname(out)
    db = os.path.join(tmp, os.path.basename(out) + ".db")
    os.makedirs(os.path.join(tmp, "dth_" + os.path.basename(out)), exist_ok=True)
    a = sqlite3.connect("file:%s?mode=ro" % os.path.join(lab, "lab.db"), uri=True, timeout=30)
    b = sqlite3.connect(db)
    a.backup(b)
    a.close()
    b.close()
    seed(db)
    fdb = os.environ.get("FIN_DB", os.path.join(fin, "finance.db"))
    os.environ.update(LAB_HOME=tmp, LAB_DB=db, LAB_DTH_DB=os.path.join(tmp, "dth_" + os.path.basename(out), "lab.db"), FIN_DB=fdb,
                      LAB_PUSH_STUB=os.path.join(tmp, "p.jsonl"), LAB_DISC_SINCE="off", LAB_DELTA_SPAWN="0",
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
    app = Flask("w1507")
    lab_door.init(app, lambda: f)
    import lab_masters_page as P
    cl = app.test_client()
    res = {}

    def dig(r):
        body = r.get_data()
        if (r.mimetype or "").startswith(("text/", "application/json")):
            body = STAMP.sub("~", body.decode("utf-8", "replace")).encode("utf-8")
        return "%s %s" % (r.status_code, hashlib.md5(body).hexdigest()[:12])

    def get(case, u, p):
        WHO["user"] = u
        try:
            res[case] = dig(cl.get(p))
        except Exception as ex:                                            # noqa: BLE001
            res[case] = "raised %s" % type(ex).__name__

    n = [0]

    def tap(what, u, body, raw=None):
        WHO["user"] = u
        n[0] += 1
        case = "%03d %s" % (n[0], what)
        try:
            r = cl.post(API, data=raw, content_type="text/plain") if raw is not None else cl.post(API, json=body)
            res[case] = dig(r)
        except Exception as ex:                                            # noqa: BLE001
            res[case] = "raised %s" % type(ex).__name__

    def m5():
        c = P.con_ro()
        try:
            return P.model5(c)
        finally:
            c.close()

    def last_id():
        c = sqlite3.connect(db)
        try:
            return (c.execute("SELECT MAX(id) FROM lab_answer").fetchone() or [0])[0] or 0
        finally:
            c.close()

    def note_of(like):
        c = sqlite3.connect(db)
        try:
            r = c.execute("SELECT note FROM lab_answer WHERE note LIKE ? AND status IS NULL ORDER BY id DESC LIMIT 1", (like,)).fetchone()
            return r[0] if r else "bulk:b1:00000000000000"
        finally:
            c.close()

    M = m5()
    r0 = next((r for r in M["rows"] if r["state"] == "same" and r.get("lm") is not None and P._close(r["lm"], r.get("card"))
               and r.get("web") is not None), None)
    if r0 is not None:
        sj = json.load(open(P.SOURCES, encoding="utf-8"))
        for w in ((sj.get("sources") or {}).get("website") or {}).get("rows") or []:
            if w.get("key") == r0["key"] and not w.get("type"):
                w["price"] = (w.get("price") or 0) + 10
        P.SOURCES = os.path.join(tmp, os.path.basename(out) + "_sources.json")
        with open(P.SOURCES, "w", encoding="utf-8") as fh:
            json.dump(sj, fh)
    res["_seeded"] = "a row moved: %s" % (r0 is not None)
    for u in ("manoj", "bhawna", "shivani", ""):
        for p in GETS:
            get("before: %s as %s" % (p, u or "nobody"), u, p)
    # ---- the refusals of the door
    tap("rate as reception", "shivani", {"a": "rate", "key": "x", "value": "100"})
    tap("rate as nobody", "", {"a": "rate", "key": "x", "value": "100"})
    tap("pk_all as reception", "shivani", {"a": "pk_all", "kind": "pkg", "keys": ["x"]})
    tap("not JSON", "manoj", None, raw="a=rate")
    tap("pk_all not JSON", "manoj", None, raw='{"a": "pk_all"}')
    tap("a JSON list", "manoj", [])
    tap("a JSON list with one", "manoj", [1])
    tap("unknown action", "manoj", {"a": "zzz"})
    tap("no action", "bhawna", {})
    M = M0 = m5()
    rows = M["rows"] + M["profs"]
    left = [r for r in rows if r["state"] == "waiting" and (r0 is None or r["key"] != r0["key"])]
    k1 = (left[0] if left else rows[0])["key"]
    k2 = (left[1] if len(left) > 1 else rows[-1])["key"]
    src1 = next((s for s in ("lm", "card", "web") if (left[0] if left else rows[0]).get(s) is not None), "lm")
    # ---- S1293: rates, the bulk rules, duplicates, MKA sets
    tap("rate from a source", "manoj", {"a": "rate", "key": k1, "src": src1})
    tap("rate typed", "bhawna", {"a": "rate", "key": k2, "value": "345"})
    tap("rate typed out of range", "manoj", {"a": "rate", "key": k2, "value": "-5"})
    tap("rate unknown test", "manoj", {"a": "rate", "key": "lm:G99S99T99", "value": "100"})
    tap("rate a website typo", "manoj", {"a": "rate", "key": k2, "src": "web"})
    M = m5()
    tap("bulk b1", "manoj", {"a": "bulk", "rule": "b1", "n": len(M["b1"])})
    tap("bulk b2 out of date", "manoj", {"a": "bulk", "rule": "b2", "n": len(M["b2"]) + 1})
    tap("bulk unknown rule", "manoj", {"a": "bulk", "rule": "b9", "n": 1})
    tap("bulk_undo b1", "manoj", {"a": "bulk_undo", "note": note_of("bulk:b1:%")})
    tap("bulk_undo bad note", "manoj", {"a": "bulk_undo", "note": "bulk:b1:x"})
    M = m5()
    tap("bulk b2", "bhawna", {"a": "bulk", "rule": "b2", "n": len(M["b2"])})
    M = m5()
    if M["dups"]:
        d = M["dups"][0]
        tap("dup keep", "manoj", {"a": "dup", "key": d["key"], "code": d["members"][-1]["code"]})
    tap("dup unknown", "manoj", {"a": "dup", "key": "LFT", "code": "G99"})
    tap("mka S1293", "manoj", {"a": "mka", "key": "PP3", "tests": ["COMPLETE HAEMOGRAM", "ESR (WGN)"], "rate": "1250"})
    tap("mka no tests", "manoj", {"a": "mka", "key": "PP3", "tests": [], "rate": "1250"})
    tap("mka unknown set", "manoj", {"a": "mka", "key": "Not a set", "tests": ["X"], "rate": "10"})
    # ---- S1299: rule b3 and its undo
    M = m5()
    tap("bulk b3 out of date", "manoj", {"a": "bulk", "rule": "b3", "n": len(M.get("b3") or []) + 1})
    tap("bulk b3", "manoj", {"a": "bulk", "rule": "b3", "n": len(M.get("b3") or [])})
    tap("bulk_undo b3", "manoj", {"a": "bulk_undo", "note": note_of("bulk:b3:%")})
    tap("bulk_undo b3 again", "manoj", {"a": "bulk_undo", "note": note_of("bulk:b3:%")})
    # ---- S1295: the report times' codes; the first door's report times
    tat = M["m"]["tat"]
    t1 = tat[0]["key"] if tat else "x"
    t2 = tat[1]["key"] if len(tat) > 1 else "y"
    tap("tat_code typed", "manoj", {"a": "tat_code", "key": t1, "codes": "G01S01T13, g02s01t04"})
    tap("tat_code a code Labmate lacks", "manoj", {"a": "tat_code", "key": t1, "codes": "G99S99T99"})
    tap("tat_code empty with none before", "manoj", {"a": "tat_code", "key": t2, "codes": ""})
    tap("tat_code cleared", "bhawna", {"a": "tat_code", "key": t1, "codes": ""})
    tap("tat_code typed on the second", "manoj", {"a": "tat_code", "key": t2, "codes": "G01S01T13"})
    tap("tat_code unknown row", "manoj", {"a": "tat_code", "key": "zz", "codes": "G01S01T13"})
    tap("tat from the list", "manoj", {"a": "tat", "key": t1, "src": "list"})
    tap("tat from Labmate", "manoj", {"a": "tat", "key": t2, "src": "lm"})
    tap("tat typed", "bhawna", {"a": "tat", "key": t2, "value": "6 h"})
    tap("tat empty", "manoj", {"a": "tat", "key": t2, "value": ""})
    tap("tat unknown", "manoj", {"a": "tat", "key": "zz", "value": "6 h"})
    tap("sent", "manoj", {"a": "sent"})
    tap("undo the last row", "manoj", {"a": "undo", "id": last_id()})
    tap("undo it again", "manoj", {"a": "undo", "id": last_id() - 1})
    tap("undo nothing", "manoj", {"a": "undo", "id": "x"})
    # ---- S1300: packages and sets
    M = m5()
    pk = M["m"]["pkgs"]
    two = [d for d in pk if d.get("two")]
    p1 = pk[0]["key"] if pk else "x"
    tap("pkg save", "manoj", {"a": "pkg", "key": p1, "tests": ["COMPLETE HAEMOGRAM", "LIPID PROFILE", "LIPID PROFILE"], "offer": "999",
                              "mrp": "1500", "group": "FEVER PANELS"})
    tap("pkg MRP below", "manoj", {"a": "pkg", "key": p1, "tests": ["X"], "offer": "999", "mrp": "10"})
    tap("pkg no tests", "manoj", {"a": "pkg", "key": p1, "tests": [], "offer": "999"})
    tap("pkg no offer", "manoj", {"a": "pkg", "key": p1, "tests": ["X"], "offer": ""})
    tap("pkg unknown", "manoj", {"a": "pkg", "key": "Not a package", "tests": ["X"], "offer": "5"})
    if two:
        tap("pkg_ok the two differ, master", "manoj", {"a": "pkg_ok", "key": two[0]["key"], "src": "master"})
    wm = [d for d in pk if d.get("mastv") and not d.get("agreed")] or [d for d in pk if d.get("mastv")]
    ww = [d for d in pk if d.get("webv") and not d.get("agreed")] or [d for d in pk if d.get("webv")]
    if wm:
        tap("pkg_ok master", "manoj", {"a": "pkg_ok", "key": wm[-1]["key"], "src": "master"})
    if ww:
        tap("pkg_ok web", "bhawna", {"a": "pkg_ok", "key": ww[0]["key"], "src": "web"})
    tap("pkg_ok now", "manoj", {"a": "pkg_ok", "key": pk[-1]["key"] if pk else "x"})
    tap("pkg_ok nothing", "manoj", {"a": "pkg_ok", "key": p1, "src": "zz"})
    tap("pkg_add", "manoj", {"a": "pkg_add", "name": "Walk  Health Check", "group": "THYROID PANELS", "tests": ["TSH", "T3"],
                             "offer": "700", "mrp": "900"})
    tap("pkg_add the same name", "manoj", {"a": "pkg_add", "name": "Walk Health Check", "group": "THYROID PANELS", "tests": ["TSH"],
                                           "offer": "700"})
    tap("pkg_add no group", "manoj", {"a": "pkg_add", "name": "Walk Two", "group": "x", "tests": ["TSH"], "offer": "700"})
    tap("pkg_add short name", "manoj", {"a": "pkg_add", "name": "W", "group": "THYROID PANELS", "tests": ["TSH"], "offer": "700"})
    M = m5()
    sets = M["mka"]
    seeded = [d for d in sets if d.get("seed")]
    froml = [d for d in sets if d.get("from_lm")]
    if seeded:
        tap("mka_ok a seeded set", "manoj", {"a": "mka_ok", "key": seeded[0]["key"]})
    if froml:
        tap("mka_ok a set from Labmate", "bhawna", {"a": "mka_ok", "key": froml[0]["key"]})
    tap("mka_ok unknown", "manoj", {"a": "mka_ok", "key": "Not a set"})
    tap("mka_add", "manoj", {"a": "mka_add", "name": "Walk Set", "tests": ["TSH", "ESR (WGN)"], "rate": "450"})
    tap("mka_add no rate", "manoj", {"a": "mka_add", "name": "Walk Set Two", "tests": ["TSH"], "rate": ""})
    M = m5()
    free = [x for x in M.get("lm_mka") or [] if not x["set"] and x["off"]] or [x for x in M.get("lm_mka") or [] if not x["set"]]
    lms = [x for x in M.get("lm_mka") or [] if x["set"]]
    if free:
        tap("mka_lm a free profile", "manoj", {"a": "mka_lm", "code": free[0]["code"]})
    if lms:
        tap("mka_lm already a set", "manoj", {"a": "mka_lm", "code": lms[0]["code"]})
    tap("mka_lm unknown", "manoj", {"a": "mka_lm", "code": "G00S06T99"})
    # ---- S1431: a whole group
    two_, one_, sets_ = P._p_left(M)
    okp = [d["key"] for d in one_ if P._p_ready("pkg", d)]
    okm = [d["key"] for d in sets_ if P._p_ready("mka", d)]
    tap("pk_all changed list", "manoj", {"a": "pk_all", "kind": "pkg", "keys": okp + ["Not a package"]})
    tap("pk_all no keys", "manoj", {"a": "pk_all", "kind": "pkg", "keys": []})
    tap("pk_all keys not a list", "manoj", {"a": "pk_all", "kind": "pkg", "keys": "x"})
    tap("pk_all packages", "bhawna", {"a": "pk_all", "kind": "pkg", "keys": okp})
    tap("pk_all sets", "manoj", {"a": "pk_all", "kind": "mka", "keys": okm})
    for u in ("manoj", "bhawna"):
        for p in GETS:
            get("after: %s as %s" % (p, u), u, p)
    c = sqlite3.connect(db)
    rows_ = [tuple("~" if i == 7 else (re.sub(r"\d{14,20}", "#", x) if isinstance(x, str) else x) for i, x in enumerate(r))
             for r in c.execute("SELECT * FROM lab_answer ORDER BY id")]
    c.close()
    res["_seen"] = "b1 %d . two %d . seeded %d . from Labmate %d . one tap %d . sets %d" % (len(M0["b1"]), sum(bool(d.get("two")) for d in M0["m"]["pkgs"]),
                                                                                  len(seeded), len(froml), len(okp), len(okm))
    res["rows of lab_answer"] = "%d %s" % (len(rows_), hashlib.md5(json.dumps(rows_, default=str).encode()).hexdigest()[:12])
    res["_n"] = "%d pages as four logins, %d taps of the masters door, the rows written" % (len(GETS), n[0])
    with open(out, "w") as fh:
        json.dump(res, fh, sort_keys=True)
    for p in (db, db + "-wal", db + "-shm"):
        try:
            os.remove(p)
        except OSError:
            pass


MUTANTS = (
    ("m1 api: S1431's pk_all", '    if may(u) and isinstance(j, dict) and str(j.get("a") or "") == "pk_all":', '    if False:'),
    ("m2 api: S1301's mka_ok from Labmate", '        if d is not None and d.get("from_lm"):', '        if False:'),
    ("m3 api: S1299's rule b3", '    if a == "bulk" and rule == "b3":', '    if False:'),
    ("m4 api: S1295's tat_code", '    if a == "tat_code":', '    if False:'),
    ("m5 model5: S1427's card price", '            r["card"] = float(p)', '            pass'),
    ("m6 model5: S1429's NOT_DONE", '    m5["rows"] = [r for r in m5["rows"] if r["code5"] not in NOT_DONE]', '    pass'),
    ("m7 draw5: S1300's packages tab", '            h = h[:a] + _packages_tab(m5) + h[b:]', '            pass'),
    ("m8 page: S1299's list to verify", '    if may() and request.args.get("print") == "verify":', '    if False:'),
    ("m9 model: S1300's added packages", '        m["pkgs"].append(d)', '        pass'),
    ("m10 _mka_cards: S1301's words", '            LM_WORD, esc(json.dumps(d["key"]))), 1)', '            LM_WORD, esc(json.dumps(d["key"]))), 0)'),
    ("m11 CSS: S1429's phone", '"@media(max-width:760px){.w{padding:14px', '"@media(max-width:761px){.w{padding:14px'),
    ("m12 KINDS: S1293's m_mka", '"m_vendor", "m_dup", "m_mka")', '"m_vendor", "m_dup")'),
    ("m13 model5: S1300's sets added", '    MKA_SETS = MKA_BASE + tuple(added_sets(c))', '    MKA_SETS = MKA_BASE'),
    ("m14 _tat_row: S1295's code cell", '    tc = _CTX1295["codes"].get(x["key"])', '    tc = None'),
)


def one(folder, fin, lab, tmp, tag):
    out = os.path.join(tmp, tag)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--run", folder, fin, lab, out],
                       capture_output=True, text=True, timeout=1500, env=dict(os.environ, PYTHONHASHSEED="1507", TZ="Asia/Kolkata"))
    if not os.path.isfile(out):
        print("RED %s did not run: %s" % (tag, (p.stderr or p.stdout).strip()[-400:]))
        return None
    return json.load(open(out))


def main():
    if sys.argv[1:2] == ["--run"]:
        return run(*sys.argv[2:6])
    NEW, OLD, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:6])
    os.makedirs(TMP, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="w1507_", dir=TMP)
    os.chmod(tmp, 0o700)
    o, n = one(OLD, FIN, LAB, tmp, "old"), one(NEW, FIN, LAB, tmp, "new")
    if o is None or n is None:
        print("WALK 0/1")
        return
    cases = [k for k in o if not k.startswith("_")]
    eq = 0
    for k in cases:
        if o[k] == n.get(k):
            eq += 1
        else:
            print("RED %s: old %s | new %s" % (k, o[k], n.get(k)))
    src = open(os.path.join(NEW, "lab_masters_page.py"), encoding="utf-8").read()
    pick = os.environ.get("W1507_MUTANTS", "1")
    chosen = [m for m in MUTANTS if pick == "1" or m[0].split()[0] in pick.split(",")] if pick != "0" else []
    red, same = 0, []
    for tag, a, b in chosen:
        if src.count(a) != 1:
            print("RED mutant %s: its anchor is not in the new file once" % tag)
            continue
        md = os.path.join(tmp, "dir_" + tag.split()[0])
        shutil.copytree(NEW, md, ignore=shutil.ignore_patterns("__pycache__", "*.db", "*.bak*"))
        open(os.path.join(md, "lab_masters_page.py"), "w", encoding="utf-8").write(src.replace(a, b))
        m = one(md, FIN, LAB, tmp, tag.split()[0])
        if m is not None and any(o[k] != m.get(k) for k in cases):
            red += 1
        else:
            same.append(tag.split()[0])
    if chosen:
        print("MUTANTS %d/%d red%s" % (red, len(chosen), "; equivalent on this data: " + ", ".join(same) if same else ""))
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d (%s)" % (eq, len(cases), o.get("_n")))


if __name__ == "__main__":
    main()
