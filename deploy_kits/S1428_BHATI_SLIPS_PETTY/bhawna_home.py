#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bhawna_home.py -- kit S1321_BHAWNA_HOME (the parent, S697, 14-Dec-2026). NEW.

THE OWNER, 14-Dec-2026: Dr Bhawna's portal home reworked -- "only relevant tiles", the lab at the top, then attendance, then
Bhati's petty book, then the Sanjeevni cash she receives; a Scan a paper tile; colour-coded tiles; and "a proper navigation from
her portal so that she can come back to the portal through a prominent button wherever she moves". His FINAL 09:28 IST on mock-up
https://claude.ai/artifact/M2RCeCApPEmLUaUe96GUxZ (rev 6), PROCEED 09:34.

WHAT IT IS:
  /finance/mine        her home (one phone screen). The login bhawna; manoj may open it too (a preview line says so).
  /finance/mine/api    its JSON: today's attendance (who is in, first punch), the petty book (in hand, last entry), the Sanjeevni
                       days handed to her and not yet received. READ ONLY -- att_core's own files, petty_book.figures, darpan_kal_day.
  /finance/mine/att    today's attendance in full (in, with times; not yet in).
  THE LAB TILE reads NK Pathology's route LAB_API in the browser (NK's to build -- messages/parent_S697_bhawna_home_nkpath). Until it
  answers ok, the tile says "Lab data coming" and opens the lab desk. Nothing of NK's is read or written here.
  THE PORTAL HOME BAR: an after_request hook puts a fixed green bar with a large "Portal home" button at the top of every HTML page
  of this finance app she opens under BAR_PREFIXES (petty book, Kal ka hisaab, the lab pages, her attendance page) -- for the login
  bhawna only, display only; every other login and every other response untouched. The Scan App is a separate app (its own bar).
  OFF: the file /root/finance/_off/S1321 -- her home sends her to the old tile home and the bar is not drawn (the portal checks the
  same file). A fault in any part: that part says so on her home; the rest of the finance app is untouched.
