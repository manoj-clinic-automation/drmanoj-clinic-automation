#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
marg_door.py  --  S240 (D467 Phase 2a).  "Send a Marg export to the server, from anything."

THE OWNER, 12-Sep-2026: "...in worst scenario, a fallback for manual upload to vps works."

This is that fallback, and it is the floor the whole design stands on.  If the medical PC's push
is broken, if Google Drive is signed out, if his own PC is switched off -- a person opens this
page on a phone or any browser, picks the export file, and the server takes it.  Nothing else is
needed: no Tailscale, no token, no scheduled task, no other machine.

It is also, deliberately, the SAME door everything else uses: it calls marg_take.take(), so a file
sent by hand is classified, verified, counted and de-duplicated exactly like one that arrived by
itself.  Sending a report that the server already has is harmless and says so -- that is what
makes it safe to use when nobody is sure whether a report got through.

  GET  /finance/clinic/marg/upload     the page: what to do, and the last 20 files taken
  POST /finance/clinic/marg/upload     up to 10 files at once; one line of verdict each

Login: maker or checker on the clinic desk, like the Day Revenue page.  The path sits under
/finance/clinic/ because the app resolves the unit from the path.
No JavaScript.  No table is created here.  Nothing is sent anywhere.

S240 phase 2b ALSO adds the machine door, so the medical PC can push each capture the moment it
is taken -- the same take(), the same de-duplication, the same PHI rule, no person involved:

  GET  /finance/api/marg-file          "are you there?"  -> READY, and how much is held
  POST /finance/api/marg-file          one export; answers TAKEN / ALREADY / REFUSED / BUSY

  It carries NO NEW SECRET.  It uses FINANCE_MARG_TOKEN, the scoped stage-only key the medical
  PC already holds -- which is why a rebuilt machine needs one file and not a new credential.
  The key opens this path and nothing else, grants no identity and no role, and this handler
  re-checks it even though the app's front gate already did (defence in depth, S187_M1a).
  A sender may declare the md5 it believes it sent; if the bytes disagree, nothing is taken.
