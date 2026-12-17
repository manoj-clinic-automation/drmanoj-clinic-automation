#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1438.py <dir with the old files> <dir with the new files> <scratch dir>
Made-up patients and slips only; no live database is opened. Each side runs in its own process; the old side is the control (it must not have
the new behaviour). Prints PASS / FAIL lines and RESULT S1438 n/m."""
import json
import os
import sqlite3
import subprocess
import sys

TODAY, DAY = "2026-12-17", "2026-12-16"
os.environ["SLIP_NOW"] = TODAY + "T14:00:00"
N = [0, 0]


def check(name, cond, why=""):
    N[1] += 1
    N[0] += 1 if cond else 0
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, "" if cond else " -- " + str(why)[:300]))


class Side:
    def __init__(self, d, scr):
        sys.path.insert(0, d)
        from flask import Flask
        self.f, self.n = os.path.join(scr, "w.db"), 0
        self.who = {"user": "walker", "roles": ["maker"]}
        self.fresh()
        import slip_log as SL
        app = Flask("walk")

        def req(*roles, **kw):
            return (self.who, None) if set(roles) & set(self.who["roles"]) else (None, ("no", 403))

        def aud(con, t, i, a, before=None, after=None, who=""):
            con.execute("INSERT INTO audit_log VALUES (?,?,?,?,?,?)", (t, i, a, before, after, who))
        self.SL = SL
        SL.init(app, self.con, req, aud)
        if "parchi_desk" not in app.blueprints:
            import parchi_desk
            parchi_desk.init(app, self.con, req, aud)
        import parchi_desk as PD
        self.PD = PD
        self.c = app.test_client()

    def con(self):
        c = sqlite3.connect(self.f, timeout=5)
        c.row_factory = sqlite3.Row
        return c

    def fresh(self):
        """The made-up day: Anand (901) X-ray Rs 500 and Bimal (902) X-ray Rs 1,000 + an injection; the second X-ray slip is on Anand too."""
        self.n += 1
        self.f = self.f.rsplit("w", 1)[0] + "w%d.db" % self.n
        if os.path.exists(self.f):
            os.remove(self.f)
        c = self.con()
        c.executescript("""
        CREATE TABLE audit_log(t,i,a,b,f,w);
        CREATE TABLE owner_service(id INTEGER PRIMARY KEY, kind, name, price_p, active DEFAULT 1, status DEFAULT 'approved', side DEFAULT '');
        INSERT INTO owner_service(id,kind,name,price_p,side) VALUES (1,'xray','Knee AP & Lateral',50000,'ask'),(2,'xray','Spine AP & Lateral',50000,''),
          (3,'xray','Knee studies',100000,'ask'),(4,'proc','ILI knee',50000,'ask');
        CREATE TABLE patient_ref(id INTEGER PRIMARY KEY, clinic_id, name, first_seen, last_seen, merged_into);
        INSERT INTO patient_ref(clinic_id,name,first_seen,last_seen) VALUES ('901','Anand Namoona','2026-12-16','2026-12-16'),('902','Bimal Namoona','2026-12-16','2026-12-16'),
          ('903','Chetan Namoona','2026-12-01','2026-12-16');
        CREATE TABLE clinic_day_revenue(business_date TEXT, taken_at TEXT);
        CREATE TABLE clinic_day_line(business_date TEXT, section TEXT, sn INTEGER, patient TEXT, clinic_id TEXT, amount_p INTEGER, mode TEXT);
        CREATE TABLE xray_filing(src_id TEXT, file_time TEXT, action TEXT, clinic_id TEXT, day TEXT, state TEXT);
        CREATE TABLE nid_mark(id INTEGER PRIMARY KEY, slip_id, kind, act, state);
        """)
        for a in (("consult", 1, "Anand", "901", 60000), ("consult", 2, "Bimal", "902", 60000), ("xray", 1, "Bimal", "902", 100000),
                  ("xray", 2, "Anand", "901", 50000), ("proc", 1, "Bimal", "902", 100000)):
            c.execute("INSERT INTO clinic_day_line VALUES (?,?,?,?,?,?,'Cash')", (DAY,) + a)
        c.execute("INSERT INTO clinic_day_revenue VALUES (?,?)", (DAY, DAY + " 22:00"))
        c.executemany("INSERT INTO xray_filing VALUES (?,?,?,?,?,'done')", [("a", DAY + " 14:33:00", "file", "901", DAY), ("b", DAY + " 13:13:00", "file", "902", DAY)])
        c.commit()

    def day(self, empty=False, arrive=True):
        """fresh + the slips: 50 Anand spine, 51 Bimal ILI x2, 52 Anand spine again (or left empty)."""
        self.fresh()
        import slip_adjust
        for m in (slip_adjust, self.SL):                  # their "made once" marks: every made-up day has its own file
            for k in [k for k in vars(m) if k.endswith("_done") and vars(m)[k] is True]:
                setattr(m, k, False)
        c = self.con()
        self.SL.ensure(c)
        slip_adjust.ensure(c)
        c.execute("UPDATE slip_book SET first_no=1, last_no=100, start_no=50")
        ids = []
        for s, no, cid, its in (("opd", 10, "902", []), ("opd", 11, "901", []), ("xp", 50, "901", [2]), ("xp", 51, "902", [4, 4]), ("xp", 52, "901", [] if empty else [2])):
            i = c.execute("INSERT INTO slip(series,slip_no,day,clinic_id,name_seen,logged_by,logged_at,updated_at) VALUES (?,?,?,?,?,'walker',?,?)",
                          (s, no, DAY, cid, {"901": "Anand", "902": "Bimal"}[cid], DAY + " 21:07:00", DAY + " 21:07:00")).lastrowid
            for k, sv in enumerate(its):
                r = c.execute("SELECT * FROM owner_service WHERE id=?", (sv,)).fetchone()
                c.execute("INSERT INTO slip_item(slip_id,kind,service_id,name,side,price_p,sort) VALUES (?,?,?,?,'',?,?)", (i, r["kind"], sv, r["name"], r["price_p"], k))
            ids.append(i)
        c.commit()
        return ids

    def slip(self, no, s="xp"):
        c = self.con()
        r = c.execute("SELECT * FROM slip WHERE series=? AND slip_no=? AND state='ok'", (s, no)).fetchone()
        return (r["clinic_id"], [(i["name"], i["side"], i["price_p"]) for i in c.execute("SELECT * FROM slip_item WHERE slip_id=? ORDER BY sort,id", (r["id"],))]) if r else None

    def st(self, day=DAY):
        return self.c.get("/finance/slips/desk/api/state?day=" + day).get_json()["state"]

    def row(self, no):
        st = self.st()
        return next(x for x in st["xp"] + st["opd"] if x["no"] == no)

    def post(self, path, **b):
        r = self.c.post("/finance/slips/desk/api/correct" + path, json=b)
        return r.get_json(silent=True) if r.status_code == 200 else {"http": r.status_code}

    def dump(self):
        c = self.con()
        return [[tuple(r) for r in c.execute(q)] for q in ("SELECT id,series,slip_no,day,clinic_id,no_id_name,is_new,name_seen,state,note,logged_by,logged_at FROM slip ORDER BY id",
                                                         "SELECT * FROM slip_item ORDER BY id", "SELECT id,state,clinic_id FROM slip_adjust ORDER BY id")]


def common(S, out):
    S.day()
    out["page"] = S.c.get("/finance/slips/desk?day=" + DAY).get_data(as_text=True)
    out["door"] = S.post("", id=1)
    S.day(empty=True)
    m = S.SL.match_day(S.con(), DAY)
    out["empty"] = [(r["slip"]["slip_no"], r["verdict"]) for r in m["xp"]]
    S.day()
    import day_check as DC
    c = S.con()
    sl = [s for s in S.SL.day_slips(c, DAY, "xp")]
    s3 = [s for s in sl if s["slip_no"] == 52][0]
    U = {"user": "manoj", "roles": ["checker"]}
    DC.can_parchi = lambda u: True
    DC._late_ok = lambda d: True
    card = dict(kind="parchi", key="k", amount=0, day=DAY, who="parchi", en="x", hi="x", pkind="dup_item", slip=s3, items=s3["items"], cid="901")
    out["dc_dup"] = DC._one_card(c, card, U, True, DAY)
    s2 = [s for s in sl if s["slip_no"] == 51][0]
    out["dc_dup2"] = DC._one_card(c, dict(card, slip=s2, items=s2["items"][1:], cid="902"), U, True, DAY)
    out["dc_miss"] = DC._one_card(c, dict(card, pkind="parchi_missing", slip=None, items=None, cid="902"), U, True, DAY)
    out["dc_miss3"] = DC._one_card(c, dict(card, pkind="parchi_missing", slip=None, items=None, cid="903"), U, True, DAY)


def side(d, scr, new):
    S = Side(d, scr)
    out = {}
    common(S, out)
    if not new:
        print("JSON " + json.dumps(out))
        return
    import slip_correct as C
    R = []

    def t(name, cond, why=""):
        R.append((name, bool(cond), str(why)))
    # ---- the named slip
    S.day()
    h = C.hints(S.con(), DAY)
    t("named: Anand has two slips, one is Bimal's", len(h) == 1 and (h[0]["a"], h[0]["b"], h[0]["amt"]) == ("901", "902", 100000) and [x["no"] for x in h[0]["slips"]] == [50, 52], h)
    t("named: the photo times put the first slip first", h and h[0]["word"] == "first" and h[0]["likely"] == h[0]["slips"][0]["id"], h)
    t("named: what it can be at that price", h and [o["id"] for o in h[0]["opts"]] == ["s:3", "d:1"], h)
    before = S.dump()
    r = S.post("/named", key=h[0]["key"], id=h[0]["slips"][0]["id"], opt="s:3")
    t("named: one tap -- 50 is Bimal's with the picked X-ray", r.get("ok") and S.slip(50) == ("902", [("Knee studies", "", 100000)]), (r, S.slip(50)))
    t("named: 52 stays Anand's with his own X-ray, 51 untouched", S.slip(52) == ("901", [("Spine AP & Lateral", "", 50000)]) and len(S.slip(51)[1]) == 2)
    m = S.SL.match_day(S.con(), DAY)
    t("named: the report then matches every slip, no flag", all(x["verdict"] == "matched" for x in m["xp"]) and not [f for f in m["flags"] if "X-ray" in f], m["flags"])
    t("named: nothing is named any more", C.hints(S.con(), DAY) == [])
    t("named: a second tap does nothing", not S.post("/named", key=h[0]["key"], id=h[0]["slips"][0]["id"], opt="s:3").get("ok"))
    u = S.post("/undo", id=r.get("corr"))
    t("undo: every row as it was", u.get("ok") and S.dump() == before, u)
    t("undo: only once", not S.post("/undo", id=r.get("corr")).get("ok"))
    S.day(empty=True)
    h = C.hints(S.con(), DAY)
    b0 = S.dump()
    r = S.post("/named", key=h[0]["key"], id=h[0]["slips"][0]["id"], opt="s:3")
    t("named, one slip left empty: his line moves to it", r.get("ok") and S.slip(50) == ("902", [("Knee studies", "", 100000)]) and S.slip(52) == ("901", [("Spine AP & Lateral", "", 50000)]), (r, S.slip(52)))
    t("named, one slip left empty: undo", S.post("/undo", id=r.get("corr")).get("ok") and S.dump() == b0)
    S.day()
    h = C.hints(S.con(), DAY)
    r = S.post("/named", key=h[0]["key"], id=h[0]["slips"][1]["id"], opt="d:1")
    t("named: the other slip, one X-ray on both sides", r.get("ok") and S.slip(52) == ("902", [("Knee AP & Lateral", "R", 50000), ("Knee AP & Lateral", "L", 50000)]) and S.slip(50)[0] == "901", S.slip(52))
    S.day()
    h = C.hints(S.con(), DAY)
    S.post("/right", key=h[0]["key"])
    t("'both are right' is not asked again", C.hints(S.con(), DAY) == [])
    S.day()
    c = S.con()
    c.execute("DELETE FROM slip WHERE slip_no=52")
    c.execute("UPDATE slip SET clinic_id='903' WHERE slip_no=50")
    c.execute("UPDATE slip_item SET name='Knee studies', price_p=100000, service_id=3 WHERE slip_id=(SELECT id FROM slip WHERE slip_no=50)")
    c.execute("DELETE FROM clinic_day_line WHERE clinic_id='901'")
    c.commit()
    h = C.hints(c, DAY)
    t("named: a single slip on a patient Docterz never billed", len(h) == 1 and h[0]["n"] == 1 and h[0]["opts"][0]["id"] == "w", h)
    r = S.post("/named", key=h[0]["key"], id=h[0]["slips"][0]["id"], opt="w")
    t("named: single slip moved, its line kept", r.get("ok") and S.slip(50) == ("902", [("Knee studies", "", 100000)]), r)
    for nm, q in (("no Docterz export", None), ("two patients without a slip", "INSERT INTO clinic_day_line VALUES ('%s','xray',9,'Chetan','903',50000,'Cash')" % DAY),
                  ("a slip with no clinic ID", "INSERT INTO slip(series,slip_no,day,no_id_name) VALUES ('xp',53,'%s','x')" % DAY),
                  ("one slip left empty, the other holds injections only", "DELETE FROM slip_item WHERE slip_id=(SELECT id FROM slip WHERE slip_no=52); UPDATE slip_item SET kind='proc' "
                   "WHERE slip_id=(SELECT id FROM slip WHERE slip_no=50); UPDATE clinic_day_line SET section='proc', sn=8 WHERE clinic_id='901' AND section='xray'"),
                  ("his own answer on a slip", "INSERT INTO nid_mark(slip_id,kind,act,state) SELECT id,'xray','outside','live' FROM slip WHERE slip_no=52"),
                  ("injections written twice, an X-ray slip missing", "UPDATE slip_item SET kind='proc' WHERE slip_id IN (SELECT id FROM slip WHERE slip_no IN (50,52)); "
                   "UPDATE clinic_day_line SET section='proc', sn=8 WHERE clinic_id='901' AND section='xray'"),
                  ("Docterz agrees with both slips", "UPDATE clinic_day_line SET amount_p=100000 WHERE clinic_id='901' AND section='xray'")):
        S.day()
        c = S.con()
        if q is None:
            c.execute("DELETE FROM clinic_day_revenue")
        else:
            c.executescript(q)
        c.commit()
        t("nothing named: " + nm, C.hints(c, DAY) == [], C.hints(c, DAY))
    # ---- the Correct button
    S.day()
    x = S.row(50)
    b0 = S.dump()
    r = S.post("", id=x["id"], v=x["v"], clinic_id="902", keep=[], add=[{"id": 3, "k": "xray", "side": "B"}], day=DAY)
    t("Correct: patient and X-ray changed, number and day kept", r.get("ok") and S.slip(50) == ("902", [("Knee studies", "B", 100000)]) and S.row(50)["name"].startswith("Bimal") and r["state"]["day"] == DAY, r)
    a = S.con().execute("SELECT count(*) FROM audit_log WHERE a='slip_correct'").fetchone()[0]
    t("Correct: the old entry kept (record and audit)", a == 1 and json.loads(S.con().execute("SELECT before FROM slip_correction").fetchone()[0])[0]["slip"]["clinic_id"] == "901")
    t("Correct: undo", S.post("/undo", id=r["corr"]).get("ok") and S.dump() == b0)
    r = S.post("", id=x["id"], v="stale", clinic_id="902", keep=[], add=[{"id": 3, "k": "xray"}])
    t("Correct: a slip changed meanwhile is refused", not r["ok"] and S.dump() == b0, r)
    x = S.row(50)
    k = [i["i"] for i in x["items"]]
    for nm, kw in (("nothing changed", dict(clinic_id="901", keep=k)), ("no X-ray left", dict(clinic_id="902", keep=[])), ("no patient", dict(clinic_id="", keep=k, add=[{"id": 1, "k": "xray"}])),
                   ("a name as the clinic ID", dict(clinic_id="Bimal", keep=k)), ("an ID far ahead", dict(clinic_id="99999", keep=k)), ("an X-ray not on the rate page", dict(clinic_id="902", keep=k, add=[{"id": 77, "k": "xray"}]))):
        r = S.post("", id=x["id"], v=x["v"], **kw)
        t("Correct refuses: " + nm, r.get("ok") is False and r["err"] and S.dump() == b0, r)
    y = S.row(52)
    r = S.post("", id=y["id"], v=y["v"], clinic_id="901", keep=[i["i"] for i in y["items"]], add=[{"id": 1, "k": "xray", "side": "R"}])
    t("Correct: the same line on his other slip asks first", r.get("ask") == "dup_ok" and S.dump() == b0, r)
    r = S.post("", id=y["id"], v=y["v"], clinic_id="901", keep=[i["i"] for i in y["items"]], add=[{"id": 1, "k": "xray", "side": "R"}], dup_ok=True)
    t("Correct: and goes through on yes", r.get("ok") and len(S.slip(52)[1]) == 2, r)
    S.day()
    x = S.row(11)
    r = S.post("", id=x["id"], v=x["v"], clinic_id="902")
    t("Correct OPD: an ID that has its OPD slip is refused", r["ok"] is False, r)
    r = S.post("", id=x["id"], v=x["v"], clinic_id="903")
    t("Correct OPD: another patient", r["ok"] and S.slip(11, "opd")[0] == "903", r)
    # chhoot, radd, refund
    S.day()
    c = S.con()
    sid, iid = [tuple(r) for r in c.execute("SELECT s.id, i.id FROM slip s JOIN slip_item i ON i.slip_id=s.id WHERE slip_no=50")][0]

    def adj(kind, state, rt=""):
        c.execute("DELETE FROM slip_adjust")
        c.execute("INSERT INTO slip_adjust(slip_id,item_id,kind,amount_p,clinic_id,day,made_by,made_at,state) VALUES (?,?,?,10000,'901',?,'w','x',?)", (sid, None if kind == "cancel" else iid, kind, DAY, state))
        if rt:
            c.execute("UPDATE slip_adjust SET refund_t=?", (rt,))
        c.commit()
    ch = dict(id=sid, v=S.row(50)["v"], clinic_id="902", keep=[], add=[{"id": 3, "k": "xray"}])
    adj("cancel", "approved")
    t("Correct refuses a slip with a radd", S.post("", **ch)["ok"] is False)
    adj("discount", "approved", "cash")
    S.who = {"user": "manoj", "roles": ["checker"]}
    t("Correct refuses a slip with money given back, his login too", S.post("", **ch)["ok"] is False)
    S.who = {"user": "walker", "roles": ["maker"]}
    adj("discount", "approved")
    t("Correct: an approved chhoot's line is not staff's to take off", S.post("", **ch)["ok"] is False and S.slip(50)[0] == "901")
    r = S.post("", id=sid, v=S.row(50)["v"], clinic_id="902", keep=[iid])
    t("Correct: a kept line's chhoot goes with its patient", r["ok"] and c.execute("SELECT clinic_id FROM slip_adjust").fetchone()[0] == "902", r)
    S.post("/undo", id=r["corr"])
    S.who = {"user": "manoj", "roles": ["checker"]}
    b0 = S.dump()
    r = S.post("", **ch)
    t("Correct: Dr Manoj may, and undo brings the chhoot back", r["ok"] and c.execute("SELECT state FROM slip_adjust").fetchone()[0] == "replaced" and S.post("/undo", id=r["corr"])["ok"] and S.dump() == b0, r)
    c.execute("UPDATE slip SET day='2026-12-05' WHERE id=?", (sid,))
    c.commit()
    t("Correct refuses a slip past the week", S.post("", **dict(ch, v=C._sig(S.con(), sid)))["ok"] is False)
    S.day()
    S.who = {"user": "manoj", "roles": ["checker"]}
    pg = S.c.get("/finance/slips/desk?day=" + DAY).get_data(as_text=True)
    t("his page is English, the staff's Hindi", "Which slip is Bimal" in pg and "parchi kaun si hai" in out["page"])
    S.who = {"user": "z", "roles": ["viewer"]}
    t("no door without the desk's login", all(S.post(p, id=1).get("http") == 403 for p in ("", "/named", "/right", "/undo")) and S.c.get("/finance/slips/desk/api/correct/box").status_code == 403)
    S.who = {"user": "walker", "roles": ["maker"]}
    S.day()
    c = S.con()
    c.execute("UPDATE clinic_day_line SET patient='<b>x' WHERE clinic_id='902'")
    c.commit()
    t("a name is written as text, never as code", "<b>x" not in S.c.get("/finance/slips/desk/api/correct/box").get_json()["html"])
    out["R"] = R
    print("JSON " + json.dumps(out))


def main():
    old, new, scr = sys.argv[1:4]
    res = {}
    for k, d in (("old", old), ("new", new)):
        w = os.path.join(scr, k)
        os.makedirs(w, exist_ok=True)
        p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--side", k, d, w], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        j = [ln for ln in p.stdout.splitlines() if ln.startswith("JSON ")]
        if not j:
            print("FAIL the %s side did not run -- %s" % (k, p.stderr[-900:]))
            print("RESULT S1438 0/1")
            return 1
        res[k] = json.loads(j[0][5:])
    o, n = res["old"], res["new"]
    check("control: the old desk has no Correct and no door", "api/correct" not in o["page"] and o["door"].get("http") == 404, o["door"])
    check("the new desk names the slip and has the button", 'class="sch"' in n["page"] and '"fix": true' in n["page"] and "fixOpen" in n["page"])
    check("control: the old report called the empty slip MATCHED", dict(o["empty"]).get(52) == "matched", o["empty"])
    check("the new report asks for a look at it", dict(n["empty"]).get(52) == "check" and dict(n["empty"]).get(50) == "matched", n["empty"])
    check("control: the old day check offered to empty the second slip", "dupitem" in o["dc_dup"], o["dc_dup"])
    check("the day check sends a doubled slip to the desk", "dupitem" not in n["dc_dup"] and "/finance/slips/desk?day=" + DAY in n["dc_dup"], n["dc_dup"])
    check("a line twice on one slip: the day check as before", n["dc_dup2"] == o["dc_dup2"] and "dupitem" in n["dc_dup2"])
    check("the missing slip's Fix goes to the desk when it is named", "/finance/slips/desk?day=" in n["dc_miss"] and "/finance/slips/desk" not in o["dc_miss"], n["dc_miss"])
    check("a missing slip that is not named: as before", n["dc_miss3"] == o["dc_miss3"], n["dc_miss3"])
    for nm, c, w in n["R"]:
        check(nm, c, w)
    print("RESULT S1438 %d/%d" % tuple(N))
    return 0 if N[0] == N[1] else 1


if __name__ == "__main__":
    if sys.argv[1] == "--side":
        side(sys.argv[3], sys.argv[4], sys.argv[2] == "new")
        sys.exit(0)
    sys.exit(main())
