#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_reception.py -- kit S1208_LAB_RECEPTION_SLIP (NK Pathology, session 666, 09-Dec-2026). NK PATHOLOGY'S FILE.

THE OWNER, 10:56 09-Dec: the booking-slip number is typed in Labmate's "Req. No"; 11:29: "the booking slip number
might be missed by staff in Labmate, so reception entry should help in such cases -- they will enter lab serial number
and booking slip number both". The screen follows mock-up v5 (A-D265) "सैंपल आया"; its payment boxes come later
(Labmate stays the record of money, A-D257).

  GET  /finance/lab/aaya         reception (Hindi): booking-slip no. + Lab No. (Labmate's day serial) -> "मिला — सेव
                                 करें"; the slip book read from the number; the day's entries, each checked against
                                 Labmate: matched / slip only here / Labmate says another slip / not in Labmate yet;
                                 Labmate bills of the day with a slip number nowhere -- asked for, one box each
  POST /finance/lab/aaya/api     every tap (JSON only): save . cancel (own entry within 24 h; the owner any)
  GET  /finance/lab/slips        the owner's check (English): per day, Labmate bills against slip numbers (Labmate /
                                 reception / both / different / none), and the lists to act on

Writes ONLY its own table lab_reception in /root/labdata/lab.db (A-D262). Labmate's bills (with req_no, S1207) are
READ, never written; Labmate is never written (A-D264). A slip number is used once (a cancelled entry frees it); a
Lab No. once per day. Gate: the logins in the finance setting lab.reception.logins (default: lab.staff.logins) while
lab.reception.on = 1; the owner always. Every other login: 403.
"""
import datetime as dt
import json
import re
import sys

from flask import Response, jsonify, request

import lab_staff as LS

KIT = "S1208_LAB_RECEPTION_SLIP"
BASE = "/finance/lab/aaya"
CHECK = "/finance/lab/slips"
SLIP_RE = re.compile(r"^\d{1,6}$")
LAB_RE = re.compile(r"^\d{1,4}$")
# the slip books -- mock-up v5 (A-D265): one hundred numbers each; the origin is read from the number
BOOKS = ((6601, 6700, "TPA", "TPA"), (7500, 7599, "डॉ भाटिया", "Dr Bhatia"), (7700, 7799, "DTH OPD", "DTH OPD"),
         (7800, 7899, "आयुष्मान", "Ayushman"), (7900, 7999, "डॉ मेहता", "Dr Mehta"), (8000, 8099, "डॉ अंजू", "Dr Anju"),
         (8200, 8299, "लैब काउंटर", "Lab counter"), (8300, 8399, "डॉ रेणुका", "Dr Renuka"))
CHECK_DAYS = 14
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_reception (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL,"
    " lab_no TEXT NOT NULL, slip_no TEXT NOT NULL, book TEXT, urgent INTEGER NOT NULL DEFAULT 0, who TEXT, at TEXT,"
    " via TEXT, cancelled_at TEXT, cancelled_by TEXT)",
    "CREATE INDEX IF NOT EXISTS lab_reception_d ON lab_reception (day, lab_no)",
    "CREATE INDEX IF NOT EXISTS lab_reception_s ON lab_reception (slip_no)",
)


def attach(bp, fin_db_getter):
    """Called by lab_door.py at import time, after lab_staff.attach (whose settings and login this page shares)."""
    if LS._fin_db is None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(BASE, "s1208_aaya", aaya)
    bp.add_url_rule(BASE + "/api", "s1208_api", api, methods=["POST"])
    bp.add_url_rule(CHECK, "s1208_slips", slips)
    return bp


# ------------------------------------------------------------------------------------------------------ who may
def logins():
    v = LS.setting("lab.reception.logins", "") or LS.setting("lab.staff.logins", "ranjeet,sukhveer")
    return set(w.strip().lower() for w in (v or "").split(",") if w.strip())


def may(u=None):
    u = LS.user() if u is None else u
    if LS.is_owner(u):
        return True
    return bool(u) and str(LS.setting("lab.reception.on", "0")).strip() == "1" and u in logins()


# ------------------------------------------------------------------------------------------------- the database
def con(path=None):
    c = LS.con_rw(path)
    for s in SCHEMA:
        c.execute(s)
    c.commit()
    return c


def book_of(slip):
    try:
        n = int(slip)
    except (TypeError, ValueError):
        return None
    for a, b, hi, en in BOOKS:
        if a <= n <= b:
            return (hi, en)
    return None


def norm_num(v):
    s = ("%s" % (v,)).strip() if v is not None else ""
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    return s.lstrip("0") or ("0" if s else "")


def has_req(c):
    return "req_no" in [r[1] for r in c.execute("PRAGMA table_info(bills)")]


def day_bills(c, day):
    """Labmate's bills of one day (not cancelled), by Lab No. -> list (a Lab No. can repeat across the lab PC and the
    DTH laptop: the lab PC's comes first)."""
    rq = "req_no" if has_req(c) else "NULL"
    out = {}
    for src, ref, srl, name, net, req in c.execute(
            "SELECT source, refno, srlno, name, net, %s FROM bills WHERE bill_date LIKE ? AND cancelled=0"
            " ORDER BY CASE source WHEN 'labpc' THEN 0 ELSE 1 END, refno" % rq, (day + "%",)):
        k = norm_num(srl)
        if k:
            out.setdefault(k, []).append({"source": src, "refno": ref, "name": name, "net": net,
                                          "req": norm_num(req) if req is not None and str(req).strip() else None})
    return out


