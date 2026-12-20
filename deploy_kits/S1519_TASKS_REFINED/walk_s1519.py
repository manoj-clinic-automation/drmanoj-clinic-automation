#!/usr/bin/env python3
"""walk_s1519.py <dir of the new files> -- the Tasks page driven on a made-up root: made-up people, jobs, messages. Nothing live is read or written.
Last line: WALK OK n/n, or WALK RED."""
import base64
import datetime as dt
import json
import os
import sqlite3
import sys
import tempfile

KD = os.path.abspath(sys.argv[1])
T = tempfile.mkdtemp(prefix="s1519_walk_")
DB = os.path.join(T, "finance.db")
PORTAL = os.path.join(T, "portal")
os.makedirs(PORTAL)
json.dump({"users": {"manoj": {"role": "doctor", "active": True}, "bhawna": {"role": "doctor", "active": True}, "parvesh": {"role": "staff", "active": False},
                     **{u: {"role": "staff", "active": True} for u in ("shavez", "shivani", "alisha", "reception", "darpan", "ranjit", "labstaff", "naya_ladka")}}},
          open(os.path.join(PORTAL, "clinic_users.json"), "w"))
json.dump({"users": {"shavez": [{"endpoint": "x"}], "reception": [{"endpoint": "y"}]}}, open(os.path.join(PORTAL, "push_subs.json"), "w"))
os.environ.update(FINANCE_DB=DB, TASK_PORTAL_DIR=PORTAL, TASK_VPY="/nonexistent", TZ="Asia/Kolkata")
os.environ.pop("CLINIC_USERS_FILE", None)
sys.path.insert(0, KD)
import task_desk as TD                                                    # noqa: E402
import flask                                                              # noqa: E402

TD._start_sender = lambda path: None                                      # the walk rings by hand, into a list
con = sqlite3.connect(DB)
con.executescript("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT);"
                  "CREATE TABLE aaj_task (id INTEGER PRIMARY KEY, person TEXT NOT NULL, text TEXT NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL, due TEXT NOT NULL DEFAULT '', "
                  "state TEXT NOT NULL DEFAULT 'open', state_at TEXT NOT NULL DEFAULT '', state_by TEXT NOT NULL DEFAULT '', src TEXT NOT NULL DEFAULT '');"
                  "CREATE TABLE aaj_task_note (id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL, kind TEXT NOT NULL, note TEXT NOT NULL DEFAULT '');"
                  "CREATE TABLE vn_inbox (id INTEGER PRIMARY KEY, at TEXT, note_id TEXT DEFAULT '', title TEXT DEFAULT '', text TEXT, state TEXT DEFAULT 'new', state_at TEXT DEFAULT '', state_by TEXT DEFAULT '');")
NOW = [dt.datetime(2026, 12, 20, 11, 0)]
TD.now_ = lambda: NOW[0]
D = lambda n: (NOW[0].date() + dt.timedelta(days=n)).isoformat()          # noqa: E731
con.execute("INSERT INTO aaj_task (person, text, by_whom, at, due, state_at) VALUES ('shavez','Purana kaam','manoj','2026-12-15 10:00:00','2026-12-18','2026-12-15 10:00:00')")   # given before this page
con.commit()
con.close()

app = flask.Flask("walkapp")
IDENTITY_ONLY_PATHS = ("/finance/aaj",)
app.import_name = "__main__"
WHO = [""]


def db():
    if not hasattr(flask.g, "c"):
        flask.g.c = sqlite3.connect(DB)
        flask.g.c.row_factory = sqlite3.Row
    return flask.g.c


@app.before_request
def gate():
    if flask.request.path not in IDENTITY_ONLY_PATHS:
        return flask.jsonify(ok=False, error="shut"), 403


@app.teardown_appcontext
def shut(_e):
    c = getattr(flask.g, "c", None)
    if c is not None:
        c.close()


