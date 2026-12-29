"""walk_s1703.py -- S1703_FOR_CLAUDE_LIST (the parent, S809, 29-Dec-2026). Mounts the task_desk.py found in $FIN:
  A  on a made-up finance.db: the 'For Claude' list, one line per issue, photos, Claude's answers, his phone, Voicenotes, the photo sweep;
  B  on $DB (a copy of the live finance.db): his page and three staff lists still read, his other lists' lines all there.
Prints 'N of M green'. On the live (old) file A goes red -- the control."""
import datetime as dt, importlib.util, json, os, re, sqlite3, sys, tempfile
FIN, DB = os.environ["FIN"], os.environ["DB"]
R = []
def ok(name, cond, why=""):
    R.append((name, bool(cond))); print(("green " if cond else "RED   ") + name + ("" if cond else "  " + str(why)[:160]))
def guard(name, f):
    try:
        return f()
    except Exception as e:                                               # a crash is a red, never a stop
        ok(name, False, "%s: %s" % (type(e).__name__, e)); return None
def load(users, portal):
    os.environ["CLINIC_USERS_FILE"], os.environ["TASK_PORTAL_DIR"] = users, portal
    spec = importlib.util.spec_from_file_location("task_desk_w1703", os.path.join(FIN, "task_desk.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
now = dt.datetime(2026, 12, 29, 12, 0)
# ---------------------------------------------------------------- A: made up
tmp = tempfile.mkdtemp(prefix="w1703_", dir=os.environ.get("TMPDIR") or None)
fake = os.path.join(tmp, "finance.db"); uf = os.path.join(tmp, "clinic_users.json")
json.dump({"users": {"manoj": {"role": "doctor"}, "shavez": {"role": "staff"}}}, open(uf, "w"))
src = open(os.path.join(FIN, "aaj_kaam.py"), encoding="utf-8").read()
sqls = [re.sub(r'"\s*"', "", re.search(n + r'\s*=\s*\(?((?:\s*"[^"]*"\s*)+)\)?', src).group(1)).strip().strip('"') for n in ("TASK_SQL", "NOTE_SQL")]
con = sqlite3.connect(fake); con.row_factory = sqlite3.Row
for x in sqls: con.execute(x)
con.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
con.execute("CREATE TABLE vn_inbox (id INTEGER PRIMARY KEY, text TEXT, state TEXT, state_at TEXT, state_by TEXT)"); con.commit()
M = load(uf, tmp); M.ensure(con)
png = b"\x89PNG\r\n\x1a\n" + b"0" * 40
def photo(i):
    pid = "%024x" % i
    con.execute("INSERT INTO task_photo (id, by_whom, at, kind, data) VALUES (?,?,?,?,?)", (pid, "manoj", "2026-12-29 11:00:00", "image/png", sqlite3.Binary(png))); con.commit(); return pid
def lists(login="manoj"):
    return {l["name"]: l for l in M.state(con, login, now)["lists"]}
def claude_todo():
    return lists()["For Claude"]["todo"]
st = M.state(con, "manoj", now); names = [l["name"] for l in st["lists"]]
ok("A01 his three lists kept, in order", names[:3] == ["Clinic", "Home", "Reading"], names)
ok("A02 'For Claude' made for his login, last", names[-1:] == ["For Claude"], names)
cl = st.get("claude_list")
ok("A03 the page is told which list is Claude's", bool(cl) and any(l["id"] == cl and l.get("claude") for l in st["lists"]))
ok("A04 made once", [l["name"] for l in M.state(con, "manoj", now)["lists"]].count("For Claude") == 1)
p1, p2, p3 = photo(1), photo(2), photo(3)
guard("A05", lambda: M.do(con, "manoj", {"op": "my_add", "list": cl, "text": "Console is slow\nsecond line of the same issue", "photos": [p1, p2, "nope"]}, now)); con.commit()
it = guard("A05", claude_todo) or []
ok("A05 a two-line issue is ONE line on Claude's list", len(it) == 1 and "\n" in it[0]["text"], [i.get("text") for i in it])
ok("A06 both photos on it, an unknown id dropped", len(it) == 1 and it[0].get("pics") == [p1, p2])
iid = it[0]["id"] if it else -1
guard("A07", lambda: M.do(con, "manoj", {"op": "my_add", "list": lists()["Clinic"]["id"], "text": "a\nb"}, now)); con.commit()
ok("A07 an ordinary list still makes one line per line", len(lists()["Clinic"]["todo"]) == 2)
guard("A08", lambda: M.do(con, "manoj", {"op": "my_photo", "id": iid, "photo": p3}, now)); con.commit()
it = guard("A08", claude_todo) or []
ok("A08 a screenshot added afterwards", bool(it) and it[0].get("pics") == [p1, p2, p3])
n0 = con.execute("SELECT COUNT(*) FROM task_push").fetchone()[0]
guard("A09", lambda: M.do(con, "manoj", {"op": "my_reply", "id": iid, "text": "On it -- session 809"}, now)); con.commit()
guard("A09", lambda: M.do(con, "manoj", {"op": "my_reply", "id": iid, "text": "Fixed: opens in 0.4 s."}, now + dt.timedelta(minutes=30))); con.commit()
it = guard("A09", claude_todo) or []
rp = (it[0].get("replies") if it else None) or []
ok("A09 two answers under the line, in order, by claude", [x["text"] for x in rp] == ["On it -- session 809", "Fixed: opens in 0.4 s."] and all(x["by"] == "claude" for x in rp), rp)
ps = [dict(r) for r in con.execute("SELECT login, title FROM task_push")][n0:]
ok("A10 his phone rings for each answer", len(ps) == 2 and all(x["login"] == "manoj" and x["title"] == "Claude answered" for x in ps), ps)
def refused(b, login="manoj"):
    try:
        M.do(con, login, b, now); con.rollback(); return False
    except Exception:
        con.rollback(); return True
ok("A11 an empty answer is refused", refused({"op": "my_reply", "id": iid, "text": "  "}))
ok("A12 another login cannot answer his line", refused({"op": "my_reply", "id": iid, "text": "x"}, "shavez"))
con.execute("INSERT INTO vn_inbox (text, state) VALUES ('Claude, the X-ray page is blank', 'new')")
con.execute("INSERT INTO vn_inbox (text, state) VALUES ('buy milk', 'new')"); con.commit()
L = guard("A13", lists) or {}
ok("A13 a Voicenote 'Claude, ...' lands on Claude's list, the word taken off", any(i["text"] == "the X-ray page is blank" for i in L.get("For Claude", {}).get("todo", [])))
ok("A14 any other Voicenote still lands on the first list", any(i["text"] == "buy milk" for i in L.get("Clinic", {}).get("todo", [])))
con.execute("UPDATE task_photo SET at='2026-09-01 00:00:00'"); con.commit(); guard("A15", lambda: M.tick(con, now))
kept = {r[0]: r[1] is not None for r in con.execute("SELECT id, data FROM task_photo")}
ok("A15 the 60-day sweep keeps every photo of an open line", kept.get(p1) and kept.get(p2) and kept.get(p3), kept)
guard("A16", lambda: M.do(con, "manoj", {"op": "list_remove", "id": cl}, now)); con.commit()
ok("A16 a list he removes is not made again", "For Claude" not in [l["name"] for l in M.state(con, "manoj", now)["lists"]])
ok("A17 no Claude list for another login", "For Claude" not in [l["name"] for l in M.state(con, "shavez", now)["lists"]])
con.close()
# ---------------------------------------------------------------- B: the live copy
lc = sqlite3.connect(DB); lc.row_factory = sqlite3.Row
users = os.environ.get("USERS_FILE") or "/root/portal/clinic_users.json"
N = load(users, os.path.dirname(users)); N.ensure(lc)
before = {r[0]: r[1] for r in lc.execute("SELECT list_id, COUNT(*) FROM my_item WHERE login='manoj' AND removed='' AND done_at='' GROUP BY list_id")} if lc.execute("SELECT 1 FROM sqlite_master WHERE name='my_item'").fetchone() else {}
s = guard("B01", lambda: N.state(lc, "manoj", now))
ok("B01 his page reads on the live copy", bool(s and s.get("ok")))
got = {l["id"]: len(l["todo"]) for l in (s or {}).get("lists", [])}
ok("B02 every line of his own lists still there", all(got.get(k, -1) >= v for k, v in before.items()), (before, got))
ok("B03 'For Claude' on his live page", any(l["name"] == "For Claude" for l in (s or {}).get("lists", [])))
for lg in ("shavez", "shivani", "alisha"):
    d = guard("B04 " + lg, lambda: N.staff_data(lc, lg, now))
    ok("B04 %s's list still reads" % lg, isinstance(d, dict) and "jobs" in d)
lc.close()
red = [n for n, c in R if not c]
print("\n%d of %d green; red: %s" % (len(R) - len(red), len(R), red[:12]))