def entries(c, day):
    return [dict(zip(("id", "day", "lab_no", "slip_no", "book", "urgent", "who", "at"), r)) for r in c.execute(
        "SELECT id, day, lab_no, slip_no, book, urgent, who, at FROM lab_reception WHERE day=? AND cancelled_at IS NULL"
        " ORDER BY id DESC", (day,))]


def slip_elsewhere(c, slip, day, lab):
    """Labmate bills carrying this slip number on another Lab No. or day (only once req_no exists, S1207)."""
    if not has_req(c):
        return []
    return [r for r in c.execute("SELECT substr(bill_date,1,10), srlno FROM bills WHERE cancelled=0 AND req_no=?",
                                 (slip,)) if not (r[0] == day and norm_num(r[1]) == lab)]


def judge(c, e, bills):
    """The state of one reception entry against Labmate: (code, words for staff, words for the owner)."""
    bl = bills.get(e["lab_no"]) or []
    other = slip_elsewhere(c, e["slip_no"], e["day"], e["lab_no"])
    if not bl:
        if other:
            return ("other", "Labmate में ये स्लिप लैब नं. %s (%s) पर है" % (other[0][1], LS.dm(other[0][0])),
                    "Labmate has this slip on Lab No. %s (%s)" % (other[0][1], other[0][0]))
        return ("wait", "Labmate में अभी नहीं", "not in Labmate yet")
    b = bl[0]
    if b["req"] == e["slip_no"]:
        return ("ok", "Labmate में मिला ✓", "matched")
    if b["req"] is None:
        if other:
            return ("other", "Labmate में ये स्लिप लैब नं. %s (%s) पर है" % (other[0][1], LS.dm(other[0][0])),
                    "Labmate has this slip on Lab No. %s (%s)" % (other[0][1], other[0][0]))
        return ("here", "Labmate में स्लिप नं. नहीं — यहाँ से जुड़ गया", "slip only at reception")
    return ("diff", "Labmate में स्लिप %s लिखा है — कौन सही?" % b["req"],
            "Labmate says slip %s" % b["req"])


