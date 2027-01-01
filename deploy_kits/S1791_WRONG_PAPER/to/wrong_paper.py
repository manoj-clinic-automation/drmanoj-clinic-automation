#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wrong_paper.py -- S1791_WRONG_PAPER (Sanjeevni S830, 01-Jan-2027; D1796, F-2568): a paper that is not a bill, scanned as one.

30-Dec: a handwritten register page was scanned in place of Shivaaz's bill (B-0506); it reached only reception's order page, and the real bill came a day and
a half later.  Now: nobody waits at the scan.  When the server has read the scan and finds it is not a bill (shared scan_quality, code 'not_bill'), the
paper leaves every purchase list by itself (aside_ids: scan_ask's list for Amir, scan_register.asset_scans) and stands in the staff's red 'Check karein' line
(staff_jobs.SOURCES) -- of reception and Shavez, and of Darpan when he scanned it -- until one of three answers:
  scanned   the real bill is scanned from here (the Scan App's own rescan link: the new scan names the old one)
  is_bill   it IS a bill (the server read it wrong): back in every list, never asked again
  mistake   scanned by mistake, there is no bill: it stays aside
It also closes by itself when a later reading finds a bill in it ('reread') or the scan is deleted.  A scan Marg's bill is paired with is never touched.  The
owner sees it on his purchase check from the next morning, and after an answer who said what.  No message to anyone.
Writes: its table wrong_paper, scan_rescan_ask (the server's own question about the same scan, withdrawn with the answer), purchase_audit.  assets.db READ ONLY.
OFF: setting wrong_paper.on '0', or /root/finance/_off/ALL_OFF."""
import datetime as dt
import json
import os
import sqlite3
import sys
import time

KIT, VERSION = "S1791_WRONG_PAPER", "1.0"
PAGE = "/finance/porders/wrong-scan"
SINCE = "2026-12-30"                                               # the day of B-0506; setting wrong_paper.since
EVERY_S = 120                                                      # the scans are looked at again at most this often
DDL = ("CREATE TABLE IF NOT EXISTS wrong_paper (scan INTEGER PRIMARY KEY, stamp TEXT, by_name TEXT, scanned_at TEXT, found_at TEXT NOT NULL, answer TEXT, "
       "real_scan INTEGER, real_stamp TEXT, by_user TEXT, at TEXT)")
ANSWERS = ("is_bill", "mistake")
EN = {"scanned": "Real bill scanned as %s", "is_bill": "It is a bill", "mistake": "Scanned by mistake, no bill", "reread": "Read again: it is a bill", "deleted": "Scan deleted"}
_last = [0.0]


def esc(s):
    return str("" if s is None else s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")


def now():
    return dt.datetime.now().replace(microsecond=0)


def _setting(con, key, default):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return str(r[0]) if r and r[0] not in (None, "") else default
    except sqlite3.Error:
        return default


def on(con):
    return _setting(con, "wrong_paper.on", "1") != "0" and not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_off", "ALL_OFF"))


def _rows(con, sql, args=()):
    c = con.execute(sql, args)
    k = [d[0] for d in c.description]
    return [dict(zip(k, tuple(r))) for r in c.fetchall()]


def _assets():
    import purchase_app                                            # noqa: PLC0415 -- beside this file
    return purchase_app._assets_con()


def _ist(s):
    """The Scan App's submitted_at is IST, its created_at UTC."""
    return str(s or "").replace("T", " ")[:16]


def _utc(s):
    try:
        return (dt.datetime.strptime(str(s)[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S") + dt.timedelta(minutes=330)).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return ""


def _read(acon, since):
    """({scan: row with its verdict} since that day, {old scan: (new scan, its stamp)} rescanned)."""
    import scan_quality as SQ                                      # noqa: PLC0415 -- /root/shared
    rows = {int(r["id"]): r for r in _rows(acon, "SELECT * FROM bills WHERE lane='pharmacy' AND substr(created_at,1,10)>=?", (since,))}
    good = {}
    for r in _rows(acon, "SELECT bill_id, data FROM claude_reading WHERE ok=1 AND bill_id IN (SELECT id FROM bills WHERE lane='pharmacy' AND substr(created_at,1,10)>=?) ORDER BY at",
                   (since,)):
        try:
            good[int(r["bill_id"])] = json.loads(r["data"] or "{}")
        except (TypeError, ValueError):
            pass
    for i, r in rows.items():
        d = SQ.detail(r, good.get(i), None) if i in good else None
        r["verdict"] = None if i not in good else ((d or {}).get("code") or "ok")
    new = {int(r["rescan_of"]): (i, r.get("stamp_no") or "#%d" % i) for i, r in sorted(rows.items()) if r.get("rescan_of")}
    return rows, new


def find(con, force=False):
    """Looks at the scans again (at most every EVERY_S seconds): new wrong papers in, those that settled themselves closed."""
    if not on(con) or (not force and time.time() - _last[0] < EVERY_S):
        return
    _last[0] = time.time()
    acon = _assets()
    if acon is None:
        return
    try:
        rows, new = _read(acon, _setting(con, "wrong_paper.since", SINCE)[:10])
    finally:
        acon.close()
    con.execute(DDL)
    have = {r["scan"]: r for r in _rows(con, "SELECT * FROM wrong_paper")}
    linked = {int(r[0]) for r in con.execute("SELECT asset_bill_id FROM purchase_scan_link")}
    t, n = now().isoformat(), 0
    for i, r in rows.items():
        if i not in have and r["verdict"] == "not_bill" and i not in linked and str(r.get("status") or "") == "captured" and not r.get("page_of"):
            n += con.execute("INSERT OR IGNORE INTO wrong_paper (scan, stamp, by_name, scanned_at, found_at) VALUES (?,?,?,?,?)",
                             (i, r.get("stamp_no") or "#%d" % i, str(r.get("scanned_by") or r.get("submitted_by") or ""), _ist(r.get("submitted_at")) or _utc(r.get("created_at")), t)).rowcount
    for i, h in have.items():
        if h["answer"]:
            continue
        a = ("scanned", new[i][0], new[i][1]) if i in new else ("deleted", None, None) if i not in rows else None
        if a is None and (i in linked or rows[i]["verdict"] not in (None, "not_bill") or str(rows[i].get("kind") or "") in ("Summary", "Stock voucher")
                          or str(rows[i].get("lane") or "") != "pharmacy"):
            a = ("reread", None, None)
        if a is None and str(rows[i].get("status") or "") == "rejected":
            a = ("mistake", None, None)                            # set aside by a person in the Scan App
        if a:
            n += con.execute("UPDATE wrong_paper SET answer=?, real_scan=?, real_stamp=?, by_user='server', at=? WHERE scan=? AND answer IS NULL", a + (t, i)).rowcount
    if n or con.in_transaction:
        con.commit()


def _all(con):
    try:
        return _rows(con, "SELECT * FROM wrong_paper ORDER BY scanned_at, scan") if on(con) else []
    except sqlite3.Error:                                          # the table is not there yet
        return []


def aside_ids(con):
    """The scans that are in no purchase list: open ones, and those scanned by mistake or scanned again."""
    return {int(r["scan"]) for r in _all(con) if r["answer"] in (None, "mistake", "scanned")}


def mine(con, login):
    """The open ones this login answers: reception and Shavez every one, Darpan those he scanned."""
    import purchase_statement as PS                                # noqa: PLC0415 -- the same logins as the month's list
    lg = (login or "").lower()
    if lg in PS.logins(con, "bws.reception_logins"):
        return [r for r in _all(con) if not r["answer"]]
    if lg in PS.logins(con, "bws.darpan_logins"):
        return [r for r in _all(con) if not r["answer"] and lg in str(r["by_name"] or "").lower()]
    return []


def _when(r):
    try:
        return dt.datetime.strptime(r["scanned_at"], "%Y-%m-%d %H:%M").strftime("%d-%m, %H:%M")
    except (TypeError, ValueError):
        return str(r["scanned_at"] or "")


def red_jobs(con, login):
    """staff_jobs' source."""
    find(con)
    return [dict(key="wrong:%d" % r["scan"], short="Galat scan", text="Galat scan %s: asli bill scan kijiye" % r["stamp"], sub="%s · %s" % (str(r["by_name"] or "").split(" (")[0], _when(r)),
                 since=str(r["scanned_at"] or r["found_at"])[:10], href="%s?scan=%d" % (PAGE, r["scan"])) for r in mine(con, login)]


def answer(con, who, login, scan, a):
    """One of the two taps; the third answer is the real bill's own scan. -> (ok, words, http code)"""
    if a not in ANSWERS:
        return False, "नहीं हुआ।", 400
    con.execute(DDL)
    r = next((x for x in mine(con, login) if x["scan"] == scan), None)
    if r is None:
        done = next((x for x in _all(con) if x["scan"] == scan and x["answer"]), None)
        return (True, "यह पहले ही हो चुका है ✓", 200) if done else (False, "यह काम आपकी लिस्ट में नहीं है।", 404)
    t = now().isoformat()
    con.execute("UPDATE wrong_paper SET answer=?, by_user=?, at=? WHERE scan=? AND answer IS NULL", (a, who, t, scan))
    try:                                                           # the server's own question about this scan closes with it, and is never raised later
        if not con.execute("UPDATE scan_rescan_ask SET withdrawn_at=?, withdrawn_by=? WHERE asset_bill_id=? AND done_at IS NULL AND withdrawn_at IS NULL", (t, who, scan)).rowcount:
            con.execute("INSERT INTO scan_rescan_ask (asset_bill_id, stamp, reason, asked_by, asked_at, withdrawn_at, withdrawn_by) SELECT ?,?,'not_bill','server',?,?,? "
                        "WHERE NOT EXISTS (SELECT 1 FROM scan_rescan_ask WHERE asset_bill_id=?)", (scan, r["stamp"], t, t, who, scan))
    except sqlite3.Error as e:
        print("wrong_paper ask: %r" % (e,), file=sys.stderr)
    try:
        con.execute("INSERT INTO purchase_audit (at, who, action, ref, detail) VALUES (?,?,?,?,?)", (t, who, "wrong_paper", str(scan), json.dumps(dict(answer=a, stamp=r["stamp"], kit=KIT))))
    except sqlite3.Error as e:
        print("wrong_paper audit: %r" % (e,), file=sys.stderr)
    con.commit()
    return True, "हो गया ✓", 200


CSS = ("<style>body{margin:0;background:#f3f5f7;color:#1f2a36;font:400 17px/1.45 'Noto Sans Devanagari',Inter,Arial,sans-serif}.w{max-width:560px;margin:0 auto;padding:12px}"
       ".c{background:#fff;border:1px solid #d9dfe6;border-radius:12px;padding:14px;margin:0 0 14px}h1{font-size:21px;margin:0 0 10px}img{display:block;max-width:100%;max-height:320px;margin:0 auto 10px;"
       "border:1px solid #c9d2dc}.m{color:#5a6673;font-size:15px;margin:0 0 12px}.b{display:block;width:100%;box-sizing:border-box;min-height:54px;margin:0 0 10px;padding:13px 12px;border-radius:10px;"
       "border:2px solid #0F5F5F;background:#fff;color:#0F5F5F;font:700 18px/1.4 inherit;font-family:inherit;text-align:center;text-decoration:none;cursor:pointer}.g{background:#0F5F5F;color:#fff}"
       ".ok{background:#e4f2e6;color:#1f5b27;border-radius:10px;padding:14px;font-weight:700}</style>")


def page(con, login, back):
    L = mine(con, login)
    h = ["<!doctype html><html lang=hi><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Galat scan</title>", CSS,
         "</head><body><div class=w><p><a href='%s' style='color:#0F5F5F;font-weight:700'>‹ वापस</a></p>" % esc(back)]
    for r in L:
        h.append("<div class=c id='w%d'><h1>यह bill नहीं है</h1><a href='/scanapp/bills/%d/file' target=_blank rel=noopener><img src='/scanapp/bills/%d/thumb' alt='scan की photo'></a>"
                 "<p class=m>%s · %s · %s</p><a class='b g' href='/scanapp/intake?lane=pharmacy&amp;rescan_of=%d&amp;from=%s'>असली bill scan कीजिए</a>"
                 "<button class=b onclick=\"go(%d,'is_bill',this)\">यह bill ही है</button><button class=b onclick=\"go(%d,'mistake',this)\">गलती से scan हुआ, कोई bill नहीं</button></div>"
                 % (r["scan"], r["scan"], r["scan"], esc(r["stamp"]), esc(str(r["by_name"] or "").split(" (")[0]), esc(_when(r)), r["scan"], PAGE, r["scan"], r["scan"]))
    if not L:
        h.append("<div class=ok>कोई काम बाकी नहीं ✓</div>")
    h.append("<script>function go(i,a,b){b.disabled=true;fetch('%s/answer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scan:i,answer:a})})"
             ".then(function(r){return r.json()}).then(function(j){if(!j.ok){b.disabled=false;alert(j.message||'नहीं हुआ');return}document.getElementById('w'+i).innerHTML='<div class=ok>'+j.message+'</div>'})"
             ".catch(function(){b.disabled=false;alert('नहीं हुआ। दोबारा दबाइए।')})}</script></div></body></html>" % PAGE)
    return "".join(h)


def owner_html(con, month, today=None):
    """His purchase check of that month (English): those still open, from the day after the scan, with the picture; then what was answered."""
    try:
        find(con)
    except Exception as e:                                         # noqa: BLE001 -- his page stands without a fresh look
        print("wrong_paper find: %r" % (e,), file=sys.stderr)
    today = today or dt.date.today()
    L = [r for r in _all(con) if str(r["scanned_at"] or r["found_at"])[:7] == month]
    wait = [r for r in L if not r["answer"] and str(r["scanned_at"] or r["found_at"])[:10] < today.isoformat()]
    done = [r for r in L if r["answer"] and r["answer"] != "deleted"]
    if not wait and not done:
        return ""
    name = lambda r: esc(str(r["by_name"] or "").split(" (")[0])   # noqa: E731
    at = lambda s: dt.datetime.fromisoformat(str(s)[:16].replace(" ", "T")).strftime("%d-%b %H:%M") if s else ""      # noqa: E731
    h = ['<div id="s1791" style="background:#fff;border:1px solid #d9dfe6;border-left:4px solid %s;border-radius:8px;padding:10px 12px;margin:0 0 10px">' % ("#b3261e" if wait else "#2e7d5b")]
    if wait:
        h.append("<b>%d wrong paper%s scanned, real bill not scanned</b>" % (len(wait), "" if len(wait) == 1 else "s"))
    for r in wait:
        n = (today - dt.date.fromisoformat(str(r["scanned_at"] or r["found_at"])[:10])).days
        h.append('<div style="display:flex;gap:12px;align-items:center;margin:8px 0"><a href="/scanapp/bills/%d/file" target="_blank" rel="noopener"><img src="/scanapp/bills/%d/thumb" alt="the scan" '
                 'style="max-height:120px;border:1px solid #c9d2dc"></a><div>%s · scanned by %s, %s<br>%d day%s pending</div></div>'
                 % (r["scan"], r["scan"], esc(r["stamp"]), name(r), esc(at(r["scanned_at"])), n, "" if n == 1 else "s"))
    for r in done:
        a = EN[r["answer"]] % esc(r["real_stamp"]) if r["answer"] == "scanned" else EN[r["answer"]]
        h.append('<div class="mut" style="margin:6px 0 0">Wrong paper %s (%s, %s): %s%s</div>'
                 % (esc(r["stamp"]), name(r), esc(at(r["scanned_at"])), a, (" · %s, %s" % (esc(r["by_user"]), esc(at(r["at"])))) if r["by_user"] != "server" else ", %s" % esc(at(r["at"]))))
    return "".join(h) + "</div>"


def init(app, auth):
    """Mounted by purchase_statement.init (auth = porders._auth)."""
    from flask import Response, jsonify, request                  # noqa: PLC0415

    def who():
        u, con, _kind, err = auth()
        if not err and con.in_transaction:
            con.commit()
        return u, con, str((u or {}).get("login") or (u or {}).get("user") or "").lower(), err

    def wrong_page():
        _u, con, login, err = who()
        if err:
            return err
        find(con, True)
        return Response(page(con, login, "/finance/mine" if login == "darpan" else "/finance/checks"), mimetype="text/html; charset=utf-8")

    def wrong_answer():
        u, con, login, err = who()
        if err:
            return err
        b = request.get_json(silent=True) or {}
        try:
            ok, msg, code = answer(con, str((u or {}).get("user") or login), login, int(b.get("scan") or 0), str(b.get("answer") or ""))
        except (TypeError, ValueError, sqlite3.Error) as e:
            if con.in_transaction:
                con.rollback()
            print("wrong_paper answer: %r" % (e,), file=sys.stderr)
            return jsonify(ok=False, message="नहीं हुआ।"), 500
        return jsonify(ok=ok, message=msg), code

    app.add_url_rule(PAGE, "s1791_page", wrong_page, methods=["GET"])
    app.add_url_rule(PAGE + "/answer", "s1791_answer", wrong_answer, methods=["POST"])
