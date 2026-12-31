#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1772.py -- S1772_OT_STORE_FLOW: the real scan app on a made-up root (nothing of the box's data is opened, nothing leaves the machine).
  --live DIR  the app as it is on the box     --files DIR  the kit's files laid over a copy of it (absent = the control)
Proves: with ots.flow off the team's pages are byte for byte today's and the owner has the new ones; on, the team has them too; every Save
(a thing, a shelf all correct, used in a case, stock came) lands in the store's own tables, whole or not at all, and once; the old pages
stand behind ?old=1 / ?all=1; the parent's counts door and the other pages as before.
  --serve PORT  the same made-up app on 127.0.0.1 for the browser walk."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, json


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES, PROBE = opt("--live", "/root/assetapp"), opt("--files"), opt("--probe")
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
KIT = ("asset_register.py", "ot_flow.py")
URLS = ("/intake", "/intake?lane=pharmacy", "/intake?lane=pharmacy&vendor=Walk%20Medicos&bill_no=W-17&amount=120&rescan_of=B-0001", "/intake?lane=owner_expense",
        "/intake?from=/scanapp/bills", "/intake?old=1", "/intake?lane=other_doc&bill_month=2020-01", "/intake?lane=clinic&new=1&open=1", "/intake?new=1", "/intake?lane=pharmacy&new=1", "/intake?lane=clinic&old=1")
MINE = ("scan.v3_me", "scan.v3", "scan.v3_auto", "scan.v3_old_link", "scan.v3_shavez", "scan.v3_sanj")
WHO = {"shavez": "shavez|manager|1", "alisha": "alisha|manager|1", "manoj": "manoj|doctor|1", "shivani": "shivani|staff|1", "nobody": "", "forged": "shavez|manager|9"}


def build(files):
    """the made-up root; returns (module, work dir)"""
    w = tempfile.mkdtemp(prefix="walk_s1772_"); app = os.path.join(w, "app")
    for d in ("app", "app/static", "uploads", "key", "shared", "portal"):
        os.makedirs(os.path.join(w, d))
    for f in os.listdir(LIVE):
        p = os.path.join(LIVE, f)
        if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
            shutil.copy2(p, os.path.join(app, f))
    for f in KIT:
        if files and os.path.exists(os.path.join(files, f)):
            shutil.copy(os.path.join(files, f), os.path.join(app, f))
    lib = os.path.join(LIVE, "static", "opencv.js")
    if os.path.exists(lib):
        os.symlink(os.path.abspath(lib), os.path.join(app, "static", "opencv.js"))
    for f in os.listdir(LIVE_SH):
        if re.fullmatch(r"[A-Za-z0-9_]+\.py", f):
            shutil.copy2(os.path.join(LIVE_SH, f), os.path.join(w, "shared", f))
    open(os.path.join(w, "key", "k"), "w").write("made-up\n")
    open(os.path.join(w, "portal", "clinic_sso.py"), "w").write('COOKIE_NAME = "clinic_sso"\ndef verify_token(tok, secret, current_epoch=None):\n    u, r, e = tok.split("|")\n    return {"user": u, "role": r} if int(e) == int(current_epoch) else None\n')
    open(os.path.join(w, "portal", "portal_config.py"), "w").write('CLINIC_SSO_SECRET = "made-up"\n'); open(os.path.join(w, "portal", "clinic_users.json"), "w").write('{"epoch": 1}\n')
    no = lambda n: os.path.join(w, "none", n)                          # noqa: E731
    os.environ.update(ASSETS_DB=os.path.join(w, "assets.db"), ASSETS_UPLOADS=os.path.join(w, "uploads"), SHARED_LIB_DIR=os.path.join(w, "shared"),
                      SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(w, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", SARVAM_API_KEY="",
                      CLINIC_PORTAL_DIR=os.path.join(w, "portal"), FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=no("s"), READER_WATCH_STATE=no("r"),
                      READER_WATCH_STUB=no("rl"), READER_WATCH_ALL_OFF=no("off"), FINANCE_DB_FOR_STOCK=no("f"), FINANCE_DB_FOR_SCANS=no("f2"),
                      SPINE_DB_FOR_SCANS=no("n3"), OTHERDOC_ALL_OFF=no("AO"), OTS_LIBRARY_DB=no("lib"), OTS_FINANCE_DB=no("f"), LAB_DB_FOR_STK=no("lab"))
    os.chdir(app)
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path = [app] + [p for p in sys.path if os.path.abspath(p or ".") != here]
    import urllib.request as ur                                        # nothing leaves the machine
    def _no(*a, **k): raise OSError("walk: no network")
    ur.urlopen = _no
    import asset_register as A                                         # noqa: E402
    con = sqlite3.connect(os.path.join(w, "assets.db"))
    con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('scan.lanes5','on')"); con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('scan.cv','on')")
    con.commit(); con.close()
    return A, w


