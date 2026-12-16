#!/usr/bin/env python3
"""cleanup_plan.py -- S1404_PLAN_CARD (the parent, S722, 16-Dec-2026; the owner's YES 08:53 and 'card final' 11:52 on mock-up M2RCeCApPEmLUaUe96GUxZ, board
CleanupCard). The clean-up plan of all four projects, live here (D202): one card on his Command console, pending first, done folded.

  GET  /finance/console/api/plan    the plan as the card draws it (his login alone: the console's own gate)
  POST /finance/console/api/plan    {act, ...}  -- his three buttons: first / unfirst . hold / unhold . note {id, text};
                                    a session, from his login: set {id, fields} (a new id makes a step) . done / undone {id, kit} . project {project, line}
  GET  /finance/console/plan.js     the card's drawing; owner_console.html hands it a place (planPut)
  python3 cleanup_plan.py --done <step> --kit <KIT>     an install marks its own step done
  python3 cleanup_plan.py --morning [--dry]             cron 07:15: one line on his phone (done . today . what is needed . what remains)
  python3 cleanup_plan.py --list                        the plan in text

Three tables of its own in finance.db: plan_step, plan_project, plan_log (every change: when, who, what). 'Waiting for you' is worked out, never typed: a step
with something needed from him whose date is tomorrow or earlier. Off (the morning line only): /root/finance/_off/S1404_PUSH. No patient data."""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

KIT = "S1404_PLAN_CARD"
FIN = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("PLAN_FINANCE_DB") or os.path.join(FIN, "finance.db")
PORTAL_DIR = os.environ.get("PLAN_PORTAL_DIR") or "/root/portal"
PUSH_OFF = os.environ.get("S1404_PUSH_OFF") or "/root/finance/_off/S1404_PUSH"
SCHEMA = ("CREATE TABLE IF NOT EXISTS plan_step (id TEXT PRIMARY KEY, project TEXT NOT NULL, ord REAL NOT NULL, day TEXT NOT NULL, what TEXT NOT NULL, "
          "model TEXT NOT NULL DEFAULT 'O', need TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'todo', done_on TEXT NOT NULL DEFAULT '', "
          "kit TEXT NOT NULL DEFAULT '', counted INTEGER NOT NULL DEFAULT 1, proposed INTEGER NOT NULL DEFAULT 0, first_at TEXT NOT NULL DEFAULT '', "
          "note TEXT NOT NULL DEFAULT '', note_at TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT '')",
          "CREATE TABLE IF NOT EXISTS plan_project (key TEXT PRIMARY KEY, ord INTEGER NOT NULL, name TEXT NOT NULL, line TEXT NOT NULL DEFAULT '', "
          "cls TEXT NOT NULL DEFAULT 'a', updated_at TEXT NOT NULL DEFAULT '')",
          "CREATE TABLE IF NOT EXISTS plan_log (id INTEGER PRIMARY KEY, at TEXT NOT NULL, by_whom TEXT NOT NULL, step TEXT NOT NULL, act TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '')")
COLS = ("id", "project", "ord", "day", "what", "model", "need", "state", "done_on", "kit", "counted", "proposed", "first_at", "note", "note_at", "updated_at")
ID = re.compile(r"^[a-z0-9_-]{1,24}$")
DAY = re.compile(r"^20\d\d-\d\d-\d\d$")
MODEL = {"O": "Opus 5.5", "F": "Fable"}


def now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None)


def stamp(t=None):
    return (t or now()).strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------ the plan as it stood when the card was made (CLEANUP_PLAN_AND_PROGRESS, 16-Dec-2026)
_P = (("parent", 1, "This project", "", "a", "2026-12-16 11:05:00"),
      ("sanj", 2, "Sanjeevni", "own plan under way", "a", "2026-12-16 08:50:00"),
      ("nk", 3, "NK Pathology", "main part done", "g", "2026-12-16 07:50:00"),
      ("scan", 4, "Scan App", "review waits for your word", "w", "2026-12-16 08:50:00"))
