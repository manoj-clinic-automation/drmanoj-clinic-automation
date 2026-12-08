#!/usr/bin/env python3
"""walk_s1185.py NEWFIN OLDFIN COPYDB [--control] -- S1185_ALERT_ROAD on copies of the live data.

NEWFIN holds the files as the kit leaves them, OLDFIN as they are now. COPYDB is a copy of the live database (never written: each scene
takes its own copy beside it). Side by side: the Hub's Needs you, every Aaj ka kaam item and the staff lists are read by the OLD files and
the NEW on the same copy -- with no alert they must be equal, line for line, but for the kit's own new rows. Then a made-up alert walks the
road: his red box, the Hub line, the console line, each person's door, page and tap, Amir's Marg step closed only by its checker, the
pushes, Noted, settling, the switch. --control runs the same checks with the OLD files as the new: they must go red.
Last line: 'S1185 walk N/N' or 'CONTROL: R/N went red as they must'."""
import datetime as dt
import json
import os
import shutil
import sqlite3
import subprocess
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]   # only NEW's files load
NEW, OLD, COPY = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv[4:]
if CONTROL:
    NEW = OLD
SCR = os.path.join(os.path.dirname(os.path.abspath(COPY)), "s1185_walk")
shutil.rmtree(SCR, ignore_errors=True)
os.makedirs(SCR)
REPO_MAP = os.environ.get("DUTY_MAP_JSON", "/root/deploy/repo/claude_code_briefs/DUTY_MAP.json")
RES = []


def check(name, ok, detail=""):
    RES.append((name, bool(ok)))
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, (" -- " + str(detail)[:300]) if detail else ""))


def scene(tag):
    p = os.path.join(SCR, "%s.db" % tag)
    s = sqlite3.connect("file:%s?mode=ro" % COPY, uri=True)
    d = sqlite3.connect(p)
    s.backup(d)
    d.close()
    s.close()
    return p


SUB = r'''
import json, os, sys, sqlite3
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
db = sys.argv[2]; what = sys.argv[3]
out = {}
if what in ("needs", "all"):
    import sanjeevni_approvals as A
    c = sqlite3.connect(db, timeout=30); c.row_factory = sqlite3.Row
    r = A.needs_you(c)
    out["needs"] = [dict(cls=l.get("cls"), target=l.get("target"), text=l.get("text"), href=l.get("href")) for l in (r.get("lines") or [])]
    out["groups"] = [(g["key"], g["n"]) for g in (r.get("groups") or [])]
if what in ("aaj", "all"):
    import aaj_kaam as K, aaj_seed as S
    b = K.build_all(db)
    out["items"] = {i["id"]: dict(person=i["person"], kind=i["kind"], n=i.get("n"), err=i.get("err"), hi=i.get("hi"), door=i.get("door"))
                    for i in b["items"]}
    out["errs"] = [b.get("map_err"), b.get("extra_err")]
    out["people"] = {p["key"]: [l["id"] for l in p["lines"]] for p in S.PEOPLE}
    out["rewrite"] = sorted(S.REWRITE)
print(json.dumps(out, default=str))
'''


def read(fin, db, what):
    env = dict(os.environ, FINANCE_DB=db, DUTY_MAP_JSON=REPO_MAP, PYTHONHASHSEED="0", TZ="Asia/Kolkata", AAJ_DUTIES_JSON=os.path.join(fin, "aaj_duties.json"))
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", SUB, fin, db, what], capture_output=True, text=True, env=env, timeout=600)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:                                              # noqa: BLE001
        return dict(_err=(r.stderr or r.stdout)[-400:])


NEW_IDS = {"manoj.pharm_alerts", "darpan.pharm_alerts", "amir.pharm_alerts", "reception.pharm_alerts"}

# ---------------------------------------------------------------- A: with no alert, side by side
dbA = scene("A")
if os.path.exists(os.path.join(NEW, "pharm_alert.py")):           # the install makes the tables before the service restarts ([4/6])
    subprocess.run([sys.executable, "-B", os.path.join(NEW, "pharm_alert.py"), "--db", dbA, "--ensure"], capture_output=True, timeout=60)
