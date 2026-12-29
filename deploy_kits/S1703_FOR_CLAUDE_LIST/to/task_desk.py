#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""task_desk.py -- S1519_TASKS_REFINED (the parent, S743, 20-Dec-2026; the owner's FINAL 19:41 IST on mock-up 7b60fade 'Tasks and messages, refined').
Mounted by aaj_kaam.py. Three things on one page, /finance/tasks:
  MINE      the owner's own checklists (Keep-like): private to his login; what Voicenotes sends lands here.
  JOBS      the jobs he gives: the table aaj_task stays the one store (the staff homes, the console and the old doors read it); what is new about a job
            stands beside it in task_x -- its group (two people, either one), seen, 'another day' asked, photo, removed.
  MESSAGES  to one, some or all, with who has read it, and their answers.
  the same address for a staff login is their own list ('Dr Manoj ke kaam'), one compact line for each job; ?as=<login> shows it to the owner, taps off.

Doors (all need a signed-in login; each asks again who it is):
  GET  /finance/tasks                 the owner: task_desk.html . staff: task_staff.html
  GET  /finance/tasks/api/state       the owner: everything the page shows
  POST /finance/tasks/api/do          the owner: {op, ...} -> the state after it
  GET  /finance/tasks/api/line        the owner: the portal tile's four counts . staff: their two
  GET  /finance/tasks/api/staff       one login's jobs and messages (?as= for the owner)
  POST /finance/tasks/api/answer      the staff's answers: {task|msg, act, note, photo} . {act:'seen'}
  GET|POST /finance/tasks/api/photo   ?id= . {data}: a picture on a job, a message or an answer (kept in finance.db; dropped 60 days after the job is closed)
  GET  /finance/tasks/api/staff.js . bar.js . font     the staff list for Aaj ka kaam, the line on the staff homes, the two fonts