def put(w, **kv):
    con = sqlite3.connect(os.path.join(w, "assets.db"))
    for k in MINE:
        con.execute("DELETE FROM settings WHERE key=?", (k,))
    for k, v in kv.items():
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k.replace("__", "."), v))
    con.commit(); con.close()


OTU = ("/ot/store", "/ot/store/find", "/ot/store/find?place=rack", "/ot/store/in", "/ot/store/use", "/ot/store/kits", "/ot/store/kits/1", "/ot/store/count", "/ot/store/count?step=2",
       "/ot/store/dth", "/ot/store/admin/dth", "/ot/store/api/summary", "/ot/store/api/counts", "/ot/store/admin", "/ot/store/admin/library", "/ot/store/admin/kits", "/ot/drums", "/intake")
NEW = ("/ot/store", "/ot/store/in", "/ot/store/use", "/ot/store/place?p=main", "/ot/store/place?p=rack&c=M-M", "/ot/store/place?p=sbox", "/ot/store/place?p=box", "/ot/store/thing/1",
       "/ot/store/thing/new?name=Walk%20Item&at=rack:L-T", "/ot/store/kits", "/ot/store/kits/1")


def sset(w, **kv):
    con = sqlite3.connect(os.path.join(w, "assets.db"), timeout=20)
    for k, v in kv.items():
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k.replace("__", "."), v))
    con.commit(); con.close()


def stock(w):
    """the made-up shelves"""
    con = sqlite3.connect(os.path.join(w, "assets.db"), timeout=20)
    for n, (p, c) in enumerate([("main", "L-T"), ("main", "M-M"), ("main", "M-M"), ("main", "M-M"), ("main", "R-L")]):
        con.execute("UPDATE ots_item SET place=?, cell=? WHERE id=?", (p, c, n + 1))
    con.execute("UPDATE ots_item SET place='sbox', cell=NULL WHERE cat='टाँके'"); con.execute("UPDATE ots_kit SET ready=1")
    con.commit(); con.close()


if opt("--serve") or PROBE:
    A, w = build(FILES)
    sset(w, ots__on="on", ots__count1="on", otd__on="on", ots__case="on"); stock(w)
    con = sqlite3.connect(os.path.join(w, "assets.db")); con.execute("INSERT INTO ots_people(username, display, active) VALUES('awd2','Awd',1)"); con.commit(); con.close()
    WHO["awd2"] = "awd2|staff|1"
if opt("--serve"):
    sset(w, ots__flow=opt("--flow", "on"))
    print("ROOT " + w, flush=True); A.app.run("127.0.0.1", int(opt("--serve")), threaded=True); sys.exit(0)
