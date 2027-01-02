#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_slip.py -- S1482_LAB_SLIP_PHOTO (NK Pathology, session 740, 19-Dec-2026; his 05:48 and 08:32: "for all patients reception enters ... they stay for a few days, and after that they are
deleted ... maximum a week or so ... a settings feature which I could switch on and switch off").

  Reception's Samples page    'Add slip' on every patient's card and in the entry form (the photo goes with Save). After it: 'Slip ✓', which opens the photo in place, with Close.
  Dr Bhawna's patient card    the slip in one line, opened in place; 'Add slip' only where the bill has a discount and no slip yet.
  /finance/lab/slip/photos    the switch and the days (him only), and the photos kept now (him and Dr Bhawna).
  POST /finance/lab/slip/do   add . remove . on . days        GET /finance/lab/slip/img?id=   the photo
  lab_slip.py purge           the nightly deletion (crontab, 00:25); it also runs after every photo added, at most once an hour.

The photo is made small on the phone (about 150 KB). It lies in /root/labdata/slips/ (700, each file 600), in no backup, and is shown to reception, Dr Bhawna and him only. A photo added on
day D is kept D and the days after it, 3, 5 or 7 in all (setting lab.slip.days, 7 unless he says less), and is not shown one minute longer, whether or not the deletion has run. The switch
(setting lab.slip.on) takes 'Add slip' away; the photos already there still open and still go on their day. The table lab_slip keeps who and when, never the picture.
A slip belongs to reception's entry where there is one, else to the bill: never to both, so a match put right later cannot show it on another patient. Labmate is never written."""
import base64
import binascii
import datetime as dt
import json
import os
import re
import sys
import time
import uuid

from flask import Response, g, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_bhawna_pages as B                                               # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1482_LAB_SLIP_PHOTO"
BASE = "/finance/lab/slip"
PAGE, DO, IMG = BASE + "/photos", BASE + "/do", BASE + "/img"
DIR = os.path.join(J.LAB_HOME, "slips")
KEY_ON, KEY_DAYS = "lab.slip.on", "lab.slip.days"
DAYS, MOST = (3, 5, 7), 7
BIG = 900 * 1024                                                           # a photo made small on the phone is about 150 KB
NAME = re.compile(r"^[0-9a-f]{32}\.jpg$")
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_slip (id INTEGER PRIMARY KEY AUTOINCREMENT, sample_id INTEGER, bkey TEXT, fname TEXT NOT NULL, who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_why TEXT, gone_by TEXT)",
          "CREATE INDEX IF NOT EXISTS lab_slip_live ON lab_slip (gone_at, at)")
esc = LK.esc
_LAST = {"t": 0.0}


# ------------------------------------------------------------------------------------------------------------ the switch, the days, who may
def on():
    return str(LS.setting(KEY_ON, "1")).strip() != "0"


def _days(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return MOST
    return n if n in DAYS else MOST


def days():
    return _days(LS.setting(KEY_DAYS, str(MOST)))


def may_see(u):
    return bool(u) and (W.may_rec(u) or W.may_desk(u))


def may_add(u):
    return may_see(u) and on()


def goes_on(at, n):
    """The day a photo is deleted: the first day on which it is no longer shown."""
    return (dt.date.fromisoformat(at[:10]) + dt.timedelta(days=n)).isoformat()


# ------------------------------------------------------------------------------------------------------------ the table and the folder
def ensure(c):
    if not J.has(c, "lab_slip"):
        for s in SCHEMA:
            c.execute(s)
        c.commit()


def rows(c, n=None):
    """The photos that may be shown today, the oldest first."""
    ensure(c)
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=(n or days()) - 1)).isoformat()
    k = ("id", "sid", "bkey", "fname", "who", "at")
    return [dict(zip(k, r)) for r in c.execute("SELECT id, sample_id, bkey, fname, who, at FROM lab_slip WHERE gone_at IS NULL AND at>=? ORDER BY id", (since,))]


def live(c):
    """{entry or bill: its photo}, read once for a page"""
    try:
        if "s1482" in g:
            return g.s1482
    except RuntimeError:                                                   # outside a request
        pass
    m = dict((r["sid"] or r["bkey"], r) for r in rows(c))
    try:
        g.s1482 = m
    except RuntimeError:
        pass
    return m


def of(c, d):
    """This patient's slip: by reception's entry; one added to the bill before there was an entry, by the bill."""
    m = live(c)
    return (m.get(d["sid"]) if d["sid"] else None) or (m.get(d["bkey"]) if d["bkey"] else None)


def _unlink(fname):
    if not NAME.match(fname or ""):
        return True
    try:
        os.remove(os.path.join(DIR, fname))
    except FileNotFoundError:
        pass
    except OSError:
        return False
    return True


def _gone(c, r, why, who=None):
    """The picture first, then the mark: a picture that could not be deleted is tried again the next time."""
    if _unlink(r["fname"]):
        c.execute("UPDATE lab_slip SET gone_at=?, gone_why=?, gone_by=? WHERE id=? AND gone_at IS NULL", (J.stamp(), why, who, r["id"]))
        c.commit()
        return True
    return False