TD.init(app, db, lambda *a, **k: (({"user": WHO[0]}, None) if WHO[0] == "manoj" else (None, 1)), lambda: {"user": WHO[0]})
cl = app.test_client()
OK = BAD = 0


def t(name, got, want=True):
    global OK, BAD
    if got == want:
        OK += 1
    else:
        BAD += 1
        print("   RED %s: %r, not %r" % (name, got, want))


def get(u, p):
    WHO[0] = u
    r = cl.get("/finance/tasks" + p)
    return r.get_json() if "json" in (r.mimetype or "") else r


def do(**b):
    WHO[0] = "manoj"
    return cl.post("/finance/tasks/api/do", json=b).get_json()


def ans(u, **b):
    WHO[0] = u
    return cl.post("/finance/tasks/api/answer", json=b).get_json()


def job(s, text, where="jobs"):
    return next((j for j in s[where] if j["text"] == text), None)


RANG = []


def push(login, p, **k):
    RANG.append((login, p["title"], p["body"], p["url"]))
    return (1, 0) if login in ("shavez", "reception", "manoj") else (0, 0)


def rang():
    RANG.clear()
    TD.send_waiting(DB, push, NOW[0])
    return list(RANG)


def later(m=1):
    NOW[0] += dt.timedelta(minutes=m)