"""
import hashlib
import hmac
import html
import json
import os
import sys
import time

from flask import Blueprint, jsonify, request

DOOR_DIR = "/root/marg_ingest"
if DOOR_DIR not in sys.path:
    sys.path.insert(0, DOOR_DIR)

bp = Blueprint("marg_door", __name__)
# S722 (F-1134): the medical PC's beat -- its pusher's GET carrying X-Marg-Beat, every 5 minutes -- noted with its waiting count and the
# first beat after a gap.  owner_notice reads it to say "Medical PC offline / back".  ONLY a beat writes it (a pushed file never does: the
# old pusher must not start the messages).  Written atomically; never fails a request.
SEEN_FILE = os.environ.get("S722_SEEN_FILE", "/root/marg_ingest/medical_seen.json")
S722_GAP_S = 600                                               # a beat after this long a silence starts a new "first"


def _s722_beat(h):
    """'MEDICAL waiting=3' -> 3; a beat with no readable count -> None (still a beat)."""
    for part in str(h or "").split():
        if part.startswith("waiting="):
            v = part[8:]
            return int(v) if v.isascii() and v.isdigit() and len(v) < 7 else None
    return None


def _s722_seen(header):
    try:
        import datetime as _dt                                 # noqa: PLC0415
        import json as _json                                   # noqa: PLC0415
        now = _dt.datetime.utcnow() + _dt.timedelta(hours=5, minutes=30)
        at = now.strftime("%Y-%m-%dT%H:%M:%S+05:30")
        first = at
        try:
            with open(SEEN_FILE, "r", encoding="utf-8") as fh:
                old = _json.load(fh)
            prev = _dt.datetime.strptime(str(old.get("at"))[:19], "%Y-%m-%dT%H:%M:%S")
            if (now - prev).total_seconds() < S722_GAP_S and old.get("first_at"):
                first = str(old.get("first_at"))
        except Exception:                                      # noqa: BLE001 -- no note yet, or a spoiled one: this beat is the first
            pass
        tmp = "%s.%d.part" % (SEEN_FILE, os.getpid())
        with open(tmp, "w", encoding="utf-8") as fh:
            _json.dump({"at": at, "first_at": first, "waiting": _s722_beat(header), "how": "beat"}, fh)
        os.replace(tmp, SEEN_FILE)
    except Exception:                                          # noqa: BLE001
        pass
_db = None
_require = None
_unit = "clinic"
MAX_FILES = 10
RATE_PER_MIN = 240          # the medical PC sends a handful a day; this is a runaway guard
_hits = []


def init(app, db_getter, require_fn, unit="clinic", url_prefix=""):
    """Mounted at import time from finance_app.py, like every other module here."""
    global _db, _require, _unit
    _db, _require, _unit = db_getter, require_fn, unit
    app.register_blueprint(bp, url_prefix=url_prefix)
    try:                                                       # S1761 (D1782): the log of AnyDesk sessions on the medical PC
        import anydesk_book                                    # noqa: PLC0415
        anydesk_book.mount(app, db_getter, require_fn)
    except Exception as e:                                     # noqa: BLE001 -- the Marg door never depends on it
        print("anydesk_book not mounted: %s" % str(e)[:160], file=sys.stderr)
    try:                                                       # S1810 (D1786): the bills as they are printed on the medical PC
        import live_sale                                       # noqa: PLC0415
        live_sale.mount(app, db_getter, require_fn)
    except Exception as e:                                     # noqa: BLE001 -- the Marg door never depends on it
        print("live_sale not mounted: %s" % str(e)[:160], file=sys.stderr)
    return bp


def _s1761():
    try:
        import anydesk_book                                    # noqa: PLC0415
        return anydesk_book if anydesk_book._db is not None else None
    except Exception:                                          # noqa: BLE001
        return None


def _s1810():
    try:
        import live_sale                                       # noqa: PLC0415
        return live_sale if live_sale._db is not None and not live_sale.off() else None
    except Exception:                                          # noqa: BLE001
        return None


# ------------------------------------------------------------------ the page frame
_CSS = """
:root{--ink:#1b1b1b;--soft:#6b6b6b;--line:#e3e3e3;--ok:#137333;--warn:#8a6d00;--bad:#a50e0e;--bg:#fafafa}
*{box-sizing:border-box}
body{margin:0;padding:16px;background:var(--bg);color:var(--ink);
     font:15px/1.5 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:820px;margin:0 auto}
h1{font-size:20px;margin:0 0 4px}
.sub{color:var(--soft);font-size:13px;margin:0 0 16px}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px;margin:0 0 14px}
.card h2{font-size:15px;margin:0 0 8px}
input[type=file]{display:block;width:100%;padding:10px;border:1px dashed #bbb;border-radius:8px;
                 background:#fcfcfc;margin:0 0 10px}
button{appearance:none;border:0;border-radius:8px;background:#1a73e8;color:#fff;
       font:600 15px/1 inherit;padding:12px 18px;width:100%}
.tscroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
th{color:var(--soft);font-weight:600}
td.wrap0{white-space:normal}
.ok{color:var(--ok);font-weight:600}.warn{color:var(--warn);font-weight:600}.bad{color:var(--bad);font-weight:600}
.note{color:var(--soft);font-size:13px;margin:8px 0 0}
ul{margin:6px 0 0 18px;padding:0}li{margin:2px 0}
"""


def _shell(title, body):
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>%s</title><style>%s</style></head><body><div class=wrap>"
            "<h1>%s</h1>%s</div></body></html>" % (html.escape(title), _CSS, html.escape(title), body))


def _denied():
    return _shell("Send a Marg export", """
      <div class="card"><h2>Not permitted</h2>
      <p>This page loads pharmacy reports into the clinic's books. Your login is not on the
      clinic desk, so it is not open to you. If that is wrong, ask Dr Manoj.</p></div>""")


def _cls(status, verdict):
    if status == "TAKEN" and verdict == "VERIFIED":
        return "ok"
    if status in ("ALREADY", "BUSY") or (status == "TAKEN" and verdict):
        return "warn"
    return "bad"


def _say(r):
    if r["status"] == "TAKEN":
        what = r["type"] or "not recognised"
        span = (" %s" % r["date_from"]) if r["date_from"] else ""
        if r["date_to"] and r["date_to"] != r["date_from"]:
            span += " to %s" % r["date_to"]
        tail = ""
        if r["lines"]:
            tail = " · %d item lines kept, the file itself deleted (it carries patient numbers)" % r["lines"]
        elif r["kept"]:
            tail = " · file kept"
        return "taken — %s%s · %s%s" % (what, span, r["verdict"] or "no verdict", tail)
    if r["status"] == "ALREADY":
        return "already here — %s%s, taken %s. Nothing was counted twice." % (
            r["type"] or "?", (" " + r["date_from"]) if r["date_from"] else "", (r["when"] or "")[:16].replace("T", " "))
    if r["status"] == "BUSY":
        return "busy — %s" % r["reason"]
    return "not taken — %s" % (r["reason"] or "refused")


def _recent_table(rows):
    if not rows:
        return "<p class=note>Nothing has been taken yet.</p>"
    out = ["<div class=tscroll><table><tr><th>when</th><th>report</th><th>for</th>"
           "<th>verdict</th><th>lines</th><th>came by</th></tr>"]
    by = {"manual": "by hand", "push": "medical PC", "drive": "Drive", "pc": "Dr Manoj's PC", "": "Drive"}
    for r in rows:
        span = r["date_from"] or ""
        if r["date_to"] and r["date_to"] != r["date_from"]:
            span += " – " + r["date_to"]
        out.append("<tr><td>%s</td><td class=wrap0>%s</td><td>%s</td><td class=%s>%s</td>"
                   "<td>%s</td><td>%s</td></tr>" % (
                       html.escape((r["when"] or "")[:16].replace("T", " ")),
                       html.escape(r["type"] or "?"), html.escape(span),
                       "ok" if r["verdict"] == "VERIFIED" else "bad", html.escape(r["verdict"] or "—"),
                       r["lines"] or "", html.escape(by.get(r["source"], r["source"]))))
    out.append("</table></div>")
    return "".join(out)


# ------------------------------------------------------------------ routes
@bp.route("/finance/clinic/marg/upload", methods=["GET", "POST"])
def marg_upload():
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return _denied()
    try:
        import marg_take as MT
    except Exception as e:                                     # noqa: BLE001
        return _shell("Send a Marg export", "<div class=card><h2>Not ready</h2><p class=note>"
                      "The server's Marg reader is not installed here (%s). Nothing was lost — "
                      "keep the file and try again once it is.</p></div>" % html.escape(str(e)[:120]))

    done = ""
    if request.method == "POST":
        files = [f for f in request.files.getlist("f") if f and f.filename]
        if not files:
            done = "<div class=card><h2>Nothing chosen</h2><p class=note>Pick the export file first.</p></div>"
        else:
            lines = []
            for f in files[:MAX_FILES]:
                raw = f.read()
                r = MT.take(raw, name=f.filename, source="manual")
                lines.append("<li><b>%s</b><br><span class=%s>%s</span></li>" % (
                    html.escape(f.filename[:80]), _cls(r["status"], r["verdict"]), html.escape(_say(r))))
            extra = ("<p class=note>Only the first %d files were taken; send the rest in another "
                     "go.</p>" % MAX_FILES) if len(files) > MAX_FILES else ""
            done = "<div class=card><h2>What happened</h2><ul>%s</ul>%s</div>" % ("".join(lines), extra)

    c = MT.counts()
    body = done + """
      <div class="card">
        <h2>Send an export</h2>
        <form method=post enctype="multipart/form-data">
          <input type=file name=f multiple accept=".xls,.xlsx,.pdf">
          <button type=submit>Send to the server</button>
        </form>
        <p class=note>The file Marg wrote, exactly as it is — <b>.xls</b>, <b>.xlsx</b> or <b>.pdf</b>,
        up to 10 at a time. Sending the same report again is safe: the server knows it by its own
        contents and will say it already has it. A sale report is read into item lines and the file
        is then deleted here, because it carries patients' numbers.</p>
      </div>
      <div class="card">
        <h2>Last taken</h2>
        %s
        <p class=note>%d reports held in all, %d of them verified, %d today.</p>
      </div>""" % (_recent_table(MT.recent(20)), c["total"], c["verified"], c["today"])
    return _shell("Send a Marg export", body)


# ------------------------------------------------------------------ the machine door
def _rate_ok():
    """A crude, honest guard: a sender gone mad cannot spend this box's day."""
    now = time.time()
    while _hits and now - _hits[0] > 60:
        _hits.pop(0)
    if len(_hits) >= RATE_PER_MIN:
        return False
    _hits.append(now)
    return True


def _answer(r, code):
    return jsonify(ok=r["status"] in ("TAKEN", "ALREADY"), status=r["status"], md5=r["md5"],
                   type=r["type"], variant=r["variant"], verdict=r["verdict"], lines=r["lines"],
                   kept=r["kept"], stamp=r["stamp"], date_from=r["date_from"], date_to=r["date_to"],
                   message=_say(r)), code


# ---- S1435_PUBLISH_FROM_TERMIUS (17-Dec-2026, Sanjeevni session 718; his 'Yes' 09:44) ---------------------------------------------------------
# The owner types 'publish' on the server (Termius, his phone).  That command, and only that command, writes ask.json in S1435_DIR -- no web
# request can.  The small task on manojz asks here whether a publish is waited for, CLAIMS it once, runs PUBLISH_ALL.bat unchanged and says how
# it ended.  What this token can do here: see that a publish is asked, claim it, write the ending.  It can never start one; and the command on
# the server believes GitHub, not the ending written here.
S1435_DIR = os.environ.get("S1435_DIR", "/root/deploy/publish_ask")
S1435_FRESH_S = 180                                            # an ask older than this is dead: the command has stopped waiting
S1435_MAX = 8000


def _s1435_read(name):
    try:
        with open(os.path.join(S1435_DIR, name), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _s1435_write(name, d):
    tmp = os.path.join(S1435_DIR, ".%s.%d" % (name, os.getpid()))
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False)
    os.replace(tmp, os.path.join(S1435_DIR, name))


def _s1435_publish():
    try:
        os.makedirs(S1435_DIR, mode=0o700, exist_ok=True)
        if request.method == "GET":
            _s1435_write("seen.json", {"at": time.time()})      # the PC is there: the command can say so
            a = _s1435_read("ask.json")
            fresh = bool(a.get("id")) and 0 <= time.time() - float(a.get("at") or 0) <= S1435_FRESH_S
            return jsonify(ok=True, status="ASKED" if fresh else "NONE", id=str(a["id"]) if fresh else ""), 200
        if (request.content_length or 0) > S1435_MAX * 4:
            return jsonify(ok=False, status="TOO_BIG"), 413
        d = request.get_json(silent=True)
        d = d if isinstance(d, dict) else {}
        pid, phase = str(d.get("id") or ""), str(d.get("phase") or "")
        if not pid.isalnum() or len(pid) > 40 or phase not in ("claim", "done"):
            return jsonify(ok=False, status="BAD"), 400
        if phase == "claim":
            a = _s1435_read("ask.json")
            if a.get("id") != pid or not 0 <= time.time() - float(a.get("at") or 0) <= S1435_FRESH_S:
                return jsonify(ok=False, status="GONE"), 409
            try:                                                # one rename decides: this claim, another one, or the command giving up
                os.rename(os.path.join(S1435_DIR, "ask.json"), os.path.join(S1435_DIR, "claimed.json"))
            except OSError:
                return jsonify(ok=False, status="GONE"), 409
            return jsonify(ok=True, status="CLAIMED"), 200
        if _s1435_read("claimed.json").get("id") != pid:
            return jsonify(ok=False, status="GONE"), 409
        _s1435_write("done.json", {"id": pid, "ok": d.get("ok") is True, "head": str(d.get("head") or "")[:40],
                                   "text": str(d.get("text") or "")[-S1435_MAX:], "at": time.time()})
        return jsonify(ok=True, status="NOTED"), 200
    except (OSError, ValueError, TypeError) as e:
        return jsonify(ok=False, status="ERROR", message=e.__class__.__name__), 500
# ---- S1435 end ------------------------------------------------------------------------------------------------------------------------


@bp.route("/finance/api/marg-file", methods=["GET", "POST"])
def api_marg_file():
    tok = os.environ.get("FINANCE_MARG_TOKEN", "")
    if not tok:
        return jsonify(ok=False, status="NO_TOKEN",
                       message="FINANCE_MARG_TOKEN is not set on this server"), 503
    if not hmac.compare_digest(str(request.headers.get("X-Finance-Marg", "")), str(tok)):
        return jsonify(ok=False, status="NOT_YOU", message="bad or missing key"), 401
    if request.headers.get("X-Publish-Agent"):                 # S1435: the owner's 'publish' from his phone -- never reaches the Marg reader
        return _s1435_publish()
    try:
        import marg_take as MT
    except Exception as e:                                     # noqa: BLE001
        return jsonify(ok=False, status="NOT_READY",
                       message="the Marg reader is not installed here: %s" % str(e)[:120]), 503
    if request.method == "GET":
        if str(request.headers.get("X-Marg-Beat") or "").startswith("MEDICAL"):   # S722: the medical PC's beat
            _s722_seen(request.headers.get("X-Marg-Beat"))
            if _s1761() is not None:                           # S1767: an AnyDesk message that could not go is tried again
                _s1761().on_beat(lambda: MT._connect(MT.MI.DB_DEFAULT))
            try:
                if _s1810() is not None:                       # S1810: a printed bill whose number was not read is tried again
                    _s1810().on_beat(lambda: MT._connect(MT.MI.DB_DEFAULT))
            except Exception as e:                             # noqa: BLE001 -- the beat is answered all the same
                print("live_sale: the beat: %s" % str(e)[:160], file=sys.stderr)
        c = MT.counts()
        return jsonify(ok=True, status="READY", held=c["total"], verified=c["verified"],
                       today=c["today"], max_bytes=MT.MAX_BYTES, anydesk=_s1761() is not None, printed=_s1810() is not None), 200
    if not _rate_ok():
        return jsonify(ok=False, status="SLOW_DOWN",
                       message="more than %d files in a minute; nothing was taken" % RATE_PER_MIN), 429
    if str(request.headers.get("X-Marg-Note") or "").strip().lower() == "refused":   # S454 P4 (10.2): the PC's note, before take()
        return _s454_pc_note(MT)
    if str(request.headers.get("X-Marg-Note") or "").strip().lower() == "again":     # S763 (F-802): the same export, received again
        return _s763_again(MT)
    if str(request.headers.get("X-Marg-Note") or "").strip().lower() == "anydesk":   # S1761: AnyDesk's session lines, never a Marg file
        A = _s1761()
        return A.note(lambda: MT._connect(MT.MI.DB_DEFAULT)) if A else (jsonify(ok=False, status="NOT_READY"), 503)
    if str(request.headers.get("X-Marg-Note") or "").strip().lower() == "printed":   # S1810: a bill as it was printed, never a Marg file
        L = _s1810()
        return L.note(lambda: MT._connect(MT.MI.DB_DEFAULT)) if L else (jsonify(ok=False, status="NOT_READY"), 503)
    if (request.content_length or 0) > MT.MAX_BYTES + 65536:
        return jsonify(ok=False, status="REFUSED",
                       message="too big; a Marg export is a few hundred KB"), 413
    f = request.files.get("f")
    if f is not None:
        raw = f.read()
        name = (request.form.get("name") or f.filename or "").strip()
    else:
        raw = request.get_data(cache=False) or b""
        name = (request.headers.get("X-Marg-Name") or "").strip()
    want = (request.form.get("md5") or request.headers.get("X-Marg-MD5") or "").strip().lower()
    if want:
        if len(want) != 32 or hashlib.md5(raw).hexdigest() != want:
            return jsonify(ok=False, status="REFUSED", md5="",
                           message="the bytes do not match the md5 you declared -- nothing taken"), 400
    src = (request.form.get("source") or request.headers.get("X-Marg-Source") or "push").strip()
    r = MT.take(raw, name=name, source=src)
    return _answer(r, {"TAKEN": 200, "ALREADY": 200, "BUSY": 503}.get(r["status"], 400))


# ==========================================================================================================================================
# S454_BILL_REGISTER part 4 (03-Oct-2026, S454 10.2): THE MEDICAL PC'S NOTE OF A REFUSED FILE. Until now a text the medical PC refused stayed
# on that PC (a file in _captured_txt\refused\ and a log line) and reached nobody. Its watcher now sends a note -- the file's name, its md5,
# the kind it looked like and the reason; no content -- to this same door with the same token. One mi_file row is written, refused by the
# PC, and the readers that already exist name it: the owner's "Report refused today", the reports tile, Darpan's order-sheet card.
# ==========================================================================================================================================
_S454_KINDS = {"SALE": "SALE_BILLWISE", "STOCK": "STOCK_CLOSING", "ORDER": "ORDER_PENDING", "": "",
               # S480 (D.2 / G): one word per text spec of marg_txt S480. PURCHASE is four signature types, not one: its row carries no
               # type, and the watcher writes the kind into the reason ("PURCHASE text -- ...").
               "PURCHASE": "", "SALT": "SALT_WISE_ITEM_LIST", "CATEGORY": "CATEGORY_WISE_ITEM_LIST", "ITEMS": "ITEM_MASTER",
               "SALE_SHORT": "SALE_BILLWISE", "RETURN": "SALE_RETURN", "VALUATION": "STOCK_VALUATION", "EXPIRY": "STOCK_EXPIRY",
               "LEDGER": "STOCK_ITEM_LEDGER"}
_S454_KEYS = ("name", "md5", "kind", "reason", "at")


def _s454_pc_note(MT):
    if request.files or (request.content_length or 0) > 4096:
        return jsonify(ok=False, status="REFUSED", message="a note carries no file content -- nothing written"), 400
    b = request.get_json(silent=True)
    if not isinstance(b, dict) or [k for k in b if k not in _S454_KEYS]:
        return jsonify(ok=False, status="REFUSED", message="a note is {name, md5, kind, reason} and nothing else -- nothing written"), 400
    md5 = str(b.get("md5") or "").strip().lower()
    kind = str(b.get("kind") or "").strip().upper()
    if len(md5) != 32 or any(c not in "0123456789abcdef" for c in md5) or kind not in _S454_KINDS:
        return jsonify(ok=False, status="REFUSED", message="a note needs the file's md5 and a known kind (SALE, STOCK, ORDER or none)"), 400
    name = MT.safe_name(str(b.get("name") or ""))[:120]
    why = " ".join(str(b.get("reason") or "").split())[:240] or "no reason given"
    MI = MT.MI
    con = MT._connect(MI.DB_DEFAULT)
    try:
        if con.execute("SELECT 1 FROM mi_file WHERE md5=?", (md5,)).fetchone():
            return jsonify(ok=True, status="ALREADY", md5=md5, message="this file is already on the server's list -- nothing written twice"), 200
        now = MI.now_ist()
        con.execute(
            "INSERT INTO mi_file (md5, drive_id, drive_name, drive_folder, drive_mtime, size, stamp, type, variant, date_from, date_to, verdict, "
            "reason, server_name, kept, lines, pc_type, pc_verdict, agree, received_at, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (md5, "", name, "pc_note", "", 0, now.strftime("%Y%m%d-%H%M%S"), _S454_KINDS[kind], "", "", "", "REFUSED",
             ("the medical PC refused it: %s" % why)[:300], "", 0, 0, kind, "REFUSED", "", now.isoformat(), "push"))
        con.commit()
    finally:
        con.close()
    return jsonify(ok=True, status="NOTED", md5=md5, type=_S454_KINDS[kind], message="the refusal is on the owner's list"), 200