def add(c, who, sid, bk, raw):
    ensure(c)
    if sid:
        s = J.sample(c, sid)
        if not s or c.execute("SELECT cancelled_at FROM lab_sample WHERE id=?", (sid,)).fetchone()[0]:
            raise ValueError("This entry is not there any more. Please open the page again.")
        bk = None
    else:
        src, _, ref = (bk or "").partition("|")
        if not ref or not c.execute("SELECT 1 FROM bills WHERE source=? AND refno=? LIMIT 1", (src, ref)).fetchone():
            raise ValueError("This patient is not there any more. Please open the page again.")
    if not (1000 < len(raw) <= BIG and raw[:3] == b"\xff\xd8\xff"):
        raise ValueError("This photo could not be read. Please take it again.")
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    os.chmod(DIR, 0o700)
    fname = uuid.uuid4().hex + ".jpg"
    p = os.path.join(DIR, fname)
    with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as fh:
        fh.write(raw)
    old = [r for r in rows(c, MOST) if (r["sid"] == sid if sid else (not r["sid"] and r["bkey"] == bk))]
    try:
        at = J.stamp()
        i = c.execute("INSERT INTO lab_slip (sample_id, bkey, fname, who, at) VALUES (?,?,?,?,?)", (sid or None, bk, fname, who, at)).lastrowid
        c.commit()
    except Exception:
        _unlink(fname)
        raise
    for r in old:                                                          # one slip a patient: the new photo takes the old one's place
        _gone(c, r, "replaced", who)
    return {"id": i, "sid": sid, "bkey": bk, "fname": fname, "who": who, "at": at}


def purge(c, n=None):
    """(deleted, kept, could not be deleted) -- every photo past its day, and any file in the folder that belongs to no photo."""
    ensure(c)
    ok = {r["id"] for r in rows(c, n)}
    dead = [{"id": r[0], "fname": r[1]} for r in c.execute("SELECT id, fname FROM lab_slip WHERE gone_at IS NULL").fetchall() if r[0] not in ok]
    done = sum(1 for r in dead if _gone(c, r, "time"))
    left = len(dead) - done
    have = {r[0] for r in c.execute("SELECT fname FROM lab_slip WHERE gone_at IS NULL")}
    if os.path.isdir(DIR):
        for x in os.listdir(DIR):
            p = os.path.join(DIR, x)
            if NAME.match(x) and x not in have and time.time() - os.path.getmtime(p) > 86400:
                done, left = (done + 1, left) if _unlink(x) else (done, left + 1)
    return done, len(ok), left


# ------------------------------------------------------------------------------------------------------------ the pieces
CAM = "<svg aria-hidden='true' width='19' height='19' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round' style='flex:none'><path d='M4 8h3l2-3h6l2 3h3v11H4z'/><circle cx='12' cy='13' r='3.5'/></svg>"
CSS = (".slw{display:flex;align-items:center;gap:8px}.slw>div{flex:1;min-width:0}"
       ".slb{display:inline-flex!important;align-items:center;justify-content:center;gap:6px;white-space:nowrap;min-height:44px;border:1.5px solid #0B5F5F!important;background:#fff!important;color:#0B5F5F!important;border-radius:9px;font:inherit;font-size:14px;font-weight:700;padding:0 11px;cursor:pointer}"
       ".slb.has{border-color:#7FB394!important;background:#E6F3EB!important;color:#1B5E38!important}.slb[disabled]{opacity:.55}.slp{display:grid;grid-template-rows:0fr;transition:grid-template-rows .25s ease}.slp.o{grid-template-rows:1fr}.slp>div{overflow:hidden;min-height:0}"
       ".slp .t{display:flex;align-items:center;gap:8px;padding:9px 0 7px}.slp .t b{flex:1;font-size:14px}.slp img{display:block;width:100%;max-height:80vh;object-fit:contain;background:#EEF3F1;border-radius:8px;min-height:120px}.slp .w{font-size:13px;font-weight:600;color:#2C3A36;line-height:1.4;padding:7px 0}"
       ".slp .u{display:flex;flex-wrap:wrap;gap:8px;padding-bottom:4px}.slp .rd{border-color:#9E2318!important;color:#9E2318!important}.slc{padding:8px 12px!important;gap:0!important}.slc .h{display:flex;align-items:center;gap:10px}.slc .h>div{flex:1;min-width:0;font-size:13px;font-weight:600;color:#2C3A36}"
       ".slc .h b{display:block;font-size:14px;color:#101C19}.slc .h img{width:46px;height:58px;object-fit:cover;border-radius:5px;border:1px solid #A9BAB3;background:#EEF3F1;flex:none}.slf{margin-top:8px}.slf .slb{width:100%}@media(prefers-reduced-motion:reduce){.slp{transition:none}}")