def save(c, day, lab, slip, urgent, who, via="reception"):
    lab, slip = norm_num(lab), norm_num(slip)
    if not LAB_RE.match(lab or "") or lab == "0":
        raise ValueError("लैब नं. सही नहीं")
    if not SLIP_RE.match(slip or "") or slip == "0":
        raise ValueError("स्लिप नं. सही नहीं")
    t = LS.today()
    y = (dt.date.fromisoformat(t) - dt.timedelta(days=1)).isoformat()
    if day not in (t, y) and not LS.is_owner(who):
        raise ValueError("सिर्फ़ आज या कल की एंट्री")
    r = c.execute("SELECT day, lab_no FROM lab_reception WHERE slip_no=? AND cancelled_at IS NULL", (slip,)).fetchone()
    if r:
        raise ValueError("स्लिप %s पहले से लैब नं. %s (%s) पर है" % (slip, r[1], LS.dm(r[0])))
    r = c.execute("SELECT slip_no FROM lab_reception WHERE day=? AND lab_no=? AND cancelled_at IS NULL",
                  (day, lab)).fetchone()
    if r:
        raise ValueError("लैब नं. %s पहले से स्लिप %s के साथ है" % (lab, r[0]))
    bk = book_of(slip)
    c.execute("INSERT INTO lab_reception (day, lab_no, slip_no, book, urgent, who, at, via) VALUES (?,?,?,?,?,?,?,?)",
              (day, lab, slip, bk[1] if bk else None, 1 if urgent else 0, who, LS.stamp(), via))
    c.commit()


def cancel(c, eid, who):
    r = c.execute("SELECT who, at FROM lab_reception WHERE id=? AND cancelled_at IS NULL", (eid,)).fetchone()
    if not r:
        raise ValueError("एंट्री नहीं मिली")
    if not LS.is_owner(who):
        if r[0] != who:
            raise ValueError("ये एंट्री किसी और की है")
        t = dt.datetime.strptime(r[1], "%Y-%m-%d %H:%M:%S").replace(tzinfo=LS.IST)
        if LS.now() - t > dt.timedelta(hours=24):
            raise ValueError("24 घंटे बीत गए — डॉक्टर साहब से कहिए")
    c.execute("UPDATE lab_reception SET cancelled_at=?, cancelled_by=? WHERE id=? AND cancelled_at IS NULL",
              (LS.stamp(), who, eid))
    c.commit()


# ----------------------------------------------------------------------------------------------- reception (HI)
CSS = (".chip{border-radius:10px;padding:2px 8px;font-size:13px;font-weight:600;display:inline-block}"
       ".ok{background:#e3f2ec;color:#1f6b45}.here{background:#fff4dc;color:#8a5a00}.wait{background:#f1ece4;"
       "color:#7a5a2e}.diff,.other{background:#fdeeee;color:#a12626}.org{font-size:13px;color:#0B5F5F;font-weight:600;"
       "min-height:18px}.urg{background:#d64545;color:#fff;border-radius:6px;padding:0 6px;font-size:12px}"
       ".tabs{display:flex;gap:6px}.tabs a{flex:1;text-align:center;padding:8px;border-radius:8px;background:#fff;"
       "border:1px solid #c9d2da;text-decoration:none;color:#1b2430;font-weight:600}.tabs a.on{background:#0B5F5F;"
       "color:#fff;border-color:#0B5F5F}.x{height:34px;border:1px solid #c9d2da;background:#fff;border-radius:8px;"
       "padding:0 10px;font-size:13px;cursor:pointer}.lbl{font-size:13px;color:#56636f}")
JS = r"""
var BOOKS=%BOOKS%;
function bookOf(v){var n=parseInt(v,10);if(!n)return '';for(var i=0;i<BOOKS.length;i++){if(n>=BOOKS[i][0]&&n<=BOOKS[i][1])
 return BOOKS[i][2]+' (स्लिप '+BOOKS[i][0]+'–'+BOOKS[i][1]+' से अपने-आप)';}return 'ये नंबर किसी स्लिप बुक में नहीं';}
function showBook(){var o=document.getElementById('org');if(o){o.textContent=bookOf(val('slip'));}}
function rpost(body,el){if(el){el.disabled=true;}
 fetch('%BASE%/api',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
  body:JSON.stringify(body)}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{
  alert(j.error||'नहीं हुआ');if(el){el.disabled=false;}}}).catch(function(){alert('नेट नहीं है — फिर से कीजिए');
  if(el){el.disabled=false;}});}
function saveIt(el,day){var u=document.getElementById('urg');rpost({act:'save',day:day,slip:val('slip'),lab:val('lab'),
 urgent:u&&u.checked?1:0},el);}
function saveRow(el,day,lab,fid){rpost({act:'save',day:day,lab:lab,slip:val(fid),urgent:0},el);}
function cancelIt(el,id){if(el.getAttribute('data-sure')!=='1'){el.setAttribute('data-sure','1');el.textContent='पक्का हटाएँ?';
 return;}rpost({act:'cancel',id:id},el);}
"""