No data written. No patient data here (the lab rows come from NK's route straight to her browser).
"""
import datetime as dt
import os
import sys

from flask import Blueprint, Response, jsonify, redirect, request

KIT = "S1321_BHAWNA_HOME"
VERSION = "S1397"  # + S1397 (Log out at the foot; the Labmate activity tile; her bar on Physiotherapy) + S1379 (her phone-alert bar; a home left open renews itself when the version moves, F-2211)
# S1358  # + S1358 (an alert's time reads 14-Dec 20:20)
# S1354  # + S1354 (NK's Alerts block on her lab card) . S1332  # + S1332 (the lab staff homes, through staff_home.py) . S1321 + S1326 (no Check karein bar for her) + S1331 (Sanjeevni's cash card embedded on her home)
bp = Blueprint("bhawna_home_s1321", __name__)
_db = None
_require = None
_current_user = None
UNIT = "medical"
HOME_USERS = {"bhawna": "dr_bhawna", "manoj": "dr_manoj"}      # login -> her/his party on Darpan's handovers (darpan_kal_day.handed_to)
BAR_USERS = ("bhawna",)
BAR_PREFIXES = ("/finance/physio", "/finance/petty", "/finance/darpan/kal", "/finance/lab", "/finance/mine/")
BAR_SKIP = ("/finance/darpan/kal/card",)   # S1331: the cash card is drawn inside a frame on her home -- no bar inside it
LAB_API = "/finance/lab/api/bhawna_home"
LAB_DESK = "/finance/lab/desk"
SCAN_URL = "/scanapp"
PORTAL = "/portal"
OLD_HOME = "/portal?tiles=1"
ATT_DIR = os.environ.get("CONSOLE_ATT_DIR", "/root")
OFF_FILE = os.environ.get("S1321_OFF", "/root/finance/_off/S1321")
BAR_ID = "s1321bar"
CKBAR_API = "/finance/checks/api/bar"
CKBAR_OFF_USERS = ("bhawna",)                            # S1326: his word 10:07 -- reception's 'Check karein: N' bar is not hers


def init(app, db_getter, require_fn, current_user_fn, unit="medical"):
    """Mount the blueprint and the bar hook. Called once by finance_app (guarded there)."""
    global _db, _require, _current_user, UNIT
    _db, _require, _current_user, UNIT = db_getter, require_fn, current_user_fn, unit
    app.register_blueprint(bp)
    app.after_request(_bar_hook)
    app.before_request(_ckbar_hook)
    try:                                                 # S1332: the lab staff homes' Home bar (staff_home.py beside this file)
        import staff_home                                # noqa: PLC0415
        staff_home.init(app, _login)
    except Exception as ex:                              # noqa: BLE001 -- her home and every page as before
        print("S1332 staff_home NOT mounted: %r" % (ex,), file=sys.stderr)


def _off():
    return os.path.exists(OFF_FILE)


def _now():
    return dt.datetime.now()


def _login():
    try:
        return str((_current_user() or {}).get("user") or "").strip().lower()
    except Exception:                                    # noqa: BLE001
        return ""


def _me():
    """(login, None) for a home login (bhawna, or manoj's preview); (None, a redirect to the tile home) otherwise."""
    lg = _login()                                        # identity only: /finance/mine* are IDENTITY_ONLY_PATHS (no redirect loop)
    if lg not in HOME_USERS:
        return None, redirect(OLD_HOME)
    return lg, None


# ------------------------------------------------------------------ the three readers (each alone; a fault says so)
def _short_names(rows):
    """First word of each name; the full name where two share a first word."""
    firsts = [str(r.get("name") or "").split()[0] if str(r.get("name") or "").split() else "?" for r in rows]
    out = []
    for r, f in zip(rows, firsts):
        out.append(f if firsts.count(f) == 1 else str(r.get("name") or f))
    return out


def read_att(today):
    if ATT_DIR not in sys.path:
        sys.path.append(ATT_DIR)                         # appended: the finance app's own modules win
    import att_core                                      # noqa: PLC0415
    d = att_core.compute_day(today)
    pres = list(d.get("present") or [])
    absn = list(d.get("absent") or [])
    pn, an = _short_names(pres), _short_names(absn)
    return dict(ok=True, n_in=len(pres), total=len(pres) + len(absn),
                present=[dict(name=n, at=r["first"].strftime("%H:%M"), late=bool(r.get("late")),
                              late_min=int(r.get("late_min") or 0)) for n, r in zip(pn, pres)],
                absent=an)


def read_petty(con):
    import petty_book                                    # noqa: PLC0415 -- the finance app's own module, already mounted
    f = petty_book.figures(con)
    r = con.execute("SELECT entry_date, at FROM petty_entry WHERE void_at='' ORDER BY at DESC LIMIT 1").fetchone()
    return dict(ok=True, hand_p=int(f["hand_p"]), last_date=(r["at"][:10] if r else ""), last_at=(r["at"] if r else ""))


def read_sanj(con, party):
    rows = con.execute(
        "SELECT business_date, handed_p FROM darpan_kal_day WHERE unit=? AND handed_to=? AND handed_p IS NOT NULL "
        "AND COALESCE(received_at,'')='' ORDER BY business_date LIMIT 30", (UNIT, party)).fetchall()
    days = [dict(date=r["business_date"], handed_p=int(r["handed_p"])) for r in rows]
    n, tot = con.execute("SELECT COUNT(*), COALESCE(SUM(handed_p),0) FROM darpan_kal_day WHERE unit=? AND handed_to=? AND handed_p IS NOT NULL "
                         "AND COALESCE(received_at,'')=''", (UNIT, party)).fetchone()
    return dict(ok=True, days=days, n=int(n), total_p=int(tot))


def build(con, login, today):
    out = dict(ok=True, version=VERSION, login=login, now=_now().strftime("%Y-%m-%dT%H:%M"))
    for key, fn in (("att", lambda: read_att(today)), ("petty", lambda: read_petty(con)),
                    ("sanj", lambda: read_sanj(con, HOME_USERS.get(login, "")))):
        try:
            out[key] = fn()
        except Exception as ex:                          # noqa: BLE001 -- this part says so; the others stand
            out[key] = dict(ok=False, error=type(ex).__name__)
    return out


def _s1332():
    """S1332: staff_home.py, or None when it is missing or faulty (then everything as S1331)."""
    try:
        import staff_home                                # noqa: PLC0415
        return staff_home
    except Exception:                                    # noqa: BLE001
        return None


def _s1332_who():
    """(staff_home, login, preview) for a lab staff login, or the owner's ?as=<login> preview; (None, None, False) otherwise."""
    sh = _s1332()
    if sh is None:
        return None, None, False
    lg = _login()
    if sh.is_staff(lg):
        return sh, lg, False
    a = str(request.args.get("as") or "").strip().lower()
    if lg == "manoj" and sh.is_staff(a):
        return sh, a, True
    return None, None, False


def _s1397_foot(lang, preview, old):
    """S1397: the old tiles and Log out (home_foot.py); a fault: the old tiles alone, as before."""
    try:
        import home_foot                                 # noqa: PLC0415
        return home_foot.foot(lang, preview, old)
    except Exception:                                    # noqa: BLE001
        return '<div class=foot><a href="' + old + '">' + ("Saare tiles" if lang == "hi" else "All my tiles") + '</a></div>'


NO_HOME = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\"><title>No new home yet</title></head>"
           "<body style=\"margin:0;background:#F4F6F5;font-family:system-ui,-apple-system,sans-serif;color:#161C1A\"><main style=\"max-width:480px;margin:0 auto;padding:24px 16px\">"
           "<h1 style=\"font-size:20px\">%s has no new home yet</h1><p>This login still opens the old tile page.</p><p><a href=\"/portal\" style=\"color:#0E6E5C;font-weight:700\">&#8592; Portal</a></p></main></body></html>")


def _s1397_no_home():
    """S1397: the owner's ?as=<login> for a login without a new home said nothing and drew Dr Bhawna's page."""
    a = "".join(ch for ch in str(request.args.get("as") or "").strip().lower() if ch.isalnum())[:20]
    return Response(NO_HOME % a.title(), mimetype="text/html") if a and a != "bhawna" and _login() == "manoj" else None


# ------------------------------------------------------------------ routes
@bp.route("/finance/mine")
def home():
    sh, sl, pv = _s1332_who()                           # S1332: the lab staff homes
    if sh is not None:
        try:
            return sh.old_home() if (sh.off() and not pv) else sh.page(sl, preview=pv)
        except Exception:                                # noqa: BLE001 -- their tile home, as before
            return redirect(OLD_HOME)
    nh = _s1397_no_home()
    if nh is not None:
        return nh
    if _off():
        return redirect(OLD_HOME)
    lg, err = _me()
    if err:
        return err
    page = HOME_HTML.replace("__PREVIEW__", "" if lg == "bhawna" else PREVIEW_LINE)
    page = page.replace("__LAB_API__", LAB_API).replace("__LAB_DESK__", LAB_DESK).replace("__SCAN__", SCAN_URL)
    page = page.replace("__FOOT__", _s1397_foot("en", lg != "bhawna", OLD_HOME)).replace("__VERSION__", VERSION)
    return Response(page, mimetype="text/html")


@bp.route("/finance/mine/api")
def api():
    sh, sl, pv = _s1332_who()                           # S1332
    if sh is not None:
        return jsonify(sh.build(sl, _now().date()))
    lg, err = _me()
    if err:
        return jsonify(ok=False, error="not_this_login"), 403
    return jsonify(build(_db(), lg, _now().date()))


@bp.route("/finance/mine/att")
def att_page():
    lg, err = _me()
    if err:
        return err
    try:
        a = read_att(_now().date())
    except Exception as ex:                              # noqa: BLE001
        a = dict(ok=False, error=type(ex).__name__)
    rows = []
    if a.get("ok"):
        for p in a["present"]:
            rows.append("<div class=r><span>%s</span><b class='%s'>%s%s</b></div>"
                        % (_esc(p["name"]), "late" if p["late"] else "", _esc(p["at"]),
                           (" · %d min late" % p["late_min"]) if p["late"] and p["late_min"] else ""))
        body = ("<h2>In today · %d of %d</h2>%s" % (a["n_in"], a["total"], "".join(rows) or "<p>Nobody has punched in yet.</p>"))
        if a["absent"]:
            body += "<h2>Not in yet</h2><p>%s</p>" % _esc(", ".join(a["absent"]))
    else:
        body = "<p>Today's punches could not be read just now.</p>"
    body += "<p><a href='https://attendance.dr-manoj.in'>The full attendance site</a></p>"
    return Response(ATT_HTML.replace("__BODY__", body), mimetype="text/html")


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


# ------------------------------------------------------------------ S1326: no Check karein bar for her
def _ckbar_hook():
    """S1326 (the owner, 14-Dec-2026 10:07: the red 'Check karein: 118' bar on her pages should not be there): the bar's own door
    answers 'no bar' for the login bhawna -- exactly as it already does for the owner (check_screens S1022). Check karein itself, its
    tile and every other login are untouched. The off file brings the bar back. A fault: the door as before."""
    try:
        if request.path != CKBAR_API or _off():
            return None
        if _login() in CKBAR_OFF_USERS:
            return jsonify(ok=True, open=0, bar=False)
    except Exception:                                    # noqa: BLE001
        pass
    return None


# ------------------------------------------------------------------ the Portal home bar (her pages only)
BAR_HTML = ('<div id="' + BAR_ID + '" style="position:fixed;top:0;left:0;right:0;z-index:99999;background:#0E6E5C;'
            'padding:8px 12px;display:flex;align-items:center;gap:10px;box-shadow:0 2px 6px rgba(0,0,0,.2);'
            'font-family:system-ui,-apple-system,sans-serif"><a href="' + PORTAL + '" style="display:inline-flex;align-items:center;'
            'gap:6px;background:#fff;color:#0E6E5C;font-size:15px;font-weight:800;border-radius:10px;padding:10px 14px;'
            'min-height:44px;box-sizing:border-box;text-decoration:none">&#8962; Portal home</a></div>'
            '<div style="height:62px" aria-hidden="true"></div>')


def _bar_hook(resp):
    """Display only: for the login bhawna, a fixed 'Portal home' bar on the HTML pages under BAR_PREFIXES. Anything odd: untouched."""
    try:
        if request.method != "GET" or resp.status_code != 200 or not request.path.startswith(BAR_PREFIXES) or request.path.startswith(BAR_SKIP):
            return resp
        if resp.mimetype != "text/html" or resp.direct_passthrough or resp.is_streamed or _off():
            return resp
        if _login() not in BAR_USERS:
            return resp
        html = resp.get_data(as_text=True)
        if BAR_ID in html or "portal home" in html.lower():
            return resp                                  # the page already has its own way home (e.g. Sanjeevni's own bar): no second one
        i = html.lower().find("<body")
        if i < 0:
            return resp
        j = html.find(">", i)
        if j < 0:
            return resp
        resp.set_data(html[:j + 1] + BAR_HTML + html[j + 1:])
    except Exception:                                    # noqa: BLE001 -- the page exactly as it was
        pass
    return resp


PREVIEW_LINE = ('<div style="background:#FFF4D6;color:#7A520A;font-size:12px;padding:6px 10px;border-radius:8px;margin-bottom:8px">'
                'Preview of Dr Bhawna&#39;s home. The Sanjeevni line shows the days handed to you.</div>')

ATT_HTML = """<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Attendance today</title><style>body{margin:0;background:#F4F6F5;font-family:system-ui,-apple-system,sans-serif;color:#161C1A}
main{padding:14px;max-width:520px;margin:0 auto}h2{font-size:15px;color:#1D5B8C;margin:14px 0 6px}.r{display:flex;justify-content:space-between;
background:#fff;border:1px solid #D9DFDB;border-radius:10px;padding:10px 12px;margin:0 0 6px;font-size:15px}.late{color:#A9730E}a{color:#0E6E5C}</style>
</head><body><main>__BODY__</main></body></html>"""

HOME_HTML = r"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name=apple-mobile-web-app-capable content=yes>
<title>Dr Bhawna</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#F4F6F5;font-family:-apple-system,system-ui,Inter,sans-serif;color:#161C1A;-webkit-text-size-adjust:100%}
main{max-width:480px;margin:0 auto;padding:14px 12px calc(20px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:10px}
a{text-decoration:none;color:inherit}.hd{display:flex;align-items:baseline;justify-content:space-between;padding:0 2px}
.hd h1{margin:0;font-size:18px}.mut{font-size:12px;color:#5B6661}
.t{display:flex;flex-direction:column;gap:6px;border-radius:12px;padding:10px 12px;border:1px solid}
.lab{background:#fff;border-color:#CFE3DD;border-left:6px solid #0E6E5C;gap:8px}
.att{background:#EEF4FB;border-color:#CFE0F2;border-left:6px solid #1D5B8C}
.pet{background:#FBF5E8;border-color:#EEDDB8;border-left:6px solid #A9730E}
.scn{background:#F3EFFA;border-color:#DED3F0;border-left:6px solid #5B3E96;flex-direction:row;align-items:center;gap:8px}
.snj{background:#EDF6EE;border-color:#CDE5D0;border-left:6px solid #2E7D3A;flex-direction:row;align-items:center;justify-content:space-between}
.ttl{font-size:14px;font-weight:800}.row2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.ps{background:#E3F0FA;color:#1D5B8C;font-size:11px;font-weight:700;border-radius:6px;padding:2px 6px;white-space:nowrap}
.cnt{display:flex;gap:12px;font-size:12px;color:#5B6661;flex-wrap:wrap}.cnt b{font-size:14px}
.box{border-radius:8px;padding:6px 8px;display:flex;flex-direction:column;gap:6px}.box.u{background:#FBECEA}.box.p{background:#FBF5E8}
.cap{font-size:10px;font-weight:800;letter-spacing:.1em;text-transform:uppercase}
.pt{display:flex;flex-direction:column;gap:1px}.l1,.l2{display:flex;justify-content:space-between;gap:6px}.l1{font-size:13px}.l2{font-size:12px;color:#3B4642}
.dth{color:#1D5B8C;font-weight:700}.stp{font-size:11px;font-weight:700;border:1px solid;border-radius:4px;padding:0 5px;white-space:nowrap}
.crit{background:#B23A2E;color:#fff;border-radius:8px;padding:6px 8px;display:flex;align-items:center;justify-content:space-between;gap:6px}
.crit button{background:#fff;color:#B23A2E;font-size:12px;font-weight:800;border:0;border-radius:6px;padding:8px 10px;min-height:36px}
.mini{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;font-size:11px;line-height:1.3}.mini a{border:1px solid;border-radius:8px;padding:4px 6px}
.gr{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:18px;row-gap:3px;font-size:13px}.gr div{display:flex;justify-content:space-between}
.foot{font-size:12px;color:#5B6661;text-align:center;padding-top:4px}.foot a{color:#0E6E5C;font-weight:600}
</style></head><body><main>
__PREVIEW__
<div class=hd><h1>Dr Bhawna</h1><div class=mut id=clock></div></div>

<div class="t lab" id=lab>
 <div class=l1 style="align-items:center"><div><div class=ttl style="font-size:15px;color:#0E6E5C">NK Lab — today</div>
 <div style="font-size:10px;color:#5B6661">time = report promised by · tag = where it is now</div></div><span class=ps id=ps hidden></span></div>
 <div id=labbody><a href="__LAB_DESK__" class=mut>Lab data coming — open the lab desk →</a></div>
</div>

<a class="t" href="/finance/lab/activity" id=lact style="background:#fff;border-color:#CFE3DD;border-left:6px solid #0E6E5C;flex-direction:row;align-items:center;justify-content:space-between;min-height:44px"><span class=ttl style="color:#0E6E5C">Labmate activity</span><span class=mut>discounts · bills changed · open →</span></a>

<a class="t att" href="/finance/mine/att" id=att><div class=l1 style="align-items:center"><span class=ttl style="color:#1D5B8C">Attendance</span><span class=mut id=attn></span></div>
 <div class=gr id=attg><span class=mut>Reading…</span></div></a>

<div class=row2>
 <a class="t pet" href="/finance/petty"><span class=ttl style="font-size:13px;color:#7A520A">Bhati petty book</span>
  <span style="font-size:17px;font-weight:800" id=pamt>…</span><span class=mut id=pdate></span></a>
 <a class="t scn" href="__SCAN__"><svg width=24 height=24 viewBox="0 0 24 24" fill=none stroke="#5B3E96" stroke-width=1.8 stroke-linecap=round stroke-linejoin=round aria-hidden=true><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><path d="M4 12h16"/></svg>
  <span class=ttl style="color:#5B3E96">Scan a paper</span></a>
</div>

<div class="t snj" id=snjc style="flex-direction:column;align-items:stretch;padding:4px">
 <iframe id=cashf src="/finance/darpan/kal/card" title="Sanjeevni cash" style="border:0;width:100%;height:170px;display:block;border-radius:8px;background:transparent"></iframe>
 <a id=snjold href="/finance/darpan/kal" hidden style="padding:6px 8px"><span class=ttl style="color:#2E7D3A">Sanjeevni cash — open Kal ka hisaab →</span></a>
</div>

__FOOT__
</main>
<script>/* __VERSION__ */(function(){
function sh(u){return (typeof u==='string'&&/^\/(?!\/)/.test(u))?u:'__LAB_DESK__';}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function rs(p){return '₹ '+Math.round((p||0)/100).toLocaleString('en-IN');}
function dm(iso){var m=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];if(!iso||iso.length<10)return '';return iso.slice(8,10)+'-'+m[+iso.slice(5,7)-1];}
function p2(n){return ('0'+n).slice(-2);}
function tick(){var d=new Date(),w=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][d.getDay()];document.getElementById('clock').textContent=w+' '+dm(d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate()))+' · '+p2(d.getHours())+':'+p2(d.getMinutes());}
function fresh(v){if(!v||v==='__VERSION__')return;try{if(sessionStorage.getItem('s1379v')===v)return;sessionStorage.setItem('s1379v',v);}catch(e){return;}location.reload();}   /* S1379: once per version */
function mine(){fetch('/finance/mine/api',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){
 if(!j||!j.ok)return;fresh(j.version);var a=j.att||{},g=document.getElementById('attg');g.textContent='';
 if(a.ok){document.getElementById('attn').textContent=a.n_in+' of '+a.total+' in';
  if(!a.present.length)g.appendChild(el('span','mut','Nobody has punched in yet.'));
  a.present.forEach(function(p){var d=el('div');d.appendChild(el('span',null,p.name));var b=el('b',null,p.at);if(p.late)b.style.color='#A9730E';d.appendChild(b);g.appendChild(d);});}
 else g.appendChild(el('span','mut','Today’s punches could not be read just now.'));
 var p=j.petty||{};document.getElementById('pamt').textContent=p.ok?rs(p.hand_p):'—';document.getElementById('pdate').textContent=p.ok?(p.last_date?dm(p.last_date):'no entry yet'):'could not be read';
}).catch(function(){});}
function step(r){var t=r.step||'',c='#5B6661',bg='#fff';if(/running/i.test(t)){c='#1D5B8C';bg='#E3F0FA';}else if(/not printed/i.test(t)){c='#B23A2E';}else if(/sent out/i.test(t)){c='#5B3E96';bg='#F3EFFA';}
 var s=el('span','stp',t);s.style.color=c;s.style.background=bg;s.style.borderColor=c;return s;}
function prow(r,urgent){var a=el('a','pt');a.href=sh(r.url);var l1=el('div','l1'),n=el('span');n.appendChild(el('b',null,r.name||''));
 n.appendChild(document.createTextNode(' '));var no=el('span',null,'#'+(r.lab_no||''));no.style.color='#5B6661';n.appendChild(no);l1.appendChild(n);
 var tm;if(r.late_min>0){tm=el('span',null,'late '+r.late_min+'m');tm.style.cssText='color:#fff;background:#B23A2E;border-radius:4px;padding:0 4px;font-weight:800;font-size:12px';}
 else{tm=el('span',null,r.due||'');tm.style.cssText='font-weight:'+(urgent?'800':'700')+';color:'+(urgent?'#B23A2E':'#7A520A');}l1.appendChild(tm);a.appendChild(l1);
 var l2=el('div','l2'),w=el('span');w.appendChild(document.createTextNode((r.tests||'')+' · '));if(r.dth){w.appendChild(el('span','dth','DTH'));w.appendChild(document.createTextNode(' · '));}
 w.appendChild(document.createTextNode(r.doctor||''));l2.appendChild(w);if(r.step)l2.appendChild(step(r));a.appendChild(l2);return a;}
function lab(){fetch('__LAB_API__',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){
 if(!j||!j.ok)return;var b=document.getElementById('labbody');b.textContent='';
 var ps=document.getElementById('ps');if(j.ps){ps.textContent='(PS: Lab '+(j.ps.lab||0)+' · DTH '+(j.ps.dth||0)+')';ps.hidden=false;}
 var c=j.counts||{},cn=el('div','cnt');[['samples','#161C1A'],['reported','#0E6E5C'],['pending','#A9730E'],['urgent','#B23A2E']].forEach(function(k){var s=el('span');var v=el('b',null,String(c[k[0]]||0));v.style.color=k[1];s.appendChild(v);s.appendChild(document.createTextNode(' '+k[0]));cn.appendChild(s);});b.appendChild(cn);
 (j.critical||[]).forEach(function(x){var d=el('div','crit'),t=el('div');t.style.cssText='display:flex;flex-direction:column;gap:1px';t.appendChild(el('span','cap','Critical · call now'));
  var l=el('span');l.style.fontSize='13px';l.appendChild(el('b',null,(x.test||'')+' '+(x.value||'')));l.appendChild(document.createTextNode(' · '+(x.name||'')+' #'+(x.lab_no||'')+' · '+(x.doctor||'')));t.appendChild(l);d.appendChild(t);
  var bt=el('button',null,'Called ✓');bt.type='button';bt.onclick=function(){if(!(typeof j.called_url==='string'&&j.called_url.indexOf('/finance/lab/')===0))return;bt.disabled=true;bt.textContent='Saving…';
   fetch(j.called_url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:x.id})}).then(function(r){return r.ok?r.json():null;}).then(function(k){if(k&&k.ok){d.remove();}else{bt.disabled=false;bt.textContent='Not saved — tap again';}}).catch(function(){bt.disabled=false;bt.textContent='Not saved — tap again';});};
  d.appendChild(bt);b.appendChild(d);});
 function dm(v){var m=/^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d:\d\d))?/.exec(String(v));return m?m[3]+'-'+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+m[2]-1]+(m[4]?' '+m[4]:''):String(v);} /* S1358 */
 /* S1354: NK's alerts (S1348) -- red first, a row with a url opens it, 'Open all' */
 var al=j.alerts||{},ai=(al.items||[]).slice();if(Number(al.n||0)>0&&ai.length){var LV={red:['#B23A2E','#FBECEA'],amber:['#7A520A','#FBF5E8'],blue:['#1D5B8C','#E3F0FA'],green:['#0E6E5C','#E2F0EB']};
  ai.sort(function(x,y){return (x.level==='red'?0:1)-(y.level==='red'?0:1);});var rc=Number(al.red_n||0)>0?'#B23A2E':'#7A520A';
  var ab=el('div','box');ab.style.cssText='border-radius:8px;padding:6px 8px;display:flex;flex-direction:column;gap:6px;background:'+(Number(al.red_n||0)>0?'#FBECEA':'#FBF5E8');
  var ac=el('div','cap','Alerts · '+Number(al.n)+(Number(al.red_n||0)?(' · '+Number(al.red_n)+' red'):''));ac.style.color=rc;ab.appendChild(ac);
  ai.slice(0,5).forEach(function(x){var t=LV[x.level]||LV.amber,a=el(x.url?'a':'div');if(x.url)a.href=sh(x.url);a.style.cssText='display:flex;flex-direction:column;gap:1px;border-left:4px solid '+t[0]+';background:#fff;border-radius:6px;padding:5px 8px';
   var l1=el('div');l1.style.cssText='display:flex;justify-content:space-between;gap:6px;font-size:13px';var tt=el('b',null,x.title||'');tt.style.color=t[0];l1.appendChild(tt);if(x.at){var w=el('span',null,dm(x.at));w.style.cssText='font-size:11px;color:#5B6661;white-space:nowrap';l1.appendChild(w);}a.appendChild(l1);
   if(x.text){var tx=el('span',null,x.text);tx.style.cssText='font-size:12px;color:#3B4642';a.appendChild(tx);}ab.appendChild(a);});
  var oa=el('a',null,'Open all alerts →');oa.href=sh(al.url||'/finance/lab/alerts');oa.style.cssText='font-size:12px;font-weight:700;color:'+rc;ab.appendChild(oa);b.appendChild(ab);}
 var m=el('div','mini');function mi(href,col,big,txt,sub){var a=el('a');a.href=sh(href);a.style.borderColor=col;var v=el('b',null,big);v.style.cssText='font-size:14px;color:'+col;a.appendChild(v);a.appendChild(document.createTextNode(' '+txt));if(sub){a.appendChild(el('br'));var s=el('span',null,sub);s.style.color=col;a.appendChild(s);}m.appendChild(a);}
 mi(j.to_sign_url,'#0E6E5C',String(j.to_sign||0),'to sign');var ag=j.agilus||{};mi(ag.url,'#5B3E96',String(ag.n||0),'at Agilus',ag.n?('oldest '+(ag.oldest_days||0)+' days'):'');
 var mo=j.money||{};mi(mo.url,'#2E7D3A',rs(mo.total_p),'yesterday',mo.matches===true?'matches bills ✓':(mo.matches===false?'does not match':''));b.appendChild(m);
 function sec(cls,cap,col,list,more,urgent){if(!list||!list.length)return;var bx=el('div','box '+cls);var cp=el('div','cap',cap);cp.style.color=col;bx.appendChild(cp);list.forEach(function(r){bx.appendChild(prow(r,urgent));});
  if(more){var mm=el('a',null,'+ '+more+' more · open lab desk →');mm.href='__LAB_DESK__';mm.style.cssText='font-size:12px;font-weight:600;color:'+col;bx.appendChild(mm);}b.appendChild(bx);}
 sec('u','Urgent · '+(j.urgent||[]).length,'#B23A2E',j.urgent,0,true);sec('p','Pending today · '+((j.pending||[]).length+(j.pending_more||0)),'#A9730E',j.pending,j.pending_more||0,false);
}).catch(function(){});}
/* S1331: Sanjeevni's cash card -- its height from its own message; if it does not load, the old link instead */
(function(){var f=document.getElementById('cashf'),o=document.getElementById('snjold');if(!f)return;
 window.addEventListener('message',function(e){if(e.origin!==location.origin||e.source!==f.contentWindow)return;var d=e.data||{};
  if(d.kind==='s1328_height'){var h=Math.round(+d.h||0);if(h>20)f.style.height=Math.min(h+4,1400)+'px';}});
 f.addEventListener('load',function(){var ok=false;try{ok=/sanjeevni cash/i.test((f.contentDocument&&f.contentDocument.title)||'');}catch(x){}
  if(!ok){f.hidden=true;if(o)o.hidden=false;}});})();
tick();mine();lab();setInterval(function(){tick();mine();lab();},60000);
})();</script><script src="/portal/push/lab.js" defer></script></body></html>"""