JS = r"""
function slPick(cb){var i=document.createElement('input');i.type='file';i.accept='image/*';i.setAttribute('capture','environment');i.style.display='none';document.body.appendChild(i);i.onchange=function(){var f=i.files&&i.files[0];i.parentNode&&i.parentNode.removeChild(i);if(f){slSmall(f,cb)}};i.click()}
function slSmall(f,cb){var u=URL.createObjectURL(f),m=new Image();m.onload=function(){var k=Math.min(1,1280/Math.max(m.width,m.height)),c=document.createElement('canvas');c.width=Math.max(1,Math.round(m.width*k));c.height=Math.max(1,Math.round(m.height*k));var x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.drawImage(m,0,0,c.width,c.height);URL.revokeObjectURL(u);
var q=0.72,d=c.toDataURL('image/jpeg',q);while(d.length>270000&&q>0.35){q-=0.1;d=c.toDataURL('image/jpeg',q)}cb(d)};m.onerror=function(){URL.revokeObjectURL(u);alert('This photo could not be read. Please take it again.')};m.src=u}
function slPost(b,ok,no){fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(j.ok){ok(j)}else{no(j.error||'Not saved.')}}).catch(function(){no('Not saved: no connection. Please try again.')})}
function slKey(b,x){if(b.dataset.s){x.sid=+b.dataset.s}else{x.bk=b.dataset.k}return x}
function slAdd(b){slPick(function(d){var t=b.lastChild.textContent;b.disabled=true;b.lastChild.textContent='Sending…';slPost(slKey(b,{a:'add',img:d}),function(j){b.disabled=false;if(b.closest('.slc')){location.reload();return}slShut(b);b.className='slb has';b.dataset.i=j.id;b.dataset.w=j.by;b.dataset.g=j.goes;b.lastChild.textContent='Slip ✓';b.setAttribute('onclick','slOpen(this)')},function(e){b.disabled=false;b.lastChild.textContent=t;alert(e)})})}
function slShut(b){var h=b.closest('.kr')||b.closest('.slc'),p=h&&h.querySelector('.slp');if(p){h.removeChild(p);slHide(h,b,false)}}
function slHide(h,b,o){var t=h.querySelector('.h img');if(t){t.parentNode.style.display=o?'none':''}else{b.style.visibility=o?'hidden':''}b.setAttribute('aria-expanded',o?'true':'false')}
function slOpen(b){var h=b.closest('.kr')||b.closest('.slc'),p=h.querySelector('.slp');if(p){p.classList.add('o');slHide(h,b,true);return}
p=document.createElement('div');p.className='slp';p.innerHTML="<div><div class='t'><b>Slip</b><button type='button' class='slb x'>✕ Close</button></div><img alt='Photo of the slip'><div class='w'></div><div class='u'></div></div>";p.querySelector('img').src='%IMG%?id='+b.dataset.i;p.querySelector('img').onerror=function(){this.style.display='none';p.querySelector('.w').textContent='This photo is not there any more.'};
p.querySelector('.w').textContent='Added by '+b.dataset.w+'. It is deleted on '+b.dataset.g+'.';p.querySelector('.x').onclick=function(){p.classList.remove('o');slHide(h,b,false);b.focus()};
if(b.dataset.a==='1'){var u=p.querySelector('.u'),n=document.createElement('button'),r=document.createElement('button');n.type=r.type='button';n.className='slb';n.textContent='Take it again';n.onclick=function(){slAdd(b)};r.className='slb rd';r.textContent='Remove';r.onclick=function(){if(!r.dataset.k){r.dataset.k=1;r.textContent='Sure? Remove';setTimeout(function(){delete r.dataset.k;r.textContent='Remove'},5000);return}r.disabled=true;slPost({a:'remove',id:+b.dataset.i},function(){location.reload()},function(e){r.disabled=false;alert(e)})};u.appendChild(n);u.appendChild(r)}
h.appendChild(p);void p.offsetHeight;p.classList.add('o');slHide(h,b,true)}
var _slip=null;function slForm(b){slPick(function(d){_slip=d;b.className='slb has';b.lastChild.textContent='Slip ✓ goes with Save · tap to change'})}
if(typeof jpost==='function'){var _slj=jpost;jpost=function(b,el,cb,to){if(b&&b.a==='save'&&_slip&&!cb){return _slj(b,el,function(j){if(!j.id){if(j.held){var gh=function(){if(j.go){location.href=j.go}else{location.reload()}};slPost({a:'add',cid:j.held,img:_slip},gh,function(){alert('Written as on its way, but the slip photo did not go. Please add it on the card when the sample comes.');gh()});return}location.reload();return}slPost({a:'add',sid:j.id,img:_slip},function(){location.reload()},function(){alert('The patient is saved, the slip photo is not. Please add it from the patient’s card below.');location.reload()})},to)}return _slj(b,el,cb,to)}}
""".replace("%DO%", DO).replace("%IMG%", IMG)


def _by(r):
    return "%s, %s" % (W.display(r["who"]), LK.when(r["at"]))


def button(r, d, edit, word="Slip ✓"):
    """'Slip ✓' of a patient who has one, else 'Add slip'."""
    k = "data-s='%d'" % d["sid"] if d["sid"] else "data-k='%s'" % esc(d["bkey"] or "")
    if r:
        return "<button type='button' class='slb has' %s data-i='%d' data-w='%s' data-g='%s' data-a='%d' aria-expanded='false' onclick='slOpen(this)'>%s<span>%s</span></button>" % (
            k, r["id"], esc(_by(r)), esc(J.dm(goes_on(r["at"], days()))), 1 if edit else 0, CAM, esc(word))
    return "<button type='button' class='slb' %s data-a='1' onclick='slAdd(this)'>%s<span>Add slip</span></button>" % (k, CAM) if edit and (d["sid"] or d["bkey"]) else ""



def _with_slip(h, d, c):
    """Reception's card with the slip's button at its right; the card as it was if anything is not as expected."""
    try:
        if c is None or request.path != W.R:
            return h
        b = button(of(c, d), d, may_add(LS.user()))
        i = h.find("<div class='ku'>")
        head, rest = (h, "") if i < 0 else (h[:i], h[i:])
        end = "</div></div></div>" if i < 0 else "</div></div>"            # .km, .kt (and .kr when nothing follows)
        k = head.find("</div>", head.find("<div class='kn'>")) + 6         # the name and its chips keep the whole width; the button stands beside the lines under them
        if not b or not h.startswith("<div class='kr'") or k < 6 or "<div class='kz'>" in head or not head.endswith(end) or k > len(head) - len(end):
            return h
        return head[:k] + "<div class='slw'><div>%s</div>%s</div>" % (head[k:-len(end)], b) + end + rest
    except Exception:                                                      # noqa: BLE001
        return h


