#!/usr/bin/env python3
"""walk_s1533.py -- S1533's walk on a made-up root: made-up punches, passwords and calls; no live file, no network. Needs flask.
  python3 walk_s1533.py <kit dir> <live portal code dir> [old]      'old' = the CONTROL: the files before this kit (must go RED)."""
import csv, datetime as dt, json, os, re, shutil, sys, tempfile, importlib
KIT, LIVE, OLD = sys.argv[1], sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "old"
R = tempfile.mkdtemp(prefix="s1533w_"); P = R + "/portal"; os.makedirs(P)
for f in os.listdir(LIVE):
    if f.endswith(".py") and "BACKUP" not in f: shutil.copy(LIVE + "/" + f, P)
if not OLD:
    for f in ("phone_desk.py", "portal.py", "home_frame.py", "calls_console.py"):
        if os.path.exists(KIT + "/" + f): shutil.copy(KIT + "/" + f, P)
E = os.environ
E.update(CLINIC_SSO_SECRET="walk-secret", CLINIC_USERS_FILE=P + "/clinic_users.json", PHONE_DESK_DB=P + "/phone_desk.db", SR_STAFF_MASTER=R + "/staff.csv", SR_PUNCH_CSV=R + "/punches.csv",
         SIGNIN_LOG_DB=P + "/signin.db", PRESENCE_SILENCE_STATE=R + "/silence.json", S1533_OFF=R + "/S1533", SR_DB_PATH=R + "/none.db", RING_PORTAL_DIR=P, TZ="Asia/Kolkata")
shutil.copy(LIVE + "/tile_grants.json", P); E["TILE_GRANTS_FILE"] = P + "/tile_grants.json"
sys.path.insert(0, P); sys.dont_write_bytecode = True
json.dump({"agents": {"9": {"name": "Reception Mobile", "user": "reception"}, "1": {"name": "Shivani A", "user": "shivani"}}}, open(P + "/ring_agents.json", "w"))
bad = []; n = 0
def ok(c, w):
    global n
    n += 1
    if not c: bad.append(w); print("   RED  " + w)