if PROBE:
    import datetime as _dt, io
    A._now_ist = lambda: "2026-12-31 16:00:00"; sys.modules["ot_store"].TODAY = _dt.date(2026, 12, 31)
    out = {}
    def cl(who):
        c = A.app.test_client()
        if WHO[who]: c.set_cookie("clinic_sso", WHO[who])
        return c
    def get(who, u):
        r = cl(who).get(u); return [r.status_code, r.get_data(as_text=True), r.headers.get("Location") or ""]
    def q(sql, *a):
        con = sqlite3.connect(os.path.join(w, "assets.db"), timeout=20); x = con.execute(sql, a).fetchall(); con.close(); return x
    def post(who, u, b):
        r = cl(who).post(u, json=b); return [r.status_code, r.get_json(silent=True)]
    sset(w, ots__flow="off")
    for who in ("manoj", "shavez", "awd2", "shivani", "nobody"):
        for u in OTU: out["off|%s|%s" % (who, u)] = get(who, u)
    out["off_doors"] = [post("shavez", u, {})[0] for u in ("/ot/store/thing/save", "/ot/store/place/ok", "/ot/store/used/save")] + [get("shavez", "/ot/store/place?p=main")[0]]
    for u in ("/ot/store?old=1", "/ot/store/use?old=1", "/ot/store/in?old=1", "/ot/store/find?old=1", "/ot/store/admin?all=1"): out["old|" + u] = get("manoj", u)
    if FILES:
        for u in NEW: out["mine|" + u] = get("manoj", u)
        out["yours"] = get("manoj", "/ot/store/admin")
        sset(w, ots__flow="on")
        for who in ("shavez", "awd2", "shivani"):
            for u in NEW: out["on|%s|%s" % (who, u)] = get(who, u)
        out["on_admin"] = get("shavez", "/ot/store/admin")[0]; out["on_find"] = get("shavez", "/ot/store/find?place=rack")[2]; out["on_dth"] = get("awd2", "/ot/store/dth")[2]
        S = lambda b, who="shavez": post(who, "/ot/store/thing/save", b)                                      # noqa: E731
        row = lambda i: q("SELECT qty, expiry, place, cell, counted_at FROM ots_item WHERE id=?", i)[0]         # noqa: E731
        lots = lambda i: q("SELECT qty, expiry FROM ots_lot WHERE item_id=? ORDER BY expiry IS NULL, expiry", i)  # noqa: E731
        out["t1"] = [S({"id": 1, "q": "9", "exp": "03/27", "shelf": "rack:M-M"}), row(1), lots(1)]
        out["t2"] = [S({"id": 1, "lots": [{"q": "4", "e": "05/28"}, {"q": "3", "e": "02/27"}], "shelf": "rack:M-M"}), row(1), lots(1)]
        out["t3"] = [S({"id": 1, "q": "7", "exp": "", "shelf": "rack:M-M"}), row(1), lots(1)]
        sut = q("SELECT id FROM ots_item WHERE cat='टाँके' ORDER BY id")[0][0]
        out["t4"] = [S({"id": sut, "q": "5", "exp": "", "shelf": "main:L-T"}), row(sut)]; out["t4b"] = [S({"id": sut, "q": "6", "exp": "", "shelf": "main:L-T"}), row(sut)]
        out["t5"] = [S({"name": "Walk new thing", "q": "3", "exp": "08/28", "shelf": "rack:L-T"}), q("SELECT qty, expiry, place, cell, cat FROM ots_item WHERE name='Walk new thing'")]
        n0 = q("SELECT COUNT(*) FROM ots_item")[0][0]
        out["t6"] = [S({"id": 1, "q": "7", "exp": "13/27"})[0], S({"id": 1, "q": "x"})[0], S({"id": 1, "q": "1", "shelf": "rack:Z-Z"})[0], S({"name": "", "q": "1"})[0], S({"name": "Half", "q": "1", "exp": "99/99"})[0], q("SELECT COUNT(*) FROM ots_item")[0][0] - n0]
        imp = q("SELECT id FROM ots_item WHERE cat='इम्प्लांट और K-wire' ORDER BY id")[0][0]; out["t7"] = [S({"id": imp, "q": "1"})[0], get("shavez", "/ot/store/thing/%d" % imp)]
        out["t8"] = S({"id": 1, "q": "1"}, "shivani")[0]
        con = sqlite3.connect(os.path.join(w, "assets.db")); con.execute("UPDATE ots_item SET counted_at='2026-12-01 10:00' WHERE cell='M-M' AND place='main'"); con.execute("UPDATE ots_item SET qty=NULL, counted_at=NULL WHERE id=4"); con.commit(); con.close()
        m0 = q("SELECT COUNT(*) FROM ots_move")[0][0]
        out["ok"] = [post("awd2", "/ot/store/place/ok", {"p": "main", "c": "M-M"}), row(2), row(4), q("SELECT COUNT(*) FROM ots_move")[0][0] - m0, post("awd2", "/ot/store/place/ok", {"p": "main", "c": "Z"})[0], get("awd2", "/ot/store/place?p=main&c=M-M")[1]]
        U = lambda b: post("awd2", "/ot/store/used/save", b)                                                   # noqa: E731
        b = {"t": "tokentoken01", "name": " Walk  Patient ", "kits": [2], "lines": [{"id": 2, "q": 2}, {"id": 4, "q": 1}, {"id": 3, "q": 1, "dth": 1}, {"id": None, "name": "Bone wax walk", "q": 2, "dth": 1}]}
        q2, q3 = row(2)[0], row(3)[0]
        out["u1"] = [U(b), row(2)[0] - q2, row(3)[0] - q3, row(4)[0], q("SELECT ready FROM ots_kit WHERE id=2")[0][0], q("SELECT act, name, ctype, clinic_id FROM ots_case ORDER BY id"), q("SELECT name, qty, state FROM ots_borrow ORDER BY id"), q("SELECT kind, delta, qty_after, ref FROM ots_move WHERE kind='out' ORDER BY id")]
        out["u2"] = [U(b), q("SELECT COUNT(*) FROM ots_case")[0][0], row(2)[0] - q2]
        c0 = [q("SELECT COUNT(*) FROM ots_case")[0][0], row(2)[0]]
        out["u3"] = [U({"t": "tokentoken02", "name": "X", "kits": [1, 2], "lines": [{"id": 2, "q": 1}]}), U({"t": "tokentoken03", "name": "", "lines": [{"id": 2, "q": 1}]})[0], U({"t": "tokentoken04", "name": "X"})[0], [q("SELECT COUNT(*) FROM ots_case")[0][0], row(2)[0]] == c0, q("SELECT ready FROM ots_kit WHERE id=1")[0][0]]
        def came(tok, lines, photo=None):
            d = {"t": tok, "lines": json.dumps(lines)}
            if photo is not None: d["photo"] = (io.BytesIO(photo), "p.jpg")
            r = cl("shavez").post("/ot/store/came/save", data=d, content_type="multipart/form-data"); return [r.status_code, r.get_json(silent=True)]
        con = sqlite3.connect(os.path.join(w, "assets.db")); con.execute("UPDATE ots_item SET qty=3, expiry='2027-10' WHERE id=3"); con.execute("UPDATE ots_item SET qty=0, expiry='2026-02' WHERE id=5"); con.execute("DELETE FROM ots_lot WHERE item_id IN (3,5)"); con.commit(); con.close()
        L = [{"id": 3, "q": "10", "exp": "08/28", "shelf": "main:R-T"}, {"id": 5, "q": "4", "exp": "", "shelf": ""}, {"id": None, "name": "Walk suture", "q": "6", "exp": "01/29", "shelf": "sbox:"}]
        JP = b"\xff\xd8\xff" + b"0" * 60
        out["c1"] = [came("tokencame01", L, JP), row(3), lots(3), row(5), q("SELECT qty, expiry, place, cell, cat FROM ots_item WHERE name='Walk suture'"), q("SELECT lines_n, photo IS NOT NULL FROM ots_receipt"), came("tokencame01", L, JP)[0], row(3)[0], q("SELECT COUNT(*) FROM ots_receipt")[0][0]]
        r0 = q("SELECT COUNT(*) FROM ots_receipt")[0][0]
        out["c2"] = [came("tokencame02", [{"id": 3, "q": "0"}])[0], came("tokencame03", [{"id": 3, "q": "2", "exp": "44/28"}])[0], came("tokencame04", [{"name": "Never made", "q": "2"}, {"id": 3, "q": ""}])[0], came("tokencame05", [{"id": 3, "q": "1"}], b"not a photo")[0], q("SELECT COUNT(*) FROM ots_receipt")[0][0] - r0, q("SELECT COUNT(*) FROM ots_item WHERE name='Never made'")[0][0], row(3)[0]]
        kq = q("SELECT ready FROM ots_kit WHERE id=2")[0][0]; c9 = cl("awd2"); r = c9.post("/ot/store/kits/2/make"); h1, h2 = c9.get("/ot/store/kits").get_data(as_text=True), c9.get("/ot/store/kits").get_data(as_text=True)
        out["kit"] = [r.status_code, q("SELECT ready FROM ots_kit WHERE id=2")[0][0] - kq, "Kit बन गई" in h1, "Kit बन गई" in h2]
        out["yours2"] = get("manoj", "/ot/store/admin"); out["dthadm"] = get("shavez", "/ot/store/admin/dth"); out["full"] = get("manoj", "/ot/store/admin?all=1")
        r = cl("manoj").post("/ot/store/admin/item", data={"act": "edit", "iid": "2", "name": "Walk renamed", "minq": "99"}); out["edit"] = [r.status_code, r.headers.get("Location")]
        out["low"] = get("manoj", "/ot/store/admin")[1]; out["home2"] = get("shavez", "/ot/store")[1]; out["home3"] = get("awd2", "/ot/store")[1]
        out["counts"] = get("manoj", "/ot/store/api/counts")[0]
        r = cl("awd2").post("/ot/store/use", data={"lines": json.dumps([{"id": 1, "q": 1}]), "note": "old form"}); out["oldpost"] = [r.status_code, row(1)[0]]
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)