def _wrap_row(fn):
    def w(d, c=None):
        return _with_slip(fn(d, c), d, c)
    w.__name__, w._s1482 = getattr(fn, "__name__", "w"), True
    return w


FORM = "<div class='slf'><button type='button' class='slb' onclick='slForm(this)'>%s<span>Add slip</span></button></div>" % CAM
SAVE = re.compile(r"<button class='big dark' onclick=\"jpost\(\{a:'save'")


def _tail(t):
    i = t.rfind("</body>")
    t = t[:i] + "<script>" + JS + "</script>" + t[i:] if i >= 0 else t + "<script>" + JS + "</script>"
    return t.replace("</style>", CSS + "</style>", 1)


def card_of(c, d):
    """Dr Bhawna's card: one line, opened in place."""
    r, u = of(c, d), LS.user()
    if r:
        return "<div class='cr slc'><div class='h'><img alt='' loading='lazy' src='%s?id=%d'><div><b>Slip</b>%s</div>%s</div></div>" % (IMG, r["id"], esc(_by(r)), button(r, d, may_add(u), "Open").replace(CAM, ""))
    if may_add(u) and d["bkey"]:
        src, _, ref = d["bkey"].partition("|")
        x = c.execute("SELECT disc FROM bills WHERE source=? AND refno=? LIMIT 1", (src, ref)).fetchone()
        if x and (x[0] or 0) > 0:
            return "<div class='cr slc'><div class='h'><div><b>Slip</b>Not added</div>%s</div></div>" % button(None, d, True)
    return ""


def after(resp):
    """The slip on reception's Samples page, and the way to the list on the cash page. The patient's card draws its own line (S1483, lab_card)."""
    try:
        if request.path not in (W.R, B.MONEY) or resp.status_code != 200 or (resp.mimetype or "") != "text/html" or not may_see(LS.user()):
            return resp
        t = resp.get_data(as_text=True)
        if request.path == W.R:
            m = SAVE.search(t) if on() else None
            if m:
                t = t[:m.start()] + FORM + t[m.start():]
            if "class='slb" in t:
                resp.set_data(_tail(t))
            return resp
        c = J.con()
        try:
            n, m = len(rows(c)), re.search(r"</nav>", t)
        finally:
            c.close()
        if n and m:
            resp.set_data(t[:m.end()] + "<a href='%s' style='display:block;margin:10px 12px 0;padding:11px 14px;background:#fff;border:1px solid #7C8F88;border-radius:9px;color:#073F3F;font-weight:700;font-size:15px;text-decoration:none'>Slip photos · %d ›</a>" % (PAGE, n) + t[m.end():])
    except Exception:                                                      # noqa: BLE001 -- the page as it was
        pass
    return resp