# ---- who may ask
t("the owner's page", get("manoj", "").data.count(b"task_desk.html") > 0)
t("the staff's page", get("shavez", "").data.count(b"s1519staff") > 0)
t("the state is the owner's only", get("shavez", "/api/state").get("error"), "owner_only")
t("an act is the owner's only", cl.post("/finance/tasks/api/do", json={"op": "my_add", "text": "x"}).status_code, 403)
t("the owner cannot answer for staff", ans("manoj", task=1, act="done")["ok"], False)
t("a form post is refused", cl.post("/finance/tasks/api/do", data={"op": "my_add"}).status_code in (400, 403))
# ---- the roster
s = get("manoj", "/api/state")
ks = [p["key"] for p in s["people"]]
t("everyone who signs in, a new one too", all(k in ks for k in ("shavez", "shivani", "alisha", "reception", "darpan", "ranjit", "naya_ladka")))
t("not the doctors, not who left, not the shared lab login", any(k in ks for k in ("manoj", "bhawna", "parvesh", "labstaff")), False)
t("whose phone takes alerts", {p["key"]: p["phone"] for p in s["people"] if p["key"] in ("shavez", "darpan", "reception")}, {"shavez": True, "darpan": False, "reception": True})
# ---- the job given before this page
t("an old job stands, late", (job(s, "Purana kaam")["grp"], job(s, "Purana kaam")["late"]), ("late", True))
# ---- his own lists
t("three lists to begin with", [x["name"] for x in s["lists"]], ["Clinic", "Home", "Reading"])
s = do(op="my_add", list=s["lists"][1]["id"], text="- doodh lana\n2. bijli ka bill\n\n10.30 baje phone")
t("a pasted list is one line each, in its order", [i["text"] for i in s["lists"][1]["todo"]], ["doodh lana", "bijli ka bill", "10.30 baje phone"])
i1 = s["lists"][1]["todo"][0]["id"]
s = do(op="my_tick", id=i1, on=True)
t("ticked goes to done", ([i["text"] for i in s["lists"][1]["done"]], s["counts"]["mine"]), (["doodh lana"], 2))
s = do(op="my_tick", id=i1, on=False)
t("and back", s["counts"]["mine"], 3)
s = do(op="my_edit", id=i1, text="doodh aur dahi")
s = do(op="my_move", id=i1, list=s["lists"][2]["id"])
t("edited and moved", [i["text"] for i in s["lists"][2]["todo"]], ["doodh aur dahi"])
s = do(op="my_due", id=i1, due=D(1))
t("a remind line has its day", s["lists"][2]["todo"][0]["due"], D(1))
s = do(op="list_add", text="Ghar")
t("a new list", [x["name"] for x in s["lists"]][-1], "Ghar")
s = do(op="list_name", id=s["lists"][-1]["id"], text="Gaadi")
s = do(op="list_remove", id=s["lists"][-1]["id"])
t("renamed and removed", len(s["lists"]), 3)
t("somebody else's line cannot be touched", do(op="my_tick", id=99999, on=True)["ok"], False)
c = sqlite3.connect(DB)
c.execute("INSERT INTO vn_inbox (at, text) VALUES ('x','Voicenotes wali line')")
c.execute("INSERT INTO my_item (login, list_id, text, at) VALUES ('bhawna', 1, 'kisi aur ki', 'x')")
c.commit()
s = get("manoj", "/api/state")
t("Voicenotes comes to the top of the first list", s["lists"][0]["todo"][0]["text"], "Voicenotes wali line")
t("once", (get("manoj", "/api/state")["counts"]["mine"], c.execute("SELECT state FROM vn_inbox").fetchone()[0]), (4, "used"))
t("another login's line is never shown", "kisi aur ki" in json.dumps(s), False)
# ---- a job for two, either one
later()
s = do(op="job_add", text="Bike ka meter", to=["shavez", "darpan"], mode="either", due=D(0))
j = job(s, "Bike ka meter")
t("one job, two people", ([p["key"] for p in j["people"]], j["mode"], j["grp"]), (["shavez", "darpan"], "either", "today"))
r = rang()
t("both phones rung, with the day", ([x[0] for x in r], r[0][2], r[0][3]), (["shavez", "darpan"], "Bike ka meter · Aaj", "/finance/tasks"))
t("nothing is rung twice", rang(), [])
s = get("manoj", "/api/state")
t("the phone that took no alert is named", job(s, "Bike ka meter")["no_phone"], ["Darpan"])
d = get("shavez", "/api/staff")
m = next(x for x in d["jobs"] if x["text"] == "Bike ka meter")
t("the staff line", (m["day"], m["who"], m["tone"], d["jobs"][0]["text"], d["late"]), ("Aaj", "aap ya Darpan", "a", "Purana kaam", 1))
later()
ans("shavez", act="seen")
s = get("manoj", "/api/state")
t("seen by one, not by the other", [bool(p["seen"]) for p in job(s, "Bike ka meter")["people"]], [True, False])
later()
t("a job that is not theirs", ans("ranjit", task=m["id"], act="done")["ok"], False)
d = ans("shavez", task=m["id"], act="done")
t("done leaves the list and is counted", ([x["text"] for x in d["jobs"]], len(d["done"])), (["Purana kaam"], 1))
t("the other is freed", [x["text"] for x in get("darpan", "/api/staff")["jobs"]], [])
s = get("manoj", "/api/state")
j = job(s, "Bike ka meter")
t("it waits for the owner to see", (j["grp"], j["state"], j["done_by"], s["counts"]["see"]), ("see", "done", "Shavez", 1))
t("a finished job does not ring him", rang(), [])
later()
ans("shavez", task=m["id"], act="undo")
t("tapped by mistake: back on both lists", ([x["text"] for x in get("darpan", "/api/staff")["jobs"]], job(get("manoj", "/api/state"), "Bike ka meter")["state"]), (["Bike ka meter"], "open"))
later()
ans("darpan", task=next(x["id"] for x in get("darpan", "/api/staff")["jobs"]), act="done")
later()
s = do(op="job_seen", gid=j["gid"])
t("Seen closes it", (job(s, "Bike ka meter"), job(s, "Bike ka meter", "closed")["grp"]), (None, "closed"))
# ---- each, and the old answers
s = do(op="job_add", text="Fire ki jaanch", to=["shavez", "ranjit"], mode="each", due="")
t("each has a job of their own", sum(1 for x in s["jobs"] if x["text"] == "Fire ki jaanch"), 2)
t("no date", job(s, "Fire ki jaanch")["grp"], "none")
rang()
d = get("ranjit", "/api/staff")
later()
ans("ranjit", task=d["jobs"][0]["id"], act="cant", note="chabi nahin mili")
s = get("manoj", "/api/state")
j = next(x for x in s["jobs"] if x["state"] == "cant")
t("could not, with the reason", (j["grp"], j["last"]["note"], j["people"][0]["key"]), ("see", "chabi nahin mili", "ranjit"))
t("his phone rings for it", [x[:3] for x in rang()], [("manoj", "Ranjit could not do it", "Fire ki jaanch — chabi nahin mili")])
later()
s = do(op="job_back", gid=j["gid"], text="reception mein hai")
t("sent back with a word", (next(x for x in s["jobs"] if x["gid"] == j["gid"])["grp"], get("ranjit", "/api/staff")["jobs"][0]["says"][-1]["note"]), ("none", "reception mein hai"))
t("and their phone rings", [x[0] for x in rang()], ["ranjit"])
# ---- another day
s = do(op="job_add", text="Alaav ki lakdi", to=["shavez"], due=D(0))
rang()
later()
aid = next(x["id"] for x in get("shavez", "/api/staff")["jobs"] if x["text"] == "Alaav ki lakdi")
d = ans("shavez", task=aid, act="ask")
t("their line says it was asked", next(x for x in d["jobs"] if x["id"] == aid)["ask"], "Kal tak")
s = get("manoj", "/api/state")
j = job(s, "Alaav ki lakdi")
t("it stands in For you to see", (j["grp"], j["ask"]), ("see", D(1)))
t("and rings him", [x[1] for x in rang()], ["Shavez asks for another day"])
later()
s = do(op="job_ok", gid=j["gid"])
t("OK moves the day", (job(s, "Alaav ki lakdi")["due"], job(s, "Alaav ki lakdi")["grp"], job(s, "Alaav ki lakdi")["ask"]), (D(1), "coming", ""))
rang()
# ---- change, give to another, remove
later()
s = do(op="job_edit", gid=j["gid"], text="Alaav ki sookhi lakdi")
s = do(op="job_date", gid=j["gid"], due=D(4))
t("words and date changed", (job(s, "Alaav ki sookhi lakdi")["due"], [n["kind"] for n in job(s, "Alaav ki sookhi lakdi")["says"]][-2:]), (D(4), ["edit", "date"]))
rang()
later()
s = do(op="job_people", gid=j["gid"], to=["darpan", "ranjit"], mode="either")
k = job(s, "Alaav ki sookhi lakdi")
t("given to two others", (sorted(p["key"] for p in k["people"]), k["mode"]), (["darpan", "ranjit"], "either"))
t("off the first one's list", "Alaav ki sookhi lakdi" in [x["text"] for x in get("shavez", "/api/staff")["jobs"]], False)
t("the new ones are rung", sorted(x[0] for x in rang()), ["darpan", "ranjit"])
later()
s = do(op="job_people", gid=k["gid"], to=["shavez"], mode="each")
t("back to one", [p["key"] for p in job(s, "Alaav ki sookhi lakdi")["people"]], ["shavez"])
t("and off the others'", [x["text"] for x in get("darpan", "/api/staff")["jobs"]], [])
gid = job(s, "Alaav ki sookhi lakdi")["gid"]
rang()
s = do(op="job_reply", gid=gid, text="sookhi ho")
t("his words reach the line", next(x for x in get("shavez", "/api/staff")["jobs"] if x["text"] == "Alaav ki sookhi lakdi")["says"][-1]["note"], "sookhi ho")
rang()
s = do(op="job_remind", gid=gid)
t("remind now", [x[:2] for x in rang()], [("shavez", "Dr Manoj ne yaad dilaya")])
s = do(op="job_remove", gid=gid)
t("removed is gone from every list", (job(s, "Alaav ki sookhi lakdi"), job(s, "Alaav ki sookhi lakdi", "closed"), "Alaav ki sookhi lakdi" in [x["text"] for x in get("shavez", "/api/staff")["jobs"]]), (None, None, False))
# ---- the desk
s = do(op="job_add", text="Register nikaliye", to=["reception"], due=D(0))
t("the desk's job rings the desk and its two people", [x[0] for x in rang()], ["reception", "shivani", "alisha"])
t("Shivani sees it", [x["text"] for x in get("shivani", "/api/staff")["jobs"]], ["Register nikaliye"])
s = do(op="job_add", text="Sirf Alisha", to=["alisha"], due=D(0))
t("a job in one name is that one's", ("Sirf Alisha" in [x["text"] for x in get("shivani", "/api/staff")["jobs"]], "Sirf Alisha" in [x["text"] for x in get("alisha", "/api/staff")["jobs"]]), (False, True))
rang()
# ---- from his list to the staff, and to himself
iid = s["lists"][0]["todo"][0]["id"]
s = do(op="my_give", id=iid, to=["shavez"], due=D(1))
t("given from his list", (job(s, "Voicenotes wali line")["grp"], [x["text"] for x in s["lists"][0]["todo"]]), ("coming", []))
s = do(op="job_add", text="Dono ke liye", to=["me", "shavez"], due="")
t("Me puts it on his own list too", (s["lists"][0]["todo"][0]["text"], bool(job(s, "Dono ke liye"))), ("Dono ke liye", True))
t("nobody chosen is said", do(op="job_add", text="x", to=[])["error"], "Choose who gets it.")
rang()
# ---- messages
later()
s = do(op="msg_add", text="Kal clinic 11 baje khulegi", all=True)
t("to all, who is on the list", (len(s["msgs"][0]["to"]), s["msgs"][0]["toall"]), (len(s["people"]), True))
rang()
s = do(op="msg_add", text="Generator ki chabi kahan hai?", to=["shavez"])
rang()
d = get("shavez", "/api/staff")
t("both wait for him, the question marked", [(x["text"], x["ask"]) for x in d["msgs"]], [("Generator ki chabi kahan hai?", True), ("Kal clinic 11 baje khulegi", False)])
later()
ans("shavez", msg=d["msgs"][1]["id"], act="read")
d = ans("shavez", msg=d["msgs"][0]["id"], act="reply", note="daraz mein")
t("read and answered: off the list", (d["msgs"], len(d["read"])), ([], 2))
s = get("manoj", "/api/state")
t("the owner sees who read", sum(1 for p in s["msgs"][1]["to"] if p["read"]), 1)
t("and the answer, new", (s["msgs"][0]["says"][0]["text"], s["msgs"][0]["fresh"], s["counts"]["msgs"]), ("daraz mein", 1, 1))
t("the answer rings him", [x[:3] for x in rang()], [("manoj", "Shavez answered", "daraz mein")])
later()
t("looked at: no longer new", do(op="msgs_seen")["counts"]["msgs"], 0)
later()
do(op="msg_reply", id=s["msgs"][0]["id"], text="kaunsi daraz?")
t("his answer brings it back", get("shavez", "/api/staff")["msgs"][0]["says"][-1]["text"], "kaunsi daraz?")
rang()
do(op="msg_remind", id=s["msgs"][1]["id"])
t("remind only those who have not read", "shavez" in [x[0] for x in rang()], False)
t("a message that is not theirs", ans("darpan", msg=s["msgs"][0]["id"], act="read")["ok"], False)
# ---- a photo
jpg = b"\xff\xd8\xff" + b"x" * 500
WHO[0] = "shavez"
pid = cl.post("/finance/tasks/api/photo", json={"data": "data:image/jpeg;base64," + base64.b64encode(jpg).decode()}).get_json()["id"]
t("a photo is kept and shown", get("manoj", "/api/photo?id=" + pid).data == jpg)
t("what is no photo is refused", cl.post("/finance/tasks/api/photo", json={"data": base64.b64encode(b"<svg onload=1>").decode()}).status_code, 400)
tid = next(x["id"] for x in get("shavez", "/api/staff")["jobs"] if x["text"] == "Purana kaam")
later()
ans("shavez", task=tid, act="note", note="mistri aaya", photo=pid)
t("a word with its photo reaches him", job(get("manoj", "/api/state"), "Purana kaam")["last"]["note"], "mistri aaya[photo:%s]" % pid)
do(op="job_seen", gid=1)
t("Seen on an open job only marks it read", job(get("manoj", "/api/state"), "Purana kaam")["grp"], "late")
rang()
# ---- the five-minute run
con = sqlite3.connect(DB)
L = TD.late_items(con, D(0))
t("a late job is a line of Staff jobs late", [(x["id"], x["person"], x["since"], x["late"], x["door"]) for x in L], [("task.1", "shavez", "2026-12-18", True, "/finance/tasks")])
later()
ans("shavez", task=1, act="ask")
t("a late job whose other day waits for his word is not theirs", TD.late_items(con, D(0)), [])
do(op="job_date", gid=1, due="2026-12-18")
t("and is again when he sets the day", len(TD.late_items(con, D(0))), 1)
rang()
t("its holder is rung when its hour has come", (TD.tick(con, NOW[0], ["task.1"]), [x[:2] for x in rang()]), (1, [("shavez", "Yeh kaam late hai")]))
t("once a day", TD.tick(con, NOW[0], ["task.1"]), 0)
t("not before its hour", TD.tick(con, NOW[0], []), 0)
NOW[0] = dt.datetime(2026, 12, 21, 7, 30)
t("his own reminder waits for 08:00", TD.tick(con, NOW[0]), 0)
NOW[0] = dt.datetime(2026, 12, 21, 8, 0)
t("and rings him that morning", (TD.tick(con, NOW[0]), [x[:3] for x in rang()]), (1, [("manoj", "For today", "doodh aur dahi")]))
t("once", TD.tick(con, NOW[0]), 0)
# ---- the tile and the line on the homes
w = get("manoj", "/api/line")
s = get("manoj", "/api/state")
t("the tile's counts are the page's", {k: w[k] for k in ("mine", "see", "late", "open", "msgs")}, s["counts"])
w = get("shavez", "/api/line")
d = get("shavez", "/api/staff")
t("the home's line is the list's", (w["jobs"], w["late"], w["msgs"], w["owner"]), (len(d["jobs"]), d["late"], len(d["msgs"]), False))
# ---- settings
s = do(op="set", key="hide", value=["darpan"])
t("hidden from the list", "darpan" in [p["key"] for p in s["people"]], False)
do(op="set", key="answers", value=False)
ans("shavez", task=tid, act="note", note="ek aur baat")
t("his phone quiet when he says so", [x for x in rang() if x[0] == "manoj"], [])
# ---- the alerts' own switch
os.makedirs(os.path.join(T, "_off"))
open(os.path.join(T, "_off", "S1519_PUSH_OFF"), "w").close()
TD.OFF_DIR = os.path.join(T, "_off")
do(op="job_remind", gid=1)
t("alerts switched off ring nobody", rang(), [])
# ---- the two scripts and the fonts
t("the two scripts", (b"s1519" in get("shavez", "/api/staff.js").data, b"__s1519bar" in get("shavez", "/api/bar.js").data), (True, True))
t("a font of ours, and no other file", (get("shavez", "/api/font?f=hind-latin-400").status_code, get("shavez", "/api/font?f=../finance").status_code), (200, 404))
print("%s %d/%d" % ("WALK OK" if not BAD else "WALK RED", OK, OK + BAD))