o, n = read(OLD, dbA, "all"), read(NEW, dbA, "all")
check("A1 both sides read (old %s, new %s)" % ("ok" if "_err" not in o else o["_err"][-80:], "ok" if "_err" not in n else n["_err"][-80:]),
      "_err" not in o and "_err" not in n)
if "_err" not in o and "_err" not in n:
    check("A2 the Hub's Needs you identical with no alert (%d lines)" % len(o["needs"]), o["needs"] == n["needs"] and o["groups"] == n["groups"])
    oi = o["items"]
    ni = {k: v for k, v in n["items"].items() if k not in NEW_IDS}
    diff = [k for k in set(oi) | set(ni) if oi.get(k) != ni.get(k)]
    check("A3 every Aaj ka kaam item identical but the kit's four (%d items)" % len(oi), not diff, diff[:5])
    got = {k: n["items"].get(k) for k in NEW_IDS}
    check("A4 the four new items read: manoj n=0, three fetch lines, no error",
          all(got.values()) and got["manoj.pharm_alerts"]["n"] == 0 and not got["manoj.pharm_alerts"]["err"]
          and all(got[k]["kind"] == "fetch" for k in NEW_IDS - {"manoj.pharm_alerts"}), got)
    op, np_ = o["people"], n["people"]
    strip = {k: [x for x in v if x not in NEW_IDS] for k, v in np_.items()}
    check("A5 the staff lists: old lines unchanged, the new line first on Darpan's, Amir's and reception's",
          strip == op and np_["darpan"][0] == "darpan.pharm_alerts" and np_["amir"][0] == "amir.pharm_alerts"
          and np_["reception"][0] == "reception.pharm_alerts" and sum(len(v) for v in np_.values()) == sum(len(v) for v in op.values()) + 3)
    check("A6 REWRITE pieces unchanged; the duty files read with no error", o["rewrite"] == n["rewrite"] and n["errs"] == [None, None], n["errs"])
    xo = json.load(open(os.path.join(OLD, "aaj_duties.json"), encoding="utf-8"))
    xn = json.load(open(os.path.join(NEW, "aaj_duties.json"), encoding="utf-8"))
    check("A7 aaj_duties.json: every old row and key unchanged, four rows added",
          xn["extra"][:len(xo["extra"])] == xo["extra"] and len(xn["extra"]) == len(xo["extra"]) + 4
          and {k: v for k, v in xn.items() if k != "extra"} == {k: v for k, v in xo.items() if k != "extra"})

# ---------------------------------------------------------------- B: the road, in this process, on its own copy
sys.path.insert(0, NEW)
os.chdir(NEW)
try:
    import pharm_alert as PA
except Exception as e:                                             # noqa: BLE001
    PA = None
    check("B0 pharm_alert loads", False, e)