def page(title, body, code=200, lang="hi"):
    r = LS.shell(title, body, code, lang)
    js = JS.replace("%BASE%", BASE).replace("%BOOKS%", json.dumps([[a, b, hi] for a, b, hi, _ in BOOKS], ensure_ascii=False))
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1).replace("</script>", js + "</script>", 1))
    return r


def closed():
    return page("NK Pathology", LS.header("सैंपल आया") +
                "<div class='bd'><div class='err'>ये पेज अभी आपके लिए चालू नहीं है।</div></div>", 403)


def _row(e, st):
    urg = " <span class='urg'>URGENT</span>" if e.get("urgent") else ""
    return ("<div class='cd'><div class='ln'><b>लैब नं. %s</b> <span class='mu'>· स्लिप %s · %s</span>%s</div>"
            "%s<div class='row'><span class='chip %s'>%s</span><span class='f1'></span>"
            "<button class='x' onclick='cancelIt(this,%d)'>हटाएँ</button></div></div>"
            % (LS.esc(e["lab_no"]), LS.esc(e["slip_no"]), LS.esc((book_of(e["slip_no"]) or ("किताब नहीं",))[0]), urg,
               ("<div class='ln'>%s</div>" % LS.esc(st[3])) if st[3] else "", st[0], LS.esc(st[1]), e["id"]))


def aaya():
    u = LS.user()
    if not may(u):
        return closed()
    try:
        c = con()
    except Exception as ex:                                                # noqa: BLE001
        return page("NK Pathology", LS.header("सैंपल आया") + "<div class='bd'><div class='err'>लैब का डेटा अभी नहीं"
                    " मिला (%s)</div></div>" % LS.esc(type(ex).__name__), 503)
    try:
        t = LS.today()
        y = (dt.date.fromisoformat(t) - dt.timedelta(days=1)).isoformat()
        day = y if request.args.get("din") == "kal" else t
        bills = day_bills(c, day)
        es = entries(c, day)
        rows, n_ok, n_bad = [], 0, 0
        for e in es:
            code, hi, _en = judge(c, e, bills)
            b = (bills.get(e["lab_no"]) or [None])[0]
            n_ok += code in ("ok", "here")
            n_bad += code in ("diff", "other")
            rows.append(_row(e, (code, hi, _en, b["name"] if b else "")))
        have = set(e["lab_no"] for e in es)
        missing = [(k, v[0]) for k, v in sorted(bills.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0)
                   if v[0]["req"] is None and k not in have and v[0]["source"] == "labpc"]
        d = LS.now() if day == t else LS.now() - dt.timedelta(days=1)
        tabs = ("<div class='tabs'><a class='%s' href='%s'>आज %s</a><a class='%s' href='%s?din=kal'>कल %s</a></div>"
                % ("on" if day == t else "", BASE, LS.dm(t), "on" if day == y else "", BASE, LS.dm(y)))
        form = ("<section><div class='cd'><div class='row'><div class='f1'><div class='lbl'>बुकिंग स्लिप नं.</div>"
                "<input class='in' id='slip' inputmode='numeric' style='width:100%%' oninput='showBook()'></div>"
                "<div class='f1'><div class='lbl'>Lab No. (Labmate का)</div><input class='in' id='lab' inputmode='numeric'"
                " style='width:100%%'></div></div><div class='org' id='org'></div><label class='row' style='font-size:15px'>"
                "<input type='checkbox' id='urg' style='width:22px;height:22px'> Urgent</label>"
                "<button class='big dark' onclick=\"saveIt(this,'%s')\">मिला — सेव करें</button></div></section>" % day)
        tot = ("<div class='msg' style='text-align:left;padding:0 2px'>%s · %d एंट्री · Labmate से जुड़ीं %d%s</div>"
               % ("आज" if day == t else "कल", len(es), n_ok, (" · <b style='color:#a12626'>देखिए %d</b>" % n_bad) if n_bad else ""))
        parts = [LS.header("सैंपल आया", "%s %s · %s" % (LS.DAYS[d.weekday()], LS.dm(day), LS.esc(u)), back=LS.BASE),
                 "<div class='bd'>", tabs, form, tot]
        if missing:
            cards = "".join(
                "<div class='cd'><div class='ln'><b>लैब नं. %s</b> <span class='mu'>· %s · %s</span></div>"
                "<div class='row'><input class='in' id='m%d' inputmode='numeric' placeholder='स्लिप नं.'>"
                "<button class='bt' onclick=\"saveRow(this,'%s','%s','m%d')\">सेव</button></div></div>"
                % (LS.esc(k), LS.esc(b["name"] or LS.DASH), LS.inr(b["net"]), i, day, LS.esc(k), i)
                for i, (k, b) in enumerate(missing))
            parts.append("<section><h2 class='am'>Labmate में बिल है, स्लिप नं. कहीं नहीं — %d</h2>%s</section>"
                         % (len(missing), cards))
        parts.append("<section><h2>%s की एंट्री</h2>%s</section>" % ("आज" if day == t else "कल",
                                                                  "".join(rows) or "<div class='cd'>अभी कोई एंट्री नहीं।</div>"))
        parts.append("<div class='msg'>Labmate की कॉपी हर 15 मिनट में आती है — \"अभी नहीं\" थोड़ी देर में बदल जाएगा।"
                     "</div></div>")
        return page("सैंपल आया — NK Pathology", "".join(parts))
    finally:
        c.close()


