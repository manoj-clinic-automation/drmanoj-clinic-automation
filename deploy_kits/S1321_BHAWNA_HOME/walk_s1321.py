#!/usr/bin/env python3
"""walk_s1321.py -- S1321_BHAWNA_HOME's walk on a made-up root (no live data written; a live db copy is only READ).

    python3 walk_s1321.py <dir: bhawna_home.py? finance_app.py portal.py> <petty_book.py> [<finance db copy, read only>]
Prints one line per check and 'RESULT S1321 n/N'. The CONTROL is the same walk on today's files (no bhawna_home.py): red.
"""
import importlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import types
import datetime as dt

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]   # the walk's own folder never supplies a module
D, PETTY = sys.argv[1], sys.argv[2]
DBC = sys.argv[3] if len(sys.argv) > 3 else ""
TMP = tempfile.mkdtemp(prefix="w1321_")
RES = []


def ok(name, cond, why=""):
    RES.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else (" -- " + str(why)[:200])))


def guard(name, fn):
    try:
        fn()
    except Exception as ex:                              # noqa: BLE001
        ok(name, False, "%s: %s" % (type(ex).__name__, ex))


def rd(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- W1 the three files
def w1():
    import py_compile
    fa, po = rd(os.path.join(D, "finance_app.py")), rd(os.path.join(D, "portal.py"))
    ok("W1a finance_app carries the S1321 mount once, its three paths identity-only", fa.count("# --- S1321_BHAWNA_HOME end ---") == 1
       and fa.count("bhawna_home.init(") == 1 and fa.count('IDENTITY_ONLY_PATHS = IDENTITY_ONLY_PATHS + ("/finance/mine"') == 1)
    ok("W1b portal carries the S1321 home once", po.count("def _s1321_home():") == 1)
    for n in ("bhawna_home.py", "finance_app.py", "portal.py"):
        py_compile.compile(os.path.join(D, n), cfile=os.path.join(TMP, n + "c"), doraise=True)
    ok("W1c all three compile", True)


guard("W1 files", w1)

# ---------------------------------------------------------------- the made-up root
ATT = os.path.join(TMP, "att")
os.makedirs(ATT)
with open(os.path.join(ATT, "att_core.py"), "w") as f:
    f.write('''import datetime as dt, os
def compute_day(d, staff=None, punches=None):
    if os.path.exists(os.environ["W1321_ATT_FAIL"]):
        raise RuntimeError("punches unreadable")
    t = lambda h, m: dt.datetime.combine(d, dt.time(h, m))
    pres = [dict(uid=1, name="Shavez Khan", first=t(8, 52), late=False, late_min=0),
            dict(uid=2, name="Sandip Kumar", first=t(9, 4), late=True, late_min=4)]
    return dict(present=pres, absent=[dict(uid=3, name="Darpan Singh")], present_count=2, absent_count=1, total=3)
''')
os.environ["W1321_ATT_FAIL"] = os.path.join(TMP, "att_fail")
os.environ["CONSOLE_ATT_DIR"] = ATT
OFF = os.path.join(TMP, "off_S1321")
os.environ["S1321_OFF"] = OFF
DBP = os.path.join(TMP, "f.db")
sys.path.insert(0, os.path.dirname(os.path.abspath(PETTY)))
sys.path.insert(0, D)

APP = None
H = {}


def setup():
    global APP
    import flask
    import petty_book
    con = sqlite3.connect(DBP)
    con.row_factory = sqlite3.Row
    petty_book._ensure(con)
    con.execute("CREATE TABLE IF NOT EXISTS darpan_kal_day (unit TEXT, business_date TEXT, handed_p INTEGER, handed_to TEXT, "
                "received_by TEXT, received_at TEXT)")
    con.executemany("INSERT INTO darpan_kal_day VALUES (?,?,?,?,?,?)", [
        ("medical", "2026-12-12", 1845000, "dr_bhawna", None, None),
        ("medical", "2026-12-13", 1120000, "dr_bhawna", "", ""),
        ("medical", "2026-12-11", 900000, "dr_bhawna", "bhawna", "2026-12-12T09:00"),
        ("medical", "2026-12-13", 500000, "dr_manoj", None, None),
        ("lab", "2026-12-13", 777700, "dr_bhawna", None, None)])
    cols = [r[1] for r in con.execute("PRAGMA table_info(petty_entry)")]
    row = {c: "" for c in cols}
    row.update(kind="receive", amount_p=426000, entry_date="2026-12-13", at="2026-12-13T18:40:00", void_at="", by_whom="bhati")
    for c in cols:
        if c in ("id",):
            row.pop(c, None)
    con.execute("INSERT INTO petty_entry (%s) VALUES (%s)" % (",".join(row), ",".join("?" * len(row))), list(row.values()))
    con.commit()
    con.close()
    import bhawna_home
    if os.path.dirname(os.path.abspath(bhawna_home.__file__)) != os.path.abspath(D):
        raise RuntimeError("bhawna_home from %s, not the walked folder" % bhawna_home.__file__)
    app = flask.Flask("w1321")
    roles = {"bhawna": {"viewer"}, "manoj": {"checker"}, "shavez": {"viewer"}}

    def cu():
        return {"user": flask.request.headers.get("X-U", ""), "role": ""}

    def require(*rs, unit="medical"):
        u = cu()
        have = roles.get(u["user"], set())
        if not have.intersection(rs):
            return None, (flask.jsonify(ok=False), 403)
        return dict(u, roles=sorted(have)), None

    def db():
        if "db" not in flask.g:
            flask.g.db = sqlite3.connect(DBP)
            flask.g.db.row_factory = sqlite3.Row
        return flask.g.db

    @app.route("/finance/petty")
    def petty():
        return "<!doctype html><html><head><title>p</title></head><body class=x><p>PETTY</p></body></html>"

    @app.route("/finance/other")
    def other():
        return "<html><body><p>OTHER</p></body></html>"

    @app.route("/finance/darpan/kal")
    def kal():
        return "<html><body><div class=own><a href='/portal'>Portal Home</a></div><p>KAL</p></body></html>"

    @app.route("/finance/petty/j")
    def pj():
        return flask.jsonify(ok=True)

    bhawna_home.init(app, db, require, cu, unit="medical")
    APP = app
    H["bh"] = bhawna_home


guard("SETUP the made-up root", setup)


def get(path, who):
    c = APP.test_client()
    return c.get(path, headers={"X-U": who})


def w2():
    r = get("/finance/mine", "bhawna")
    t = r.get_data(as_text=True)
    ok("W2 her home 200 with lab . attendance . petty . scan . Sanjeevni, NK's route, no preview line",
       r.status_code == 200 and all(x in t for x in ("NK Lab", "Attendance", "Bhati petty book", "Scan a paper", "Sanjeevni cash",
                                                       "/finance/lab/api/bhawna_home", "/portal?tiles=1", "/scanapp", "function sh(u)", "a.href=sh(r.url)"))
       and "Preview of" not in t and "__" not in re.sub(r"<script>/\* S1321 \*/", "", t).replace("__proto__", ""), r.status_code)


def w3():
    r = get("/finance/mine", "manoj")
    ok("W3 the owner sees her home with the preview line", r.status_code == 200 and "Preview of" in r.get_data(as_text=True), r.status_code)


def w4():
    a, b = get("/finance/mine", "shavez"), get("/finance/mine", "nobody")
    ok("W4 any other login goes to the tile home", a.status_code == 302 and a.headers["Location"].endswith("/portal?tiles=1")
       and b.status_code == 302, (a.status_code, b.status_code))


def w5():
    j = get("/finance/mine/api", "bhawna").get_json()
    a, p, s = j["att"], j["petty"], j["sanj"]
    ok("W5a attendance: 2 of 3 in, first names, times, late", a["ok"] and a["n_in"] == 2 and a["total"] == 3
       and a["present"][0] == {"name": "Shavez", "at": "08:52", "late": False, "late_min": 0}
       and a["present"][1]["late"] and a["absent"] == ["Darpan"], a)
    import petty_book
    con = sqlite3.connect(DBP)
    con.row_factory = sqlite3.Row
    hand = petty_book.figures(con)["hand_p"]
    ok("W5b petty: in hand = the book's own figure, last entry 13-Dec", p["ok"] and p["hand_p"] == hand and p["last_date"] == "2026-12-13", (p, hand))
    ok("W5c Sanjeevni: only her medical days not received (12 and 13-Dec)", s["ok"] and s["n"] == 2
       and [d["date"] for d in s["days"]] == ["2026-12-12", "2026-12-13"] and s["total_p"] == 2965000, s)


def w6():
    s = get("/finance/mine/api", "manoj").get_json()["sanj"]
    ok("W6 the owner's own line: dr_manoj's day", s["n"] == 1 and s["total_p"] == 500000, s)
    ok("W6b another login: 403 on the JSON", get("/finance/mine/api", "shavez").status_code == 403)


def w7():
    t = get("/finance/petty", "bhawna").get_data(as_text=True)
    ok("W7a her petty page carries the Portal home bar once, right after <body>",
       t.count('id="s1321bar"') == 1 and re.search(r"<body class=x><div id=\"s1321bar\"", t) is not None and "PETTY" in t, t[:160])
    ok("W7b the owner's petty page: no bar", 's1321bar' not in get("/finance/petty", "manoj").get_data(as_text=True))
    ok("W7c a page outside her prefixes: no bar", 's1321bar' not in get("/finance/other", "bhawna").get_data(as_text=True))
    ok("W7d JSON untouched", get("/finance/petty/j", "bhawna").get_json() == {"ok": True})
    k = get("/finance/darpan/kal", "bhawna").get_data(as_text=True)
    ok("W7e a page with its own Portal home: no second bar", "s1321bar" not in k and "KAL" in k, k[:120])
    t2 = get("/finance/mine/att", "bhawna").get_data(as_text=True)
    ok("W8 her attendance page: bar + names + times + not yet in", t2.count('s1321bar') == 1 and "Shavez" in t2 and "09:04" in t2
       and "Not in yet" in t2 and "Darpan" in t2, t2[:200])


def w9():
    open(OFF, "w").close()
    try:
        r = get("/finance/mine", "bhawna")
        t = get("/finance/petty", "bhawna").get_data(as_text=True)
        ok("W9 off file: her home goes to the tiles, no bar", r.status_code == 302 and r.headers["Location"].endswith("/portal?tiles=1")
           and "s1321bar" not in t, r.status_code)
    finally:
        os.remove(OFF)


def w10():
    open(os.environ["W1321_ATT_FAIL"], "w").close()
    try:
        j = get("/finance/mine/api", "bhawna").get_json()
        ok("W10 punches unreadable: attendance says so, petty and Sanjeevni still there", (not j["att"]["ok"]) and j["petty"]["ok"] and j["sanj"]["ok"], j)
    finally:
        os.remove(os.environ["W1321_ATT_FAIL"])


def w11():
    import flask
    po = rd(os.path.join(D, "portal.py"))
    i = po.index("# ================================================================ S1321 ")
    j = po.index('\n\nif __name__ == "__main__":\n', i)
    block = po[i:j]
    app = flask.Flask("w1321p")

    @app.route("/portal")
    @app.route("/portal/")
    def home():
        return "OLD HOME"

    ns = dict(app=app, request=flask.request, redirect=flask.redirect, os=os, _sso_ready=lambda: True,
              _sso_user=lambda req: ({"user": req.headers.get("X-U")} if req.headers.get("X-U") else None))
    exec(compile(block, "portal_s1321", "exec"), ns)            # noqa: S102 -- the block alone, on a made-up app
    c = app.test_client()
    a = c.get("/portal", headers={"X-U": "Bhawna"})
    b = c.get("/portal/?tiles=1", headers={"X-U": "bhawna"})
    m = c.get("/portal", headers={"X-U": "manoj"})
    n = c.get("/portal")
    open(OFF, "w").close()
    ns["S1321_OFF"] = OFF
    o = c.get("/portal", headers={"X-U": "bhawna"})
    os.remove(OFF)
    ok("W11 portal: bhawna -> /finance/mine; ?tiles=1, the owner, no login, the off file -> the home as before",
       a.status_code == 302 and a.headers["Location"].endswith("/finance/mine") and b.get_data(as_text=True) == "OLD HOME"
       and m.get_data(as_text=True) == "OLD HOME" and n.get_data(as_text=True) == "OLD HOME" and o.get_data(as_text=True) == "OLD HOME",
       (a.status_code, b.status_code, m.status_code, o.status_code))


def w12():
    if not DBC:
        ok("W12 live shape (db copy): skipped -- none given", False, "no db copy")
        return
    bh = H["bh"]
    con = sqlite3.connect("file:%s?mode=ro" % DBC, uri=True)
    con.row_factory = sqlite3.Row
    p = bh.read_petty(con)
    s = bh.read_sanj(con, "dr_bhawna")
    ok("W12 live shape: the real book and handovers read (in hand an integer; %d Sanjeevni day(s) open)" % s["n"],
       p["ok"] and isinstance(p["hand_p"], int) and s["ok"] and isinstance(s["total_p"], int), (p.get("ok"), s.get("ok")))


for n, f in (("W2", w2), ("W3", w3), ("W4", w4), ("W5", w5), ("W6", w6), ("W7", w7), ("W9", w9), ("W10", w10), ("W11", w11), ("W12", w12)):
    if APP is None and n not in ("W11",):
        ok(n + " (no module)", False, "setup failed")
        continue
    guard(n, f)

print("RESULT S1321 %d/%d" % (sum(RES), len(RES)))
