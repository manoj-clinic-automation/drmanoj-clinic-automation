#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthdis.py -- the DTH staff's discharge entry (NK Pathology, session 829, 02-Jan-2027). His words that morning: "in DTH module, a discharge entry system should be there, where the
IPD number, booking slip, and the slip photo are there"; "booking slip और फाइल की बैक कवर की एक साथ फोटो लें"; "These photo are to retained till payment is settled"; "keep flow simplest".

  /finance/lab/dth/discharge      the DTH staff: IPD, discharge date, booking slip number, one photo (slip + the file's back cover); below it the slips still to be handed to the lab
  /finance/lab/subah/discharge    the lab: the same address as before, now the slips to check, one tap each; date and slip number can be corrected there
  POST .../dth/discharge/do       find . save . cancel . check . fix          GET .../dth/discharge/img?id=   the photo

The discharge itself is filed by lab_staff.file_discharge into lab_discharge, as Sukhveer's screen did, so the register, the receivable and DTH payments have it at once. This module's own
table, lab_dis_slip, keeps the slip number, the photo's name and the lab's check. An IPD Labmate does not have yet is kept and filed by itself once its bill is there.

The switch is the finance setting lab.dthdis.on. Off (the start): only he sees the tab and the pages, and everything else is as it was. On: the DTH staff have the tab, the old entry screen
is the lab's checking list, and the logins that work at DTH only are taken to their own tab. A patient without a slip (an old one) is still marked from the morning list, as before.

THE PHOTOS lie in labdata/dis_slips (700, each file 600), apart from the slip photos. They go only when DTH has paid that admission in full or he has accepted the difference; the same is now
asked of the first slip's photo (lab_slip._settled). Labmate is never written."""
import base64
import binascii
import datetime as dt
import json
import os
import re
import sys
import uuid

from flask import Response, jsonify, redirect, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_collect as LC                                                   # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_slip as SL                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1801_NK_DTH_DISCHARGE"
PAGE = LC.DTH + "/discharge"
DO, IMG = PAGE + "/do", PAGE + "/img"
LAB = LS.BASE + "/discharge"
DIR = os.path.join(J.LAB_HOME, "dis_slips")
KEY = "lab.dthdis.on"
LOOK = 90                                                                  # a discharge is looked for among the bills of this many days
ASK = "Booking slip और फाइल के बैक कवर की एक साथ फोटो लें"
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_dis_slip (id INTEGER PRIMARY KEY AUTOINCREMENT, did INTEGER, ipd TEXT NOT NULL, dod TEXT NOT NULL, slip_no TEXT NOT NULL, fname TEXT, who TEXT, at TEXT NOT NULL,"
          " checked_by TEXT, checked_at TEXT, was TEXT, gone_at TEXT, gone_by TEXT, photo_gone_at TEXT)",
          "CREATE INDEX IF NOT EXISTS lab_dis_slip_i ON lab_dis_slip (ipd, gone_at)")
COLS = ("id", "did", "ipd", "dod", "slip_no", "fname", "who", "at", "checked_by", "checked_at", "was", "photo_gone_at")
esc, dm = LS.esc, LS.dm


class No(Exception):
    pass


# ------------------------------------------------------------------------------------------------------------ the switch, who may
def on():
    return str(LS.setting(KEY, "0")).strip() == "1"


def may_enter(u):
    return LS.is_owner(u) or (on() and LC.may_dth(u))


def may_check(u):
    return LS.is_owner(u) or (on() and LS.is_staff(u) and not dth_only(u))


def dth_only(u):
    """The logins that work at DTH and do not keep the lab's own list (Sandeep, Surendra; lab.watch.logins names them)."""
    w = set(x.strip().lower() for x in str(LS.setting("lab.watch.logins", "") or "sandeep,surendra").split(",") if x.strip())
    return bool(u) and u in LC.dth_logins() and (u in w or not LS.is_staff(u))


# ------------------------------------------------------------------------------------------------------------ the table, one patient
def con():
    c = LS.con_rw()
    for s in SCHEMA:
        c.execute(s)
    c.commit()
    return c


def rows(c, where="", args=()):
    return [dict(zip(COLS, r)) for r in c.execute("SELECT %s FROM lab_dis_slip WHERE gone_at IS NULL %s ORDER BY id" % (", ".join(COLS), where), args)]


def digits(v):
    return re.sub(r"\D", "", str(v or ""))[:9].lstrip("0")


def find(c, ipd):
    """The newest admission of this IPD with a bill in the last days: {ipd, fy, name, class, first, last, n, total, did} or None."""
    L = c.execute("SELECT fy, company, name, bill_date FROM bills WHERE cancelled=0 AND ipd_no=? AND bill_date>=? ORDER BY bill_date DESC, refno DESC", (ipd, LS.days_ago(LOOK))).fetchall()
    L = [r for r in L if "DTH" in (r[1] or "").upper()]
    if not L:
        return None
    fy = L[0][0]
    ks = [LS.klass(r[1]) for r in L if r[0] == fy]
    k = next((x for x in ks if x in ("ayushman", "tpa")), ks[0])           # a credit admission with one cash bill is a credit admission
    s = LS.ipd_bills(c, LS.answers(c), ipd, fy)
    if k in ("ayushman", "tpa"):
        s = [r for r in s if LS.klass(r[6]) != "dth_paid"]
    d = c.execute("SELECT id, dod FROM lab_discharge WHERE ipd=? AND fy=? AND cancelled_at IS NULL", (ipd, fy)).fetchone()
    return {"ipd": ipd, "fy": fy, "name": L[0][2] or "", "class": k, "first": s[0][2][:10], "last": s[-1][2][:10], "n": len(s), "total": round(sum(r[5] or 0 for r in s), 2), "did": d[0] if d else None, "dod": d[1] if d else None}


def still_open(c):
    """S1803: the Ayushman / TPA admissions with a bill in the last 45 days and no discharge: not entered here, not by the lab, not in the old Excel."""
    out, ans = [], LS.answers(c)
    have = set(r["ipd"] for r in rows(c, "AND did IS NULL"))
    for ipd, fy in c.execute("SELECT ipd_no, fy FROM bills WHERE cancelled=0 AND bill_date>=? AND ipd_no IS NOT NULL AND ipd_no<>'' AND (UPPER(company) LIKE '%AYUSH%' OR UPPER(company) LIKE '%CASHLESS%'"
                             " OR UPPER(company) LIKE '%TPA%') GROUP BY ipd_no, fy", (LS.days_ago(45),)).fetchall():
        ipd = str(ipd)
        x = LS.admission_info(c, ans, ipd, fy)["excel"]
        p = find(c, ipd) if ipd not in have and not (x and x[3]) else None
        if p and p["fy"] == fy and not p["did"] and p["class"] in ("ayushman", "tpa"):
            out.append(p)
    return sorted(out, key=lambda p: p["first"])


def refill(c, did):
    """The discharge's bills as Labmate has them now, without the bills the patient paid in cash at DTH."""
    d = c.execute("SELECT ipd, fy, scheme FROM lab_discharge WHERE id=? AND cancelled_at IS NULL", (did,)).fetchone()
    if not d:
        return
    ans = LS.answers(c)
    co = [LS.klass(r[6]) for r in LS.ipd_bills(c, ans, d[0], d[1])]
    bl = [b for b, k in zip(LS.summary(c, d[0], d[1], ans)["bills"], co) if k != "dth_paid" or d[2] not in ("ayushman", "tpa")]
    if bl:
        c.execute("UPDATE lab_discharge SET bills=?, total=?, detail=? WHERE id=?", (len(bl), round(sum(b["net"] or 0 for b in bl), 2), json.dumps(bl, ensure_ascii=False), did))


def link(c, r, p):
    """Files the discharge of an entry whose bill is there."""
    did, _no = LS.file_discharge(c, r["ipd"], p["fy"], r["dod"], r["who"])
    c.execute("UPDATE lab_discharge SET scheme=? WHERE id=?", (p["class"], did))
    refill(c, did)
    c.execute("UPDATE lab_dis_slip SET did=? WHERE id=?", (did, r["id"]))
    c.commit()
    return did


def link_waiting(c):
    """The entries whose IPD Labmate did not have: filed once the bill has come."""
    for r in rows(c, "AND did IS NULL"):
        p = find(c, r["ipd"])
        if p and not p["did"] and p["class"] in ("ayushman", "tpa"):
            try:
                link(c, r, p)
            except ValueError:
                pass


# ------------------------------------------------------------------------------------------------------------ the photo
def keep_photo(raw):
    if not (1000 < len(raw) <= SL.BIG and raw[:3] == b"\xff\xd8\xff"):
        raise No("फोटो पढ़ी नहीं जा सकी। दोबारा लें।")
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    os.chmod(DIR, 0o700)
    n = uuid.uuid4().hex + ".jpg"
    with os.fdopen(os.open(os.path.join(DIR, n), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as fh:
        fh.write(raw)
    return n


def drop_photo(n):
    if n and SL.NAME.match(n):
        try:
            os.remove(os.path.join(DIR, n))
        except FileNotFoundError:
            pass


def short_paid(c):
    """{(IPD, financial year)} DTH paid less than ours for, and he has not accepted it."""
    if not J.has(c, "dthpay_line"):
        return set()
    import lab_dthpay as P                                                 # noqa: PLC0415
    return set((SL._num(r["ipd"]), r["fy"] or "") for r in P.lines(c, " AND state='paid'") if (P.differ(r) or 0) < 0 and r["decided"] != "ok")


_settled_s1569 = SL._settled


def settled(c):
    """What lab_slip asks before a DTH photo may go: paid, and no difference still open."""
    ipds, cash = _settled_s1569(c)
    return ipds - short_paid(c), cash


def purge(c):
    """The photos of the admissions DTH has settled; nothing when that cannot be read."""
    ipds, _cash = settled(c)
    n = 0
    for r in rows(c, "AND fname IS NOT NULL AND photo_gone_at IS NULL AND did IS NOT NULL"):
        f = c.execute("SELECT fy FROM lab_discharge WHERE id=?", (r["did"],)).fetchone()
        if f and (SL._num(r["ipd"]), f[0]) in ipds:
            drop_photo(r["fname"])
            c.execute("UPDATE lab_dis_slip SET photo_gone_at=? WHERE id=?", (LS.stamp(), r["id"]))
            n += 1
    c.commit()
    return n


def purge_slips(fn):
    """lab_slip's own purge (every night, and after a photo) takes these along."""
    def w(c, n=None):
        out = fn(c, n)
        try:
            for s in SCHEMA:
                c.execute(s)
            purge(c)
        except Exception as ex:                                            # noqa: BLE001 -- nothing deleted
            print("lab_dthdis: what DTH has settled could not be read (%s): no photo deleted" % type(ex).__name__, file=sys.stderr)
        return out
    w._dthdis = True
    return w


# ------------------------------------------------------------------------------------------------------------ the taps
def good_date(v):
    v = str(v or "")
    try:
        dt.date.fromisoformat(v)
    except ValueError:
        raise No("डिस्चार्ज की तारीख चुनिए।")
    if v > LS.today():
        raise No("यह तारीख अभी आई नहीं है।")
    return v


def good_slip(c, v, me=None):
    v = digits(v)
    if not 3 <= len(v) <= 6:
        raise No("Booking slip का नंबर लिखिए।")
    x = next((r for r in rows(c, "AND slip_no=? AND at>=?", (v, LS.days_ago(300))) if r["id"] != me), None)
    if x:
        raise No("स्लिप %s पहले से IPD %s पर लगी है।" % (v, x["ipd"]))
    return v


def act(c, u, j):
    a = j.get("a")
    if a == "find":
        ipd = digits(j.get("ipd"))
        p = find(c, ipd) if ipd else None
        if not p:
            return {"ok": True, "none": 1}
        return {"ok": True, "t": "✓ %s · %s" % (p["name"], LS.SCHEME_EN.get(p["class"], "")), "s": "पहली जाँच %s · %d बिल · कुल %s" % (dm(p["first"]), p["n"], LS.inr(p["total"])),
                "no": "यह cash मरीज़ है। डिस्चार्ज सिर्फ़ Ayushman / TPA का भरना है।" if p["class"] not in ("ayushman", "tpa") else "इस IPD का डिस्चार्ज %s का पहले से भरा है।" % dm(p["dod"]) if p["did"] else ""}
    if a == "save":
        if not may_enter(u):
            raise No("यह DTH लैब के लिए है।")
        ipd = digits(j.get("ipd"))
        if not 2 <= len(ipd) <= 7:
            raise No("IPD नंबर लिखिए।")
        p = find(c, ipd)
        if p and p["class"] not in ("ayushman", "tpa"):
            raise No("यह cash मरीज़ है। डिस्चार्ज सिर्फ़ Ayushman / TPA का भरना है।")
        if (p and p["did"]) or rows(c, "AND ipd=? AND did IS NULL", (ipd,)):
            raise No("इस IPD का डिस्चार्ज पहले से भरा है।")
        dod, slip = good_date(j.get("dod")), good_slip(c, j.get("slip"))
        if p and dod < p["first"]:
            raise No("इस मरीज़ की पहली जाँच %s की है। डिस्चार्ज की तारीख फिर देखें।" % dm(p["first"]))
        ask = []
        if not p:
            ask.append("यह IPD Labmate में अभी नहीं है। नंबर स्लिप से फिर देखें।")
        elif dod < p["last"]:
            ask.append("%s के बाद भी जाँच हुई है (%s)। तारीख फिर देखें।" % (dm(dod), dm(p["last"])))
        if not j.get("img"):
            ask.append("फोटो नहीं ली।")
        if ask and not j.get("sure"):
            return {"ok": False, "warn": " ".join(ask) + " सब सही है तो Save दोबारा दबाएँ।"}
        name = None
        if j.get("img"):
            try:
                name = keep_photo(base64.b64decode(str(j["img"]).split(",", 1)[-1], validate=True))
            except (binascii.Error, ValueError):
                raise No("फोटो पढ़ी नहीं जा सकी। दोबारा लें।")
        try:
            i = c.execute("INSERT INTO lab_dis_slip (ipd, dod, slip_no, fname, who, at) VALUES (?,?,?,?,?,?)", (ipd, dod, slip, name, u, LS.stamp())).lastrowid
            c.commit()
            if p:
                link(c, rows(c, "AND id=?", (i,))[0], p)
        except Exception as ex:
            c.execute("UPDATE lab_dis_slip SET gone_at=?, gone_by='failed' WHERE slip_no=? AND ipd=? AND did IS NULL", (LS.stamp(), slip, ipd))
            c.commit()
            drop_photo(name)
            if isinstance(ex, ValueError):
                raise No("इस IPD का डिस्चार्ज पहले से भरा है।")
            raise
        return {"ok": True, "id": i}
    r = next(iter(rows(c, "AND id=?", (J.as_int(j.get("id")) or 0,))), None)
    if not r:
        raise No("यह एंट्री अब नहीं है। पेज दोबारा खोलें।")
    if a == "cancel":
        if not (may_check(u) or (u == r["who"] and not r["checked_at"])):
            raise No("लैब ने यह स्लिप जाँच ली है। लैब से कहिए।" if r["checked_at"] else "यह आपकी एंट्री नहीं है।")
        if r["did"]:
            LS.cancel_discharge(c, r["did"], u, owner=True)
        c.execute("UPDATE lab_dis_slip SET gone_at=?, gone_by=? WHERE id=?", (LS.stamp(), u, r["id"]))
        c.commit()
        drop_photo(r["fname"])
        return {"ok": True}
    if not may_check(u):
        raise No("यह लैब के लिए है।")
    if a == "check":
        if not r["did"]:
            raise No("यह IPD Labmate में अभी नहीं है। पहले IPD सही कीजिए।")
        c.execute("UPDATE lab_dis_slip SET checked_by=?, checked_at=? WHERE id=? AND checked_at IS NULL", (u, LS.stamp(), r["id"]))
        refill(c, r["did"])
    elif a == "fix":
        dod, slip = good_date(j.get("dod")), good_slip(c, j.get("slip"), r["id"])
        ipd = digits(j.get("ipd"))
        if not 2 <= len(ipd) <= 7:
            raise No("IPD नंबर लिखिए।")
        p = find(c, ipd)
        other = ipd != r["ipd"]
        if p and dod < p["first"]:
            raise No("इस मरीज़ की पहली जाँच %s की है। डिस्चार्ज की तारीख फिर देखें।" % dm(p["first"]))
        if p and p["class"] not in ("ayushman", "tpa"):
            raise No("यह cash मरीज़ है।")
        if (p and p["did"] and p["did"] != r["did"]) or (other and rows(c, "AND ipd=? AND did IS NULL", (ipd,))):
            raise No("इस IPD का डिस्चार्ज पहले से भरा है।")
        if other and r["did"]:
            LS.cancel_discharge(c, r["did"], u, owner=True)
        was = json.loads(r["was"] or "[]") + [[r["ipd"], r["dod"], r["slip_no"], u, LS.stamp()]]
        c.execute("UPDATE lab_dis_slip SET ipd=?, dod=?, slip_no=?, was=?, did=? WHERE id=?", (ipd, dod, slip, json.dumps(was), None if other else r["did"], r["id"]))
        if r["did"] and not other:
            c.execute("UPDATE lab_discharge SET dod=? WHERE id=?", (dod, r["did"]))
        c.commit()
        link_waiting(c)
    else:
        raise No("?")
    c.commit()
    return {"ok": True}


def do():
    u = LS.user()
    bad = lambda t, code=400: (jsonify(ok=False, error=t), code)           # noqa: E731
    if not (may_enter(u) or may_check(u)):
        return bad("यह आपके लिए नहीं है।", 403)
    if (request.content_length or 0) > SL.BIG * 3 // 2:
        return bad("फोटो बहुत बड़ी है। दोबारा लें।", 413)
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    c = con()
    try:
        return jsonify(act(c, u, j))
    except No as ex:
        return bad(str(ex))
    finally:
        c.close()


def img():
    u = LS.user()
    c = con()
    try:
        r = next(iter(rows(c, "AND id=?", (J.as_int(request.args.get("id")) or 0,))), None)
    finally:
        c.close()
    if not (may_check(u) or W.may_desk(u) or (r and may_enter(u) and u == r["who"])):
        return Response("", 403)
    try:
        if not r or r["photo_gone_at"] or not SL.NAME.match(r["fname"] or ""):
            raise FileNotFoundError
        with open(os.path.join(DIR, r["fname"]), "rb") as fh:
            b = fh.read()
    except OSError:
        return Response("", 404, {"Cache-Control": "no-store"})
    return Response(b, mimetype="image/jpeg", headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


# ------------------------------------------------------------------------------------------------------------ the pages
CSS = ("<style>.dd .lbl{margin-top:4px}.dd .okb{background:#D9EFE2;color:#123F26;border-radius:8px;padding:9px 11px;font-size:15px;line-height:1.45;display:none}.dd .pb{min-height:52px;border:2px solid #0B5F5F;background:#CFE6E4;color:#073F3F;"
       "border-radius:9px;font-size:16px;font-weight:700;width:100%;display:flex;align-items:center;justify-content:center;gap:8px}.dd .pv{display:none;align-items:center;gap:10px;border:1px solid #1B5E38;border-radius:9px;padding:8px}"
       ".dd .pv img{width:96px;height:72px;object-fit:cover;border-radius:6px;background:#EEF3F1}.dd .pv b{color:#1B5E38;flex:1}.dd .late{color:#9E2318;font-weight:800}.dd .big2{display:none;width:100%;border-radius:8px;background:#EEF3F1}"
       ".dd .fx{display:none;flex-direction:column;gap:6px}.dd .no{background:#FFF3F1;color:#9E2318}</style>")
JS = r"""<script>
var DP='',DS=0,DT=0;
function dpost(b,ok,el){if(el){el.disabled=true}fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(el){el.disabled=false}ok(j)}).catch(function(){if(el){el.disabled=false}derr('नेट नहीं है। कुछ सेव नहीं हुआ, फिर से दबाएँ।')})}
function derr(t,w){var e=document.getElementById(w?'dw':'de'),o=document.getElementById(w?'de':'dw');if(!e){alert(t);return}o.style.display='none';e.style.display=t?'block':'none';e.textContent=t}
function dfind(){var v=document.getElementById('di').value,o=document.getElementById('dn');DS=0;if(!v){o.style.display='none';return}var n=++DT;dpost({a:'find',ipd:v},function(j){if(n!==DT){return}o.style.display='block';o.className='okb'+(j.none||j.no?' no':'');o.textContent='';var b=document.createElement('b');b.textContent=j.none?'यह IPD Labmate में नहीं मिला। स्लिप से नंबर फिर देखें।':j.t;o.appendChild(b);if(!j.none){o.appendChild(document.createElement('br'));o.appendChild(document.createTextNode(j.no||j.s))}})}
function dopen(v){var e=document.getElementById('di');e.value=v;dfind();window.scrollTo(0,0)}
function dphoto(){var i=document.createElement('input');i.type='file';i.accept='image/*';i.setAttribute('capture','environment');i.style.display='none';document.body.appendChild(i);i.onchange=function(){var f=i.files&&i.files[0];document.body.removeChild(i);if(!f){return}var u=URL.createObjectURL(f),m=new Image();m.onload=function(){var k=Math.min(1,2000/Math.max(m.width,m.height)),c=document.createElement('canvas');c.width=Math.round(m.width*k);c.height=Math.round(m.height*k);c.getContext('2d').drawImage(m,0,0,c.width,c.height);URL.revokeObjectURL(u);var q=0.8,d=c.toDataURL('image/jpeg',q);while(d.length>1000000&&q>0.35){q-=0.1;d=c.toDataURL('image/jpeg',q)}DP=d;document.getElementById('dpi').src=d;document.getElementById('dpv').style.display='flex';document.getElementById('dpb').style.display='none'};m.onerror=function(){derr('फोटो पढ़ी नहीं जा सकी। दोबारा लें।')};m.src=u};i.click()}
function dsave(el){derr('');dpost({a:'save',ipd:document.getElementById('di').value,dod:chosen('dd'),slip:document.getElementById('ds').value,img:DP,sure:DS},function(j){if(j.ok){location.reload();return}if(j.warn){DS=1;derr(j.warn,1);el.textContent='Save दोबारा';return}derr(j.error||'नहीं हुआ')},el)}
function dtap(b,el){dpost(b,function(j){if(j.ok){location.reload()}else{alert(j.error||'नहीं हुआ')}},el)}
function dcan(id,el){if(!el.getAttribute('data-k')){el.setAttribute('data-k','1');el.textContent='पक्का हटाएँ?';return}dtap({a:'cancel',id:id},el)}
function dsee(id,el){var m=document.getElementById('dm'+id);if(!m.src){m.src='%IMG%?id='+id}var o=m.style.display==='block';m.style.display=o?'none':'block';el.textContent=o?'फोटो देखें':'फोटो बंद करें'}
function dfx(id){var e=document.getElementById('fx'+id);e.style.display=e.style.display==='flex'?'none':'flex'}
function dfix(id,el){var g=function(k){var e=document.getElementById(k+id);return e?e.value:''};dtap({a:'fix',id:id,ipd:g('fi'),dod:g('fd'),slip:g('fs')},el)}
</script>""".replace("%DO%", DO).replace("%IMG%", IMG)


def notice(u):
    return "<div class='warn'>Preview: this is not open to the staff yet. What you save here is a real entry.</div>" if LS.is_owner(u) and not on() else ""


def dth_tabs(active):
    return LC.tabs([("s", LC.DTH, "सैंपल"), ("r", LC.DTH + "?v=r", "रिपोर्ट"), ("d", PAGE, "डिस्चार्ज")], active)


def name_of(c, r):
    x = c.execute("SELECT name, scheme, total FROM lab_discharge WHERE id=?", (r["did"],)).fetchone() if r["did"] else None
    return x or ("", "", None)


def line(c, r):
    n, k, t = name_of(c, r)
    return "<div class='ln'><b>IPD %s%s</b>%s</div><div class='sm2 mu'>डिस्चार्ज %s · स्लिप %s%s</div>" % (
        esc(r["ipd"]), (" · " + esc(LS.SCHEME_EN.get(k, ""))) if k else "", (" · " + esc(n)) if n else "", dm(r["dod"]), esc(r["slip_no"]), "" if r["fname"] else " · <span class='late'>फोटो नहीं</span>")


def page():
    u = LS.user()
    if not may_enter(u):
        return LC.closed("DTH लैब → NK")
    c = con()
    try:
        link_waiting(c)
        t, y = LS.today(), LS.days_ago(1)
        chips = "".join("<button class='bt2 f1' data-g='dd' data-v='%s' onclick=\"pick(this,'dd')\">%s</button>" % (v, w) for v, w in ((t, "आज"), (y, "कल · " + dm(y)), ("other", "और")))
        form = ("<section class='dd'><div class='cd'><div class='lbl'>IPD no.</div><input class='in' id='di' inputmode='numeric' maxlength='7' onchange='dfind()' style='width:100%%'><div class='okb' id='dn'></div>"
                "<div class='lbl'>डिस्चार्ज की तारीख</div><div class='row'>%s</div><div id='dd_o' style='display:none'><input class='in' type='date' id='dd_d' max='%s' style='width:100%%'></div>"
                "<div class='lbl'>Booking slip no.</div><input class='in' id='ds' inputmode='numeric' maxlength='6' style='width:100%%'><div class='lbl'>%s</div>"
                "<button type='button' class='pb' id='dpb' onclick='dphoto()'>%s फोटो लें</button><div class='pv' id='dpv'><img id='dpi' alt='फोटो'><b>✓ फोटो आ गई</b><button type='button' class='bt2' onclick='dphoto()'>फिर से लें</button></div>"
                "<div class='warn' id='dw' style='display:none'></div><div class='err' id='de' style='display:none'></div><button class='big dark' onclick='dsave(this)'>डिस्चार्ज दर्ज करें</button></div></section>"
                % (chips, t, esc(ASK), SL.CAM))
        L = rows(c, "AND checked_at IS NULL")[::-1]
        ls = "".join("<div class='cd'><div class='row'><div class='f1'>%s%s</div>%s</div></div>" % (
            line(c, r), "" if r["did"] else "<div class='sm2 late'>IPD Labmate में अभी नहीं है</div>",
            "<button class='bt2' onclick='dcan(%d,this)'>हटाएँ</button>" % r["id"] if u == r["who"] or LS.is_owner(u) else "") for r in L)
        op = still_open(c)                                                 # S1803: one tap puts the IPD in the form
        ol = "".join("<div class='cd'><div class='row'><div class='f1'><div class='ln'><b>IPD %s · %s</b> · %s</div><div class='sm2 mu'>जाँच %s%s · कुल %s</div></div><button class='bt2' onclick=\"dopen('%s')\">डिस्चार्ज हुआ</button></div></div>" % (
            esc(p["ipd"]), esc(LS.SCHEME_EN.get(p["class"], "")), esc(p["name"]), dm(p["first"]), "" if p["last"] == p["first"] else " से %s" % dm(p["last"]), LS.inr(p["total"]), esc(p["ipd"])) for p in op)
        form += "<section class='dd'><h2>डिस्चार्ज नहीं भरा · %d</h2>%s</section>" % (len(op), ol or "<div class='cd'>कोई नहीं।</div>")
        body = form + "<section class='dd'><h2>स्लिप लैब को देनी है · %d</h2>%s</section>" % (len(L), ls or "<div class='cd'>कोई नहीं।</div>")
        h = LS.header("DTH लैब → NK", "%s · %s" % (J.dm(t), esc(LC.name_of(u) if u in LC.names() else "DTH staff"))) + dth_tabs("d") + "<div class='bd'>%s%s</div>" % (notice(u), body)
        return _tail(LC.shell("DTH लैब → NK", h, me=u))
    finally:
        c.close()


def _tail(r):
    r.set_data(r.get_data(as_text=True).replace("</body>", CSS + JS + "</body>", 1))
    return r


def lab_page(old):
    """The lab's tab: the old entry screen while the switch is off, the slips to check once it is on. He can look at it before, with ?new=1."""
    def w(*a, **k):
        u = LS.user()
        if on() and dth_only(u):
            return redirect(PAGE, 302)
        if not (on() or (LS.is_owner(u) and request.args.get("new") == "1")) or not may_check(u):
            return old(*a, **k)
        c = con()
        try:
            link_waiting(c)
            L = rows(c, "AND checked_at IS NULL")
            done = rows(c, "AND checked_at>=?", (LS.days_ago(7),))[::-1]
            h = ""
            for r in L:
                n, _k, t = name_of(c, r)
                age = (dt.date.fromisoformat(LS.today()) - dt.date.fromisoformat(r["at"][:10])).days
                h += ("<div class='cd'%s>%s<div class='sm2 mu'>%s%s ने भरा, %s</div>%s%s%s<div class='row'>%s<button class='bt2' onclick='dfx(%d)'>सुधारें</button></div>"
                      "<div class='fx' id='fx%d'>%s<div class='lbl'>डिस्चार्ज की तारीख</div><input class='in' type='date' id='fd%d' value='%s' max='%s'><div class='lbl'>Booking slip no.</div><input class='in' id='fs%d' inputmode='numeric' value='%s'>"
                      "<div class='row'><button class='bt f1' onclick='dfix(%d,this)'>Save</button><button class='bt2' onclick='dcan(%d,this)'>एंट्री हटाएँ</button></div></div></div>") % (
                          " style='border-left:5px solid #9E2318'" if age >= 2 or not r["did"] else "", line(c, r), ("कुल %s · " % LS.inr(t)) if t is not None else "", esc(LS.who_name(r["who"])), dm(r["at"]),
                          "<div class='late sm2'>%d दिन से स्लिप नहीं जाँची</div>" % age if age >= 2 else "", "" if r["did"] else "<div class='late sm2'>यह IPD Labmate में नहीं है। स्लिप से IPD देखकर सुधारें।</div>",
                          "<button class='bt2' onclick='dsee(%d,this)'>फोटो देखें</button><img class='big2' id='dm%d' alt='स्लिप और बैक कवर'>" % (r["id"], r["id"]) if r["fname"] else "",
                          "<button class='bt f1' onclick=\"dtap({a:'check',id:%d},this)\">✓ स्लिप मिल गई, सही है</button>" % r["id"] if r["did"] else "", r["id"], r["id"],
                          "<div class='lbl'>IPD no.</div><input class='in' id='fi%d' inputmode='numeric' value='%s'>" % (r["id"], esc(r["ipd"])), r["id"], r["dod"], LS.today(), r["id"], esc(r["slip_no"]), r["id"], r["id"])
            ds = "".join("<div class='cd'>%s<div class='sm2 mu'>✓ %s ने जाँची, %s</div></div>" % (line(c, r), esc(LS.who_name(r["checked_by"])), dm(r["checked_at"])) for r in done)
            body = "<section class='dd'><h2>स्लिप जाँचनी है · %d</h2>%s</section>" % (len(L), h or "<div class='cd'>कोई स्लिप बाकी नहीं।</div>")
            if ds:
                body += "<section class='dd'><details><summary style='min-height:44px;font-weight:700;color:#0B5F5F'>जाँची हुई, 7 दिन · %d</summary>%s</details></section>" % (len(done), ds)
            return _tail(W.shell("डिस्चार्ज — NK Pathology", LS.header("डिस्चार्ज · आयुष्मान / TPA", back=LS.BASE) + W.lab_tabs("dis") + "<div class='bd'>%s%s</div>" % (notice(u), body)))
        finally:
            c.close()
    w.__name__ = "lab_dthdis_lab"
    return w


def old_entry(old):
    """The old step 2 (one IPD): for the lab's own login as before, for an old patient without a slip; the DTH logins go to their tab."""
    def w(*a, **k):
        return redirect(PAGE, 302) if on() and dth_only(LS.user()) else old(*a, **k)
    w.__name__ = "lab_dthdis_ipd"
    return w


def old_tap(old):
    def w(*a, **k):
        j = request.get_json(silent=True) if request.is_json else None
        if on() and dth_only(LS.user()) and isinstance(j, dict) and j.get("a") == "discharge":
            return jsonify(ok=False, error="डिस्चार्ज अब DTH लैब के डिस्चार्ज टैब में भरें।"), 403
        return old(*a, **k)
    w.__name__ = "lab_dthdis_tap"
    return w


def after(resp):
    """The third tab on the DTH sample page."""
    try:
        if request.path == LC.DTH and resp.status_code == 200 and (resp.mimetype or "") == "text/html" and may_enter(LS.user()):
            t = resp.get_data(as_text=True)
            i = t.find("<div class='tabs'>")
            k = t.find("</div>", i)
            if i >= 0 and k > i:
                resp.set_data(t[:k] + "<a class='' href='%s'>डिस्चार्ज</a>" % PAGE + t[k:])
    except Exception as ex:                                                # noqa: BLE001 -- the page as it was
        print("lab_dthdis: %s" % type(ex).__name__, file=sys.stderr)
    return resp


SL._settled = settled                                                      # here, so that the nightly deletion (lab_slip.py purge) has it too
if not getattr(SL.purge, "_dthdis", False):
    SL.purge = purge_slips(SL.purge)

WRAPS = {"s1198_dis1": lab_page, "s1198_dis2": old_entry, "s1198_api": old_tap}


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_slip. The three old addresses are wrapped as the app registers them."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(PAGE, "s1801_page", page)
    bp.add_url_rule(DO, "s1801_do", do, methods=["POST"])
    bp.add_url_rule(IMG, "s1801_img", img)
    bp.after_request(after)

    def late(state):
        for tail, wrap in WRAPS.items():
            k = "%s.%s" % (state.blueprint.name, tail)
            f = state.app.view_functions.get(k)
            if f is None:
                raise RuntimeError("lab_dthdis: %s is not there" % k)
            state.app.view_functions[k] = wrap(f)
    bp.record(late)
    return bp


def main(argv):
    """settle: the discharges filed before this kit whose amount still holds the patient's own cash bills (run once, by the installer)."""
    if argv[1:] != ["settle"]:
        print("lab_dthdis.py settle")
        return 2
    c, n = con(), 0
    try:
        for i, ipd, fy, tot in c.execute("SELECT id, ipd, fy, total FROM lab_discharge WHERE cancelled_at IS NULL AND scheme IN ('ayushman','tpa')").fetchall():
            bl = [(LS.klass(r[6]), r[5] or 0) for r in LS.ipd_bills(c, LS.answers(c), ipd, fy)]
            if any(k == "dth_paid" and v for k, v in bl) and abs((tot or 0) - sum(v for k, v in bl if k != "dth_paid")) >= 1:
                refill(c, i)
                n += 1
        c.commit()
    finally:
        c.close()
    print("SETTLED %d" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