R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:400]) if extra and not cond else ""))


def run(files):
    p = tempfile.mktemp(prefix="s1772_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", p] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(p)); os.remove(p); return d, r.stdout.decode(errors="replace")
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}, ""


(old, _l0), (new, log) = run(None), run(FILES)
g = lambda k, d=None: new.get(k) if new.get(k) is not None else (d if d is not None else [0, "", ""])          # noqa: E731
MINE_NEW = {"/ot/store", "/ot/store/find", "/ot/store/find?place=rack", "/ot/store/in", "/ot/store/use", "/ot/store/dth", "/ot/store/admin", "/ot/store/kits", "/ot/store/kits/1"}
P = [k for k in old if k.startswith("off|") and not (k.startswith("off|manoj|") and k[10:] in MINE_NEW)]
bad = [k for k in P if new.get(k) != old[k]]
ok(len(P) == 81 and not bad and old["off|shavez|/ot/store"][0] == 200 and old["off|awd2|/ot/store"][0] == 200 and old["off|shivani|/ot/store"][0] == 403, "the switch off: %d pages of 5 logins byte for byte today's" % len(P), (len(P), bad[:4]))
ok(g("off_doors") == [403, 403, 403, 302], "the switch off: the new doors are shut to the team", g("off_doors"))
o = [u for u in ("/ot/store?old=1", "/ot/store/use?old=1", "/ot/store/in?old=1", "/ot/store/find?old=1") if g("old|" + u) != old.get("old|" + u)]
ok(not o and "o2store" in g("old|/ot/store/admin?all=1")[1], "the old pages stand behind ?old=1, his full page behind ?all=1", o)
ok(all(g("mine|" + u)[0] == 200 and "class=\"pg" in g("mine|" + u)[1] for u in NEW) and "To order" in g("yours")[1], "the owner has the new screens with the switch off", [u for u in NEW if g("mine|" + u)[0] != 200])
ok(all(g("on|%s|%s" % (x, u))[0] == 200 and "class=\"pg" in g("on|%s|%s" % (x, u))[1] for x in ("shavez", "awd2") for u in NEW) and all(g("on|shivani|" + u)[0] == 403 for u in NEW), "the switch on: Shavez and a listed login have them, another login is refused")
ok(g("on_admin", 0) == 403 and "/ot/store/place?p=rack" in str(g("on_find")) and str(g("on_dth")).endswith("/ot/store/use"), "his page stays his; the old finder and DTH addresses lead into the new ones", (g("on_admin"), g("on_find"), g("on_dth")))
t = lambda k: new.get(k) or [[0, {}], [], [], [], [], [], [], [], []]                                          # noqa: E731
ok(t("t1")[0][0] == 200 and t("t1")[1][:4] == [9, "2027-03", "rack", "M-M"] and t("t1")[2] == [[9, "2027-03"]], "a thing: count, expiry and place in one Save", t("t1"))
ok(t("t2")[1][:4] == [7, "2027-02", "rack", "M-M"] and t("t2")[2] == [[3, "2027-02"], [4, "2028-05"]], "a split by expiry: the total, the nearest expiry, the split kept", t("t2"))
ok(t("t3")[1][:2] == [7, None] and t("t3")[2] == [[7, None]], "an emptied expiry is emptied", t("t3"))
ok(t("t4")[1][:4] == [5, None, "main", "L-T"] and t("t4b")[1][:4] == [6, None, "main", "L-T"], "a suture kept elsewhere stays where he says, count after count", (t("t4"), t("t4b")))
ok(t("t5")[0][0] == 200 and len(t("t5")[1]) == 1 and t("t5")[1][0][:4] == [3, "2028-08", "rack", "L-T"], "a new thing found on a shelf", t("t5"))
ok(g("t6") == [400, 400, 400, 400, 400, 0], "a wrong expiry, count, place or an empty name is refused and leaves nothing", g("t6"))
ok(t("t7")[0] == 400 and "id=save" not in str(t("t7")[1]) and g("t8", 0) == 403, "implants are not counted here; a login not on the list is refused", (t("t7")[0], g("t8")))
k = t("ok"); ok(k[0][0] == 200 and k[0][1].get("n") == 2 and k[0][1].get("left") == 1 and (k[1] or [0] * 5)[4] == "2026-12-31 16:00:00" and (k[2] or [1])[0] is None and k[3] == 0 and k[4] == 400 and '"ok": {"M-M": 1}' in str(k[5]), "all correct here: counted today, no change row, an uncounted line stays uncounted", k[:5])
u = t("u1"); ok(u[0][0] == 200 and u[1] == -2 and u[2] == 0 and u[3] is None and u[4] == 0, "used: the store's lines go down, the kit is given, a DTH line leaves our count, an uncounted line stays '?'", u[:5])
ok(u[5] == [["kit", "Walk Patient", "—", None], ["used", "Walk Patient", "—", None], ["dth", "Walk Patient", "—", None]] and u[6] and [x[1:] for x in u[6]] == [[1, "open"], [2, "open"]] and u[6][1][0] == "Bone wax walk" and [x[1:3] for x in u[7]][-1:] is not None and sorted(x[1] for x in u[7]) == [-2, -1], "the case, the borrow list and the change log carry it", u[5:])
ok(t("u2")[0][0] == 200 and t("u2")[1] == 3 and t("u2")[2] == -2, "the same Save twice is written once", t("u2"))
v = t("u3"); ok(v[0][0] == 400 and v[1] == 400 and v[2] == 400 and v[3] is True and v[4] == 1, "a kit not ready stops the whole Save, nothing half written", v)
c = t("c1"); ok(c[0][0] == 200 and c[1][:4] == [13, "2027-10", "main", "R-T"] and c[2] == [[3, "2027-10"], [10, "2028-08"]], "stock came: the count up, both expiries kept apart, the place", c[:3])
ok(c[3][:3] == [4, None, "main"] and c[4] == [[6, "2029-01", "sbox", None, "टाँके"]] and c[5] == [[3, 1]], "an old expiry goes with the finished stock; a new suture in its box; the photo on the paper", c[3:6])
ok(c[6] == 200 and c[7] == 13 and c[8] == 1, "the same paper saved twice is written once", c[6:])
ok(g("c2") == [400, 400, 400, 400, 0, 0, 13], "a wrong line refuses the whole paper; nothing left behind", g("c2"))
y = g("yours2")[1]; ok("Expired: take out" in y and "Not counted" in y and "No place yet" in y and "All " in y and "to settle" in y, "his page: the four lists, the DTH line")
ok(g("kit") == [302, 1, True, False], "a kit made from the new page: one more ready, said once", g("kit"))
ok("Walk Patient" in g("dthadm")[1] and "o2store" in g("full")[1] and "URLSearchParams" in g("full")[1], "the DTH record and his full page open")
ok(g("edit")[0] == 302 and str(g("edit")[1]).endswith("/ot/store/admin?all=1") and "Walk renamed" in str(g("low")) and "left, keep 99" in str(g("low")), "an edit on the full page returns to it; a minimum shows under To order", g("edit"))
ok("DTH फ़ार्मेसी का हिसाब" in str(g("home2")) and "DTH फ़ार्मेसी का हिसाब" not in str(g("home3")), "the DTH account line for Shavez, not for the others")
ok(g("counts", 0) == (old.get("off|manoj|/ot/store/api/counts") or [0])[0] and g("oldpost")[0] == 302 and g("oldpost")[1] == 6, "the parent's counts door answers; an old form still open on a phone still saves", (g("counts"), g("oldpost")))
ok("S1772" not in log and "Traceback" not in log, "nothing in the log", log[-400:])
print("FAILS %d of %d" % (R.count(False), len(R)))