# ---- S454 part 4 end -------------------------------------------------------------------------------------------------------------------


# ==========================================================================================================================================
# S763_F802_AGAIN (09-Nov-2026, S417; F-802, D867 / D868 / D879): THE SAME EXPORT, RECEIVED AGAIN. When the staff export a Marg report whose
# bytes are the same as one this door already holds, take() answers ALREADY and writes nothing, and until S763 the medical PC did not even
# send it. An export made after a salt tick when Marg's list had not changed therefore never moved the salt duty, and the duty stayed open for
# ever. The medical PC's watcher now sends a re-receipt -- {name, md5, at, from}, no content -- with header X-Marg-Note: again, ONLY when
# the file was exported after the capture it repeats. This door:
#   * writes ONE row in mi_receipt (the record: md5, received_at, name, exported_at, source) -- nothing reads it to decide anything;
#   * when the report it repeats is VERIFIED, moves the setting 'mi_again:<TYPE>' forward to the moment the PC says it was EXPORTED (never
#     later than now, never backwards) -- the salt duty reads this (amir_day._SALT_LAST, reports_tile._salt_row, DUTY_MAP amir.salt_list).
#     The setting table is there on every copy of finance.db, so the duty map can arrive before or after this file without a missing table;
#   * never touches mi_file (its received_at stays the FIRST receipt, which three hundred readers mean);
#   * answers AGAIN "received again, same as <stamp>"; an md5 it does not hold is UNKNOWN, nothing written (the PC tries again later);
#     a locked database is BUSY (503; the PC tries again). A second re-receipt of one md5 within a minute adds no second record row.
# ==========================================================================================================================================
S763_DDL = ("CREATE TABLE IF NOT EXISTS mi_receipt (id INTEGER PRIMARY KEY, md5 TEXT NOT NULL, received_at TEXT NOT NULL, "
            "name TEXT NOT NULL DEFAULT '', exported_at TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT '')")