# ------------------------------------------------------------------------------------------------------------ the photo, the saves
def img():
    u = LS.user()
    if not may_see(u):
        return Response("", 403)
    c = J.con()
    try:
        i = J.as_int(request.args.get("id"))
        r = next((x for x in rows(c) if x["id"] == i), None)
    finally:
        c.close()
    try:
        if not r or not NAME.match(r["fname"]):
            raise FileNotFoundError
        with open(os.path.join(DIR, r["fname"]), "rb") as fh:
            b = fh.read()
    except OSError:
        return Response("", 404, {"Cache-Control": "no-store"})
    return Response(b, mimetype="image/jpeg", headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": "inline; filename=slip.jpg"})


def do():
    u = LS.user()
    bad = lambda t, code=400: (jsonify(ok=False, error=t), code)           # noqa: E731
    if (request.content_length or 0) > BIG * 3 // 2:
        return bad("This photo is too big. Please take it again.", 413)
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    a = j.get("a")
    if not (LS.is_owner(u) if a in ("on", "days") else may_see(u)):
        return bad("This is not for this login.", 403)
    c = J.con()
    try:
        if a == "on":
            import lab_tools as LT                                         # noqa: PLC0415
            LT.keep(c, KEY_ON, "1" if j.get("v") else "0", u)
            return jsonify(ok=True)
        if a == "days":
            if j.get("v") not in DAYS:
                return bad("Unknown.")
            import lab_tools as LT                                         # noqa: PLC0415
            LT.keep(c, KEY_DAYS, str(j["v"]), u)
            return jsonify(ok=True)
        if a == "add":
            if not on():
                return bad("Slip photos are switched off.", 409)
            try:
                raw = base64.b64decode(str(j.get("img") or "").split(",", 1)[-1], validate=True)
            except (binascii.Error, ValueError):
                return bad("This photo could not be read. Please take it again.")
            r = add(c, u, J.as_int(j.get("sid")), str(j.get("bk") or "")[:60], raw)
            if time.time() - _LAST["t"] > 3600:
                _LAST["t"] = time.time()
                purge(c, days())
            return jsonify(ok=True, id=r["id"], by=_by(r), goes=J.dm(goes_on(r["at"], days())))
        if a == "remove":
            if not on():
                return bad("Slip photos are switched off.", 409)
            i = J.as_int(j.get("id"))
            r = next((x for x in rows(c) if x["id"] == i), None)
            if r is None:
                return bad("This photo is not there any more. Please open the page again.", 409)
            return jsonify(ok=True) if _gone(c, r, "removed", u) else bad("It could not be deleted just now. Please try again.", 503)
        return bad("Unknown.")
    except ValueError as ex:
        return bad(str(ex))
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ his page: the switch, the days, the photos kept now
def _cid_item(c, cid):
    """S1683: the entry a photo with no sample belongs to -> (its patient once it has come, its words)."""
    try:
        x = c.execute("SELECT sample_id, bkey, cancelled_at, slip_no, ipd_no, kind, state FROM lab_collect WHERE id=?", (cid,)).fetchone()
    except Exception:                                                      # noqa: BLE001 -- no lab_collect: as before
        return None, "The entry was cancelled"
    if not x or x[2] or x[6] == "cancelled":
        return None, "The entry was cancelled"
    d = None
    if x[0]:
        s = J.sample(c, x[0])
        if s:
            d = next((y for y in J.items(c, s["day"]) if y["sid"] == x[0]), None)
    elif x[1]:
        d = J.item_of(c, None, x[1])
    if d:
        return d, "The entry was cancelled"
    return None, "On its way · %s" % (("Slip %s" % x[3]) if x[3] else ("IPD %s" % x[4]) if x[4] else (x[5] or "entry"))


def page():
    u = LS.user()
    if not W.may_desk(u):
        return B.page("Slip photos", B.head("Slip photos"), B.none("This page is not for this login."), 403)
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return B.page("Slip photos", B.head("Slip photos"), B.none("The lab's data could not be read just now. Please try again in a minute."), 503)
    try:
        n, yes, xs = days(), on(), rows(c)[::-1]
        pick = lambda opts, cur, a: "<div class='fl3'>%s</div>" % "".join("<button type='button' aria-pressed='%s' onclick=\"slSet(this,'%s',%s)\">%s</button>" % ("true" if v == cur else "false", a, json.dumps(v), w) for v, w in opts)      # noqa: E731
        h = ""
        if LS.is_owner(u):
            h = ("<div class='cr'><div class='ln1'><b>Slip photos</b></div>%s<div class='ln1'><b>Keep each photo for</b></div>%s<div class='sm3'>%s</div></div>" % (
                pick(((1, "On"), (0, "Off")), 1 if yes else 0, "on"), pick([(x, "%d days" % x) for x in DAYS], n, "days"),
                "Reception can add a photo of the slip for every patient they enter. Each photo is deleted by itself after these days." if yes else
                "Off: reception does not see “Add slip”. The photos below still open, and are deleted on their day."))
        h += B.h2("Kept now · %d" % len(xs))
        by = {}
        for day in sorted({(J.sample(c, r["sid"]) or {}).get("day") for r in xs if r["sid"]} - {None}):
            by.update((d["sid"], d) for d in J.items(c, day) if d["sid"])
        for r in xs:
            d = by.get(r["sid"]) if r["sid"] else J.item_of(c, None, r["bkey"]) if r["bkey"] or not r.get("cid") else None
            d0 = {"sid": r["sid"], "bkey": r["bkey"]}
            gone = "The entry was cancelled"
            if d is None and r.get("cid"):                                 # S1683: a collector's or reception's 'on its way' entry
                d, gone = _cid_item(c, r["cid"])
            who = "Lab No. %s · %s" % (d["lab_no"], J.dm(d["day"])) if d else ""
            h += "<div class='cr slc'><div class='h'><div><b>%s</b>%s%s</div>%s</div></div>" % (
                esc((B.name(d) if d else "") or gone), esc(who + " · " if who else ""), esc(_by(r)), button(r, d0, may_add(u), "Open").replace(CAM, ""))
        if not xs:
            h += B.none("None.")
        js = "<script>function slSet(b,a,v){b.disabled=true;slPost({a:a,v:v},function(){location.reload()},function(e){b.disabled=false;alert(e)})}</script>"
        r = B.page("Slip photos", B.head("Slip photos"), h)
        r.set_data(_tail(r.get_data(as_text=True)).replace("</body>", js + "</body>", 1))
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        c.close()


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_payfix and lab_owner."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    import lab_owner as O                                                  # noqa: PLC0415
    if not any(x[1] == PAGE for x in O.TOOLS):
        O.TOOLS = O.TOOLS + (("Slip photos", PAGE, ""),)
    for k in ("_row_rec", "_old_row"):
        if not getattr(getattr(W, k), "_s1482", False):
            setattr(W, k, _wrap_row(getattr(W, k)))
    bp.add_url_rule(PAGE, "s1482_page", page)
    bp.add_url_rule(IMG, "s1482_img", img)
    bp.add_url_rule(DO, "s1482_do", do, methods=["POST"])
    bp.after_request(after)
    return bp


# =====================================================================================================================
# S1567_SLIP_PHOTO_COLLECT (NK Pathology, session 759, 23-Dec-2026; his 12:09: "when they do DTH entries, then I want them to click photos of slips
# ... as reception and collectors too"). THE SLIP PHOTO ON THE COLLECTORS' OWN PAGES:
#   /finance/lab/dth   the DTH lab's entry form ('स्लिप की फोटो' above 'सैंपल लिया — Save')
#   /finance/lab/c     the centre entry form, and home collection's 'सैंपल लिया' on each booking
# The photo goes with the Save. A Save without one is asked once ("no photo -- take it, or Save again"); the second tap saves without it.
# It belongs to the collector's entry (lab_slip.collect_id). Once that entry's sample is NK's (its sample_id or bkey, set when it arrives), reception's card
# and Dr Bhawna's show it as their own slip. Kept and deleted as every slip (lab.slip.days); the switch lab.slip.on covers it. A collector adds the photo of
# his own entry only and sees no one's. lab_collect.py is NOT changed: the id of a new entry is put into its save's answer here. Labmate is never written.
# =====================================================================================================================
KIT_S1567 = "S1567_SLIP_PHOTO_COLLECT"
COLLECT_SAVES = ("dth_save", "centre_save")
_ensure_s1482, _do_s1482, _after_s1482, _of_s1482 = ensure, do, after, of


def ensure(c):                                                             # noqa: F811 -- S1567: + collect_id
    _ensure_s1482(c)
    if "collect_id" not in J.cols(c, "lab_slip"):
        try:
            c.execute("ALTER TABLE lab_slip ADD COLUMN collect_id INTEGER")
            c.commit()
        except Exception:                                                  # noqa: BLE001 (another worker added it)
            pass


def rows(c, n=None):                                                       # noqa: F811 -- S1567: the collector's entry too
    ensure(c)
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=(n or days()) - 1)).isoformat()
    k = ("id", "sid", "bkey", "fname", "who", "at", "cid")
    return [dict(zip(k, r)) for r in c.execute("SELECT id, sample_id, bkey, fname, who, at, collect_id FROM lab_slip WHERE gone_at IS NULL AND at>=? ORDER BY id", (since,))]