PHONE ALERTS. Every alert is a row of task_push first, sent by `task_desk.py --send` (the portal's own Web Push, ring_common.push_user); what reached no
phone is said on the job. escalate.py's five-minute run calls tick(): the owner's 'Remind' on its morning (from 08:00), and a late job's holder once a day,
one hour after the punch -- the same hour at which that job reaches the owner's 'Staff jobs late' (late_items()).
Off: /root/finance/_off/S1519_PUSH_OFF or ALL_OFF -- no alert; the pages stand.
No patient field is read here. Nothing is ever deleted but an old photo: 'removed' is a mark."""
import base64
import datetime as dt
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys

KIT = "S1519_TASKS_REFINED"
VERSION = "S1519 1.0 + S1703"
KIT_S1703 = "S1703_FOR_CLAUDE_LIST"   # the parent, S809, 29-Dec-2026: his 11:31 / 11:52 -- a 'For Claude' list in Mine; Claude's answers below each line; photos and screenshots
FIN = os.path.dirname(os.path.abspath(__file__))
FDB = os.environ.get("FINANCE_DB") or os.path.join(FIN, "finance.db")
PORTAL_DIR = os.environ.get("TASK_PORTAL_DIR") or "/root/portal"
USERS = os.environ.get("CLINIC_USERS_FILE") or os.path.join(PORTAL_DIR, "clinic_users.json")
VPY = os.environ.get("TASK_VPY") or "/root/wa/venv/bin/python3"
OFF_DIR = os.path.join(FIN, "_off")
PAGE, STAFF = os.path.join(FIN, "task_desk.html"), os.path.join(FIN, "task_staff.html")
FONTS = os.path.join(FIN, "task_fonts")
HOME = "/finance/tasks"
PATHS = tuple(HOME + p for p in ("", "/api/state", "/api/do", "/api/line", "/api/staff", "/api/answer", "/api/photo", "/api/staff.js", "/api/bar.js", "/api/font"))
TEXT_MAX, MANY, PHOTO_MAX, PHOTO_DAYS = 300, 40, 600000, 60
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOGIN = re.compile(r"^[a-z_][a-z0-9_]{1,30}$")
DDL = (
    "CREATE TABLE IF NOT EXISTS task_x (task_id INTEGER PRIMARY KEY, gid INTEGER NOT NULL, mode TEXT NOT NULL DEFAULT '', seen_at TEXT NOT NULL DEFAULT '', "
    "photo TEXT NOT NULL DEFAULT '', ask TEXT NOT NULL DEFAULT '', ask_by TEXT NOT NULL DEFAULT '', ask_at TEXT NOT NULL DEFAULT '', "
    "own_seen TEXT NOT NULL DEFAULT '', removed INTEGER NOT NULL DEFAULT 0, reminded TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS my_list (id INTEGER PRIMARY KEY, login TEXT NOT NULL, name TEXT NOT NULL, pos INTEGER NOT NULL DEFAULT 0, "
    "tint INTEGER NOT NULL DEFAULT 0, removed INTEGER NOT NULL DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS my_item (id INTEGER PRIMARY KEY, login TEXT NOT NULL, list_id INTEGER NOT NULL, text TEXT NOT NULL, at TEXT NOT NULL, "
    "due TEXT NOT NULL DEFAULT '', told TEXT NOT NULL DEFAULT '', done_at TEXT NOT NULL DEFAULT '', src TEXT NOT NULL DEFAULT '', "
    "photo TEXT NOT NULL DEFAULT '', removed TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS task_msg (id INTEGER PRIMARY KEY, text TEXT NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL, photo TEXT NOT NULL DEFAULT '', "
    "toall INTEGER NOT NULL DEFAULT 0, own_seen TEXT NOT NULL DEFAULT '', removed INTEGER NOT NULL DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS task_msg_to (msg_id INTEGER NOT NULL, login TEXT NOT NULL, read_at TEXT NOT NULL DEFAULT '', PRIMARY KEY(msg_id, login))",
    "CREATE TABLE IF NOT EXISTS task_msg_say (id INTEGER PRIMARY KEY, msg_id INTEGER NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL, text TEXT NOT NULL, "
    "photo TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS task_photo (id TEXT PRIMARY KEY, by_whom TEXT NOT NULL, at TEXT NOT NULL, kind TEXT NOT NULL, data BLOB)",
    "CREATE TABLE IF NOT EXISTS task_push (id INTEGER PRIMARY KEY, login TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, url TEXT NOT NULL, "
    "tag TEXT NOT NULL, at TEXT NOT NULL, ref TEXT NOT NULL DEFAULT '', tried_at TEXT NOT NULL DEFAULT '', sent INTEGER, failed INTEGER)",
    "CREATE TABLE IF NOT EXISTS my_pic (item_id INTEGER NOT NULL, photo TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY(item_id, photo))",          # S1703: more photos on a line
    "CREATE TABLE IF NOT EXISTS my_reply (id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL, text TEXT NOT NULL)",  # S1703: Claude's answers
)
SET = {"speak": "hi-IN", "answers": "1", "hide": "labstaff", "claude_list": ""}            # setting tasks.<key>
COLOUR = {"shavez": "#7A3E9D", "shivani": "#B93A0B", "alisha": "#9D174D", "reception": "#0E6F8A", "darpan": "#3F6212", "amir": "#1E40AF", "bhati": "#92400E",
          "sukhveer": "#0F766E", "ranjit": "#6D28D9", "awdhesh": "#374151", "surendra": "#155E75", "sandeep": "#A21CAF", "vikky": "#4D7C0F"}
MORE = ("#7A3E9D", "#B93A0B", "#0E6F8A", "#3F6212", "#9D174D", "#1E40AF", "#92400E", "#0F766E")
NAMES = {"shavez": "Shavez", "shivani": "Shivani", "alisha": "Alisha", "reception": "Reception", "darpan": "Darpan", "amir": "Amir", "bhati": "Bhati",
         "sukhveer": "Sukhveer", "ranjit": "Ranjit", "awdhesh": "Awdhesh", "surendra": "Surendra", "sandeep": "Sandip", "vikky": "Vikki", "bhawna": "Dr Bhawna",
         "manoj": "Dr Manoj"}
LISTS = ("Clinic", "Home", "Reading")
CLAUDE, CLAUDE_FOR, CLAUDE_BY = "For Claude", "manoj", "claude"     # S1703: the list made once, for his login; a list he removes is not made again
LONG_MAX, PICS_MAX = 2000, 8
VN_CLAUDE = re.compile(r"^\s*claude\b[\s,.:;!-]*", re.I)
SAYS = ("done", "cant", "note", "ask")                                   # a staff member's words on a job
_ready = set()


# ------------------------------------------------------------------------------------------------ small things
def now_():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def iso(t):
    return t.isoformat(sep=" ")


def clean(text, limit=TEXT_MAX):
    t = "".join(ch if (ch >= " " and ch != "\x7f") else " " for ch in str(text or ""))
    return " ".join(t.split())[:limit]


def clean_long(text, limit=LONG_MAX):
    """S1703: an issue for Claude keeps its lines; each line cleaned as clean() does, blank runs cut to one."""
    out, blank = [], False
    for s in str(text or "").splitlines():
        s = clean(s, limit)
        if s or not blank:
            out.append(s)
        blank = not s
    return "\n".join(out).strip()[:limit]


def lines_of(text):
    """One line is one job: a list mark or a tick-box at the very start is taken off, nothing else is touched."""
    out = []
    for s in str(text or "").splitlines():
        s = re.sub(r"^\s*(?:[-*•‣◦▪]\s+|\d{1,2}[.)]\s+)", "", s)
        s = clean(re.sub(r"^\s*(?:\[[ xX]?\]|☐|☑|✅)\s*", "", s))
        if s:
            out.append(s)
    return out[:MANY]


def day_of(v):
    v = str(v or "")[:10]
    if not DAY.match(v):
        return ""
    try:
        return dt.date.fromisoformat(v).isoformat()
    except ValueError:
        return ""


def ensure(con, key=None):
    if key is not None and key in _ready:
        return
    try:
        import aaj_kaam as K                                            # noqa: PLC0415 -- the two old tables, as they are made there
        con.execute(K.TASK_SQL)
        con.execute(K.NOTE_SQL)
    except ImportError:
        pass
    for s in DDL:
        con.execute(s)
    con.commit()
    if key is not None:
        _ready.add(key)


def q(con, sql, args=()):
    cur = con.execute(sql, args)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, tuple(r))) for r in cur.fetchall()]


def setting(con, key):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", ("tasks." + key,)).fetchone()
    except sqlite3.Error:
        r = None
    return SET[key] if (r is None or r[0] is None) else str(r[0])


def put_setting(con, key, val):
    if con.execute("UPDATE setting SET value=? WHERE key=?", (val, "tasks." + key)).rowcount == 0:
        con.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?)", ("tasks." + key, val, "S1519: the owner's Tasks page, its settings"))


# ------------------------------------------------------------------------------------------------ who
def nm(login):
    lg = str(login or "")
    return NAMES.get(lg) or lg.replace("_", " ").title()


def logins_now():
    """The staff who can sign in to the clinic app: its own user list, names only. None when it cannot be read."""
    try:
        with open(USERS, encoding="utf-8") as fh:
            us = json.load(fh).get("users") or {}
        return [u for u, d in us.items() if isinstance(d, dict) and d.get("active", True) and d.get("role") != "doctor" and LOGIN.match(u)]
    except Exception:                                                   # noqa: BLE001
        return None


def subs_now():
    """The logins whose phone has said yes to the clinic app's notifications. None when that cannot be read."""
    try:
        with open(os.path.join(PORTAL_DIR, "push_subs.json"), encoding="utf-8") as fh:
            return {u for u, s in (json.load(fh).get("users") or {}).items() if s}
    except Exception:                                                   # noqa: BLE001
        return None


def keys_of(login):
    """The names under which a job reaches this login: its own, and the desk's list for the desk's people."""
    out = [login]
    try:
        import aaj_seed as S                                            # noqa: PLC0415
        k = S.LOGINS.get(login)
    except Exception:                                                   # noqa: BLE001
        k = {"shivani": "reception", "alisha": "reception"}.get(login)
    if k and k not in out:
        out.append(k)
    return out


def phones_of(person):
    """The logins rung for a job given to this name: the desk's list rings the desk's phone and the desk's two people."""
    return [person] if person != "reception" else ["reception", "shivani", "alisha"]


def roster(con, every=False):
    live = logins_now()
    base = list(dict.fromkeys([u for u in COLOUR if (live is None or u in live)] + sorted(u for u in (live or []) if u not in COLOUR)))
    hide, subs = set(setting(con, "hide").split(",")), subs_now()
    out = []
    for i, u in enumerate(base):
        if u == "manoj" or (u in hide and not every):
            continue
        ph = None if subs is None else any(p in subs for p in phones_of(u))
        out.append(dict(key=u, name=nm(u), colour=COLOUR.get(u) or MORE[sum(map(ord, u)) % len(MORE)], phone=ph, hidden=u in hide))
    return out


# ------------------------------------------------------------------------------------------------ alerts
def ring(con, logins, title, body, tag, ref="", url=HOME, at=None):
    at = iso(at or now_())
    for lg in dict.fromkeys(logins):
        con.execute("INSERT INTO task_push (login, title, body, url, tag, at, ref) VALUES (?,?,?,?,?,?,?)", (lg, title[:120], body[:240], url, tag, at, ref))


def off():
    return any(os.path.exists(os.path.join(OFF_DIR, f)) for f in ("ALL_OFF", "S1519_PUSH_OFF"))


def send_waiting(db=None, pusher=None, now=None):
    """Every alert not tried yet, at most two hours old. Claimed first, so that two senders never ring twice."""
    con = sqlite3.connect(db or FDB, timeout=30)
    n = 0
    try:
        ensure(con)
        now = now or now_()
        for p in q(con, "SELECT * FROM task_push WHERE tried_at='' AND at >= ? ORDER BY id", (iso(now - dt.timedelta(hours=2)),)):
            took = con.execute("UPDATE task_push SET tried_at=? WHERE id=? AND tried_at=''", (iso(now), p["id"])).rowcount
            con.commit()                                                # nothing is held while a phone is rung
            if not took:
                continue
            s = f = 0
            if not off():
                if pusher is None:
                    if PORTAL_DIR not in sys.path:
                        sys.path.append(PORTAL_DIR)
                    import ring_common                                  # noqa: PLC0415
                    pusher = ring_common.push_user
                try:
                    s, f = pusher(p["login"], {"title": p["title"], "body": p["body"], "url": p["url"], "tag": p["tag"], "ttl": 14400, "renotify": True})
                except Exception:                                       # noqa: BLE001
                    s, f = 0, 1
            con.execute("UPDATE task_push SET sent=?, failed=? WHERE id=?", (s, f, p["id"]))
            con.commit()
            n += 1
        con.execute("DELETE FROM task_push WHERE at < ?", (iso(now - dt.timedelta(days=45)),))
        con.commit()
        return n
    finally:
        con.close()


def _start_sender(path):
    try:
        py = VPY if os.path.exists(VPY) else (sys.executable or "/usr/bin/python3")
        ch = subprocess.Popen([py, "-B", os.path.abspath(__file__), "--send"], cwd=FIN, env=dict(os.environ, FINANCE_DB=path), stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
        import threading                                                # noqa: PLC0415
        threading.Thread(target=ch.wait, daemon=True).start()
    except Exception:                                                   # noqa: BLE001 -- the five-minute run sends what waits
        pass


# ------------------------------------------------------------------------------------------------ jobs
ROW = ("SELECT t.id, t.person, t.text, t.by_whom, t.at, t.due, t.state, t.state_at, t.state_by, COALESCE(x.gid, t.id) gid, COALESCE(x.mode,'') mode, "
       "COALESCE(x.seen_at,'') seen_at, COALESCE(x.photo,'') photo, COALESCE(x.ask,'') ask, COALESCE(x.ask_by,'') ask_by, COALESCE(x.ask_at,'') ask_at, "
       "COALESCE(x.own_seen,'') own_seen, COALESCE(x.removed,0) removed, COALESCE(x.reminded,'') reminded "
       "FROM aaj_task t LEFT JOIN task_x x ON x.task_id = t.id WHERE COALESCE(x.removed,0)=0 AND ")


def job_rows(con, where, args=()):
    try:
        return q(con, ROW + where + " ORDER BY t.id", args)
    except sqlite3.Error:
        return []


def xrow(con, t):
    con.execute("INSERT OR IGNORE INTO task_x (task_id, gid) VALUES (?,?)", (t["id"], t["gid"]))


def xset(con, rows, **kw):
    for t in rows:
        xrow(con, t)
        con.execute("UPDATE task_x SET %s WHERE task_id=?" % ", ".join(k + "=?" for k in kw), list(kw.values()) + [t["id"]])


def note(con, t, login, kind, text, at):
    con.execute("INSERT INTO aaj_task_note (task_id, by_whom, at, kind, note) VALUES (?,?,?,?,?)", (t["id"], login, at, kind, text))


def notes_of(con, ids):
    out = {}
    for i in range(0, len(ids), 400):
        part = ids[i:i + 400]
        for n in q(con, "SELECT id, task_id, by_whom, at, kind, note FROM aaj_task_note WHERE task_id IN (%s) ORDER BY id" % ",".join("?" * len(part)), part):
            out.setdefault(n["task_id"], []).append(n)
    return out


def state_of(rows):
    st = {r["state"] for r in rows}
    return "done" if "done" in st else ("open" if "open" in st else ("cant" if "cant" in st else "closed"))


def job_of(rows, notes, today):
    """One job as the owner sees it: the rows of its group, put together. `grp` is the section of his page."""
    a, st, seen, says = rows[0], state_of(rows), max(r["own_seen"] for r in rows), []
    staff = {p for r in rows for p in ([r["person"]] + phones_of(r["person"]))}
    for r in rows:
        for n in notes.get(r["id"], []):
            k = (n["by_whom"], n["at"], n["kind"], n["note"])
            if k not in [s["k"] for s in says]:
                says.append(dict(k=k, by=n["by_whom"], at=n["at"], kind=n["kind"], note=n["note"]))
    says.sort(key=lambda n: n["at"])
    ask = next((r for r in rows if r["ask"] and r["state"] == "open"), None)
    fresh = [n for n in says if n["kind"] in SAYS and n["by"] != a["by_whom"] and n["by"] in staff and n["at"] > seen]
    due = a["due"] or ""
    if st == "closed":
        grp = "closed"
    elif st in ("done", "cant") or ask or fresh:
        grp = "see"
    elif not due:
        grp = "none"
    else:
        grp = "late" if due < today else ("today" if due == today else "coming")
    last = fresh[-1] if fresh else None
    return dict(gid=a["gid"], text=a["text"], photo=a["photo"], mode=a["mode"], by=a["by_whom"], by_name=nm(a["by_whom"]), at=a["at"], due=due, state=st, grp=grp,
                late=bool(st == "open" and due and due < today), people=[dict(key=r["person"], name=nm(r["person"]), seen=r["seen_at"], state=r["state"]) for r in rows],
                ask=ask["ask"] if ask else "", ask_by=nm(ask["ask_by"]) if ask else "", done_at=max(r["state_at"] for r in rows) if st != "open" else "",
                done_by=nm(next((r["state_by"] for r in rows if r["state"] == st), "")) if st != "open" else "",
                last=dict(by=nm(last["by"]), kind=last["kind"], note=last["note"]) if last else None,
                says=[dict(by=nm(n["by"]), mine=(n["by"] not in staff), at=n["at"], kind=n["kind"], note=n["note"]) for n in says])


def jobs(con, today, where=None, args=()):
    keep = iso(dt.datetime.combine(dt.date.fromisoformat(today) - dt.timedelta(days=30), dt.time()))
    rows = job_rows(con, where or "(t.state <> 'closed' OR t.state_at >= ?)", args if where else (keep,))
    by = {}
    for r in rows:
        by.setdefault(r["gid"], []).append(r)
    ns = notes_of(con, [r["id"] for r in rows])
    return [job_of(v, ns, today) for v in by.values()]


def group_rows(con, gid):
    if isinstance(gid, bool) or not isinstance(gid, int):
        return []
    return job_rows(con, "COALESCE(x.gid, t.id) = ?", (gid,))


def job_add(con, login, text, to, mode="", due="", photo="", at=None, src=""):
    """One job for each line; two people with 'either' stand in one group, else each has a job of their own. Returns the rows made."""
    at = at or now_()
    made = []
    for line in lines_of(text):
        gid = None
        for k in to:
            cur = con.execute("INSERT INTO aaj_task (person, text, by_whom, at, due, state, state_at, state_by, src) VALUES (?,?,?,?,?,'open',?,?,?)",
                              (k, line, login, iso(at), due, iso(at), login, src))
            tid = cur.lastrowid
            gid = gid if (gid and mode == "either") else tid
            con.execute("INSERT OR REPLACE INTO task_x (task_id, gid, mode, photo) VALUES (?,?,?,?)", (tid, gid, mode if len(to) > 1 else "", photo))
            made.append(dict(id=tid, person=k, text=line, gid=gid))
            ring(con, phones_of(k), "%s: naya kaam" % nm(login), line + (" · " + hindi_day(due, at.date()) if due else ""), "task-%d" % tid, "t%d" % tid, at=at)
    return made


MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def hindi_day(due, today):
    if not due:
        return "Bina tareekh"
    d = dt.date.fromisoformat(due)
    k = (today - d).days
    return "Aaj" if k == 0 else ("Kal tak" if k == -1 else ("%d din late" % k if k > 0 else "%d %s tak" % (d.day, MON[d.month - 1])))


def after(con, task_id, act, login, text="", at=None):
    """What an answer sets going, whichever door it came by (aaj_kaam's old one, or answer() below): the other holder of an 'either one' job is freed, and
    the owner is told what needs him. The caller has written the answer itself."""
    rows = job_rows(con, "t.id = ?", (task_id,))
    if not rows:
        return
    t, at = rows[0], iso(at or now_())
    if act in ("done", "cant"):
        xset(con, [t], ask="", ask_by="")
    if act == "done" and t["mode"] == "either":
        for o in group_rows(con, t["gid"]):
            if o["id"] != t["id"] and o["state"] in ("open", "cant"):
                con.execute("UPDATE aaj_task SET state='closed', state_at=?, state_by=? WHERE id=?", (at, login, o["id"]))
                xset(con, [o], ask="", ask_by="")
    if act in ("cant", "ask", "note") and setting(con, "answers") == "1":
        head = {"cant": "%s could not do it", "ask": "%s asks for another day", "note": "%s wrote back"}[act] % nm(login)
        ring(con, ["manoj"] if t["by_whom"] == "manoj" else [t["by_whom"]], head, t["text"] + ((" — " + text) if text else ""), "ans-%d" % t["gid"], "", HOME + "?s=jobs")


def given(con, ids, login):
    """Jobs given through the old door by a login he has named (aaj_kaam._task_add, after its own commit): their phones ring too."""
    path = next((r[2] for r in con.execute("PRAGMA database_list").fetchall() if r[1] == "main"), "") or FDB
    ensure(con, path)
    for t in [r for i in ids for r in job_rows(con, "t.id=?", (i,))]:
        xrow(con, t)
        ring(con, phones_of(t["person"]), "%s: naya kaam" % nm(login), t["text"] + (" · " + hindi_day(t["due"], now_().date()) if t["due"] else ""), "task-%d" % t["id"], "t%d" % t["id"])
    con.commit()
    _start_sender(path)


def answered(con, task_id, act, login, text=""):
    """The old door's way in (aaj_kaam._task_act, after its own commit): after(), kept, and the phones."""
    path = next((r[2] for r in con.execute("PRAGMA database_list").fetchall() if r[1] == "main"), "") or FDB
    ensure(con, path)
    after(con, task_id, act, login, text)
    con.commit()
    if con.execute("SELECT 1 FROM task_push WHERE tried_at='' LIMIT 1").fetchone():
        _start_sender(path)


# ------------------------------------------------------------------------------------------------ his own lists
def my_lists(con, login):
    ls = q(con, "SELECT id, name, tint FROM my_list WHERE login=? AND removed=0 ORDER BY pos, id", (login,))
    if not ls:
        for i, n in enumerate(LISTS):
            con.execute("INSERT INTO my_list (login, name, pos, tint) VALUES (?,?,?,?)", (login, n, i, i))
        con.commit()
        ls = q(con, "SELECT id, name, tint FROM my_list WHERE login=? AND removed=0 ORDER BY pos, id", (login,))
    if login == CLAUDE_FOR and not setting(con, "claude_list"):         # S1703: once; last, so the first list stays where Voicenotes lands
        cur = con.execute("INSERT INTO my_list (login, name, pos, tint) VALUES (?,?,?,?)", (login, CLAUDE, 99, 4))
        put_setting(con, "claude_list", str(cur.lastrowid))
        con.commit()
        ls = q(con, "SELECT id, name, tint FROM my_list WHERE login=? AND removed=0 ORDER BY pos, id", (login,))
    return ls


def claude_id(con):
    """S1703: the 'For Claude' list's id, or 0."""
    v = setting(con, "claude_list")
    return int(v) if v.isdigit() else 0


def pull_voicenotes(con, login, at):
    """What Voicenotes has sent and nobody has taken: on top of his first list. The inbox row says where it went."""
    try:
        rows = q(con, "SELECT id, text FROM vn_inbox WHERE state='new' ORDER BY id")
    except sqlite3.Error:
        return 0
    if not rows:
        return 0
    ls = my_lists(con, login)
    first, cl = ls[0]["id"], claude_id(con)
    cl = cl if any(x["id"] == cl for x in ls) else 0
    for r in rows:
        if con.execute("UPDATE vn_inbox SET state='used', state_at=?, state_by=? WHERE id=? AND state='new'", (at, login, r["id"])).rowcount:
            m = VN_CLAUDE.match(str(r["text"] or "")) if cl else None     # S1703: 'Claude, ...' goes to the list for Claude
            if m and clean_long(str(r["text"])[m.end():]):
                con.execute("INSERT INTO my_item (login, list_id, text, at, src) VALUES (?,?,?,?, 'vn')", (login, cl, clean_long(str(r["text"])[m.end():]), at))
            else:
                con.execute("INSERT INTO my_item (login, list_id, text, at, src) VALUES (?,?,?,?, 'vn')", (login, first, clean(r["text"]), at))
    con.commit()
    return len(rows)


def mine(con, login, today):
    keep = iso(dt.datetime.combine(dt.date.fromisoformat(today) - dt.timedelta(days=60), dt.time()))
    ls = my_lists(con, login)
    its = q(con, "SELECT id, list_id, text, at, due, done_at, src, photo FROM my_item WHERE login=? AND removed='' AND (done_at='' OR done_at >= ?) ORDER BY id DESC",
            (login, keep))
    for li in ls:
        li["todo"] = [i for i in its if i["list_id"] == li["id"] and not i["done_at"]]
        li["todo"].sort(key=lambda i: (0 if (i["due"] and i["due"] <= today) else 1, i["due"] if (i["due"] and i["due"] <= today) else ""))
        li["done"] = sorted((i for i in its if i["list_id"] == li["id"] and i["done_at"]), key=lambda i: i["done_at"], reverse=True)
    cl, ids = claude_id(con), [i["id"] for i in its]                    # S1703: every photo of a line, and Claude's answers under it
    more, says = {}, {}
    for k in range(0, len(ids), 500):
        part = ids[k:k + 500]
        mark = ",".join("?" * len(part))
        for r in q(con, "SELECT item_id, photo FROM my_pic WHERE item_id IN (%s) ORDER BY at, photo" % mark, part):
            more.setdefault(r["item_id"], []).append(r["photo"])
        for r in q(con, "SELECT item_id, by_whom, at, text FROM my_reply WHERE item_id IN (%s) ORDER BY id" % mark, part):
            says.setdefault(r["item_id"], []).append(dict(by=r["by_whom"], at=r["at"], text=r["text"]))
    for i in its:
        i["pics"] = ([i["photo"]] if i["photo"] else []) + [x for x in more.get(i["id"], []) if x != i["photo"]]
        i["replies"] = says.get(i["id"], [])
    for li in ls:
        li["claude"] = li["id"] == cl
    return ls


def my_add(con, login, list_id, text, photo="", at=None, due="", pics=()):
    ids = [x["id"] for x in my_lists(con, login)]
    lid = list_id if list_id in ids else ids[0]
    pics = [x for x in dict.fromkeys(([photo] if photo else []) + list(pics or ())) if x][:PICS_MAX]
    if lid == claude_id(con):                                           # S1703: an issue for Claude is one line, its own lines kept
        one = clean_long(text) or ("(photo)" if pics else "")
        ls = [one] if one else []
    else:
        ls = lines_of(text)
    for line in reversed(ls):                                           # newest on top, a pasted list in its own order
        cur = con.execute("INSERT INTO my_item (login, list_id, text, at, photo, due) VALUES (?,?,?,?,?,?)",
                          (login, lid, line, iso(at or now_()), pics[0] if pics else "", due))
        for x in pics[1:]:
            con.execute("INSERT OR IGNORE INTO my_pic (item_id, photo, at) VALUES (?,?,?)", (cur.lastrowid, x, iso(at or now_())))
    return len(ls)


# ------------------------------------------------------------------------------------------------ messages
def messages(con, login=None, limit=60):
    """The owner's (login None): the last of them with who has read and what was answered. A staff login's: those that wait for them, or were read today."""
    ms = q(con, "SELECT * FROM task_msg WHERE removed=0 ORDER BY id DESC LIMIT ?", (limit,))
    if not ms:
        return []
    ids = [m["id"] for m in ms]
    mark = ",".join("?" * len(ids))
    to, says = {}, {}
    for r in q(con, "SELECT * FROM task_msg_to WHERE msg_id IN (%s) ORDER BY login" % mark, ids):
        to.setdefault(r["msg_id"], []).append(r)
    for r in q(con, "SELECT * FROM task_msg_say WHERE msg_id IN (%s) ORDER BY id" % mark, ids):
        says.setdefault(r["msg_id"], []).append(r)
    out = []
    for m in ms:
        T, S = to.get(m["id"], []), says.get(m["id"], [])
        if login is not None:
            me = next((r for r in T if r["login"] == login), None)
            if me is None:
                continue
            S = [s for s in S if s["by_whom"] in (login, m["by_whom"])]
        own = [s for s in S if s["by_whom"] != m["by_whom"]]
        out.append(dict(id=m["id"], text=m["text"], at=m["at"], photo=m["photo"], toall=bool(m["toall"]), by_name=nm(m["by_whom"]), ask=("?" in m["text"] or "？" in m["text"]),
                        to=[dict(key=r["login"], name=nm(r["login"]), read=r["read_at"]) for r in T], read_at=(me["read_at"] if login is not None else ""),
                        fresh=sum(1 for s in own if s["at"] > m["own_seen"]),
                        says=[dict(by=nm(s["by_whom"]), key=s["by_whom"], mine=s["by_whom"] == m["by_whom"], at=s["at"], text=s["text"], photo=s["photo"]) for s in S]))
    return out


def msg_add(con, login, text, to, toall, photo="", at=None):
    at = at or now_()
    cur = con.execute("INSERT INTO task_msg (text, by_whom, at, photo, toall) VALUES (?,?,?,?,?)", (text, login, iso(at), photo, int(bool(toall))))
    mid = cur.lastrowid
    for k in to:
        con.execute("INSERT OR IGNORE INTO task_msg_to (msg_id, login) VALUES (?,?)", (mid, k))
    ring(con, to, "%s ka message" % nm(login), text, "msg-%d" % mid, "m%d" % mid, at=at)
    return mid


# ------------------------------------------------------------------------------------------------ the whole of his page
def counts(js, ls, ms):
    g = {}
    for j in js:
        g[j["grp"]] = g.get(j["grp"], 0) + 1
    return dict(mine=sum(len(x["todo"]) for x in ls), see=g.get("see", 0), late=g.get("late", 0), open=g.get("today", 0) + g.get("coming", 0) + g.get("none", 0),
                msgs=sum(1 for m in ms if m["fresh"]))


def unreached(con, js):
    """Who a job's alert did not reach: the newest alert of each person on it, tried, with no phone taking it."""
    out = {}
    try:
        for r in q(con, "SELECT ref, login, sent, tried_at FROM task_push WHERE ref<>'' ORDER BY id"):
            out.setdefault(r["ref"], {})[r["login"]] = None if not r["tried_at"] or r["sent"] is None else r["sent"]
    except sqlite3.Error:
        return {}
    return {k: v for k, v in out.items() if v and all(x == 0 for x in v.values())}


def state(con, login, now=None):
    now = now or now_()
    today = now.date().isoformat()
    pull_voicenotes(con, login, iso(now))
    js, ls, ms = jobs(con, today), mine(con, login, today), messages(con)
    order = {"see": 0, "late": 1, "today": 2, "coming": 3, "none": 4, "closed": 5}
    js.sort(key=lambda j: (order[j["grp"]], j["due"] if j["grp"] in ("late", "coming") else "", -j["gid"]) if j["grp"] != "closed" else (5, "", 0))
    closed = sorted((j for j in js if j["grp"] == "closed"), key=lambda j: j["done_at"], reverse=True)
    dead = unreached(con, js)
    for j in js:
        rows = [r["id"] for r in q(con, "SELECT task_id id FROM task_x WHERE gid=?", (j["gid"],))] if dead else []
        j["no_phone"] = [p["name"] for p, i in zip(j["people"], rows) if "t%d" % i in dead and not p["seen"]] if len(rows) == len(j["people"]) else []
    everyone = roster(con, True)
    return dict(ok=True, version=VERSION, today=today, now=now.strftime("%H:%M"), lists=ls, jobs=[j for j in js if j["grp"] != "closed"], closed=closed, msgs=ms,
                people=[p for p in everyone if not p["hidden"]], everyone=everyone, counts=counts(js, ls, ms),
                set={k: setting(con, k) for k in ("speak", "answers")}, claude_list=claude_id(con))


class Say(Exception):
    """A refusal in words the person can act on."""


def do(con, login, b, now=None):
    """One act of the owner's. Every one is a small write; 'removed' is a mark, nothing is deleted."""
    now = now or now_()
    at, today, op = iso(now), now.date().isoformat(), str(b.get("op") or "")
    live = {p["key"] for p in roster(con, True)}
    to = [k for k in dict.fromkeys(b.get("to") if isinstance(b.get("to"), list) else []) if isinstance(k, str) and k in live]
    text, photo = clean(b.get("text")), str(b.get("photo") or "")
    if photo and not con.execute("SELECT 1 FROM task_photo WHERE id=?", (photo,)).fetchone():
        photo = ""
    pics = [x for x in dict.fromkeys(str(v) for v in (b.get("photos") if isinstance(b.get("photos"), list) else []))
            if x and con.execute("SELECT 1 FROM task_photo WHERE id=?", (x,)).fetchone()][:PICS_MAX]      # S1703
    due = day_of(b.get("due"))
    if op.startswith("my_") or op.startswith("list_"):
        it = None
        if op not in ("my_add", "list_add"):
            tab = "my_list" if op.startswith("list_") else "my_item"
            got = q(con, "SELECT * FROM %s WHERE id=? AND login=?" % tab, (b.get("id") if isinstance(b.get("id"), int) else -1, login))
            if not got:
                raise Say("That line is no longer there.")
            it = got[0]
        if op == "my_add":
            if not my_add(con, login, b.get("list"), b.get("text"), photo, now, pics=pics):
                raise Say("Write something first.")
        elif op == "my_tick":
            con.execute("UPDATE my_item SET done_at=? WHERE id=?", (at if b.get("on") else "", it["id"]))
        elif op == "my_edit":
            long_ = clean_long(b.get("text")) if it["list_id"] == claude_id(con) else text     # S1703
            if not long_:
                raise Say("Write something first.")
            con.execute("UPDATE my_item SET text=? WHERE id=?", (long_, it["id"]))
        elif op == "my_due":                                            # today's is already in front of him; a coming day rings that morning
            con.execute("UPDATE my_item SET due=?, told=? WHERE id=?", (due, today if due and due <= today else "", it["id"]))
        elif op == "my_move":
            if not q(con, "SELECT id FROM my_list WHERE id=? AND login=? AND removed=0", (b.get("list"), login)):
                raise Say("That list is no longer there.")
            con.execute("UPDATE my_item SET list_id=? WHERE id=?", (b.get("list"), it["id"]))
        elif op == "my_remove":
            con.execute("UPDATE my_item SET removed=? WHERE id=?", (at, it["id"]))
        elif op == "my_give":
            if not to:
                raise Say("Choose who gets it.")
            job_add(con, login, it["text"], to, "either" if b.get("mode") == "either" else "each", due or it["due"], it["photo"], now, "mine")
            con.execute("UPDATE my_item SET removed=?, src='given' WHERE id=?", (at, it["id"]))
        elif op == "my_photo":                                          # S1703: a photo or screenshot added to a line afterwards
            got = (pics or ([photo] if photo else []))[:1]
            if not got:
                raise Say("The photo could not be taken. Try again.")
            n = con.execute("SELECT COUNT(*) FROM my_pic WHERE item_id=?", (it["id"],)).fetchone()[0] + (1 if it["photo"] else 0)
            if n >= PICS_MAX:
                raise Say("This line has %d photos already." % PICS_MAX)
            if not it["photo"]:
                con.execute("UPDATE my_item SET photo=? WHERE id=?", (got[0], it["id"]))
            elif got[0] != it["photo"]:
                con.execute("INSERT OR IGNORE INTO my_pic (item_id, photo, at) VALUES (?,?,?)", (it["id"], got[0], at))
        elif op == "my_reply":                                          # S1703: Claude's answer, written from his signed-in page; his phone rings
            words = clean_long(b.get("text"))
            if not words:
                raise Say("Write something first.")
            con.execute("INSERT INTO my_reply (item_id, by_whom, at, text) VALUES (?,?,?,?)", (it["id"], CLAUDE_BY, at, words))
            ring(con, [login], "Claude answered", clean(it["text"], 60) + " \u2014 " + clean(words, 120), "claude-%d" % it["id"], "", HOME + "?s=mine", now)
        elif op == "list_add":
            if not text:
                raise Say("Give the list a name.")
            n = len(my_lists(con, login))
            con.execute("INSERT INTO my_list (login, name, pos, tint) VALUES (?,?,?,?)", (login, text[:40], n, n))
        elif op == "list_name":
            if not text:
                raise Say("Give the list a name.")
            con.execute("UPDATE my_list SET name=? WHERE id=?", (text[:40], it["id"]))
        elif op == "list_remove":
            if len(my_lists(con, login)) < 2:
                raise Say("This is your only list.")
            con.execute("UPDATE my_list SET removed=1 WHERE id=?", (it["id"],))
        else:
            raise Say("That did not work.")
    elif op == "job_add":
        if not lines_of(b.get("text")):
            raise Say("Write the job first.")
        me = "me" in (b.get("to") or [])
        if not to and not me:
            raise Say("Choose who gets it.")
        if to:
            job_add(con, login, b.get("text"), to, "either" if b.get("mode") == "either" else "each", due, photo, now)
        if me:
            my_add(con, login, None, b.get("text"), photo, now, due)
    elif op.startswith("job_"):
        rows = group_rows(con, b.get("gid"))
        if not rows:
            raise Say("That job is no longer there.")
        opened = [r for r in rows if r["state"] != "closed"]
        a = rows[0]
        who = [p for r in opened for p in phones_of(r["person"])]
        tag, ref = "task-%d" % a["id"], "t%d" % a["id"]

        def say(kind, words=""):
            for r in rows:
                note(con, r, login, kind, words, at)
            xset(con, rows, own_seen=at)
        if op == "job_seen":                                            # 'Seen': a finished job is closed, a word on an open one is read
            if state_of(rows) in ("done", "cant"):
                say("close")
                for r in rows:
                    con.execute("UPDATE aaj_task SET state='closed', state_at=?, state_by=? WHERE id=?", (at, login, r["id"]))
            xset(con, rows, own_seen=at, ask="", ask_by="")
        elif op == "job_close":
            say("close")
            for r in rows:
                con.execute("UPDATE aaj_task SET state='closed', state_at=?, state_by=? WHERE id=?", (at, login, r["id"]))
            xset(con, rows, ask="", ask_by="")
        elif op == "job_remove":
            for r in rows:
                con.execute("UPDATE aaj_task SET state='closed', state_at=?, state_by=? WHERE id=?", (at, login, r["id"]))
            xset(con, rows, removed=1)
        elif op in ("job_date", "job_ok"):
            if op == "job_ok":
                due = next((r["ask"] for r in rows if r["ask"]), "")
                if not due:
                    raise Say("No other day is waiting.")
            for r in rows:
                con.execute("UPDATE aaj_task SET due=? WHERE id=?", (due, r["id"]))
            say("date", due)
            xset(con, rows, ask="", ask_by="", reminded="")
            ring(con, who, "%s: nayi tareekh" % nm(login), a["text"] + " · " + hindi_day(due, now.date()), tag, ref, at=now)
        elif op == "job_reply":
            if not text:
                raise Say("Write something first.")
            say("reply", text)
            xset(con, rows, seen_at="")
            for r in rows:
                con.execute("UPDATE aaj_task SET state_at=? WHERE id=?", (at, r["id"]))
            ring(con, who, "%s ka jawab" % nm(login), a["text"] + " — " + text, tag, ref, at=now)
        elif op == "job_back":
            say("reopen", text)
            for r in rows:
                con.execute("UPDATE aaj_task SET state='open', state_at=?, state_by=? WHERE id=?", (at, login, r["id"]))
            xset(con, rows, seen_at="", ask="", ask_by="")
            ring(con, [p for r in rows for p in phones_of(r["person"])], "%s: yeh kaam abhi baaki hai" % nm(login), a["text"] + ((" — " + text) if text else ""), tag, ref, at=now)
        elif op == "job_edit":
            if not text:
                raise Say("Write the job first.")
            for r in rows:
                con.execute("UPDATE aaj_task SET text=? WHERE id=?", (text, r["id"]))
            say("edit", a["text"])
        elif op == "job_people":
            if not to:
                raise Say("Choose who gets it.")
            mode, gid = ("either" if b.get("mode") == "either" else "each"), a["gid"]
            say("moved", ", ".join(nm(k) for k in to))
            kept = [r for r in rows if r["person"] in to]
            free = [r for r in rows if r["person"] not in to]
            for k in [k for k in to if k not in [r["person"] for r in kept]]:
                if free:
                    r = free.pop(0)
                    con.execute("UPDATE aaj_task SET person=?, state='open', state_at=?, state_by=? WHERE id=?", (k, at, login, r["id"]))
                    xset(con, [r], seen_at="", ask="", ask_by="", reminded="")
                    tid = r["id"]
                else:
                    tid = con.execute("INSERT INTO aaj_task (person, text, by_whom, at, due, state, state_at, state_by) VALUES (?,?,?,?,?,'open',?,?)",
                                      (k, a["text"], a["by_whom"], a["at"], a["due"], at, login)).lastrowid
                    con.execute("INSERT OR REPLACE INTO task_x (task_id, gid, photo) VALUES (?,?,?)", (tid, gid, a["photo"]))
                    for n in notes_of(con, [a["id"]]).get(a["id"], []):
                        con.execute("INSERT INTO aaj_task_note (task_id, by_whom, at, kind, note) VALUES (?,?,?,?,?)", (tid, n["by_whom"], n["at"], n["kind"], n["note"]))
                ring(con, phones_of(k), "%s: naya kaam" % nm(login), a["text"] + (" · " + hindi_day(a["due"], now.date()) if a["due"] else ""), "task-%d" % tid, "t%d" % tid, at=now)
            for r in kept:
                con.execute("UPDATE aaj_task SET state='open', state_at=?, state_by=? WHERE id=?", (at, login, r["id"]))
            xset(con, free, removed=1)
            for r in free:
                con.execute("UPDATE aaj_task SET state='closed', state_at=?, state_by=? WHERE id=?", (at, login, r["id"]))
            left = group_rows(con, gid)                                  # the job keeps its number; with 'each', the others become jobs of their own
            first = next((r["id"] for r in left if r["id"] == gid), left[0]["id"])
            for r in left:
                con.execute("UPDATE task_x SET mode=?, gid=?, own_seen=? WHERE task_id=?", (mode if len(left) > 1 else "", gid if (mode == "either" or r["id"] == first) else r["id"], at, r["id"]))
        elif op == "job_remind":
            say("remind")
            ring(con, who, "Dr Manoj ne yaad dilaya" if login == "manoj" else "%s ne yaad dilaya" % nm(login), a["text"], tag, ref, at=now)
        else:
            raise Say("That did not work.")
    elif op == "msg_add":
        if not text:
            raise Say("Write the message first.")
        toall = bool(b.get("all"))
        to = [p["key"] for p in roster(con)] if toall else to
        if not to:
            raise Say("Choose who gets it.")
        msg_add(con, login, text, to, toall, photo, now)
    elif op == "msgs_seen":
        con.execute("UPDATE task_msg SET own_seen=? WHERE removed=0", (at,))
    elif op.startswith("msg_"):
        got = q(con, "SELECT * FROM task_msg WHERE id=? AND removed=0", (b.get("id") if isinstance(b.get("id"), int) else -1,))
        if not got:
            raise Say("That message is no longer there.")
        m = got[0]
        T = q(con, "SELECT * FROM task_msg_to WHERE msg_id=?", (m["id"],))
        if op == "msg_remind":
            ring(con, [r["login"] for r in T if not r["read_at"]], "Dr Manoj ka message — padhiye", m["text"], "msg-%d" % m["id"], "m%d" % m["id"], at=now)
        elif op == "msg_reply":
            if not text:
                raise Say("Write something first.")
            con.execute("INSERT INTO task_msg_say (msg_id, by_whom, at, text, photo) VALUES (?,?,?,?,?)", (m["id"], login, at, text, photo))
            spoke = {r["by_whom"] for r in q(con, "SELECT DISTINCT by_whom FROM task_msg_say WHERE msg_id=?", (m["id"],))} - {login}
            back = [r["login"] for r in T if r["login"] in spoke] or [r["login"] for r in T]
            for k in back:
                con.execute("UPDATE task_msg_to SET read_at='' WHERE msg_id=? AND login=?", (m["id"], k))
            con.execute("UPDATE task_msg SET own_seen=? WHERE id=?", (at, m["id"]))
            ring(con, back, "Dr Manoj ka jawab", text, "msg-%d" % m["id"], "m%d" % m["id"], at=now)
        elif op == "msg_remove":
            con.execute("UPDATE task_msg SET removed=1 WHERE id=?", (m["id"],))
        else:
            raise Say("That did not work.")
    elif op == "set":
        k, v = str(b.get("key") or ""), b.get("value")
        if k == "speak" and v in ("hi-IN", "en-IN"):
            put_setting(con, k, v)
        elif k == "answers":
            put_setting(con, k, "1" if v else "0")
        elif k == "hide" and isinstance(v, list):
            put_setting(con, k, ",".join(sorted({x for x in v if isinstance(x, str) and LOGIN.match(x)})))
        else:
            raise Say("That did not work.")
    else:
        raise Say("That did not work.")
    con.commit()


# ------------------------------------------------------------------------------------------------ a staff member's list
def staff_data(con, login, now=None):
    now = now or now_()
    today = now.date().isoformat()
    ks = keys_of(login)
    rows = job_rows(con, "t.person IN (%s) AND (t.state='open' OR (t.state IN ('done','cant') AND t.state_at >= ?))" % ",".join("?" * len(ks)), ks + [today])
    ns = notes_of(con, [r["id"] for r in rows])
    out, ended = [], []
    for r in rows:
        mates = [nm(o["person"]) for o in group_rows(con, r["gid"]) if o["id"] != r["id"] and o["state"] != "closed"] if r["mode"] == "either" else []
        late = bool(r["due"] and r["due"] < today)
        words = [n for n in ns.get(r["id"], []) if n["kind"] in ("reply", "reopen", "note", "cant") and n["note"]]
        j = dict(id=r["id"], text=r["text"], photo=r["photo"], due=r["due"], day=hindi_day(r["due"], now.date()), state=r["state"],
                 tone="r" if late else ("n" if not r["due"] else ("a" if r["due"] == today else ("b" if hindi_day(r["due"], now.date()) == "Kal tak" else "t"))),
                 who=("aap ya " + " ya ".join(mates)) if mates else "", by=("" if r["by_whom"] == "manoj" else nm(r["by_whom"]) + " ne diya"),
                 ask=hindi_day(r["ask"], now.date()) if r["ask"] else "", seen=bool(r["seen_at"]),
                 says=[dict(by="Aap" if n["by_whom"] == login else nm(n["by_whom"]), note=n["note"], his=n["kind"] in ("reply", "reopen")) for n in words[-3:]],
                 undo=bool(r["state"] in ("done", "cant") and r["state_by"] == login))
        (out if r["state"] == "open" else ended).append(j)
    out.sort(key=lambda j: ("rabtn".index(j["tone"]), j["due"], j["id"]))
    ms = messages(con, login, 200)
    return dict(ok=True, version=VERSION, login=login, name=nm(login), today=today, jobs=out, done=ended, msgs=[m for m in ms if not m["read_at"]],
                read=[m for m in ms if str(m["read_at"])[:10] == today], late=sum(1 for j in out if j["tone"] == "r"), speak="hi-IN")


def answer(con, login, b, now=None):
    now = now or now_()
    at, act, text = iso(now), str(b.get("act") or ""), clean(b.get("note"), 500)
    photo = str(b.get("photo") or "")
    if photo and not con.execute("SELECT 1 FROM task_photo WHERE id=?", (photo,)).fetchone():
        photo = ""
    ks = keys_of(login)
    if act == "seen":
        for r in job_rows(con, "t.state='open' AND t.person IN (%s)" % ",".join("?" * len(ks)), ks):
            if not r["seen_at"]:
                xset(con, [r], seen_at=at)
    elif b.get("msg") is not None:
        mid = b.get("msg") if isinstance(b.get("msg"), int) else -1
        if not q(con, "SELECT 1 x FROM task_msg_to o JOIN task_msg m ON m.id=o.msg_id WHERE o.msg_id=? AND o.login=? AND m.removed=0", (mid, login)):
            raise Say("Yeh message ab nahin hai.")
        if act == "reply":
            if not text and not photo:
                raise Say("Pehle jawab likhiye ya boliye.")
            con.execute("INSERT INTO task_msg_say (msg_id, by_whom, at, text, photo) VALUES (?,?,?,?,?)", (mid, login, at, text or "Photo", photo))
            if setting(con, "answers") == "1":
                ring(con, ["manoj"], "%s answered" % nm(login), text or "Photo", "msg-%d" % mid, "", HOME + "?s=messages", now)
        elif act != "read":
            raise Say("Yeh nahin ho paaya. Dobara kijiye.")
        con.execute("UPDATE task_msg_to SET read_at=? WHERE msg_id=? AND login=?", (at, mid, login))
    else:
        tid = b.get("task") if isinstance(b.get("task"), int) and not isinstance(b.get("task"), bool) else -1
        got = [r for r in job_rows(con, "t.id=?", (tid,)) if r["person"] in ks]
        if not got:
            raise Say("Yeh kaam ab aapki list mein nahin hai.")
        t = got[0]
        if act == "undo":
            if t["state"] not in ("done", "cant"):
                raise Say("Yeh kaam band ho chuka hai.")
            con.execute("UPDATE aaj_task SET state='open', state_at=?, state_by=? WHERE id=?", (at, login, tid))
            note(con, t, login, "undo", "", at)
            if t["mode"] == "either":
                for o in group_rows(con, t["gid"]):
                    if o["id"] != tid and o["state"] == "closed" and o["state_by"] == t["state_by"]:
                        con.execute("UPDATE aaj_task SET state='open', state_at=?, state_by=? WHERE id=?", (at, login, o["id"]))
        else:
            if t["state"] == "closed":
                raise Say("Yeh kaam band ho chuka hai.")
            if act not in ("done", "cant", "note", "ask"):
                raise Say("Yeh nahin ho paaya. Dobara kijiye.")
            if act == "note" and not text and not photo:
                raise Say("Pehle likhiye ya boliye.")
            if act == "ask":
                day = (now.date() + dt.timedelta(days=1)).isoformat()
                xset(con, [t], ask=day, ask_by=login, ask_at=at)
                note(con, t, login, "ask", day, at)
            else:
                note(con, t, login, act, text + (("[photo:%s]" % photo) if photo else ""), at)
                if act in ("done", "cant"):
                    con.execute("UPDATE aaj_task SET state=?, state_at=?, state_by=? WHERE id=?", (act, at, login, tid))
            if not t["seen_at"]:
                xset(con, [t], seen_at=at)
            after(con, tid, act, login, "" if act == "ask" else text, now)
    con.commit()


# ------------------------------------------------------------------------------------------------ the five-minute run (escalate.py)
def late_items(con, today):
    """The late jobs as lines of 'Staff jobs late': one for each job, on the list of its first holder. A job whose other day waits for his word is his, not theirs."""
    out, seen = [], set()
    for r in job_rows(con, "t.state='open' AND t.due<>'' AND t.due < ?", (today,)):
        if r["gid"] in seen:
            continue
        g = [x for x in group_rows(con, r["gid"]) if x["state"] == "open"]
        if any(x["ask"] for x in g):
            continue
        seen.add(r["gid"])
        out.append(dict(id="task.%d" % r["gid"], person=r["person"], kind="sql", n=1, since=r["due"], late=True, err=None, soft=False, fact=False,
                        en="Job: %s%s" % (r["text"], (" (%s)" % " or ".join(nm(x["person"]) for x in g)) if len(g) > 1 else ""), hi=r["text"], door=HOME, tile="Tasks"))
    return out


def tick(con, now, flagged=()):
    """His own reminders (from 08:00), and each late job's holder once a day when its hour has come. `flagged` = the ids escalate has flagged. Returns how many rings."""
    ensure(con)
    today, n = now.date().isoformat(), 0
    if now.hour >= 8:
        for r in q(con, "SELECT * FROM my_item WHERE removed='' AND done_at='' AND due<>'' AND due<=? AND told=''", (today,)):
            ring(con, [r["login"]], "For today", r["text"], "mine-%d" % r["id"], "", HOME + "?s=mine", now)
            con.execute("UPDATE my_item SET told=? WHERE id=?", (today, r["id"]))
            n += 1
    for lid in flagged:
        m = re.match(r"^task\.(\d+)$", str(lid))
        for r in (group_rows(con, int(m.group(1))) if m else []):
            if r["state"] != "open" or r["reminded"] == today:
                continue
            ring(con, phones_of(r["person"]), "Yeh kaam late hai", r["text"] + " · " + hindi_day(r["due"], now.date()), "task-%d" % r["id"], "t%d" % r["id"], at=now)
            xset(con, [r], reminded=today)
            note(con, r, "auto", "auto", "", iso(now))
            n += 1
    old = iso(now - dt.timedelta(days=PHOTO_DAYS))                      # a picture goes 60 days after its job is closed; its place in the history stays
    con.execute("UPDATE task_photo SET data=NULL WHERE data IS NOT NULL AND at < ? AND id NOT IN (SELECT x.photo FROM task_x x JOIN aaj_task t ON t.id=x.task_id "
                "WHERE t.state<>'closed') AND id NOT IN (SELECT photo FROM my_item WHERE removed='') "
                "AND id NOT IN (SELECT p.photo FROM my_pic p JOIN my_item i ON i.id=p.item_id WHERE i.removed='')", (old,))
    con.commit()
    return n


# ------------------------------------------------------------------------------------------------ the doors
def init(app, db_getter, require_fn, current_user_fn):
    from flask import Blueprint, Response, jsonify, redirect, request     # noqa: PLC0415
    bp = Blueprint("task_desk", __name__)
    mod = sys.modules.get(app.import_name) or sys.modules.get("finance_app") or sys.modules.get("__main__")
    have = getattr(mod, "IDENTITY_ONLY_PATHS", None)
    if isinstance(have, tuple):                                         # signed in is enough to ask; each door below asks who it is
        mod.IDENTITY_ONLY_PATHS = have + tuple(p for p in PATHS if p not in have)

    def who():
        lg = str((current_user_fn() or {}).get("user") or "").strip().lower()
        owner, _e = require_fn("checker", unit="packs")
        return lg, bool(owner)

    def ns(r):
        r.headers["Cache-Control"] = "no-store"
        return r

    def base():
        con = db_getter()
        path = next((r[2] for r in con.execute("PRAGMA database_list").fetchall() if r[1] == "main"), "") or FDB
        ensure(con, path)
        return con, path

    def body():
        b = request.get_json(silent=True) if request.is_json else None
        return b if isinstance(b, dict) else None

    def no(words, code=400):
        return ns(jsonify(ok=False, error=words)), code

    def ring_now(con, path):
        if con.execute("SELECT 1 FROM task_push WHERE tried_at='' LIMIT 1").fetchone():
            _start_sender(path)

    def as_of(lg, owner):
        a = str(request.args.get("as") or "").strip().lower()
        return (a, True) if (owner and LOGIN.match(a)) else (lg, False)

    def send(path, code=200):
        try:
            with open(path, encoding="utf-8") as fh:
                return ns(Response(fh.read(), status=code, mimetype="text/html"))
        except OSError:
            return Response("This page could not be opened just now.", status=500, mimetype="text/plain")

    def script(mark):
        """One of the two scripts of task_staff.html: kept in that one file, because the nightly bundle carries the .html."""
        try:
            with open(STAFF, encoding="utf-8") as fh:
                m = re.search(r"<script id=\"%s\"[^>]*>(.*?)</script>" % mark, fh.read(), re.S)
        except OSError:
            m = None
        return ns(Response(m.group(1) if m else "", mimetype="application/javascript"))

    @bp.route(HOME)
    def s1519_page():
        lg, owner = who()
        return send(PAGE if (owner and not request.args.get("as")) else STAFF)

    @bp.route(HOME + "/api/state")
    def s1519_state():
        lg, owner = who()
        if not owner:
            return no("owner_only", 403)
        con, _p = base()
        return ns(jsonify(**state(con, lg)))

    @bp.route(HOME + "/api/do", methods=["POST"])
    def s1519_do():
        lg, owner = who()
        b = body()
        if not owner:
            return no("owner_only", 403)
        if b is None:
            return no("That did not work.")
        con, path = base()
        try:
            do(con, lg, b)
        except Say as e:
            con.rollback()
            return no(str(e))
        ring_now(con, path)
        return ns(jsonify(**state(con, lg)))

    @bp.route(HOME + "/api/line")
    def s1519_line():
        lg, owner = who()
        con, _p = base()
        if owner:
            t = now_().date().isoformat()
            pull_voicenotes(con, lg, iso(now_()))
            return ns(jsonify(ok=True, owner=True, **counts(jobs(con, t), mine(con, lg, t), messages(con))))
        d = staff_data(con, lg)
        return ns(jsonify(ok=True, owner=False, jobs=len(d["jobs"]), late=d["late"], msgs=len(d["msgs"])))

    @bp.route(HOME + "/api/staff")
    def s1519_staff():
        lg, owner = who()
        lg, view = as_of(lg, owner)
        con, _p = base()
        return ns(jsonify(view_as=view, **staff_data(con, lg)))

    @bp.route(HOME + "/api/answer", methods=["POST"])
    def s1519_answer():
        lg, owner = who()
        b = body()
        if owner or not lg:
            return no("Yeh staff ke liye hai.", 403)
        if b is None:
            return no("Yeh nahin ho paaya. Dobara kijiye.")
        con, path = base()
        try:
            answer(con, lg, b)
        except Say as e:
            con.rollback()
            return no(str(e))
        ring_now(con, path)
        return ns(jsonify(view_as=False, **staff_data(con, lg)))

    @bp.route(HOME + "/api/photo", methods=["GET", "POST"])
    def s1519_photo():
        lg, _o = who()
        con, _p = base()
        if request.method == "GET":
            r = con.execute("SELECT kind, data FROM task_photo WHERE id=?", (str(request.args.get("id") or ""),)).fetchone()
            if not r or r[1] is None:
                return Response("The photo is no longer kept.", status=404, mimetype="text/plain")
            out = Response(bytes(r[1]), mimetype=r[0])
            out.headers["Cache-Control"] = "private, max-age=86400"
            out.headers["X-Content-Type-Options"] = "nosniff"
            return out
        b = body() or {}
        try:
            raw = base64.b64decode(str(b.get("data") or "").split(",")[-1], validate=True)
        except ValueError:
            raw = b""
        kind = "image/jpeg" if raw[:3] == b"\xff\xd8\xff" else ("image/png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "")
        if not kind or len(raw) > PHOTO_MAX:
            return no("The photo could not be taken. Try again.")
        pid = secrets.token_hex(12)
        con.execute("INSERT INTO task_photo (id, by_whom, at, kind, data) VALUES (?,?,?,?,?)", (pid, lg, iso(now_()), kind, sqlite3.Binary(raw)))
        con.commit()
        return ns(jsonify(ok=True, id=pid))

    @bp.route(HOME + "/api/staff.js")
    def s1519_staff_js():
        return script("s1519staff")

    @bp.route(HOME + "/api/bar.js")
    def s1519_bar_js():
        return script("s1519bar")

    @bp.route(HOME + "/api/font")
    def s1519_font():
        f = str(request.args.get("f") or "")
        if not re.match(r"^(hind|poppins)-(latin|devanagari)-(400|500|600|700)$", f):
            return Response("", status=404)
        try:
            with open(os.path.join(FONTS, f + ".woff2"), "rb") as fh:
                out = Response(fh.read(), mimetype="font/woff2")
        except OSError:
            return Response("", status=404)
        out.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return out

    app.register_blueprint(bp)
    _ = redirect


if __name__ == "__main__":
    if "--send" in sys.argv:
        print("%d alert(s) tried" % send_waiting())
    elif "--init" in sys.argv:
        c = sqlite3.connect(FDB, timeout=30)
        ensure(c)
        c.close()
        print("tables ready")
    else:
        raise SystemExit("task_desk.py is mounted by aaj_kaam.py; --send rings what waits")