def run():
    import clinic_users as U
    U.DEFAULT_STORE = E["CLINIC_USERS_FILE"]
    st = {"epoch": 1, "roles": list(U.DEFAULT_ROLES), "users": {}}
    U.save_store(U.DEFAULT_STORE, st)
    for u, r in (("manoj", "doctor"), ("bhawna", "doctor"), ("shivani", "reception"), ("alisha", "reception"), ("shavez", "manager"), ("ranjit", "lab"), ("awdhesh", "staff"), ("amir", "staff")):
        r in U.load_store(U.DEFAULT_STORE)["roles"] or U.add_role(U.DEFAULT_STORE, r); U.add_user(U.DEFAULT_STORE, u, r, "pw-" + u + "-1")
    DAY = "2026-12-22"
    ids = {"Shivani Test": 1, "Alisha Test": 2, "Shavez Test": 3, "Ranjeet Test": 4, "Awdhesh Test": 5, "Amir Test": 6}
    mf = open(E["SR_STAFF_MASTER"], "w", newline=""); w = csv.writer(mf); w.writerow(["user_id", "name", "active", "wd_start", "wd_end", "sun_start", "sun_end"])
    for k, i in ids.items(): w.writerow([i, k, "Y", "08:00", "21:00", "08:00", "14:30"])
    mf.close()
    key = {k.split()[0].lower(): i for k, i in ids.items()}; key["ranjit"] = key["ranjeet"]
    def punch(rows, day=DAY):
        with open(E["SR_PUNCH_CSV"], "w", newline="") as fh:
            x = csv.writer(fh); x.writerow(["user_id", "datetime"])
            for lg, t in rows: x.writerow([key[lg], "%s %s:00" % (day, t)])
        os.utime(E["SR_PUNCH_CSV"], ns=(punch.k, punch.k)); punch.k += 10 ** 9
    punch.k = 10 ** 18; punch([])
    import portal as M
    M.app.config["TESTING"] = False
    T = lambda s, d=DAY: dt.datetime.strptime(d + " " + s, "%Y-%m-%d %H:%M")
    clock = [T("07:50")]
    B = "https://followup.dr-manoj.in"; H = {"Accept": "text/html"}
    def client(): return M.app.test_client()
    def signin(c, u): return c.post("/portal/login", data={"user": u, "password": "pw-" + u + "-1"}, base_url=B)
    def get(c, p, **k): return c.get(p, base_url=B, headers=H, **k)
    def who(c):
        t = c.get_cookie("clinic_sso", domain="followup.dr-manoj.in") or c.get_cookie("clinic_sso", domain="dr-manoj.in") or c.get_cookie("clinic_sso", domain=".dr-manoj.in")
        return (M.clinic_sso.verify_token(t.value, "walk-secret", current_epoch=1) or {}).get("user", "") if t and t.value else ""
    # ---- every other browser: nothing
    a = client(); ok(signin(a, "shivani").status_code == 302 and who(a) == "shivani", "an ordinary browser signs in as before")
    r = get(a, "/portal"); ok(r.status_code == 302 and r.headers["Location"].endswith("/finance/mine"), "an ordinary browser opens her own home")
    ok("s1533strip" not in get(a, "/portal?tiles=1").get_data(as_text=True), "no strip on an ordinary browser")
    r = get(client(), "/portal/phone"); ok(r.status_code == 302 and r.headers["Location"].endswith("/portal"), "/portal/phone sends an ordinary browser to the portal")
    import phone_desk as D
    D.now = lambda: clock[0]
    # ---- the owner's page
    o = client(); signin(o, "manoj")
    ok("Reception phone" in get(o, "/portal").get_data(as_text=True), "his tile is there")
    for u in ("bhawna", "shivani"):
        x = client(); signin(x, u)
        ok(x.get("/portal/phone/owner/api", base_url=B).status_code == 403, u + " may not read his page")
        ok("/portal/phone/owner" not in get(x, "/portal?tiles=1").get_data(as_text=True), u + " has no tile")
    def own(b): return o.post("/portal/phone/owner/api", json=b, headers={"X-Desk": "1"}, base_url=B)
    ok(o.post("/portal/phone/owner/api", json={"act": "code"}, base_url=B).status_code == 400, "a post without the page's own header is refused")
    code = own({"act": "code"}).get_json()["said"]; ok(re.fullmatch(r"\d{6}", code), "a six digit code")
    # ---- setting the phone up
    p = client()
    ok("clinic_desk" not in str(p.post("/portal/phone/setup", data={"c": "000000" if code != "000000" else "111111"}, base_url=B).headers), "a wrong code sets nothing up")
    signin(p, "manoj")
    ok(p.post("/portal/phone/setup", data={"c": code}, base_url=B).status_code == 302 and who(p) == "", "the right code: the phone is set up and the old sign-in is gone")
    ok("clinic_desk" not in str(client().post("/portal/phone/setup", data={"c": code}, base_url=B).headers), "a code works once")
    c2 = own({"act": "code"}).get_json()["said"]; q = client()
    for _ in range(5): q.post("/portal/phone/setup", data={"c": "x"}, base_url=B)
    ok("clinic_desk" not in str(q.post("/portal/phone/setup", data={"c": c2}, base_url=B).headers), "five wrong tries void the code")
    # ---- before anybody punches
    t = get(p, "/portal", follow_redirects=True).get_data(as_text=True)
    ok("Phone par kaun hai?" in t and "Abhi kisi ne punch nahi kiya" in t and "?p=" not in t, "nobody punched: no names")
    ok("?p=shivani" in get(p, "/portal/phone?who=1&all=1").get_data(as_text=True), "'machine band hai' shows the names")
    ok(get(p, "/portal/login").headers["Location"].endswith("/portal/phone"), "the login page on this phone is the phone's own")
    # ---- the punches
    def at(s): clock[0] = T(s)
    def lands(): r = get(p, "/portal", follow_redirects=False); return (get(p, r.headers["Location"].replace(B, "")).headers.get("Location", "") if r.status_code == 302 and "s1533=" in r.headers["Location"] else r.headers.get("Location", ""))
    day = [("ranjit", "08:00")]; punch(day); at("08:02"); L = lands()
    ok(who(p) == "ranjit" and L.endswith("/portal/console/staff"), "Ranjit first: his name, My Call Console alone (%s %s)" % (who(p), L))
    r = get(p, "/portal/console/staff"); ok(r.status_code != 403, "My Call Console opens for Ranjit on this phone")
    x = client(); signin(x, "ranjit"); ok(get(x, "/portal/console/staff").status_code == 403, "and not on his own mobile")
    day.append(("shivani", "08:10")); punch(day); at("08:11"); L = lands()
    ok(who(p) == "shivani" and L.endswith("/finance/mine"), "Shivani punches: Ranjit is out, her own home")
    def beat(a=1): return p.post("/portal/phone/api/beat", json={"a": a}, base_url=B).get_json()
    day.append(("shavez", "09:30")); punch(day); at("08:20"); beat(); at("08:35"); beat(); at("08:50"); beat(); at("09:05"); beat(); at("09:20"); beat(); at("09:31")
    ok(beat()["login"] == "shivani", "Shavez punches after her: still hers")
    t = get(p, "/portal?tiles=1").get_data(as_text=True); ok('id="s1533strip"' in t and 'data-who="shivani"' in t, "the strip with her name")
    # ---- idle, the PIN, the password
    at("09:52"); s = beat(); ok(s["mode"] == "pin" and s["login"] == "shivani", "21 minutes without use: asks her (%s)" % s)
    r = get(p, "/portal"); ok(r.headers["Location"].endswith("/portal/phone") and who(p) == "", "and she is signed out of the browser")
    t = get(p, "/portal/phone").get_data(as_text=True); ok("20 minute se phone band tha" in t and "Main Shivani nahi" in t, "the idle page")
    def opn(u, w): return p.post("/portal/phone/open", data={"p": u, "w": w}, base_url=B)
    ok("bad=1" in opn("shivani", "nope").headers["Location"] and who(p) == "", "a wrong word opens nothing")
    ok(opn("shivani", "pw-shivani-1").status_code == 302 and who(p) == "shivani", "the portal password opens it")
    ok(own({"act": "pin", "login": "shivani", "pin": "1234"}).status_code == 400 and own({"act": "pin", "login": "shivani", "pin": "77777"}).status_code == 400, "an easy PIN is refused")
    ok(own({"act": "pin", "login": "shivani", "pin": "4826"}).status_code == 200, "he sets her PIN")
    p.post("/portal/phone/lock", base_url=B); ok(who(p) == "" and "Phone par kaun hai?" in get(p, "/portal", follow_redirects=True).get_data(as_text=True), "Lock: the names")
    t = get(p, "/portal/phone").get_data(as_text=True); ok("?p=shavez" in t and "in 9:30" in t and "?p=alisha" not in t and "?p=awdhesh" not in t, "only who is in")
    ok("bad=1" in opn("alisha", "4826").headers["Location"], "her PIN opens nobody else")
    opn("shivani", "4826"); ok(who(p) == "shivani", "her PIN opens it")
    ok(client().post("/portal/login", data={"user": "shivani", "password": "4826"}, base_url=B).status_code == 200, "a PIN is no password on the portal's own door")
    ok(client().post("/portal/phone/open", data={"p": "shivani", "w": "4826"}, base_url=B).headers["Location"].endswith("/portal/login"), "a PIN opens no other browser")
    # ---- Awdhesh
    day.append(("awdhesh", "09:40")); punch(day); at("10:00"); p.post("/portal/phone/lock", base_url=B); opn("awdhesh", "pw-awdhesh-1")
    ok(who(p) == "awdhesh" and get(p, "/portal").status_code == 200, "Awdhesh: his own portal")
    ok(D.segments(DAY, T("10:05"))[-1][1] == "shivani", "the calls stay with Shivani")
    # ---- whose phone rings
    import ring_outcome as RO
    with M.app.test_request_context("/portal/console/staff", base_url=B, headers={"Cookie": "clinic_desk=" + p.get_cookie("clinic_desk", domain="followup.dr-manoj.in").value}):
        ok(RO.ivr_agent("shivani") == "Reception Mobile" and RO.ivr_agent("ranjit") == "Reception Mobile", "a call tapped on this phone rings this phone")
        ok(RO.ivr_agent("awdhesh") == "", "not for Awdhesh")
    with M.app.test_request_context("/portal/console/staff", base_url=B): ok(RO.ivr_agent("shivani") == "Shivani A" and RO.ivr_agent("ranjit") == "", "on her own mobile, her own")
    p.post("/portal/phone/lock", base_url=B); opn("shivani", "4826")
    p.post("/portal/push/subscribe", json={"subscription": {"endpoint": "https://x/1", "keys": {"p256dh": "a", "auth": "b"}}}, base_url=B)
    import ring_common as RC; ok(len(RC.subs_for("reception")) == 1 and not RC.subs_for("shivani"), "the ring pop-up stays the phone's own")
    # ---- the overlap, the punch-outs
    day.append(("alisha", "11:30")); punch(day); at("11:31"); s = beat(); ok(s["mode"] == "open" and s["login"] == "alisha" and who(p) == "shivani", "Alisha punches: the phone is hers; the page is told, the old entry can still be saved")
    lands(); ok(who(p) == "alisha", "and opens in her name")
    p.post("/portal/phone/lock", base_url=B); opn("shivani", "4826"); at("11:45"); ok(beat()["login"] == "shivani", "Shivani takes it in the overlap with her PIN")
    day.append(("shivani", "16:03")); punch(day); at("16:04"); s = beat(); ok(s["login"] == "alisha" and s["mode"] == "open", "Shivani punches out: Alisha's")
    day.append(("alisha", "20:30")); punch(day); at("20:31"); ok(beat()["login"] == "shavez", "Alisha out: Shavez till closing")
    day += [("shavez", "21:00"), ("ranjit", "21:00")]; punch(day); at("21:01"); ok(beat()["mode"] == "who", "everyone out: nobody")
    ok([x[1] for x in D.segments(DAY)] == ["ranjit", "shivani", "alisha", "shivani", "alisha", "shavez", "ranjit", None][:len(D.segments(DAY))] and D.segments(DAY)[-1][1] is None or [x[1] for x in D.segments(DAY)] == ["ranjit", "shivani", "alisha", "shivani", "alisha", "shavez", None], "the day's record")
    j = o.get("/portal/phone/owner/api", base_url=B).get_json(); ok(j["both"] == ["11:30", "16:03"] and j["rows"][0]["name"] == "Ranjit" and j["now"] is None, "his page: the day (%s)" % j["both"])
    # ---- leave days
    c = D.con(); c.execute("DELETE FROM sign"); c.execute("DELETE FROM session"); c.close()
    punch([("shivani", "08:00"), ("shavez", "09:30"), ("shivani", "16:00")]); ok([x[1] for x in D.segments(DAY)] == ["shivani", "shavez"], "Alisha on leave: Shivani, then Shavez")
    punch([("ranjit", "08:00"), ("shavez", "09:30"), ("alisha", "11:30")]); ok([x[1] for x in D.segments(DAY)] == ["ranjit", "shavez", "alisha"], "Shivani on leave: Ranjit, Shavez, Alisha")
    punch([("shivani", "08:00"), ("shivani", "08:01"), ("shivani", "08:30")]); ok(len(D.segments(DAY)) == 1, "double taps in the morning are no punch-out")
    # ---- 15:45
    punch([("shivani", "08:00")]); ok(not D.leaving("shivani", T("15:44")) and D.leaving("shivani", T("15:46")) and not D.leaving("alisha", T("15:46")), "the punch-out line from 15:45")
    punch([("shivani", "08:00"), ("shivani", "15:50")]); ok(not D.leaving("shivani", T("15:52")), "gone once she punched out")
    # ---- the machine not working
    punch([]); at("09:40"); t = get(p, "/portal", follow_redirects=True).get_data(as_text=True); ok("machine abhi nahi chal rahi" in t and "?p=alisha" in t, "no punch by 9:30: every name")
    opn("shavez", "pw-shavez-1"); ok(who(p) == "shavez" and D.segments(DAY)[-1][1] == "shavez", "sign in and start")
    punch([("shivani", "09:45")]); at("09:46"); ok(beat()["login"] == "shivani", "the punches are back: by itself")
    # ---- not allowed, wrong five times
    own({"act": "off", "login": "awdhesh"}); p.post("/portal/phone/lock", base_url=B); opn("awdhesh", "pw-awdhesh-1"); ok(who(p) == "", "stopped by him: cannot open it")
    for _ in range(5): r = opn("alisha", "bad")
    ok("wait=" in r.headers["Location"] and "wait=" in opn("alisha", "pw-alisha-1").headers["Location"] and who(p) == "", "five wrong: that name is paused")
    ok(opn("manoj", "pw-manoj-1").headers["Location"].endswith("who=1") and who(p) == "", "his own login never opens on this phone")
    get(p, "/portal/logout"); ok(get(p, "/portal/ring/list").headers.get("Location", "").startswith("/portal/phone?n="), "a locked phone opens no page, and remembers which")
    # ---- a call is under who had it
    c = D.con(); c.execute("UPDATE device SET set_at='2026-12-01 00:00:00'"); c.close()
    import calls_console as CC
    c = D.con(); c.execute("DELETE FROM sign"); c.close()
    punch([("shivani", "08:00"), ("alisha", "11:30"), ("ranjit", "07:30")]); ok(CC._desk_holder(T("10:00")) == "shivani" and CC._desk_holder(T("12:00")) == "alisha", "a call goes under who had the phone")
    ok(CC._desk_holder(dt.datetime(2026, 11, 30, 10, 0)) is None, "before the phone was set up: as it was")
    it = lambda t: {"kind": "in_ok", "t": T(t), "agent_h": "Reception", "ch": "", "phone": "", "direction": "In", "claimed": "", "mismatch": "", "jk": "", "sort": t, "answered": True, "ring": 3, "dur": 60, "sid": t, "id": t}
    pp = [{"calls": [it("07:45"), it("10:00"), it("12:00")], "phone": "", "name": "Made Up"}]
    try:
        cs = CC.staff_cards(pp, DAY, DAY, T("13:00"), E["SR_STAFF_MASTER"], E["SR_PUNCH_CSV"], agents={"reception": ["Reception Mobile"], "shivani": ["Shivani A"], "alisha": ["Alisha A"]}, reception="reception")
        ok({c["key"]: c["answered"] for c in cs} == {"ranjit": 1, "shivani": 1, "alisha": 1}, "his cards: 10:00 Shivani's, 12:00 (both in) Alisha's (%s)" % {c["key"]: c["answered"] for c in cs})
    except KeyError as ex: ok(False, "staff_cards needs %s" % ex)
    # ---- S1535: the recording test
    import io
    ok(get(client(), "/portal/phone/test").status_code == 302 and client().post("/portal/phone/test/api", json={}, base_url=B).status_code == 403, "the test is the phone's alone")
    ok("Choose the recordings folder" in get(p, "/portal/phone/test").get_data(as_text=True), "the test page opens on the phone, locked or not")
    blob0 = b"\0\0\0\x18ftypM4A " + b"madeupaudio" * 20000
    r = p.post("/portal/phone/test/api?f=1", data=io.BytesIO(blob0), content_type="application/octet-stream", base_url=B).get_json(); ok(r["bytes"] == len(blob0) and r["audio"], "a file arrives whole (%s)" % r)
    for i in range(40): p.post("/portal/phone/test/api", json={"step": "x%d" % i}, base_url=B)
    rows = o.get("/portal/phone/test/read", base_url=B).get_json()["rows"]; ok(len(rows) == 30 and rows[-1]["step"] == "x39", "the notes are kept for him, thirty at most")
    x = client(); signin(x, "shivani"); ok(x.get("/portal/phone/test/read", base_url=B).status_code == 403, "and for nobody else")
    ok(b"madeupaudio" not in open(E["PHONE_DESK_DB"], "rb").read(), "the recording is not kept")
    # ---- the switch, and taking the phone away
    open(E["S1533_OFF"], "w").close(); ok(get(p, "/portal/login").status_code == 200 and CC._desk_holder(T("10:00")) is None, "switched off: an ordinary browser"); os.remove(E["S1533_OFF"])
    own({"act": "remove"}); ok(get(p, "/portal/login").status_code == 200, "removed: an ordinary browser")
    blob = open(E["PHONE_DESK_DB"], "rb").read(); ok(b"4826" not in blob, "no PIN in clear in the store")
try: run()
except Exception as ex:
    import traceback; traceback.print_exc(limit=3); bad.append("stopped: %r" % (ex,))
finally: shutil.rmtree(R, ignore_errors=True)
print("WALK %s: %d checks, %d red" % ("GREEN" if not bad else "RED", n, len(bad))); sys.exit(1 if bad else 0)