def _bad(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def api():
    u = LS.user()
    if not may(u):
        return _bad("चालू नहीं", 403)
    j = request.get_json(silent=True)
    if not isinstance(j, dict):
        return _bad("JSON only")
    try:
        c = con()
    except Exception:                                                      # noqa: BLE001
        return _bad("लैब का डेटा अभी नहीं मिला", 503)
    try:
        act = j.get("act")
        if act == "save":
            day = str(j.get("day") or "")
            if not LS.ISO_RE.match(day):
                return _bad("तारीख सही नहीं")
            save(c, day, j.get("lab"), j.get("slip"), bool(j.get("urgent")), u)
            return jsonify({"ok": True})
        if act == "cancel":
            try:
                eid = int(j.get("id"))
            except (TypeError, ValueError):
                return _bad("एंट्री नहीं मिली")
            cancel(c, eid, u)
            return jsonify({"ok": True})
        return _bad("unknown act")
    except ValueError as ex:
        return _bad(str(ex))
    finally:
        c.close()


# ------------------------------------------------------------------------------------------- the owner's check (EN)
def day_check(c, day):
    """Counts for one day + the rows to act on. Lab PC bills only (the DTH laptop's come with K8)."""
    bills = day_bills(c, day)
    es = {e["lab_no"]: e for e in entries(c, day)}
    n = {"bills": 0, "labmate": 0, "reception": 0, "both": 0, "diff": 0, "none": 0, "waiting": 0}
    act = []
    for k, bl in bills.items():
        b = next((x for x in bl if x["source"] == "labpc"), None)
        if b is None:
            continue
        n["bills"] += 1
        e = es.get(k)
        if b["req"] and e and e["slip_no"] == b["req"]:
            n["both"] += 1
        elif b["req"] and e:
            n["diff"] += 1
            act.append((day, k, b["name"], "Labmate slip %s . reception slip %s" % (b["req"], e["slip_no"])))
        elif b["req"]:
            n["labmate"] += 1
        elif e:
            n["reception"] += 1
        else:
            n["none"] += 1
            act.append((day, k, b["name"], "no slip number anywhere"))
    for k, e in es.items():
        if k not in bills:
            n["waiting"] += 1
            code, _hi, en = judge(c, e, bills)
            if code == "other":
                act.append((day, k, None, "reception slip %s: %s" % (e["slip_no"], en)))
    return n, act


def slips():
    u = LS.user()
    if not LS.is_owner(u):
        return Response("Not for this login.", status=403, mimetype="text/plain")
    try:
        c = con()
    except Exception as ex:                                                # noqa: BLE001
        return Response("lab.db not readable (%s)" % type(ex).__name__, status=503, mimetype="text/plain")
    try:
        t = dt.date.fromisoformat(LS.today())
        rows, todo = [], []
        for i in range(CHECK_DAYS):
            d = (t - dt.timedelta(days=i)).isoformat()
            n, act = day_check(c, d)
            if not n["bills"] and not n["waiting"]:
                continue
            rows.append("<tr><td>%s</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td class='%s'>%d</td>"
                        "<td class='%s'>%d</td><td>%d</td></tr>" % (
                            LS.dm(d), n["bills"], n["both"], n["labmate"], n["reception"], "r" if n["diff"] else "",
                            n["diff"], "a" if n["none"] else "", n["none"], n["waiting"]))
            todo.extend(act)
        books = []
        for a, b, _hi, en in BOOKS:
            used = c.execute("SELECT COUNT(*) FROM lab_reception WHERE cancelled_at IS NULL AND CAST(slip_no AS INTEGER)"
                             " BETWEEN ? AND ?", (a, b)).fetchone()[0]
            lm = c.execute("SELECT COUNT(*) FROM bills WHERE cancelled=0 AND CAST(req_no AS INTEGER) BETWEEN ? AND ?",
                           (a, b)).fetchone()[0] if has_req(c) else 0
            books.append("<tr><td>%s</td><td>%d–%d</td><td>%d</td><td>%d</td></tr>" % (en, a, b, used, lm))
        tl = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            LS.dm(d), LS.esc(k), LS.esc(nm or "—"), LS.esc(w)) for d, k, nm, w in todo)
        css = ("body{font-family:system-ui,sans-serif;margin:0;background:#f4f6f8;color:#1b2430}.w{max-width:980px;"
               "margin:0 auto;padding:14px}h1{font-size:20px;color:#0B5F5F;margin:4px 0}h2{font-size:16px;margin:18px 0 6px}"
               "table{border-collapse:collapse;width:100%;background:#fff;font-size:14px}td,th{border:1px solid #e3e8ec;"
               "padding:5px 8px;text-align:left}th{background:#e8f3f3}.r{background:#fdeeee;font-weight:700}"
               ".a{background:#fff4dc;font-weight:700}.mu{color:#56636f;font-size:13px}")
        html = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-"
                "width,initial-scale=1'><title>Lab slip check</title><style>%s</style></head><body><div class='w'>"
                "<h1>NK Pathology — booking slips against Labmate</h1><div class='mu'>Last %d days, lab PC bills. "
                "Reception types the slip no. and Lab No. on <a href='%s'>Sample received</a>; Labmate's \"Req. No\" "
                "is read every 15 minutes. Nothing here changes Labmate.</div>"
                "<h2>Per day</h2><table><tr><th>Day</th><th>Labmate bills</th><th>Slip in both, same</th><th>Only in "
                "Labmate</th><th>Only at reception</th><th>Different</th><th>No slip anywhere</th><th>Reception, not in "
                "Labmate yet</th></tr>%s</table><h2>To act on (%d)</h2><table><tr><th>Day</th><th>Lab No.</th>"
                "<th>Name</th><th>What</th></tr>%s</table><h2>Slip books</h2><table><tr><th>Book</th><th>Numbers</th>"
                "<th>Used at reception</th><th>In Labmate</th></tr>%s</table></div></body></html>"
                % (css, CHECK_DAYS, BASE, "".join(rows) or "<tr><td colspan=8>No bills yet.</td></tr>", len(todo),
                   tl or "<tr><td colspan=4>Nothing.</td></tr>", "".join(books)))
        return Response(html, mimetype="text/html", headers={"Cache-Control": "no-store"})
    finally:
        c.close()