_D = "2026-12-16"
_S = (  # id, project, day, what, model, need, done, kit, counted, proposed
    ("p0", "parent", _D, "The review and the build plans", "F", "", 1, "", 1, 0),
    ("p1", "parent", _D, "Call Console opens twice as fast", "O", "", 1, "S1400", 1, 0),
    ("p2", "parent", _D, "Common home frame, part 1", "O", "", 1, "S1401", 1, 0),
    ("p3", "parent", _D, "Common home frame, part 2", "O", "", 1, "S1402", 1, 0),
    ("p4", "parent", _D, "Shivani’s new home", "O", "", 1, "S1403", 1, 0),
    ("p1b", "parent", "2026-12-17", "This card, on your Command console", "O", "", 0, "", 1, 0),
    ("p4b", "parent", "2026-12-17", "Shivani’s Call Console page: missed calls on top, today’s follow-ups apart", "O", "your FINAL on its mock-up", 0, "", 0, 0),
    ("p5", "parent", "2026-12-18", "Alisha’s new home", "O", "your FINAL on its mock-up", 0, "", 1, 0),
    ("p6", "parent", "2026-12-19", "Command console: tidied inside, nothing you see changes", "O", "", 0, "", 1, 0),
    ("p7", "parent", "2026-12-19", "The notices: tidied inside", "O", "", 0, "", 1, 0),
    ("p8", "parent", "2026-12-20", "Patient record page and Check karein: tidied inside", "O", "", 0, "", 1, 0),
    ("p9", "parent", "2026-12-21", "X-ray pages: tidied inside", "O", "", 0, "", 1, 0),
    ("p10", "parent", "2026-12-22", "Five small files: tidied inside", "O", "", 0, "", 1, 0),
    ("p11", "parent", "2026-12-23", "Unused files moved to an archive", "O", "", 0, "", 1, 0),
    ("p12", "parent", "2026-12-24", "The short stall every five minutes: found and removed", "O", "", 0, "", 1, 0),
    ("p13", "parent", "2026-12-24", "Health check for the DTH laptop", "O", "", 0, "", 1, 0),
    ("p14", "parent", "2026-12-25", "Plan: the call list straight from the server", "F", "open the chat on Fable", 0, "", 1, 0),
    ("p16", "parent", "2026-12-25", "Help centre: the outline", "F", "your eye on the outline", 0, "", 1, 1),
    ("p15", "parent", "2026-12-26", "Measured again: before and after", "O", "", 0, "", 1, 0),
    ("p17", "parent", "2026-12-27", "Help centre, built, one home at a time", "O", "your FINAL on the mock-up and the wording", 0, "", 1, 1),
    ("c1", "scan", "2026-12-22", "Scan App: its review, in its own chat", "F", "open that chat on Fable", 0, "", 1, 0),
    ("c2", "scan", "2026-12-28", "Scan App: its files tidied inside, about 7 installs", "O", "", 0, "", 1, 0),
    ("n1", "nk", _D, "NK Pathology: two files put in order", "O", "", 1, "S1398, S1399", 1, 0),
    ("n2", "nk", "2027-01-01", "NK Pathology: three more files", "O", "", 0, "", 1, 0),
    ("s1", "sanj", "2026-12-27", "Sanjeevni: its clean-up plan finished and checked, in its own chat", "F", "open that chat on Fable", 0, "", 1, 0),
    ("s2", "sanj", "2027-01-03", "Sanjeevni: its files tidied inside, about 14 installs", "O", "", 0, "", 1, 0))