def live(c):                                                               # noqa: F811 -- S1567: a collector's photo by 'c:<entry>'
    try:
        if "s1482" in g:
            return g.s1482
    except RuntimeError:
        pass
    m = {}
    for r in rows(c):
        k = r["sid"] or r["bkey"] or ("c:%d" % r["cid"] if r["cid"] else None)
        if k:
            m[k] = r
    try:
        g.s1482 = m
    except RuntimeError:
        pass
    return m


def _collect_ids(c, d):
    if not J.has(c, "lab_collect") or not (d.get("sid") or d.get("bkey")):
        return []
    return [r[0] for r in c.execute("SELECT id FROM lab_collect WHERE cancelled_at IS NULL AND ((? IS NOT NULL AND sample_id=?) OR (? IS NOT NULL AND bkey=?)) ORDER BY id DESC",
                                    (d.get("sid"), d.get("sid"), d.get("bkey"), d.get("bkey")))]


def of(c, d):                                                              # noqa: F811 -- S1567: else the photo the collector took of this patient's slip
    r = _of_s1482(c, d)
    if r:
        return r
    m = live(c)
    for i in _collect_ids(c, d):
        if m.get("c:%d" % i):
            return m["c:%d" % i]
    return None


def may_collect_add(u):
    import lab_collect as LC                                               # noqa: PLC0415
    return on() and bool(u) and (LC.may_dth(u) or LC.may_collect(u))


