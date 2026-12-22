#!/usr/bin/env python3
"""walk_s1533.py -- S1533's walk on a made-up root: made-up punches, passwords and calls; no live file, no network. Needs flask.
  python3 walk_s1533.py <kit dir> <live portal code dir> [old]      'old' = the CONTROL: the files before this kit (must go RED)."""
import csv, datetime as dt, json, os, re, shutil, sys, tempfile, importlib
KIT, LIVE, OLD = sys.argv[1], sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "old"
R = tempfile.mkdtemp(prefix="s1533w_"); P = R + "/portal"; os.makedirs(P)
for f in os.listdir(LIVE):
    if f.endswith(".py") and "BACKUP" not in f: shutil.copy(LIVE + "/" + f, P)
if not OLD:
    for f in ("phone_rec.py", "phone_alert.py"):
        if os.path.exists(KIT + "/" + f): shutil.copy(KIT + "/" + f, P)
E = os.environ
E.update(CLINIC_SSO_SECRET="walk-secret", CLINIC_USERS_FILE=P + "/clinic_users.json", PHONE_DESK_DB=P + "/phone_desk.db", PHONE_REC_DB=P + "/phone_rec.db", PHONE_REC_DIR=P + "/recs", S1536_OFF=R + "/S1536", CC_CONSOLE_DB=R + "/cons.db", FINANCE_DB=R + "/fin.db", CALLS_FRESH_DB=R + "/no3", PORTAL_CALL_RULES_DB=R + "/rules.db", SR_STAFF_MASTER=R + "/staff.csv", SR_PUNCH_CSV=R + "/punches.csv",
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
    # ---- S1536: the calls outside MyOperator
    import phone_rec as Q, struct, hashlib, sqlite3
    from urllib.parse import quote
    Q.now = lambda: clock[0]; at("12:30")
    c = Q.con(); c.execute("UPDATE kv SET v='2026-12-22 00:00:00' WHERE k='start'"); c.close()
    def m4a(secs, n=3000): return b"\0\0\0\x18ftypM4A \0\0\0\0" + b"soundsound" * n + b"moov\0\0\0lmvhd" + struct.pack(">IIIII", 0, 0, 0, 1000, secs * 1000)
    K = lambda f: hashlib.sha256(f.encode()).hexdigest()
    def put(f, b, cl=None, **h):
        H2 = {"X-Name": quote(f), "X-Size": str(len(b))}; H2.update(h)
        return (cl or p).post("/portal/phone/rec/put?k=" + K(f), data=b, headers=H2, content_type="application/octet-stream", base_url=B)
    NUM = "+91" + "9" + "0" * 8 + "1"
    F = lambda who, t: "Call recording %s_261222_%s00.m4a" % (who, t.replace(":", ""))
    ok(put(F("Made Up", "10:00"), m4a(65), client()).status_code == 403, "only the reception phone may send")
    x = client(); signin(x, "shivani"); ok(x.get("/portal/phone/rec/day", base_url=B).status_code == 403 and x.get("/portal/phone/rec/a/" + "0" * 64, base_url=B).status_code == 403, "only he may read or listen")
    W = p.get("/portal/phone/rec/want", base_url=B).get_json(); ok(W["on"] and W["since"] == "261222000000" and W["have"] == [], "what the phone is asked for (%s)" % W["since"])
    ok(client().get("/portal/phone/rec/want", base_url=B).get_json() == {"on": False}, "another browser is asked for nothing")
    b1 = m4a(65); ok(put(F("Made Up", "10:00"), b1).get_json()["ok"] and put(F("Made Up", "10:00"), b1).get_json().get("had"), "a recording is taken once")
    ok(open(Q.path_of(K(F("Made Up", "10:00"))), "rb").read() == b1 and oct(os.stat(Q.path_of(K(F("Made Up", "10:00")))).st_mode)[-3:] == "600", "whole, and closed to others")
    ok(put(F("Made Up", "10:05"), b1, **{"X-Size": "5"}).status_code == 400 and put(F("Made Up", "10:05"), b"not audio" * 9).status_code == 400 and not [f for f in os.listdir(Q.REC_DIR) if "part" in f], "a broken one is refused and leaves nothing")
    ok(put("Call recording Made Up_261221_100000.m4a", b1).status_code == 400 and put("notes.m4a", b1).status_code == 400 and put(F("Made Up", "18:00"), b1).status_code == 400, "not yesterday's, not a stray file, not tomorrow's")
    for w_ in ("Dr Manoj", "Bhawna Mam", "Manoj Agarwal Sir", "Dr Sahab"): ok(put(F(w_, "10:10"), b1).get_json().get("left"), "left alone: " + w_)
    ok(not put(F("Manoj Bhati", "10:20"), m4a(12)).get_json().get("left"), "Manoj Bhati is not him")
    put(F(NUM, "11:45"), m4a(200)); put(F("Quiet", "11:50"), m4a(2)); put(F("Angry One", "12:10"), m4a(40))
    p.post("/portal/phone/rec/note", json={"seen": 1, "left": [["a" * 64, "261222093000"]], "looks": ["Dr Manoj", "Manoj Kumar"]}, base_url=B)
    # the work, with made-up engines
    said = {K(F("Made Up", "10:00")): "haan ji dawai", K(F("Manoj Bhati", "10:20")): "", K(F(NUM, "11:45")): "order bhej dijiye", K(F("Angry One", "12:10")): "bahut der lagti hai"}
    heard = []; pushed = []
    def hear(items): heard.append(sorted(items)); return {k: said.get(k) for k in items}
    def judge(t, s):
        if "order" in t and not judge.n: judge.n = 1; raise RuntimeError("busy")
        return 'x {"kind": "%s", "summary": "S.", "result": "", "call_back": false, "complaint": %s, "complaint_note": "Long wait"} y' % ("supplier" if "order" in t else "Nonsense" if "dawai" in t else "patient", "true" if "lagti" in t else "false")
    judge.n = 0
    pu = lambda u, m: (pushed.append((u, m["title"], m["body"])), (1, 0))[1]
    r1 = Q.work(lambda: (hear, judge), pu, T("12:31")); r2 = Q.work(lambda: (hear, judge), pu, T("12:34"))
    ok(len(heard[0]) == 4 and len(heard) == 1 and r1["read"] == 2 and r2["read"] == 1, "each is written out once; a reading that failed is tried again (%s %s)" % (r1, r2))
    ok([x_[1] for x_ in pushed] == ["Complaint on the reception phone"], "the complaint is told once")
    Q.work(lambda: (hear, judge), pu, T("21:01")); Q.work(lambda: (hear, judge), pu, T("21:04")); ok(len(pushed) == 2 and pushed[1][2].startswith("5 calls outside MyOperator, 1 with a complaint"), "the day once at 21:00 (%s)" % (pushed[-1][2]))
    D.punches; punch([("shivani", "08:00"), ("alisha", "11:30")]); c = D.con(); c.execute("DELETE FROM sign"); c.close()
    J = o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json(); by = {r_["who"]: r_ for r_ in J["rows"]}
    ok(by["Made Up"]["by"] == "Shivani" and by["Angry One"]["by"] == "Alisha" and by["Made Up"]["secs"] == 65 and by["Quiet"]["st"] == "short" and by["Made Up"]["kind"] == "Not clear" and by["Angry One"]["ai"]["complaint"], "his page: who had the phone, the length, the reading")
    ok(J["n"] == 5 and J["left"] >= 2 and J["seen"] and [n_["mode"] for n_ in J["names"]] == ["looks", "looks"], "the counts and the names that look like his (%s)" % J["left"])
    ok(o.get("/portal/phone/rec/a/" + K(F("Made Up", "10:00")), base_url=B, headers={"Range": "bytes=0-9"}).status_code == 206, "he can listen")
    def own2(b): return o.post("/portal/phone/rec/day?d=" + DAY, json=b, headers={"X-Desk": "1"}, base_url=B)
    ok(o.post("/portal/phone/rec/day", json={"act": "tell_day"}, base_url=B).status_code == 400, "a post without the page's header is refused")
    ok(own2({"act": "check", "norm": "manoj kumar"}).status_code == 200 and not put(F("Manoj Kumar", "10:30"), b1).get_json().get("left"), "a patient named Manoj: checked by his word")
    g = own2({"act": "skip", "name": "made up"}).get_json(); ok("1 earlier taken away" in g["said"] and not os.path.exists(Q.path_of(K(F("Made Up", "10:00")))) and put(F("Made Up", "10:00"), b1).get_json().get("left"), "never checked: what was taken goes, and does not come back")
    own2({"act": "skip", "name": "", "num": NUM[3:]}); ok(NUM not in [r_["who"] for r_ in o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json()["rows"]], "by number too")
    ok(own2({"act": "skip", "name": " ", "num": ""}).status_code == 400 and own2({"act": "skip", "name": "x", "num": "123"}).status_code == 400, "an empty or short one is refused")
    ok("/portal/phone/rec/owner.js" in get(o, "/portal/phone/owner").get_data(as_text=True) and "Calls never checked" in get(o, "/portal/phone/owner").get_data(as_text=True), "his page carries the two parts")
    c = Q.con(); c.execute("UPDATE rec SET at='2026-08-01 10:00:00' WHERE who='Quiet'"); c.close(); Q.work(lambda: (hear, judge), pu, T("12:40")); ok(not os.path.exists(Q.path_of(K(F("Quiet", "11:50")))), "audio goes after ninety days")
    # ---- S1537: MacroDroid
    at("13:00"); M_ = p.get("/portal/phone/macro/file", base_url=B); mac = M_.get_json(force=True); tok = json.dumps(mac).split('"X-Phone-Token", "paramValue": "')[1][:64]
    ok(get(client(), "/portal/phone/macro").status_code == 302 and client().get("/portal/phone/macro/file", base_url=B).status_code == 403, "the macro is handed to that phone alone")
    ok("macro" in M_.headers["Content-Disposition"] and mac["macro"]["m_name"] == "Clinic phone" and "macroList" not in mac, "one macro, not the Sanjeevni one")
    ids = re.findall(r'"m_SIGUID": (-?\d+)', json.dumps(mac)); ok(len(ids) == len(set(ids)) and len(ids) > 10, "every part has its own id")
    md = client()
    def tick(name="{file_name}", t_=None, b="55", pw="on"): return md.post("/portal/phone/md/tick?b=%s&p=%s" % (b, pw), data=name.encode(), headers={"X-Phone-Token": t_ or tok}, content_type="text/plain", base_url=B)
    def mput(k, body, w_="1", t_=None): return md.post("/portal/phone/md/put?k=%s&w=%s" % (k, w_), data=body, headers={"X-Phone-Token": t_ or tok}, content_type="audio/mp4", base_url=B)
    ok(tick(t_="0" * 64).status_code == 401 and mput("0" * 64, b1, t_="x").status_code == 401 and md.post("/portal/phone/md/tick", base_url=B).status_code == 401, "no key, no door")
    ok(tick().get_json() == {}, "nothing to send: {}")
    f1 = F("New Caller", "12:55"); a1 = tick(f1).get_json(); ok(a1 == {"id": K(f1), "file": f1, "way": "take-1"}, "a new recording is asked for (%s)" % a1.get("way"))
    ok(tick().get_json() == {}, "and not twice while it is on its way")
    ok(mput(a1["id"], m4a(30)[:-40]).status_code == 400 and mput(a1["id"], b"").status_code == 400 and not [f for f in os.listdir(Q.REC_DIR) if "part" in f], "one still being made is refused")
    c = Q.con(); c.execute("UPDATE seen SET handed=0"); c.close(); a2 = tick().get_json(); ok(a2["id"] == K(f1) and a2["way"] == "take-2", "asked for again, the other way")
    ok(mput(a2["id"], m4a(30), "2").get_json()["ok"] and mput(a2["id"], m4a(30), "2").get_json().get("had"), "it arrives, once")
    f2 = F("Next One", "12:57"); ok(tick("/storage/emulated/0/Recordings/Call/" + f2).get_json().get("way") == "take-2", "the way that worked is kept; a full path is read too")
    ok(tick(F("Dr Manoj", "12:58")).get_json() == {} and tick(F("Bhawna", "12:59")).get_json() == {}, "his and Dr Bhawna's are never asked for")
    G = lambda who, t: "Call %s_261222_%s02.m4a" % (who, t.replace(":", ""))       # the phone's own shape, his photo 08:20
    n0 = o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json()["left"]
    ok(tick(G("My Opreator Dr M. k. cli Ic", "12:50")).get_json() == {} and tick(G("MyOperator", "12:51")).get_json() == {} and put(G("My Operator", "12:52"), b1).get_json().get("left"), "MyOperator's own calls: left alone")
    ok(o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json()["left"] == n0, "and not counted as his list's")
    ok(tick(G("Dr Manoj Agarwal", "12:53")).get_json() == {} and Q.parse(G("Dr Manoj Agarwal", "12:53"))[1] == "Dr Manoj Agarwal" and Q.parse(G(NUM[3:], "12:54"))[1:] == (NUM[3:], NUM[3:]), "the phone's own way of naming is read right")
    ok(not Q.why_left([], "Myra Kapoor", "") and not Q.why_left([], "Mr Cooper", ""), "other names are other names")
    ok(mput(K(F("Dr Manoj", "12:58")), b1).status_code == 400 and mput(K("made up"), b1).status_code == 400, "nor taken when not asked for")
    own2({"act": "skip", "name": "Next One"}); c = Q.con(); c.execute("UPDATE seen SET handed=0"); c.close(); ok(tick().get_json() == {}, "put on the list meanwhile: not asked for")
    ok(tick("Call recording Old_261221_100000.m4a").get_json() == {} and tick("x.tmp").get_json() == {}, "old ones and other files: nothing")
    J = o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json()["phone"]; ok(J["battery"] == 55 and J["charging"] and not J["silent"], "his page: the battery")
    # S1538: the folder's list, by three roads
    h_ = Q.MACRO_HTML; ids = set(re.findall(r"\$\('(\w+)'\)", h_)) | set(re.findall(r"set\('(\w+)'", h_))
    ok(ids and all(re.search(r"id=[\"']?%s\b" % x_, h_) for x_ in ids), "every part the page's script speaks to is on the page")
    def lst(names, w_, t_=None): return md.post("/portal/phone/md/list?w=" + w_, data=("\n".join(names) + "\n").encode(), headers={"X-Phone-Token": t_ or tok}, content_type="text/plain", base_url=B)
    def tk(s): return md.post("/portal/phone/md/tick?b=60&p=off&s=" + s, data=b"-", headers={"X-Phone-Token": tok}, content_type="text/plain", base_url=B).get_json()
    c = Q.con(); c.execute("DELETE FROM kv WHERE k='md_way'"); c.close()
    ok(sorted((tk("1")["way"], tk("1")["way"])) == ["list-1", "list-2"], "no road known yet: one, then the other")
    ok(lst(["x"], "1", "bad").status_code == 401, "the list needs the key")
    lst(["ls: /storage/emulated/0/Recordings/Call: Permission denied"], "1"); ok("denied" in o.get("/portal/phone/rec/day", base_url=B).get_json()["phone"]["note"] and tk("2") == {}, "a folder that cannot be read: said, nothing asked for")
    g1, g2 = G("Listed One", "12:41"), G("Listed Two", "12:42")
    lst([g2, g1, G("Dr Manoj Agarwal", "12:40"), "Call Old_261221_120000.m4a", "stray.txt"], "2"); a3 = tk("2"); a4 = tk("2")
    ok(tk("1")["way"] == "list-2" and {a3["file"], a4["file"]} == {g1, g2} and a3["way"] == "take-2" and tk("2") == {}, "the road that worked is kept; both new ones asked for, no other")
    ok(mput(a3["id"], m4a(20), "2").get_json()["ok"], "one arrives")
    c = Q.con(); c.execute("UPDATE seen SET handed=0"); c.close(); t3 = lst([g2, g1], "3").get_data(as_text=True).splitlines(); ok(t3 == [a4["id"], a4["file"]], "by curl: two plain lines")
    ok(mput(t3[0], m4a(20), "3").get_json()["ok"] and tk("1") == {} and tk("2") == {} and lst([g2, g1], "3").get_data() == b"", "curl works: MacroDroid's own two roads rest; nothing left to ask for")
    # the script itself, run by a real shell on a made-up folder and phone
    import subprocess, threading
    from werkzeug.serving import make_server
    fo = R + "/Recordings/Call"; os.makedirs(fo); g5 = G("Shell Made O'Up", "12:43"); open(fo + "/" + g5, "wb").write(m4a(25)); open(fo + "/" + G("Dr Manoj Agarwal", "12:44"), "wb").write(m4a(25))
    srv = make_server("127.0.0.1", 0, M.app); threading.Thread(target=srv.serve_forever, daemon=True).start()
    sc = [x_ for x_ in mac["macro"]["m_actionList"] if x_["m_classType"] == "ShellScriptAction"][0]["m_script"]
    ok(not re.search(r"[\[\]{}]", sc), "nothing in the script that MacroDroid would take for its own words")
    sc = sc.replace("https://followup.dr-manoj.in", "http://127.0.0.1:%d" % srv.server_port).replace(Q.FOLDER.rsplit("/", 1)[0], R + "/Recordings").replace("/system/bin/curl", shutil.which("curl") or "/nocurl")
    subprocess.run(["sh", "-c", sc], timeout=60)
    ok(open(R + "/Recordings/clinic_list.txt").read().count(".m4a") == 2 and os.path.exists(Q.path_of(K(g5))) and not os.path.exists(Q.path_of(K(G("Dr Manoj Agarwal", "12:44")))), "the script: the list is made, the new call arrives whole, his own stays on the phone")
    srv.shutdown()
    s_ = p.get("/portal/phone/macro/state", base_url=B).get_json(); ok(s_["seen"] and s_["heard"] and s_["got"], "the set-up page's three ticks")
    pushed.clear(); Q.work(lambda: (hear, judge), pu, T("13:30")); ok(not pushed, "half an hour silent: nothing said")
    Q.work(lambda: (hear, judge), pu, T("14:10")); Q.work(lambda: (hear, judge), pu, T("14:13")); ok([x_[1] for x_ in pushed] == ["The reception phone is silent"], "an hour silent: said once")
    at("14:20"); tick(b="12", pw="off"); pushed.clear(); Q.work(lambda: (hear, judge), pu, T("14:21")); Q.work(lambda: (hear, judge), pu, T("14:24")); ok([x_[1] for x_ in pushed] == ["Reception phone: battery 12 %"], "low battery, not charging: said once")
    open(E["S1536_OFF"], "w").close(); ok(p.get("/portal/phone/rec/want", base_url=B).get_json() == {"on": False} and put(F("Late", "12:00"), b1).status_code == 403 and Q.work(None, None)["heard"] == 0, "switched off: nothing asked, taken or read"); os.remove(E["S1536_OFF"])
    # ---- S1541: the numbers
    import sqlite3, phone_alert as PA
    c = Q.con(); c.execute("DELETE FROM kv WHERE k IN ('md_way','low_told','silent_told')"); c.execute("DELETE FROM rec"); c.close(); Q.init(); PA.init()
    cd = sqlite3.connect(E["CC_CONSOLE_DB"]); cd.executescript("CREATE TABLE meta (k TEXT, v TEXT); CREATE TABLE calls (id INTEGER PRIMARY KEY, client_ref_id, ref_id, session_id, category, status, direction, answered INTEGER, total_duration, customer_result, customer_talk_duration, customer_ring_duration, recording_filename, ended_at_ist, captured_at_ist, source_event, phone10, join_key); CREATE TABLE call_agent (join_key TEXT, agent TEXT); CREATE TABLE patients (phone10, name, diagnosis, age, gender, last_visit, patient_uid, clinic_id);")
    N_ = lambda i: "98" + "7650%04d" % i
    cd.executemany("INSERT INTO patients (phone10, name, clinic_id) VALUES (?,?,?)", [(N_(1), "Akeel", "6071"), (N_(2), "Akeel", "7001"), (N_(3), "Rukhsana Only", "8001"), (N_(9), "Left Alone", "1")]); cd.commit()
    mo_ = [0]
    def mo(end, d, ag, t=30):
        mo_[0] += 1; cd.execute("INSERT INTO calls (category, status, direction, answered, total_duration, customer_talk_duration, ended_at_ist, phone10, join_key) VALUES ('incoming','bridged','In',1,?,?,?,?,?)", (str(d), str(t), DAY + "T" + end + "+05:30", N_(500 + mo_[0]), "j%d" % mo_[0])); cd.execute("INSERT INTO call_agent VALUES (?,?)", ("j%d" % mo_[0], ag)); cd.commit()
    fd = sqlite3.connect(E["FINANCE_DB"]); fd.executescript("CREATE TABLE purchase_vendor_contact (vendor, phone, phone2); CREATE TABLE supplier_msg (status, kind, queued_at, sent_by, sent_at);"); fd.execute("INSERT INTO purchase_vendor_contact VALUES ('Om Pharma',?,?)", ("+91 " + N_(4), "")); fd.commit()
    def ended(body, h=None): return md.post("/portal/phone/md/tick?b=60&p=off&s=0", data=body.encode(), headers={"X-Phone-Token": h or tok}, content_type="text/plain", base_url=B)
    at("15:00"); ok(ended("{call_number}|{call_name}").get_json() == {} and ended("|").get_json() == {} and not Q.con().execute("SELECT COUNT(*) FROM heard").fetchone()[0], "a run by the clock tells no number")
    ok(ended(N_(1) + "|x", "bad").status_code == 401, "a number needs the key")
    ended("+91" + N_(1) + "|Akeel"); ended("+91" + N_(1) + "|Akeel"); ended(NUM[3:] + "|Someone he left alone"); ended(N_(8) + "|Dr Bhawna"); ended(N_(6) + "|" + N_(6))
    rows_ = [tuple(r_) for r_ in Q.con().execute("SELECT name, num FROM heard ORDER BY num")]; ok(rows_ == [("Akeel", N_(1)), ("", N_(6))], "told once; his own, Dr Bhawna's and the left-alone numbers are not kept (%d)" % len(rows_))
    c = Q.con()
    def rec(k, who, hm, secs=30, num=""): c.execute("INSERT INTO rec (key, at, who, num, bytes, secs, got_at, st, text) VALUES (?,?,?,?,1,?,'','fail','x')", (k, DAY + " " + hm, who, num, secs))
    rec("a1", "Akeel", "14:59:20"); rec("a2", "Rukhsana Only", "14:00:00"); rec("a3", "Om Pharma", "14:05:00"); rec("a4", "Nobody Known", "14:06:00"); rec("a5", "RUKHSANA only 8001", "14:07:00")
    PA.fill(c, T("15:02")); g_ = {r_["key"]: (r_["num"], r_["how"]) for r_ in c.execute("SELECT * FROM rec")}
    ok(g_["a1"] == (N_(1), "phone"), "two patients named Akeel: the phone says which"); ok(g_["a2"] == (N_(3), "list") and g_["a3"] == (N_(4), "list") and g_["a5"] == (N_(3), "list"), "a name of one number alone: from the patients or the suppliers")
    ok(g_["a4"] == ("", ""), "a name nobody knows stays without a number")
    c.execute("DELETE FROM heard WHERE num=?", (N_(1),)); c.execute("UPDATE rec SET num='', how='' WHERE key='a1'"); PA.fill(c, T("15:03")); ok(c.execute("SELECT num FROM rec WHERE key='a1'").fetchone()[0] == "", "without the phone's word two of one name are not guessed")
    PA.call_ended(c, N_(7) + "|Rukhsana Only", T("14:01")); PA.fill(c, T("15:04")); ok(tuple(c.execute("SELECT num, how FROM rec WHERE key='a2'").fetchone()) == (N_(7), "phone"), "the phone's own word comes before the list")
    PA.call_ended(c, N_(70) + "|Om Pharma", T("09:01")); PA.call_ended(c, N_(71) + "|Om Pharma", T("09:31")); c.execute("UPDATE rec SET num='', how='' WHERE key='a3'"); PA.fill(c, T("15:04")); ok(c.execute("SELECT num FROM rec WHERE key='a3'").fetchone()[0] == "", "the phone knows two of that name: the list does not decide")
    Q.owner_do({"act": "skip", "name": "", "num": N_(9)}); rec("a6", "Left Alone", "14:08:00"); PA.fill(c, T("15:05")); ok(not c.execute("SELECT 1 FROM rec WHERE key='a6'").fetchone(), "left alone by number, saved there under a name: taken away")
    J = o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json(); ok({r_["who"]: r_["how"] for r_ in J["rows"]}["RUKHSANA only 8001"] == "list" and J["al"]["al_on"] and J["al"]["unrec"] == [], "his page has the number and the switches")
    # MyOperator's own line; the recorder
    mo("15:46:50", 75, "Shavez T", 60); mo("16:24:52", 43, "Shavez T", 20); rec("l1", "+91" + N_(50), "15:46:03", 43, N_(50)); rec("l2", "+91" + N_(50), "16:24:39", 10, N_(50)); rec("l3", "+91" + N_(51), "16:24:30", 21, N_(51))
    n_ = PA.own_line(c, T("17:00"), PA.mo_calls(DAY)); ok(n_ == 2 and c.execute("SELECT COUNT(*) FROM leftmy WHERE key IN ('l1','l2')").fetchone()[0] == 2 and c.execute("SELECT 1 FROM rec WHERE key='l3'").fetchone(), "a line whose recordings end with two MyOperator calls is MyOperator's; one meeting is not enough")
    ok(Q.why_left(c.execute("SELECT * FROM name").fetchall(), "+91" + N_(50), N_(50)) == "myop", "and it is left alone from then on")
    mo("17:10:40", 60, "Reception Mobile", 40); mo("17:12:40", 30, "Reception Mobile", 5); Q.put_kv(c, "md_list", DAY + " 17:12:00"); ok(PA.unrecorded(c, DAY, PA.mo_calls(DAY)) == ([], False), "the phone's list is older than the call: not judged yet")
    Q.put_kv(c, "md_list", DAY + " 17:20:00"); u_, off_ = PA.unrecorded(c, DAY, PA.mo_calls(DAY)); ok(len(u_) == 1 and off_, "answered on this phone, spoken, nothing recorded since: the recorder is off; a few seconds do not count")
    punch([("shivani", "08:00"), ("alisha", "11:30")]); pushed.clear(); PA.work(c, pu, T("17:25")); PA.work(c, pu, T("17:28")); ok([x_[:2] for x_ in pushed] == [("manoj", "The reception phone may not be recording")], "said once (%s)" % [x_[1] for x_ in pushed])
    rec("m1", "Someone", "17:30:00"); ok(PA.unrecorded(c, DAY, PA.mo_calls(DAY))[1] is False and o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json()["al"]["unrec"] == ["17:09"], "a later recording: his page still names the call, no notice")
    # who has the phone
    c.execute("DELETE FROM kv WHERE k IN ('unrec_told','nobody_told','eve_told')"); Q.put_kv(c, "tell_unrec", "0"); x_ = D.con(); x_.execute("DELETE FROM sign"); x_.close()
    punch([("shivani", "08:00")]); pushed.clear(); at("15:50"); PA.tell(c, pu, T("15:50")); ok(not pushed, "before 16:00 nothing"); at("16:01"); PA.tell(c, pu, T("16:01")); PA.tell(c, pu, T("16:04")); ok([x_[0] for x_ in pushed] == ["shivani"] and "punch out" in pushed[0][1], "Alisha has not come: Shivani is told once at 16:00")
    c.execute("DELETE FROM kv WHERE k='eve_told'"); punch([("shivani", "08:00"), ("alisha", "11:30")]); pushed.clear(); PA.tell(c, pu, T("16:05")); ok(not pushed, "Alisha is there: nothing"); punch([("shivani", "08:00"), ("alisha", "11:30"), ("alisha", "15:30")]); PA.tell(c, pu, T("16:06")); ok(not pushed, "she came and left early: not a day she did not come")
    punch([("amir", "08:30"), ("shivani", "09:00"), ("shivani", "13:00")]); at("13:30"); PA.tell(c, pu, T("13:30")); PA.tell(c, pu, T("13:40")); ok(not pushed, "nobody for ten minutes: nothing"); PA.tell(c, pu, T("13:46")); PA.tell(c, pu, T("13:50")); ok([x_[1] for x_ in pushed] == ["Nobody has the reception phone"], "a quarter of an hour: said once (%s)" % pushed)
    # the loud alerts
    two, none_ = (lambda a_: 2), (lambda a_: 0); L = lambda h, a_=none_, b_=none_: PA.next_line(c, T(h), a_, b_)
    ok(L("10:00", two).startswith("Reception. 2 mareez call back ka intezaar kar rahe hain") and L("10:20", two) == "" and L("10:31", two), "waiting callers: spoken, again after half an hour")
    ok("Ek mareez" in PA.next_line(c, T("11:30"), lambda a_: 1, none_) and L("08:30", two) == "" and L("20:45", two) == "", "one caller; not before 9:00 or after 20:30")
    ok("Supplier" in L("12:00", none_, two) and L("12:30", none_, two) == "", "a supplier message not sent"); boom = lambda a_: 1 / 0; ok(L("14:30", boom, two).startswith("Reception. Supplier"), "what cannot be read is silent, the other still speaks")
    own2({"act": "al_call", "on": False}); ok(L("15:00", two) == "", "its switch"); own2({"act": "al_call", "on": True}); own2({"act": "al_on", "on": False}); ok(L("16:00", two, two) == "" and own2({"act": "al_say", "text": "x"}).status_code == 400, "the switch over all"); own2({"act": "al_on", "on": True})
    ok(own2({"act": "al_say", "text": "  Shivani chamber mein aaiye {x} "}).status_code == 200 and own2({"act": "al_say", "text": " "}).status_code == 400, "a line from him")
    clock[0] = T("16:10"); Q.put_kv(c, "al_text_at", DAY + " 16:09:00")
    al = lambda: md.post("/portal/phone/md/alert", data=b"-", headers={"X-Phone-Token": tok}, content_type="text/plain", base_url=B)
    ok(md.post("/portal/phone/md/alert", data=b"-", base_url=B).status_code == 401, "the alert door needs the key"); g_ = al().get_json(); ok(g_ == {"say": "Doctor sahab ka sandesh. Shivani chamber mein aaiye x"} , "spoken once, brackets out (%s)" % g_)
    ok(p.post("/portal/phone/macro/test", base_url=B).status_code == 403 and client().post("/portal/phone/macro/test", headers={"X-Desk": "1"}, base_url=B).status_code == 403 and p.post("/portal/phone/macro/test", headers={"X-Desk": "1"}, base_url=B).status_code == 200, "a test is asked from that phone")
    ok("test" in al().get_json()["say"] and p.get("/portal/phone/macro/state", base_url=B).get_json()["spoke"], "the test is spoken, the set-up page knows")
    fd.execute("INSERT INTO supplier_msg VALUES ('queued','order',?,NULL,NULL)", (DAY + "T15:50:00",)); fd.execute("INSERT INTO supplier_msg VALUES ('queued','order',?,NULL,NULL)", (DAY + "T16:05:00+05:30",)); fd.execute("INSERT INTO supplier_msg VALUES ('sent','order',?,NULL,NULL)", (DAY + "T12:00:00",)); fd.commit(); ok(PA.unsent(T("16:10")) == 1, "ten minutes unsent counts, five do not")
    # S1543: Hindi script behind its switch
    for k_, v_ in PA.SAY.items(): ok(v_[0].isascii() and not re.search(r"[A-Za-z]{1}", v_[1].replace("%d", "")) and v_[0].count("%d") == v_[1].count("%d") == (1 if k_ in ("call", "sup") else 0), "both forms of '%s'" % k_)
    g_ = o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json()["al"]; ok(g_["al_hi"] is False, "off until he says so")
    c.execute("DELETE FROM kv WHERE k LIKE 'said_%' OR k='al_test'"); ok(own2({"act": "al_hi", "on": True}).status_code == 200 and o.get("/portal/phone/rec/day?d=" + DAY, base_url=B).get_json()["al"]["al_hi"] is True, "on, by him alone")
    ok(p.post("/portal/phone/rec/day?d=" + DAY, json={"act": "al_hi", "on": False}, headers={"X-Desk": "1"}, base_url=B).status_code == 403, "nobody else")
    g_ = al().get_json(); ok(g_ == {"say": PA.SAY["test"][1]}, "the change is heard at once, in Hindi script")
    ok(L("10:00", two) == "रिसेप्शन। 2 मरीज़ कॉल बैक का इंतज़ार कर रहे हैं। कॉल कंसोल खोलिए।" and L("11:00", lambda a_: 1).startswith("रिसेप्शन। एक मरीज़") and L("12:00", none_, two).startswith("रिसेप्शन। सप्लायर को 2 ") and L("13:30", none_, lambda a_: 1).startswith("रिसेप्शन। सप्लायर को एक "), "each line in Hindi script")
    Q.put_kv(c, "al_text", "Shivani upar aaiye"); Q.put_kv(c, "al_text_at", DAY + " 14:00:00"); ok(L("14:01") == "डॉक्टर साहब का संदेश। Shivani upar aaiye", "his own line as he wrote it")
    own2({"act": "al_hi", "on": False}); ok(al().get_json()["say"].startswith("Yeh test hai"), "off: Roman letters again, heard at once"); c.execute("DELETE FROM kv WHERE k LIKE 'said_%'"); ok(L("15:00", two).startswith("Reception. 2 mareez"), "and the alerts too")
    e_ = o.get("/portal/phone/owner", base_url=B).get_data(as_text=True); ok("id=al_hi" in e_, "the switch is on his page")
    # S1543: before the oldest recording ever listed nothing is judged
    q_ = sqlite3.connect(":memory:"); q_.row_factory = sqlite3.Row; Q.con().backup(q_); [q_.execute("DELETE FROM " + t_) for t_ in ("rec", "seen", "leftout")]; q_.execute("DELETE FROM kv WHERE k='start'")
    q_.execute("INSERT INTO rec (key, at, who, num, bytes, secs, got_at, st, text) VALUES ('z', ?, 'x', '', 1, 30, '', 'fail', '')", (DAY + " 17:11:00",)); ok(PA.unrecorded(q_, DAY, PA.mo_calls(DAY)) == ([], False), "a call before the phone's first listed recording is not called unrecorded")
    q_.execute("UPDATE rec SET at=?", (DAY + " 09:00:00",)); ok(len(PA.unrecorded(q_, DAY, PA.mo_calls(DAY))[0]) == 1, "after it, it is"); q_.close()
    # the macro's new parts
    A_ = mac["macro"]["m_actionList"]; K_ = [x_["m_classType"] for x_ in A_]; t_ = mac["macro"]["m_triggerList"]
    ok([x_["m_classType"] for x_ in t_] == ["RegularIntervalTrigger", "CallEndedTrigger"] and "{call_number}|{call_name}" in json.dumps(A_[0]) and "s" in json.dumps(A_[0]["requestConfig"]["queryParams"]), "the macro runs as a call ends, and tells it first")
    ok(K_.count("IfConditionAction") == K_.count("EndIfAction") and K_.count("SpeakTextAction") == 2 and K_.index("SetVolumeAction") < K_.index("SpeakTextAction"), "every If is closed; loud, then twice spoken")
    d_ = 0; free_ = None
    for x_ in A_:
        if x_["m_classType"] == "IfConditionAction": d_ += 1; free_ = d_ if any(y_["m_classType"] == "InCallConstraint" and y_["m_inCall"] is False for y_ in x_["m_constraintList"]) else free_
        if x_["m_classType"] == "SpeakTextAction": ok(free_ is not None and d_ == 2, "spoken only inside 'not in a call'")
        if x_["m_classType"] == "EndIfAction": d_ -= 1
    ok({"way", "resp", "al", "msg", "line"} == {v_["m_name"] for v_ in mac["macro"]["localVariables"]}, "its five variables")
    c.close(); os.rename(P + "/phone_alert.py", P + "/x.off"); sys.modules["phone_alert"] = None; ok(tick().status_code == 200 and own2({"act": "tell_day", "on": True}).status_code == 200 and Q.work(lambda: (hear, judge), pu, T("16:20")) is not None, "without the new part the recordings go on"); os.rename(P + "/x.off", P + "/phone_alert.py"); sys.modules["phone_alert"] = PA
    # ---- the switch, and taking the phone away
    open(E["S1533_OFF"], "w").close(); ok(get(p, "/portal/login").status_code == 200 and CC._desk_holder(T("10:00")) is None, "switched off: an ordinary browser"); os.remove(E["S1533_OFF"])
    own({"act": "remove"}); ok(tick().status_code == 401, "the phone let go: its macro's key is dead"); ok(get(p, "/portal/login").status_code == 200, "removed: an ordinary browser")
    blob = open(E["PHONE_DESK_DB"], "rb").read(); ok(b"4826" not in blob, "no PIN in clear in the store")
try: run()
except Exception as ex:
    import traceback; traceback.print_exc(limit=3); bad.append("stopped: %r" % (ex,))
finally: shutil.rmtree(R, ignore_errors=True)
print("WALK %s: %d checks, %d red" % ("GREEN" if not bad else "RED", n, len(bad))); sys.exit(1 if bad else 0)