if PA is not None:
    import owner_book as OB
    from flask import Flask, jsonify
    dbB = scene("B")
    con = sqlite3.connect(dbB, timeout=30)
    PA.CLOCK = dt.datetime.combine(dt.date.today(), dt.time(10, 0))   # the day pinned: a staff push goes only 08-21
    PA.ensure(con)
    PA.ensure(con)
    check("B1 tables and settings made, twice the same; alert.on '1'", PA.on(con) and con.execute(
        "SELECT COUNT(*) FROM setting WHERE key LIKE 'alert.%'").fetchone()[0] == 4)
    # the made-up page and logins
    app = Flask("w1185")
    USER = {"login": None}
    PORDERS = {"manoj": "owner", "darpan": "sender", "reception": "sender", "shivani": "sender", "alisha": "sender", "shavez": "viewer"}
    MEDICAL = {"amir", "darpan", "manoj", "shivani", "alisha", "shavez"}

    OPEN = []

    def c_():
        c = sqlite3.connect(dbB, timeout=30)
        OPEN.append(c)
        return c

    @app.teardown_request
    def _close(_e=None):                                           # as the service: a request's connections end with it
        while OPEN:
            try:
                OPEN.pop().close()
            except Exception:                                      # noqa: BLE001
                pass

    def auth():
        lg = USER["login"]
        if lg in PORDERS:
            return dict(user=lg, login=lg), c_(), PORDERS[lg], None
        return None, None, None, (jsonify(ok=False, error="not_permitted"), 403)

    def req(*roles, unit="medical"):
        lg = USER["login"]
        return (dict(user=lg), None) if lg in MEDICAL else (None, (jsonify(ok=False), 403))
    PAGE0 = "<html><body><nav>purchase</nav>" + OB.CSS + '<div id="s1134">book</div>' + OB.TOP + 'bar <a id="s937sheet">sheet</a></div></body></html>'

    def flow_page():
        return PAGE0, 200
    app.add_url_rule("/finance/porders/flow", "order_flow_s920.flow_page", flow_page)
    PA.init(app, auth, c_, req)
    cl = app.test_client()

    def as_(lg):
        USER["login"] = lg
        return cl

    r = as_("manoj").get("/finance/porders/flow")
    check("B2 no alert: his page byte for byte as before", r.get_data(as_text=True) == PAGE0)
    sent = []
    PA.PUSHER = lambda login, t, b, u, tag: sent.append((login, b, tag)) or True
    steps = [dict(person="darpan", need="tap", title_hi="Box check kijiye: WALKMED", body_hi="Order: 200\nBill par: 100",
                  buttons=[["box_ok", "Box sahi hai", "main"], ["return", "Dealer ko wapsi", "red"]]),
             dict(person="amir", need="marg", title_hi="Marg mein theek kijiye: WALKMED", body_hi="Bill scan: 100\nMarg entry: 200"),
             dict(person="reception", need="tap", title_hi="Dhyan dijiye: WALKMED", buttons=[["seen", "Dekh liya", "main"]])]
    aid, new = PA.raise_alert(con, "walk", "walk:1", "WALKMED · Walk Dealer — ordered 200, bill scan reads 100", "made up by the walk",
                              item="WALKMED", dealer="WALK", steps=steps, owner_buttons=[["walkret", "Put in the return box", "red"]])
    aid2, new2 = PA.raise_alert(con, "walk", "walk:1", "again", steps=steps)
    on_rows = con.execute("SELECT COUNT(*) FROM owner_notice WHERE key=?", ("pharm_alert:%d" % (aid or 0),)).fetchone()[0]
    check("B3 raised once per key (id %s, again %s new=%s); one owner_notice row for the tick" % (aid, aid2, new2),
          new and not new2 and aid == aid2 and on_rows == 1 and con.execute("SELECT COUNT(*) FROM pharm_alert_step WHERE alert_id=?", (aid,)).fetchone()[0] == 3)
    pg = as_("manoj").get("/finance/porders/flow").get_data(as_text=True)
    i_box, i_book = pg.find('id="pa1185"'), pg.find(OB.CSS)
    check("B4 his page: the red box first, above his order-book section; 3 chips not done; Noted + a two-tap button",
          0 < i_box < i_book and "WALKMED" in pg and pg.count('class="ch wt"') == 3 and 'data-c="noted"' in pg and 'data-two="1"' in pg)
    check("B5 the page for Darpan, and his ?rec=1 view, unchanged",
          as_("darpan").get("/finance/porders/flow").get_data(as_text=True) == PAGE0
          and as_("manoj").get("/finance/porders/flow?rec=1").get_data(as_text=True) == PAGE0)
    nb = read(NEW, dbB, "all")
    ob = read(OLD, dbB, "all")
    hub_new = [l for l in nb.get("needs", []) if l not in ob.get("needs", [])]
    check("B6 the Hub: exactly one new red line, group Orders, opening the red box",
          len(hub_new) == 1 and hub_new[0]["target"] == "porders" and hub_new[0]["cls"] == "bad" and "#pa1185" in (hub_new[0]["href"] or "")
          and any(g[0] == "orders" for g in nb.get("groups", [])), (hub_new, nb.get("groups")))
    check("B7 his console's Needs you: manoj.pharm_alerts n=1", (nb.get("items", {}).get("manoj.pharm_alerts") or {}).get("n") == 1)
    lines = {lg: as_(lg).get("/finance/sanjeevni/alerts/api/line").get_json() for lg in ("darpan", "amir", "reception", "shivani", "shavez", "manoj")}
    check("B8 the door per login: Darpan 1, Amir 1 (pharmacy unit), reception 1, Shivani 1, Shavez 0, the owner 0",
          [lines[k]["mine_open"] for k in ("darpan", "amir", "reception", "shivani", "shavez", "manoj")] == [1, 1, 1, 1, 0, 0]
          and lines["darpan"]["mine_text"].startswith("Box check"), {k: v["mine_open"] for k, v in lines.items()})
    r1 = PA.tick(con)
    check("B9 the tick pushes each step once (Darpan, Amir, reception) -- %s" % r1, sorted(x[0] for x in sent) == ["amir", "darpan", "reception"])
    PA.tick(con)
    check("B10 a second tick pushes nothing again", len(sent) == 3)
    sp = as_("darpan").get("/finance/sanjeevni/alerts")
    st = sp.get_data(as_text=True)
    check("B11 Darpan's page: his card and its two buttons only, no explanation line; 'seen' recorded",
          sp.status_code == 200 and "Box check kijiye: WALKMED" in st and st.count('data-s=') == 2 and "Marg mein theek" not in st
          and con.execute("SELECT seen_at FROM pharm_alert_step WHERE alert_id=? AND person='darpan'", (aid,)).fetchone()[0])
    sid = {p: con.execute("SELECT id FROM pharm_alert_step WHERE alert_id=? AND person=?", (aid, p)).fetchone()[0] for p in ("darpan", "amir", "reception")}
    t1 = as_("darpan").post("/finance/sanjeevni/alerts/api/tap", json=dict(step=sid["amir"], how="box_ok")).status_code
    t2 = as_("darpan").post("/finance/sanjeevni/alerts/api/tap", json=dict(step=sid["darpan"], how="nonsense")).status_code
    t3 = as_("amir").post("/finance/sanjeevni/alerts/api/tap", json=dict(step=sid["amir"], how="x")).status_code
    t4 = as_("shavez").post("/finance/sanjeevni/alerts/api/tap", json=dict(step=sid["reception"], how="seen")).status_code
    check("B12 refusals: another's step 403, a made-up button 400, Amir's Marg step by a tap 400, a login with no part 403",
          (t1, t2, t3, t4) == (403, 400, 400, 403), (t1, t2, t3, t4))
    t5 = as_("darpan").post("/finance/sanjeevni/alerts/api/tap", json=dict(step=sid["darpan"], how="box_ok"))
    pg = as_("manoj").get("/finance/porders/flow").get_data(as_text=True)
    check("B13 Darpan's tap: done; his chip reads 'Darpan: Box sahi hai'; his door 0",
          t5.status_code == 200 and "Darpan: Box sahi hai" in pg
          and as_("darpan").get("/finance/sanjeevni/alerts/api/line").get_json()["mine_open"] == 0)
    PA.tick(con)
    still = con.execute("SELECT done_at FROM pharm_alert_step WHERE id=?", (sid["amir"],)).fetchone()[0]
    PA.register("walk", check=lambda c, a, s: False)
    PA.tick(con)
    still2 = con.execute("SELECT done_at FROM pharm_alert_step WHERE id=?", (sid["amir"],)).fetchone()[0]
    PA.register("walk", check=lambda c, a, s: True)
    PA.tick(con)
    done = con.execute("SELECT done_how FROM pharm_alert_step WHERE id=?", (sid["amir"],)).fetchone()[0]
    check("B14 Amir's Marg step: open with no checker, open while Marg is wrong, closed 'marg' only when the checker reads it right",
          still is None and still2 is None and done == "marg")
    o1 = as_("manoj").post("/finance/sanjeevni/alerts/api/owner", json=dict(id=aid, code="walkret")).status_code
    o2 = as_("darpan").post("/finance/sanjeevni/alerts/api/owner", json=dict(id=aid, code="noted")).status_code
    hit = []
    PA.register("walk", check=lambda c, a, s: True, on_owner=lambda c, a, code, who: hit.append(code) or "put in the return box")
    o3 = as_("manoj").post("/finance/sanjeevni/alerts/api/owner", json=dict(id=aid, code="walkret"))
    o4 = as_("manoj").post("/finance/sanjeevni/alerts/api/owner", json=dict(id=aid, code="madeup")).status_code
    check("B15 his buttons: refused while the kind has no handler (400), refused for Darpan (403), handed to the kind (200), a made-up code 400",
          (o1, o2, o3.status_code, o4) == (400, 403, 200, 400) and hit == ["walkret"], (o1, o2, o3.status_code, o4))
    n1 = as_("manoj").post("/finance/sanjeevni/alerts/api/owner", json=dict(id=aid, code="noted")).status_code
    pg = as_("manoj").get("/finance/porders/flow").get_data(as_text=True)
    nb2 = read(NEW, dbB, "all")
    hub2 = [l for l in nb2.get("needs", []) if "Pharmacy alert" in (l.get("text") or "")]
    check("B16 Noted: gone from all three together (the box, the Hub, the console); reception's step still hers",
          n1 == 200 and pg == PAGE0 and not hub2 and (nb2.get("items", {}).get("manoj.pharm_alerts") or {}).get("n") == 0
          and as_("reception").get("/finance/sanjeevni/alerts/api/line").get_json()["mine_open"] == 1)
    as_("reception").post("/finance/sanjeevni/alerts/api/tap", json=dict(step=sid["reception"], how="seen"))
    s1 = con.execute("SELECT settled_at, settled_how FROM pharm_alert WHERE id=?", (aid,)).fetchone()
    check("B17 the last step done: the alert settled ('all done'); every door 0",
          s1[0] and s1[1] == "all done" and all(as_(lg).get("/finance/sanjeevni/alerts/api/line").get_json()["mine_open"] == 0
                                                 for lg in ("darpan", "amir", "reception")), s1)
    a3, _n = PA.raise_alert(con, "walk", "walk:solo", "SOLO — for him only", push=False)
    before = con.execute("SELECT settled_at FROM pharm_alert WHERE id=?", (a3,)).fetchone()[0]
    PA.note(con, a3, "manoj")
    after = con.execute("SELECT settled_at, settled_how FROM pharm_alert WHERE id=?", (a3,)).fetchone()
    check("B18 an alert with no step: open until his Noted, then settled 'noted'; no owner_notice row when push=False",
          before is None and after[0] and after[1] == "noted"
          and not con.execute("SELECT 1 FROM owner_notice WHERE key=?", ("pharm_alert:%d" % a3,)).fetchone())
    PA.CLOCK = dt.datetime.combine(dt.date.today(), dt.time(22, 30))
    a4, _n = PA.raise_alert(con, "walk", "walk:night", "NIGHT", steps=[steps[0]])
    k0 = len(sent)
    PA.tick(con)
    PA.CLOCK = dt.datetime.combine(dt.date.today() + dt.timedelta(days=1), dt.time(8, 5))
    PA.tick(con)
    check("B19 outside 08-21 no push; the next morning's tick sends it", k0 == 3 and len(sent) == 4 and sent[-1][0] == "darpan")
    PA.CLOCK = dt.datetime.combine(dt.date.today(), dt.time(10, 0))
    con.execute("UPDATE setting SET value='0' WHERE key='alert.on'")
    con.commit()
    a5, n5 = PA.raise_alert(con, "walk", "walk:off", "OFF")
    nb3 = read(NEW, dbB, "all")
    check("B20 switched off: nothing raised; his page, the Hub, the console and the doors empty",
          a5 is None and not n5 and as_("manoj").get("/finance/porders/flow").get_data(as_text=True) == PAGE0
          and not [l for l in nb3.get("needs", []) if "Pharmacy alert" in (l.get("text") or "")]
          and (nb3.get("items", {}).get("manoj.pharm_alerts") or {}).get("n") == 0
          and as_("darpan").get("/finance/sanjeevni/alerts/api/line").get_json()["mine_open"] == 0)
    con.close()

shutil.rmtree(SCR, ignore_errors=True)
n_ok = sum(1 for _n, ok in RES if ok)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(RES) - n_ok, len(RES)))
else:
    print("S1185 walk %d/%d" % (n_ok, len(RES)))