def ensure(con):
    """The tables, and the plan in them once (an empty table only)."""
    for s in SCHEMA:
        con.execute(s)
    if con.execute("SELECT 1 FROM plan_step LIMIT 1").fetchone() is None:
        con.executemany("INSERT INTO plan_project (key, ord, name, line, cls, updated_at) VALUES (?,?,?,?,?,?)", _P)
        t = stamp()
        con.executemany("INSERT INTO plan_step (id, project, ord, day, what, model, need, state, done_on, kit, counted, proposed, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [(i, p, n, d, w, m, q, "done" if x else "todo", d if x else "", k, c, pr, t) for n, (i, p, d, w, m, q, x, k, c, pr) in enumerate(_S, 1)])
        con.execute("INSERT INTO plan_log (at, by_whom, step, act, detail) VALUES (?,?,?,?,?)", (t, KIT, "", "seed", "%d steps" % len(_S)))
    con.commit()


# ------------------------------------------------------------------ reading
def steps(con):
    return [dict(zip(COLS, r)) for r in con.execute("SELECT %s FROM plan_step ORDER BY CASE WHEN first_at<>'' THEN 0 ELSE 1 END, first_at, day, ord" % ", ".join(COLS))]


def plan(con, t=None):
    t = t or now()
    soon, al = (t.date() + dt.timedelta(days=1)).isoformat(), steps(con)
    todo = [s for s in al if s["state"] == "todo"]
    wait = [s for s in todo if s["need"] and s["day"] <= soon]
    own = [s for s in al if s["project"] == "parent" and s["counted"]]
    prj = [dict(zip(("key", "name", "line", "cls", "updated_at"), r)) for r in con.execute("SELECT key, name, line, cls, updated_at FROM plan_project ORDER BY ord")]
    for p in prj:
        if p["key"] == "parent":
            p["line"] = "%d of %d" % (sum(1 for s in own if s["state"] == "done"), len(own))
    w = {s["id"] for s in wait}
    return dict(ok=True, kit=KIT, today=t.date().isoformat(), done_n=sum(1 for s in own if s["state"] == "done"), total_n=len(own), projects=prj, waiting=wait,
                next=[s for s in todo if s["project"] == "parent" and s["id"] not in w], others=[s for s in todo if s["project"] != "parent" and s["id"] not in w],
                hold=[s for s in al if s["state"] == "hold"], done=sorted((s for s in al if s["state"] == "done"), key=lambda s: (s["done_on"], s["ord"]), reverse=True))


# ------------------------------------------------------------------ changing
def change(con, b, by, t=None):
    """One change, logged; ValueError says why not."""
    at, act, sid = stamp(t), str(b.get("act") or ""), str(b.get("id") or "").strip().lower()
    if act == "project":
        k, line = str(b.get("project") or ""), " ".join(str(b.get("line") or "").split())[:60]
        if con.execute("UPDATE plan_project SET line=?, cls=?, updated_at=? WHERE key=?", (line, b.get("cls") if b.get("cls") in ("a", "g", "w") else "a", at, k)).rowcount != 1:
            raise ValueError("no such project")
        con.execute("INSERT INTO plan_log (at, by_whom, step, act, detail) VALUES (?,?,?,?,?)", (at, by, "", "project", k + ": " + line))
        con.commit()
        return "Saved."
    if not ID.match(sid):
        raise ValueError("no such step")
    row = con.execute("SELECT state, project FROM plan_step WHERE id=?", (sid,)).fetchone()
    if row is None and act != "set":
        raise ValueError("no such step")
    det, say = "", "Saved."
    if act in ("first", "unfirst"):
        if row[0] != "todo":
            raise ValueError("this step is not waiting to be done")
        con.execute("UPDATE plan_step SET first_at=? WHERE id=?", (at if act == "first" else "", sid))
        say = "It goes first." if act == "first" else "Back in its place."
    elif act in ("hold", "unhold"):
        if row[0] != ("todo" if act == "hold" else "hold"):
            raise ValueError("this step is not %s" % ("waiting to be done" if act == "hold" else "on hold"))
        con.execute("UPDATE plan_step SET state=?, first_at='' WHERE id=?", ("hold" if act == "hold" else "todo", sid))
        say = "On hold." if act == "hold" else "Back on the list."
    elif act == "note":
        det = " ".join(str(b.get("text") or "").split())[:400]
        con.execute("UPDATE plan_step SET note=?, note_at=? WHERE id=?", (det, at if det else "", sid))
        say = "Note saved." if det else "Note removed."
    elif act in ("done", "undone"):
        det = str(b.get("kit") or "")[:40]
        if act == "done" and row[0] == "done":
            return "It was done already."
        con.execute("UPDATE plan_step SET state=?, done_on=?, kit=CASE WHEN ?<>'' THEN ? ELSE kit END, first_at='' WHERE id=?",
                    ("done" if act == "done" else "todo", at[:10] if act == "done" else "", det, det, sid))
    elif act == "set":
        f = b.get("fields") if isinstance(b.get("fields"), dict) else {}
        v = {}
        for k, x in f.items():
            if k in ("what", "need", "kit"):
                v[k] = " ".join(str(x).split())[:160]
            elif k == "day" and DAY.match(str(x)) or k == "model" and x in MODEL or k == "project" and con.execute("SELECT 1 FROM plan_project WHERE key=?", (str(x),)).fetchone():
                v[k] = str(x)
            elif k in ("counted", "proposed"):
                v[k] = 1 if x else 0
            elif k == "ord" and isinstance(x, (int, float)):
                v[k] = x
            else:
                raise ValueError("%s is not as it should be" % str(k)[:20])
        if row is None:
            if not all(v.get(k) for k in ("project", "day", "what")):
                raise ValueError("a new step needs its project, its date and its words")
            v.setdefault("ord", con.execute("SELECT COALESCE(MAX(ord), 0) + 1 FROM plan_step").fetchone()[0])
            con.execute("INSERT INTO plan_step (id, %s) VALUES (?%s)" % (", ".join(v), ",?" * len(v)), [sid] + list(v.values()))
            row = ("todo", v["project"])
        elif v:
            con.execute("UPDATE plan_step SET %s WHERE id=?" % ", ".join(k + "=?" for k in v), list(v.values()) + [sid])
        det = json.dumps(v, ensure_ascii=False)[:400]
    else:
        raise ValueError("no such button")
    con.execute("UPDATE plan_step SET updated_at=? WHERE id=?", (at, sid))
    con.execute("UPDATE plan_project SET updated_at=? WHERE key=?", (at, row[1]))
    con.execute("INSERT INTO plan_log (at, by_whom, step, act, detail) VALUES (?,?,?,?,?)", (at, by, sid, act, det))
    con.commit()
    return say


# ------------------------------------------------------------------ the morning line
def dm(iso):
    d = dt.date.fromisoformat(iso)
    return "%d-%s" % (d.day, ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")[d.month - 1])


def morning_words(p):
    """(title, body) -- or None when nothing is left to do."""
    n = [s for s in p["waiting"] + p["next"] if s["project"] == "parent"]
    n.sort(key=lambda s: (s["first_at"] == "", s["first_at"], s["day"], s["ord"]))
    if not n:
        return None
    s, left = n[0], p["total_n"] - p["done_n"]
    when = "Today" if s["day"] <= p["today"] else "Next, " + dm(s["day"])
    need = [x["what"] + " — " + x["need"] for x in p["waiting"]]
    return ("Clean-up plan · %d of %d done" % (p["done_n"], p["total_n"]),
            ("%s: %s (%s). " % (when, s["what"], MODEL.get(s["model"], s["model"])) + ("Needs you: %s. " % "; ".join(need) if need else "Nothing needed from you. ") + "%d left." % left)[:240])


def morning(db=None, dry=False, pusher=None, t=None):
    """Once a day. A push that reached no phone leaves no mark, so a second run may try again."""
    t = t or now()
    con = sqlite3.connect(db or DB, timeout=20)
    try:
        ensure(con)
        if os.path.exists(PUSH_OFF):
            return "off"
        if con.execute("SELECT 1 FROM plan_log WHERE act='morning' AND substr(at,1,10)=?", (t.date().isoformat(),)).fetchone():
            return "told already today"
        w = morning_words(plan(con, t))
        if w is None:
            return "nothing left to say"
        if dry:
            return "%s | %s" % w
        if pusher is None:
            sys.path.insert(0, PORTAL_DIR)
            import ring_common as rc                     # noqa: PLC0415 -- the portal's own sender, as escalate.py
            pusher = rc.push_user
        s, f = pusher("manoj", {"title": w[0], "body": w[1], "url": "/finance/console#s-plan", "tag": "s1404-plan", "ttl": 21600})
        if s:
            con.execute("INSERT INTO plan_log (at, by_whom, step, act, detail) VALUES (?,?,?,?,?)", (stamp(t), "cron", "", "morning", w[1]))
            con.commit()
        return "sent to %d, failed %d" % (s, f)
    finally:
        con.close()


# ------------------------------------------------------------------ the doors
def init(app, db_getter, require_fn, unit="packs"):
    from flask import Blueprint, Response, jsonify, request            # noqa: PLC0415
    bp = Blueprint("cleanup_plan", __name__)

    def out(d, code=200):
        r = jsonify(d)
        r.headers["Cache-Control"] = "no-store"
        return r, code

    @bp.route("/finance/console/api/plan")
    def plan_get():
        _u, err = require_fn("checker", unit=unit)
        if err:
            return err
        con = db_getter()
        if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='plan_log'").fetchone() is None:
            ensure(con)
        return out(plan(con))

    @bp.route("/finance/console/api/plan", methods=["POST"])
    def plan_post():
        u, err = require_fn("checker", unit=unit)
        if err:
            return err
        b = request.get_json(silent=True)                              # a page of another site cannot send this type
        if not isinstance(b, dict):
            return out(dict(ok=False, error="nothing was sent"), 400)
        con = db_getter()
        try:
            ensure(con)
            say = change(con, b, str((u or {}).get("user") or "manoj"))
        except ValueError as e:
            con.rollback()
            return out(dict(ok=False, error=str(e)), 400)
        except sqlite3.Error as e:
            con.rollback()
            print("S1404 plan not saved: %r" % (e,), file=sys.stderr)
            return out(dict(ok=False, error="not saved, try again in a minute"), 503)
        return out(dict(plan(con), note=say))

    @bp.route("/finance/console/plan.js")
    def plan_js():
        _u, err = require_fn("checker", unit=unit)
        if err:
            return err
        r = Response(JS, mimetype="application/javascript")
        r.headers["Cache-Control"] = "no-cache"
        return r

    app.register_blueprint(bp)


JS = r"""/* S1404_PLAN_CARD -- the Clean-up plan on the Command console. Drawn once and kept: the console hands it a place at every drawing (planPut). */
(function(){
var P=null,node=null,host=null,opened={},openRow='',folds={},draft={},lost=null,said={};
var MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function dm(s){var m=/^\d{4}-(\d\d)-(\d\d)/.exec(String(s||''));return m?(Number(m[2])+'-'+MON[Number(m[1])-1]):'';}
function dh(s){return dm(s)+(String(s||'').length>=16?(' '+String(s).slice(11,16)):'');}
var css=el('style',null,
'.pl .in{background:var(--paper);border-top:1px solid var(--line)}.pl .prj{display:flex;flex-wrap:wrap;gap:8px;padding:10px 12px;background:var(--open-bg)}'+
'.pl .pj{flex:1 1 130px;min-width:0;display:flex;flex-direction:column;gap:2px;text-align:left;font:inherit;background:var(--paper);color:var(--fg);border:1px solid var(--line);border-top:4px solid var(--accent);border-radius:8px;padding:8px 10px;cursor:pointer}'+
'.pl .pj b{font-size:.88rem}.pl .pj i{font-style:normal;font-size:.82rem;font-weight:700;color:var(--accent)}.pl .pj span{font-size:.75rem;color:var(--muted)}.pl .pj.g{border-top-color:var(--good)}.pl .pj.g i{color:var(--good)}.pl .pj.w{border-top-color:var(--warn)}.pl .pj.w i{color:var(--warn-ink)}'+
'.pl .gh{display:flex;justify-content:space-between;align-items:baseline;padding:12px 12px 6px;font-size:.75rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}.pl .gh span+span{text-transform:none;letter-spacing:0;font-weight:600}'+
'.pl .rw{display:grid;grid-template-columns:58px minmax(0,1fr) auto;gap:10px;align-items:center;width:100%;min-height:46px;padding:8px 12px;border:0;border-top:1px solid var(--line);background:var(--paper);color:var(--fg);font:inherit;text-align:left;cursor:pointer}.pl .rw.nd{background:var(--warn-soft)}'+
'.pl .rw>b{font-size:.82rem;white-space:nowrap}.pl .rw .wh{display:block;font-size:.92rem;line-height:1.35;overflow-wrap:break-word}.pl .rw .ny{display:block;font-size:.82rem;font-weight:600;color:var(--warn-ink)}.pl .rw .sm{display:block;font-size:.76rem;color:var(--muted)}.pl .rw .rt{display:flex;align-items:center;gap:8px;color:var(--muted)}'+
'.pl .md{font-size:.75rem;font-weight:600;border-radius:6px;padding:2px 8px;background:var(--chip);color:var(--fg);white-space:nowrap}.pl .md.f{background:#ebe4f8;color:#4a2f86}'+
'.pl .op{padding:4px 12px 12px;background:var(--paper);display:flex;flex-direction:column;gap:8px}.pl .op .r{display:flex;gap:8px;flex-wrap:wrap}.pl .op button{font:inherit;font-size:.86rem;font-weight:600;min-height:42px;padding:0 16px;border-radius:8px;border:1px solid var(--accent);background:var(--paper);color:var(--accent);cursor:pointer}.pl .op button.s{background:var(--accent);color:var(--accent-ink)}.pl .op button:disabled{opacity:.55}'+
'.pl .op input{flex:1 1 180px;min-width:0;font:inherit;font-size:1rem;min-height:42px;border:1px solid var(--line);border-radius:8px;padding:0 12px;background:var(--bg);color:var(--fg)}.pl .op .sd{font-size:.82rem;font-weight:600;color:var(--warn-ink)}'+
'.pl details.fd{border-top:1px solid var(--line)}.pl details.fd>summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:46px;padding:0 12px;font-size:.88rem;font-weight:600}.pl details.fd>summary::-webkit-details-marker{display:none}.pl details.fd>summary span+span{color:var(--muted);white-space:nowrap}'+
'.pl .dn{display:grid;grid-template-columns:58px minmax(0,1fr);gap:10px;padding:7px 12px;border-top:1px solid var(--line);font-size:.86rem;color:var(--muted)}.pl .no{padding:8px 12px;border-top:1px solid var(--line);font-size:.86rem;color:var(--muted)}'+
'@media (min-width:600px){.pl .op{padding-left:80px}}@media (max-width:460px){details.sec.pl>summary{flex-wrap:wrap;row-gap:4px;padding-bottom:9px}.pl>summary .name{flex:1 0 70%}.pl>summary .cnt{margin-left:0}.pl>summary .cnt.g{margin-left:18px}.pl summary .nx{margin-left:auto}}.pl>summary .nm{white-space:nowrap}');
document.head.appendChild(css);
function names(k){var r='';(P.projects||[]).forEach(function(p){if(p.key===k)r=p.name;});return r;}
function post(b,row){if(row)row.querySelectorAll('button').forEach(function(x){x.disabled=true;});
 return fetch('/finance/console/api/plan',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json().catch(function(){return {ok:false,error:'the server answered '+r.status};});}).catch(function(){return {ok:false,error:'the server did not answer'};})
 .then(function(d){if(d&&d.ok){P=d;said={};said[b.id]=d.note||'Saved.';if(b.act==='note')delete draft[b.id];if(b.act==='hold')folds.hold=true;}else{said={};said[b.id]='Not saved: '+((d&&d.error)||'try again');}draw();});}
function row(s,tag){var w=el('div'),need=s.need&&s.state!=='done',b=el('button','rw'+(need?' nd':'')),m=el('span'),o=openRow===s.id;b.type='button';b.setAttribute('aria-expanded',o?'true':'false');
 b.appendChild(el('b',null,dm(s.day)));m.appendChild(el('span','wh',s.what+(s.proposed?' (proposed)':'')));if(need)m.appendChild(el('span','ny','Needs you: '+s.need));
 var sm=[];if(s.first_at)sm.push('Do first');if(tag&&s.project==='parent')sm.push(names(s.project));if(s.note)sm.push('Your note '+dm(s.note_at)+': '+s.note);if(sm.length)m.appendChild(el('span','sm',sm.join(' · ')));b.appendChild(m);
 var r=el('span','rt');r.appendChild(el('span','md'+(s.model==='F'?' f':''),s.model==='F'?'Fable':'Opus 5.5'));r.appendChild(el('span',null,o?'▴':'▾'));b.appendChild(r);
 b.onclick=function(){openRow=o?'':s.id;said={};draw();};w.appendChild(b);
 if(o){var x=el('div','op'),q=el('div','r'),n=el('div','r');
  function bt(t,a,solid){var z=el('button',solid?'s':'',t);z.type='button';z.onclick=function(){post({act:a,id:s.id},x);};return z;}
  if(s.state==='hold')q.appendChild(bt('Take off hold','unhold'));else{q.appendChild(s.first_at?bt('Back in its place','unfirst'):bt('Do first','first'));q.appendChild(bt('Hold','hold'));}
  var i=el('input','plannote');i.type='text';i.maxLength=400;i.placeholder='A note for the next session…';i.setAttribute('aria-label','A note for the next session');i.value=(s.id in draft)?draft[s.id]:(s.note||'');i.oninput=function(){draft[s.id]=i.value;};
  i.addEventListener('focusout',function(){lost=[i,Date.now()];});
  var sv=el('button','s','Save');sv.type='button';sv.onclick=function(){post({act:'note',id:s.id,text:i.value},x);};i.onkeydown=function(e){if(e.key==='Enter'){e.preventDefault();sv.click();}};
  n.appendChild(i);n.appendChild(sv);x.appendChild(q);x.appendChild(n);if(said[s.id])x.appendChild(el('span','sd',said[s.id]));w.appendChild(x);}
 return w;}
function fold(k,t,n,kids){var d=el('details','fd'),s=el('summary');s.appendChild(el('span',null,t));s.appendChild(el('span',null,n+' ▾'));d.appendChild(s);kids.forEach(function(x){d.appendChild(x);});if(folds[k])d.open=true;d.addEventListener('toggle',function(){folds[k]=d.open;});d.setAttribute('data-f',k);return d;}
function gh(t,r){var g=el('div','gh');g.appendChild(el('span',null,t));g.appendChild(el('span',null,r));return g;}
function draw(){if(!node){node=el('details','sec pl');node.id='s-plan';node.setAttribute('data-k','plan');node.addEventListener('toggle',function(e){if(e.target===node)opened.c=node.open;});}
 node.textContent='';var s=el('summary');s.appendChild(el('span','caret','▸'));var nm=el('span','name');nm.appendChild(el('span','nm','Clean-up plan'));s.appendChild(nm);node.appendChild(s);
 if(!P){s.appendChild(el('span','cnt','not read'));var z=el('div','in');z.appendChild(el('div','no','The plan could not be read just now. It is asked for again in two minutes.'));node.appendChild(z);put();return;}
 var nw=P.waiting.length,all=P.waiting.concat(P.next).map(function(x){return x.day;}).sort();
 s.appendChild(el('span','cnt g',P.done_n+' of '+P.total_n+' done'));if(nw)s.appendChild(el('span','cnt w',nw+(nw===1?' needs you':' need you')));if(all.length)s.appendChild(el('span','word nx','next '+dm(all[0])));
 var b=el('div','in'),pj=el('div','prj');
 P.projects.forEach(function(p){var a=el('button','pj '+p.cls);a.type='button';a.appendChild(el('b',null,p.name));a.appendChild(el('i',null,p.line));a.appendChild(el('span',null,'updated '+dh(p.updated_at)));
  a.onclick=function(){var k=p.key==='parent'?'later':'others';folds[k]=true;draw();var f=node.querySelector('[data-f="'+k+'"]');if(f)f.scrollIntoView({block:'nearest'});};pj.appendChild(a);});b.appendChild(pj);
 b.appendChild(gh('Waiting for you',String(nw)));if(nw)P.waiting.forEach(function(x){b.appendChild(row(x,true));});else b.appendChild(el('div','no','Nothing now.'));
 var N=P.next,top=N.slice(0,4),rest=N.slice(4),fb='';rest.forEach(function(x){if(!fb&&x.model==='F')fb=x.day;});
 b.appendChild(gh('Next, in order',N.length?(N.length+(nw?' more':'')):'0'));top.forEach(function(x){b.appendChild(row(x));});if(!N.length)b.appendChild(el('div','no','Nothing more is planned.'));
 if(rest.length)b.appendChild(fold('later','The later steps'+(fb?(' · next one on Fable: '+dm(fb)):''),String(rest.length),rest.map(function(x){return row(x);})));
 b.appendChild(fold('others','Other projects’ steps',String(P.others.length),P.others.length?P.others.map(function(x){return row(x,true);}):[el('div','no','None.')]));
 b.appendChild(fold('hold','On hold',String(P.hold.length),P.hold.length?P.hold.map(function(x){return row(x,true);}):[el('div','no','Nothing is on hold.')]));
 b.appendChild(fold('done','Done',String(P.done.length),P.done.map(function(x){var d=el('div','dn');d.appendChild(el('span',null,dm(x.done_on)));d.appendChild(el('span',null,'✓ '+x.what));return d;})));
 node.appendChild(b);put();}
function put(){if(!host||!node)return;if(node.parentNode!==host)host.appendChild(node);if(opened.c!==undefined)node.open=opened.c;
 if(lost&&Date.now()-lost[1]<400&&node.contains(lost[0])&&document.activeElement===document.body)lost[0].focus();}
window.planPut=function(h){host=h;put();};if(window.planHost)host=window.planHost;   /* the console was drawn first */
var busy=false,first=true;
function load(){if(busy)return;var a=document.activeElement;if(P&&a&&a.className==='plannote')return;busy=true;   /* never under his typing */
 fetch('/finance/console/api/plan',{credentials:'same-origin',cache:'no-store'}).then(function(r){return (r.ok&&(r.headers.get('Content-Type')||'').indexOf('json')>=0)?r.json():null;}).catch(function(){return null;}).then(function(d){busy=false;
  if(d&&d.ok)P=d;else if(P)return;if(first&&location.hash==='#s-plan')opened.c=true;draw();if(first&&location.hash==='#s-plan')setTimeout(function(){node.scrollIntoView({block:'start'});},400);first=false;});}
load();setInterval(function(){if(!document.hidden)load();},120000);document.addEventListener('visibilitychange',function(){if(!document.hidden)load();});
})();
"""

if __name__ == "__main__":
    A = sys.argv[1:]
    if A[:1] == ["--morning"]:
        print(stamp(), morning(dry="--dry" in A))
        sys.exit(0)
    if A[:1] in (["--done"], ["--list"], ["--seed"]):
        c = sqlite3.connect(DB, timeout=20)
        ensure(c)
        if A[0] == "--done":
            try:
                print(change(c, dict(act="done", id=A[1], kit=A[A.index("--kit") + 1] if "--kit" in A else ""), "install"))
            except (ValueError, IndexError) as e:
                sys.exit("not marked: %s" % e)
        pl = plan(c)
        print("%d of %d done, %d waiting for him" % (pl["done_n"], pl["total_n"], len(pl["waiting"])))
        if A[0] == "--list":
            for x in steps(c):
                print("%-4s %s %-4s %-8s %s%s" % (x["id"], x["day"], x["state"], MODEL.get(x["model"], x["model"]), x["what"], (" | needs: " + x["need"]) if x["need"] else ""))
        sys.exit(0)
    sys.exit("by hand: --list | --seed | --done <step> [--kit <KIT>] | --morning [--dry]")
