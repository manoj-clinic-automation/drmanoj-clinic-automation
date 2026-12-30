#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1753.py -- S1753's walk (S1747's, for one question a day) on a made-up root (S1533's own harness): made-up punches, passwords and people; no live file read but the code, no network, no notice sent.
  python3 walk_s1753.py <the portal code dir> <the finance code dir>      The live code (S1747): the control. Prints 'N of M green'."""
import csv, datetime as dt, json, os, re, shutil, sqlite3, sys, tempfile, types
LIVE, FINC = sys.argv[1], sys.argv[2]
R = tempfile.mkdtemp(prefix="s1747w_"); P = R + "/portal"; os.makedirs(P); G = R + "/finance"; os.makedirs(G)
for f in os.listdir(LIVE):
    if f.endswith(".py") and "BACKUP" not in f and f != "portal_config.py": shutil.copy(LIVE + "/" + f, P)
shutil.copy(LIVE + "/tile_grants.json", P)
for f in ("cover.py", "reception_home.py"): shutil.copy(FINC + "/" + f, G)
E = os.environ
E.update(CLINIC_SSO_SECRET="walk-secret", CLINIC_USERS_FILE=P + "/clinic_users.json", PHONE_DESK_DB=P + "/phone_desk.db", PHONE_REC_DB=P + "/phone_rec.db", SR_STAFF_MASTER=R + "/staff.csv", SR_PUNCH_CSV=R + "/punches.csv",
         SIGNIN_LOG_DB=P + "/signin.db", PRESENCE_SILENCE_STATE=R + "/silence.json", S1533_OFF=R + "/S1533", S1747_OFF=R + "/S1747", SR_DB_PATH=R + "/none.db", RING_PORTAL_DIR=P, TZ="Asia/Kolkata",
         FINANCE_DB=R + "/f.db", FINANCE_ATTENDANCE_DB=R + "/none.db", COVER_PORTAL_DIR=P, CC_CONSOLE_DB=R + "/nocalls.db", PHONE_REC_DIR=P + "/recs", S1536_OFF=R + "/S1536", CALLS_FRESH_DB=R + "/no3", PORTAL_CALL_RULES_DB=R + "/rules.db",
         PHONE_COPY_DB=P + "/phone_copy.db", S1551_OFF=R + "/S1551", BANK_SMS_KEY_FILE=R + "/nokey", TILE_GRANTS_FILE=P + "/tile_grants.json", S1563_ASSETS_DB=R + "/noassets.db", S1224_ASSETS_DB=R + "/norm.db")
sys.path[:0] = [P, G]; sys.dont_write_bytecode = True
json.dump({"agents": {"9": {"name": "Reception Mobile", "user": "reception"}, "1": {"name": "Shivani A", "user": "shivani"}}}, open(P + "/ring_agents.json", "w"))
res, TOTAL = [], 34


def ok(n, c, why=""):
    res.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + str(why)[:300]))


def end():
    while len(res) < TOTAL: res.append(False)
    print("%d of %d green" % (sum(res), len(res))); shutil.rmtree(R, ignore_errors=True); sys.exit(0)


import clinic_users as U
U.DEFAULT_STORE = E["CLINIC_USERS_FILE"]; U.save_store(U.DEFAULT_STORE, {"epoch": 1, "roles": list(U.DEFAULT_ROLES), "users": {}})
for u, r in (("manoj", "doctor"), ("shivani", "reception"), ("alisha", "reception"), ("shavez", "manager"), ("ranjit", "lab"), ("awdhesh", "staff")):
    r in U.load_store(U.DEFAULT_STORE)["roles"] or U.add_role(U.DEFAULT_STORE, r); U.add_user(U.DEFAULT_STORE, u, r, "pw-" + u + "-1")
ids = {"Shivani Test": 1, "Alisha Test": 2, "Shavez Test": 3, "Ranjeet Test": 4, "Awdhesh Test": 5}
with open(E["SR_STAFF_MASTER"], "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["user_id", "name", "active", "wd_start", "wd_end", "sun_start", "sun_end"])
    for k, i in ids.items(): w.writerow([i, k, "Y", "08:00", "16:00" if i == 1 else "21:00", "08:00", "12:30"])
key = {k.split()[0].lower(): i for k, i in ids.items()}; key["ranjit"] = key["ranjeet"]
tick = [10 ** 18]
WED, SUN = "2026-12-30", "2026-12-27"


def punch(rows, day=WED):
    with open(E["SR_PUNCH_CSV"], "w", newline="") as fh:
        x = csv.writer(fh); x.writerow(["user_id", "datetime"])
        for lg, t in rows: x.writerow([key[lg], "%s %s:00" % (day, t)])
    os.utime(E["SR_PUNCH_CSV"], ns=(tick[0], tick[0])); tick[0] += 10 ** 9


punch([])
import portal as M
M.app.config["TESTING"] = False
import phone_desk as D, phone_rec as Q, phone_alert as A, presence as PR, calls_console as CC
T = lambda s, d=WED: dt.datetime.strptime(d + " " + s, "%Y-%m-%d %H:%M")                                                                  # noqa: E731
clock = [T("07:50")]; D.now = lambda: clock[0]
B = "https://followup.dr-manoj.in"
client = lambda: M.app.test_client()                                                                                                     # noqa: E731
signin = lambda c, u: c.post("/portal/login", data={"user": u, "password": "pw-" + u + "-1"}, base_url=B)                                 # noqa: E731
get = lambda c, p, **k: c.get(p, base_url=B, headers={"Accept": "text/html"}, **k)                                                         # noqa: E731
f = sqlite3.connect(E["FINANCE_DB"]); f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)"); f.execute("INSERT INTO setting VALUES ('cover.on','1')"); f.commit()
o = client(); signin(o, "manoj"); own = lambda b: o.post("/portal/phone/owner/api", json=b, headers={"X-Desk": "1"}, base_url=B)          # noqa: E731
p = client(); code = own({"act": "code"}).get_json()["said"]; p.post("/portal/phone/setup", data={"c": code}, base_url=B)
c = Q.con(); [Q.put_kv(c, k, "0") for k in ("tell_unrec", "tell_nobody")]
sent = []


def push(who, m): sent.append((who, m["title"], m["body"], m["url"])); return 1, 0


def fresh(rows, day=WED):
    """A day of its own: these punches, nothing asked yet, nobody signed in on the phone."""
    x = D.con()
    for t in ("sign", "session") + (("stay",) if x.execute("SELECT 1 FROM sqlite_master WHERE name='stay'").fetchone() else ()): x.execute("DELETE FROM " + t)
    x.execute("UPDATE device SET set_at='2026-12-01 00:00:00'"); x.close(); D._seg.clear(); D._cache.clear(); sent.clear(); Q.put_kv(c, "eve_told", ""); punch(rows, day)


def run(a, b, day=WED):
    """The three-minute job from a to b."""
    t = T(a, day)
    while t <= T(b, day):
        clock[0] = t; A.tell(c, push, t + dt.timedelta(seconds=40)); t += dt.timedelta(minutes=3)


holder = lambda s, day=WED: D.holder_at(T(s, day))                                                                                        # noqa: E731
to = lambda w: [x for x in sent if x[0] == w]                                                                                             # noqa: E731
ME = [("shivani", "08:11"), ("shavez", "09:22"), ("ranjit", "09:02")]
S = client(); signin(S, "shivani")
tap = lambda a, s, h=True, who=None: (clock.__setitem__(0, T(s)), (who or S).post("/portal/phone/stay", json={"a": a}, headers={"X-Desk": "1"} if h else {}, base_url=B))[1]    # noqa: E731
api = lambda s: (clock.__setitem__(0, T(s)), S.get("/portal/phone/api/leave", base_url=B).get_json())[1]                                    # noqa: E731
fresh(ME); run("08:30", "16:12")
ok("W01 before 4:15 nobody is asked and nothing moves", not to("shivani") and holder("16:12") == "shivani", sent)
run("16:15", "16:24")
ok("W02 at 4:15 she is asked once, on her phone and on the reception phone while it is hers, and told what happens at 4:30", [x[0] for x in sent] == ["shivani", "reception"] and "rukengi" in sent[0][1] and "4:30" in sent[0][2] and sent[0][3] == "/portal/phone/stay", sent)
if not os.path.exists(P + "/stay_ask.py"): end()
ok("W03 until 4:30 the phone is still hers", holder("16:27") == "shivani")
run("16:27", "16:51")
ok("W04 no answer: the phone passes to the next person in", holder("16:26") == "shivani" and holder("16:40") == "shavez", D.segments(WED))
ok("W05 the owner is told once, in plain words: who has the phone, who has Alisha's work, attendance not changed", len(to("manoj")) == 1 and all(z in to("manoj")[0][2] for z in ("Reception phone: Shavez", "Alisha's work: Shavez", "did not answer at 4:15", "Attendance is not changed")), to("manoj"))
ok("W06 Shavez is told once that both are his", len(to("shavez")) == 1 and "Alisha" in to("shavez")[0][2], to("shavez"))
ok("W07 the reception phone opens in Shavez's name", (clock.__setitem__(0, T("16:52")), D.state(T("16:52")))[1]["login"] == "shavez", D.state(T("16:52")))
CC._CFG = CC._CFG or (lambda k, d="": E.get(k) or d)
pt = lambda s, d=WED: PR.today(CC, T(s, d))["people"]["shivani"]                                                                          # noqa: E731
ok("W08 presence: present at 4:20, gone at 4:40", pt("16:20")["present"] and not pt("16:40")["present"] and pt("16:40")["out"], pt("16:40"))
import cover as V
V._att = lambda: types.SimpleNamespace(load_staff=lambda: {i: dict(name=k, active=True, wd_start=dt.time(8), wd_end=dt.time(21), sun_start=dt.time(8), sun_end=dt.time(12, 30)) for k, i in ids.items()},
                                       load_punches=lambda: [(int(x["user_id"]), dt.datetime.strptime(x["datetime"], "%Y-%m-%d %H:%M:%S")) for x in csv.DictReader(open(E["SR_PUNCH_CSV"]))])
cv = lambda s: {a["who"]: a["to"] for a in V.assign(f, T(s))}                                                                             # noqa: E731
ok("W09 the cover: Alisha's work is Shivani's at 4:20 and Shavez's at 4:40", cv("16:20").get("alisha") == "shivani" and cv("16:40").get("alisha") == "shavez", (cv("16:20"), cv("16:40")))
rows = own({"act": "none"}) and o.get("/portal/phone/owner/api?d=" + WED, base_url=B).get_json()["rows"]
ok("W10 his page says why the phone passed", any("Shivani had not punched out" == r["why"] and r["name"] == "Shavez" for r in rows), rows)
a = api("16:45"); ok("W11 her home: gone, the phone with Shavez, still told to punch", a["show"] and a["st"] == "gone" and a["to"] == "Shavez", a)
r = tap("stay", "16:55"); ok("W12 'Main yahin hoon': she has the phone again, and the work", r.status_code == 200 and holder("16:54") == "shavez" and holder("16:56") == "shivani" and cv("16:57").get("alisha") == "shivani" and pt("16:57")["present"], (r.status_code, D.segments(WED)))
n0 = len(sent); run("16:57", "20:57"); ok("W13 once she has said she is here she is not asked again, and nothing moves, all evening", len(sent) == n0 and holder("20:57") == "shivani", sent[n0:])
fresh(ME); run("16:15", "16:18"); r = tap("stay", "16:20"); run("16:21", "20:57")
ok("W14 'Ruk rahi hoon': the phone and the work are hers until she punches out; no question at 7, nobody told", r.status_code == 200 and holder("20:57") == "shivani" and len(to("shivani")) == 1 and not to("manoj") and not to("shavez") and cv("20:50").get("alisha") == "shivani", sent)
punch(ME + [("shivani", "20:58")]); clock[0] = T("20:59"); run("21:00", "21:03")
ok("W15 covering, she punches out at 8:58: the phone passes by the punch, as always", holder("20:57") == "shivani" and holder("20:59") == "shavez" and not to("manoj"), D.segments(WED))
fresh(ME); r = tap("stay", "15:50"); run("15:51", "19:30")
ok("W16 her word before the question is enough: she is not asked", r.status_code == 200 and not to("shivani") and holder("19:30") == "shivani", sent)
fresh([("shivani", "14:40"), ("shavez", "09:22")]); run("16:15", "17:03")
ok("W17 in since 2:40: asked once two hours are over, passed on a quarter of an hour later", len(to("shivani")) == 1 and holder("16:45") == "shivani" and holder("17:02") == "shavez", (sent, D.segments(WED)))
fresh(ME); run("16:15", "16:18"); r = tap("left", "16:19"); h = holder("16:20"); run("16:21", "16:36")
ok("W18 'Ja rahi hoon': the phone passes that minute; the owner is told she said so", r.status_code == 200 and h == "shavez" and len(to("manoj")) == 1 and "leaving" in to("manoj")[0][1], (h, sent))
punch(ME + [("shivani", "16:22")]); clock[0] = T("16:40"); D._seg.clear()
ok("W19 her punch-out afterwards changes nothing more", holder("16:39") == "shavez" and not api("16:40")["show"] and [x[1] for x in D.segments(WED)] == ["shivani", "shavez"] and holder("16:19") == "shavez", D.segments(WED))
x = D.con(); x.execute("INSERT INTO stay (day, login, at, k) VALUES (?,?,?,?)", (WED, "shivani", WED + " 16:30:00", "stay")); x.close(); D._seg.clear()
res[-1] = res[-1] and holder("16:35") == "shavez"; print("      a word after the machine says she is out brings nobody in: %s" % res[-1])
fresh(ME + [("shivani", "16:05")]); run("16:06", "16:51")
ok("W20 a day she punches out: nobody is asked, the phone passes by the punch as today", not to("shivani") and not to("manoj") and holder("16:06") == "shavez", sent)
fresh(ME + [("alisha", "16:02")]); run("16:03", "16:51"); wh = holder("16:50"); punch(ME + [("alisha", "16:02"), ("alisha", "21:05")]); clock[0] = T("21:10")
ok("W21 Alisha is in: hers from her punch; Shivani is asked on her own phone alone; when Alisha leaves the phone does not go back to Shivani", wh == "alisha" and len(to("shivani")) == 1 and not to("reception") and holder("21:06") == "shavez" and "Alisha's work" not in str(to("manoj")), (wh, holder("21:06"), sent))
fresh([("shivani", "08:11")]); run("16:15", "17:00")
ok("W22 nobody else is in: the phone stays with her, the owner is told once", holder("16:59") == "shivani" and len(to("manoj")) == 1 and "nobody else" in to("manoj")[0][2], (holder("16:59"), sent))
fresh([("shivani", "14:40"), ("shavez", "09:22")]); run("16:15", "16:33")
ok("W23 not asked within two hours of her punch-in", not to("shivani") and holder("16:33") == "shivani", sent)
SR = [("shivani", "08:09"), ("shavez", "09:22")]
fresh(SR, SUN); run("12:15", "12:42", SUN); z = list(to("shivani")); run("12:45", "13:12", SUN)
ok("W24 a Sunday follows her Sunday duty (ends 12:30): asked at 12:45, passed on at 1:00", not z and len(to("shivani")) == 1 and "1:00" in to("shivani")[0][2] and holder("12:58", SUN) == "shivani" and holder("13:10", SUN) == "shavez", (sent, D.segments(SUN)))
x = client(); signin(x, "shavez"); fresh(ME); run("16:15", "16:18")
ok("W25 nobody answers for her: Shavez and the owner are refused, so is a post without the page's own header; no other word is taken", tap("left", "16:19", who=x).status_code == 403 and tap("left", "16:19", who=o).status_code == 403 and tap("left", "16:19", h=False).status_code == 400 and tap("gone", "16:19").status_code == 409 and holder("16:20") == "shivani", "")
fresh(ME); ok("W26 a tap in the morning is not taken", tap("left", "10:00").status_code == 409 and holder("10:01") == "shivani")
fresh(ME); run("16:15", "16:18"); clock[0] = T("16:19"); ask = get(S, "/portal/phone/stay").get_data(as_text=True); tap("left", "16:20"); gone = get(S, "/portal/phone/stay").get_data(as_text=True)
z27 = (tap("stay", "16:21"), get(S, "/portal/phone/stay").get_data(as_text=True))[1]
ok("W27 the page: two buttons, then who has the phone, the punch asked for on both", "Ja rahi hoon" in ask and "Ruk rahi hoon" in ask and "Reception phone ab Shavez ke paas hai" in gone and "Main abhi yahin hoon" in gone and "punch zaroor" in ask and "punch zaroor" in gone and "punch out tak" in z27 and "baje phir" not in z27, z27[-700:])
fresh(ME); get(p, "/portal", follow_redirects=True); run("16:15", "16:18"); clock[0] = T("16:19"); z = get(p, "/portal/phone/stay").get_data(as_text=True)
ok("W28 on the reception phone the question opens while the phone is hers", "Ruk rahi hoon" in z, z[-300:])
run("16:21", "16:36"); clock[0] = T("16:40"); r = p.post("/portal/phone/open", data={"p": "shivani", "w": "pw-shivani-1"}, base_url=B)
ok("W29 she signs in on the reception phone after all: in again, phone and work", holder("16:41") == "shivani" and cv("16:42").get("alisha") == "shivani" and pt("16:42")["present"], D.segments(WED))
fresh(ME); json.dump({"last_ok_iso": WED + " 15:00:00", "last_failure_iso": WED + " 16:28:00"}, open(E["PRESENCE_SILENCE_STATE"], "w")); run("16:27", "16:45"); os.remove(E["PRESENCE_SILENCE_STATE"])
ok("W30 while the attendance machine is silent nothing is asked and nothing passes", not sent and holder("16:45") == "shivani", sent)
fresh(ME); Q.put_kv(c, "tell_eve", "0"); run("16:15", "16:45"); z = not sent and holder("16:45") == "shivani"; Q.put_kv(c, "tell_eve", "1")
ok("W31 his switch off: nobody is asked, nothing passes", z and "Ask Shivani on hers" in get(o, "/portal/phone/owner").get_data(as_text=True), sent)
fresh(ME); run("16:15", "16:36"); a1 = holder("16:36"); open(E["S1747_OFF"], "w").close(); D._seg.clear(); a2 = holder("16:36"); os.remove(E["S1747_OFF"]); D._seg.clear()
ok("W32 the off file: the punches alone decide, as before this kit", a1 == "shavez" and a2 == "shivani", (a1, a2))
pf = open(E["SR_PUNCH_CSV"]).read()
ok("W33 not one punch was written, and the past of a day reads the same whoever asks", pf.count("\n") == 4 and "16:" not in pf and [D.holder_at(T(s)) for s in ("09:00", "16:20", "16:36")] == ["shivani", "shivani", "shavez"], pf)
h = open(G + "/reception_home.py", encoding="utf-8").read()
if os.environ.get("LOOK"):
    open(E["LOOK"] + "/ask.html", "w").write(ask); open(E["LOOK"] + "/gone.html", "w").write(gone)
ok("W34 her home: the strip with the two buttons, a new version so that an open page renews itself", "function lvdraw(d)" in h and "id=lvb" in h and 'VERSION = "S1747"' in h, "")
end()