def add_collect(c, who, cid, raw):
    ensure(c)
    if not J.has(c, "lab_collect"):
        raise ValueError("This entry is not there any more. Please open the page again.")
    r = c.execute("SELECT id, who, staff, cancelled_at FROM lab_collect WHERE id=?", (cid,)).fetchone()
    if not r or r[3]:
        raise ValueError("यह एंट्री अब नहीं है। पेज दोबारा खोलें।")
    if not (LS.is_owner(who) or W.may_rec(who) or who in ((r[1] or "").lower(), (r[2] or "").lower())):
        raise PermissionError("यह आपकी एंट्री नहीं है।")
    if not (1000 < len(raw) <= BIG and raw[:3] == b"\xff\xd8\xff"):
        raise ValueError("फोटो पढ़ी नहीं जा सकी। दोबारा लें।")
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    os.chmod(DIR, 0o700)
    fname = uuid.uuid4().hex + ".jpg"
    with os.fdopen(os.open(os.path.join(DIR, fname), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as fh:
        fh.write(raw)
    old = [x for x in rows(c, MOST) if x["cid"] == cid]
    try:
        at = J.stamp()
        i = c.execute("INSERT INTO lab_slip (sample_id, bkey, fname, who, at, collect_id) VALUES (NULL,NULL,?,?,?,?)", (fname, who, at, cid)).lastrowid
        c.commit()
    except Exception:
        _unlink(fname)
        raise
    for x in old:                                                          # one slip an entry: the new photo takes the old one's place
        _gone(c, x, "replaced", who)
    return {"id": i, "cid": cid, "fname": fname, "who": who, "at": at}


def do():                                                                  # noqa: F811 -- S1567: a collector's photo, by his entry
    j = request.get_json(silent=True) if request.is_json else None
    if not (isinstance(j, dict) and j.get("a") == "add" and j.get("cid") is not None):
        return _do_s1482()
    u = LS.user()
    bad = lambda t, code=400: (jsonify(ok=False, error=t), code)           # noqa: E731
    if (request.content_length or 0) > BIG * 3 // 2:
        return bad("फोटो बहुत बड़ी है। दोबारा लें।", 413)
    if not (may_collect_add(u) or may_add(u)):
        return bad("This is not for this login.", 403)
    try:
        raw = base64.b64decode(str(j.get("img") or "").split(",", 1)[-1], validate=True)
    except (binascii.Error, ValueError):
        return bad("फोटो पढ़ी नहीं जा सकी। दोबारा लें।")
    c = J.con()
    try:
        r = add_collect(c, u, J.as_int(j.get("cid")), raw)
        if time.time() - _LAST["t"] > 3600:
            _LAST["t"] = time.time()
            purge(c, days())
        return jsonify(ok=True, id=r["id"])
    except PermissionError as ex:
        return bad(str(ex), 403)
    except ValueError as ex:
        return bad(str(ex))
    finally:
        c.close()


FORM_C = "<div class='slf'><button type='button' class='slb' onclick='slColF(this)'>%s<span>स्लिप की फोटो</span></button></div>" % CAM
ROW_C = "<div class='slf'><button type='button' class='slb' data-c='%s' onclick='slColR(this)'>" + CAM.replace("%", "%%") + "<span>स्लिप की फोटो</span></button></div>"
SAVE_C = re.compile(r"<button class='big dark' onclick=\"cpost\(\{a:'(dth_save|centre_save)'")
TAKEN_C = re.compile(r"<button class='big dark' onclick=\"cpost\(\{a:'taken',id:(\d+),")
JS_C = r"""
var _slF=null,_slR={},_slS={dth_save:1,centre_save:1,taken:1};
function slColF(b){slPick(function(d){_slF=d;b.className='slb has';b.lastChild.textContent='स्लिप ✓ — Save के साथ जाएगी · बदलें'})}
function slColR(b){slPick(function(d){_slR[b.dataset.c]=d;b.className='slb has';b.lastChild.textContent='स्लिप ✓ — Save के साथ जाएगी · बदलें'})}
try{if(sessionStorage.getItem('s1567no')){sessionStorage.removeItem('s1567no');var _e=document.createElement('div');_e.className='err';_e.style.display='block';_e.textContent='सैंपल सेव हुआ, पर स्लिप की फोटो नहीं गई। रिसेप्शन पर फोटो जोड़ दें।';document.body.insertBefore(_e,document.body.firstChild)}}catch(e){}
if(typeof send==='function'){var _sls=send;send=function(b){if(!b||!_slS[b.a]){return _sls(b)}
 if(b._slc){delete b.confirm;delete b._slc}
 var d=b.a==='taken'?_slR[b.id]:_slF;
 if(!d&&!b._sla){b._sla=1;b._slc=1;return Promise.resolve({ok:false,warn:'स्लिप की फोटो नहीं ली। ऊपर “स्लिप की फोटो” दबाएँ — या फोटो के बिना Save दोबारा दबाएँ।'})}
 return _sls(b).then(function(j){var cid=b.a==='taken'?b.id:(j&&j.cid);if(!(j&&j.ok)||!d||!cid){return j}
  return new Promise(function(res){slPost({a:'add',cid:cid,img:d},function(){res(j)},function(){try{sessionStorage.setItem('s1567no','1')}catch(e){}res(j)})})})}}
"""


def _collect_page(resp):
    t = resp.get_data(as_text=True)
    n = 0
    m = SAVE_C.search(t)
    if m:
        t, n = t[:m.start()] + FORM_C + t[m.start():], 1
    out, last = [], 0
    for x in TAKEN_C.finditer(t):
        out.append(t[last:x.start()] + ROW_C % x.group(1))
        last, n = x.start(), n + 1
    t = "".join(out) + t[last:]
    if n:
        i = t.rfind("</body>")
        js = "<script>" + JS + JS_C + "</script>"
        t = t[:i] + js + t[i:] if i >= 0 else t + js
        resp.set_data(t.replace("</style>", CSS + "</style>", 1))
    return resp


def _collect_saved(resp):
    """A new entry's id put into its save's answer, so that its photo can follow it."""
    j = request.get_json(silent=True)
    if not (isinstance(j, dict) and j.get("a") in COLLECT_SAVES):
        return resp
    body = resp.get_json(silent=True)
    if not (isinstance(body, dict) and body.get("ok") and "cid" not in body):
        return resp
    u = LS.user()
    kind = "centre" if j["a"] == "centre_save" else str(j.get("kind") or "")
    c = J.con()
    try:
        since = (J.now() - dt.timedelta(seconds=90)).strftime("%Y-%m-%d %H:%M:%S")
        r = c.execute("SELECT id FROM lab_collect WHERE who=? AND kind=? AND at>=? AND cancelled_at IS NULL ORDER BY id DESC LIMIT 1", (u, kind, since)).fetchone()
    finally:
        c.close()
    if r:
        body["cid"] = r[0]
        resp.set_data(json.dumps(body))
    return resp


def after(resp):                                                           # noqa: F811 -- S1567: + the collectors' pages and saves
    resp = _after_s1482(resp)
    try:
        import lab_collect as LC                                           # noqa: PLC0415
        if resp.status_code != 200 or not may_collect_add(LS.user()):
            return resp
        if request.method == "POST" and request.path == LC.CAPI and (resp.mimetype or "") == "application/json":
            return _collect_saved(resp)
        if request.method == "GET" and request.path in (LC.DTH, LC.APP) and (resp.mimetype or "") == "text/html":
            return _collect_page(resp)
    except Exception as ex:                                                # noqa: BLE001 -- the page as it was
        print("lab_slip S1567: %s" % type(ex).__name__, file=sys.stderr)
    return resp


# =====================================================================================================================
# S1569_DTH_SLIP_KEEP (NK Pathology, session 759, 23-Dec-2026; his 13:14: "for DTH ones, we should not delete them till we settle it financially").
# A DTH patient's slip photo -- its entry (the collector's, else reception's) is DTH OPD, IPD paid, Ayushman or TPA, and not cancelled -- is kept past
# lab.slip.days until DTH has settled it, and is shown while kept (the card, his Slip photos page; the button says it goes when DTH has paid):
#   Ayushman / TPA  its admission (IPD + financial year) is paid on the DTH payments page (a closed statement, or the one-time old-case marking),
#                   or paid in the discharge Excel. No IPD number: never settled, kept.
#   OPD / IPD paid  DTH pays its cash patients as one sum: settled once a closed statement carrying cash patients was paid in a later month.
# Every other photo as before. If what DTH has settled cannot be read, nothing is deleted that night. Labmate is never written.
# =====================================================================================================================
KIT_S1569 = "S1569_DTH_SLIP_KEEP"
DTH_K = ("dth_opd", "dth_ipd", "dth_ayushman", "dth_tpa")
CREDIT_K = ("dth_ayushman", "dth_tpa")
KEEP_WORD = "the day DTH has paid for it"
_rows_s1567, _purge_s1567, _button_s1567, _page_s1567 = rows, purge, button, page


def _num(s):
    m = re.search(r"\d+", str(s or "").replace(",", ""))
    return m.group(0).lstrip("0") if m else ""


def _settled(c):
    """({(IPD, financial year) DTH has paid}, [the months in which DTH paid its cash patients])"""
    ipds, cash = set(), []
    if J.has(c, "admissions"):
        for ipd, fy in c.execute("SELECT ipd, fy FROM admissions WHERE source='excel' AND scheme IN ('ayushman','tpa') AND TRIM(COALESCE(paid_month,''))<>''"):
            ipds.add((_num(ipd), fy or ""))
    closed = set()
    if J.has(c, "dthpay_stmt"):
        for i, on_, ca in c.execute("SELECT id, paid_on, cash FROM dthpay_stmt WHERE gone_at IS NULL AND closed_at IS NOT NULL"):
            closed.add(i)
            if (ca or 0) > 0:
                cash.append(str(on_ or "")[:7])
    if J.has(c, "dthpay_line"):
        for ipd, fy, st in c.execute("SELECT ipd, fy, stmt FROM dthpay_line WHERE gone_at IS NULL AND state='paid'"):
            if st is None or st in closed:
                ipds.add((_num(ipd), fy or ""))
    return ipds, cash


def _dth(c, r):
    """(kind, IPD, day) when this photo's patient is DTH's and the entry stands, else None. Reception's entry, once there, decides."""
    k, sid = None, r.get("sid")
    if r.get("cid") and J.has(c, "lab_collect"):
        x = c.execute("SELECT kind, ipd_no, day, sample_id, cancelled_at FROM lab_collect WHERE id=?", (r["cid"],)).fetchone()
        if not x or x[4]:
            return None
        k, sid = (x[0], x[1], x[2]), sid or x[3]
    if sid:
        s = c.execute("SELECT kind, ipd_no, day, cancelled_at FROM lab_sample WHERE id=?", (sid,)).fetchone() if J.has(c, "lab_sample") else None
        if s:
            if s[3]:
                return None
            k = (s[0], s[1] or (k[1] if k else None), s[2])
    return k if k and k[0] in DTH_K else None


def kept(c, n=None):
    """DTH's photos past their days that DTH has not settled yet, the oldest first. Raises if what DTH settled cannot be read."""
    ensure(c)
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=(n or days()) - 1)).isoformat()
    ks = ("id", "sid", "bkey", "fname", "who", "at", "cid")
    old = [dict(zip(ks, x)) for x in c.execute("SELECT id, sample_id, bkey, fname, who, at, collect_id FROM lab_slip WHERE gone_at IS NULL AND at<? ORDER BY id", (since,))]
    if not old:
        return []
    ipds, cash = _settled(c)
    out = []
    for r in old:
        d = _dth(c, r)
        if not d:
            continue
        kind, ipd, day = d
        if kind in CREDIT_K:
            if _num(ipd) and (_num(ipd), LS.fy_of(day or "") or "") in ipds:
                continue
        elif any(m > str(day or "")[:7] for m in cash):
            continue
        r["keep"] = 1
        out.append(r)
    return out