S763_IDX = "CREATE INDEX IF NOT EXISTS mi_receipt_md5 ON mi_receipt (md5)"
S763_KEY = "mi_again:"                                                 # + the report's type, e.g. mi_again:SALT_WISE_ITEM_LIST
_S763_KEYS = ("name", "md5", "at", "from")
S763_SAME_S = 60
S763_AHEAD_S = 600                                                     # a PC export time further ahead of this server's clock is not believed


def _s763_again(MT):
    n = request.content_length
    if n is None or n > 4096:
        return jsonify(ok=False, status="REFUSED", message="a re-receipt is a small JSON with its length -- nothing written"), 400
    if request.files:
        return jsonify(ok=False, status="REFUSED", message="a re-receipt carries no file content -- nothing written"), 400
    b = request.get_json(silent=True)
    if not isinstance(b, dict) or [k for k in b if k not in _S763_KEYS]:
        return jsonify(ok=False, status="REFUSED", message="a re-receipt is {name, md5, at, from} and nothing else -- nothing written"), 400
    md5 = str(b.get("md5") or "").strip().lower()
    if len(md5) != 32 or any(c not in "0123456789abcdef" for c in md5):
        return jsonify(ok=False, status="REFUSED", message="a re-receipt needs the report's md5 -- nothing written"), 400
    name = MT.safe_name(str(b.get("name") or ""))[:120]
    at = " ".join(str(b.get("at") or "").split())[:19]
    import re as _re                                                    # noqa: PLC0415
    import sqlite3 as _sq                                               # noqa: PLC0415
    from datetime import timedelta                                      # noqa: PLC0415
    MI = MT.MI
    now = MI.now_ist()
    now_s = now.strftime("%Y-%m-%d %H:%M:%S")
    at_s = at.replace("T", " ") if _re.match(r"^\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d$", at) else ""
    ahead_s = (now + timedelta(seconds=S763_AHEAD_S)).strftime("%Y-%m-%d %H:%M:%S")
    eff = min(at_s, now_s) if (at_s and at_s <= ahead_s) else ""         # the export's own moment; no moment, or a PC clock running
    try:
        con = MT._connect(MI.DB_DEFAULT)
        try:
            f = con.execute("SELECT type, verdict, stamp, received_at FROM mi_file WHERE md5=?", (md5,)).fetchone()
            if not f:
                return jsonify(ok=True, status="UNKNOWN", md5=md5,
                               message="the server holds no report with this md5 -- nothing written; send the report itself"), 200
            typ, verdict, stamp, first = (f[0] or ""), (f[1] or ""), (f[2] or ""), (f[3] or "")
            con.execute(S763_DDL)
            con.execute(S763_IDX)
            cut = (now - timedelta(seconds=S763_SAME_S)).isoformat()
            dup = con.execute("SELECT 1 FROM mi_receipt WHERE md5=? AND received_at >= ?", (md5, cut)).fetchone()
            if not dup:
                con.execute("INSERT INTO mi_receipt (md5, received_at, name, exported_at, source) VALUES (?,?,?,?,?)",
                            (md5, now.isoformat(), name, at, "push"))
            counted = bool(verdict == "VERIFIED" and typ and eff)          # ahead of ours by more than 10 min: recorded, never counted
            if counted:
                con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
                con.execute("INSERT OR IGNORE INTO setting (key, value) VALUES (?, '')", (S763_KEY + typ,))
                con.execute("UPDATE setting SET value=? WHERE key=? AND (value IS NULL OR value < ?)", (eff, S763_KEY + typ, eff))
            con.commit()
        finally:
            con.close()
    except _sq.OperationalError as e:
        return jsonify(ok=False, status="BUSY", md5=md5, message="the database is busy (%s) -- try again" % str(e)[:60]), 503
    return jsonify(ok=True, status="AGAIN", md5=md5, type=typ, verdict=verdict, stamp=stamp, first=first, recorded=not dup,
                   counted=counted, exported=eff,
                   message="received again, same as %s" % (stamp or first[:19] or "an earlier export")), 200
# ---- S763 end -------------------------------------------------------------------------------------------------------------------------