def rows(c, n=None):                                                       # noqa: F811 -- S1569: + DTH's photos not yet settled
    xs = _rows_s1567(c, n)
    try:
        ks = kept(c, n)
    except Exception as ex:                                                # noqa: BLE001 -- shown as before; purge() deletes nothing
        print("lab_slip S1569: %s" % type(ex).__name__, file=sys.stderr)
        return xs
    have = {x["id"] for x in xs}
    return sorted(xs + [x for x in ks if x["id"] not in have], key=lambda x: x["id"])


def purge(c, n=None):                                                      # noqa: F811 -- S1569: nothing deleted while what DTH settled cannot be read
    try:
        kept(c, n)
    except Exception as ex:                                                # noqa: BLE001
        print("lab_slip S1569: what DTH has paid could not be read (%s): nothing deleted" % type(ex).__name__, file=sys.stderr)
        return 0, len(_rows_s1567(c, n)), 0
    return _purge_s1567(c, n)


def button(r, d, edit, word="Slip ✓"):                                      # noqa: F811 -- S1569: a kept photo goes when DTH has paid
    h = _button_s1567(r, d, edit, word)
    return re.sub(r"data-g='[^']*'", "data-g='%s'" % esc(KEEP_WORD), h, count=1) if r and r.get("keep") else h


def page():                                                                # noqa: F811 -- S1569: his page says so
    r = _page_s1567()
    try:
        if r.status_code == 200:
            r.set_data(r.get_data(as_text=True).replace("Each photo is deleted by itself after these days.",
                                                        "Each photo is deleted by itself after these days; a DTH patient's photo is kept until DTH has paid for it.", 1))
    except Exception:                                                      # noqa: BLE001
        pass
    return r


def main(argv):
    if argv[1:] != ["purge"]:
        print("lab_slip.py purge")
        return 2
    import lab_dthdis as D                                                 # noqa: PLC0415 -- S1801: not before DTH's payment and any difference are settled
    c = J.con()
    try:
        done, kept, left = D.SL.purge(c, _days(J.setting_fin(KEY_DAYS, str(MOST))))
    finally:
        c.close()
    print("SLIPS %s deleted %d, kept %d%s" % (J.stamp(), done, kept, ", NOT deleted %d" % left if left else ""))
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
