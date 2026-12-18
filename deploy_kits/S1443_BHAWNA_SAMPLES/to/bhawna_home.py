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

S1443_BHAWNA_SAMPLES (NK S732, 18-Dec-2026, the owner's FINAL 21:53 17-Dec, D1512): her new home is drawn by NK's lab_bhawna_pages.home_page. She has it
while NK's switch is on (lab_bhawna_pages.live()); the owner sees it always, ?old=1 shows him the one below. Any fault: the home below, as before.

S1401_HOME_FRAME (the parent, S722, 16-Dec-2026): /finance/mine is every home's door. Who has one, which module draws it, the bars on the pages they
open and the foot are the common frame's table (/root/portal/home_frame.py, through home_foot.py); the bar hooks that were written here, in
staff_home.py and in shavez_home.py are its after() and before(). Without the frame: the old tile home, no bars.

S1409_LAB_HOMES_LOOK (the parent, S723, 16-Dec-2026; NK S721's list, the owner's go on canvas SX6VfhWkgaZDzfodpmxVgF v3, board 3): the lab tile -- darker words on
stronger colours (no text size changed), patients as rows of one box; with NK's `strip_line` a row is name + tag / Lab No. and date / tests; dates '14 Dec';
'Agilus' for SRL; NK's `sugar` as two boxes at the foot. Without NK's fields a row says what it said before.
"""
import datetime as dt
import importlib
import os
import sys

import home_foot
from flask import Blueprint, Response, jsonify, redirect, request

KIT = "S1321_BHAWNA_HOME"
VERSION = "S1414"  # S1414 (a critical value: approve in two taps, a corrected value not yet printed) + S1409 (the lab tile's look) + S1397 (Log out at the foot; the Labmate activity tile; her bar on Physiotherapy) + S1379 (her phone-alert bar; a home left open renews itself when the version moves, F-2211)
# S1358  # + S1358 (an alert's time reads 14-Dec 20:20)
# S1354  # + S1354 (NK's Alerts block on her lab card) . S1332  # + S1332 (the lab staff homes, through staff_home.py) . S1321 + S1326 (no Check karein bar for her) + S1331 (Sanjeevni's cash card embedded on her home)
bp = Blueprint("bhawna_home_s1321", __name__)
_db = None
_require = None
_current_user = None
UNIT = "medical"
HOME_USERS = {"bhawna": "dr_bhawna", "manoj": "dr_manoj"}      # login -> her/his party on Darpan's handovers (darpan_kal_day.handed_to)
LAB_API = "/finance/lab/api/bhawna_home"
LAB_DESK = "/finance/lab/desk"
SCAN_URL = "/scanapp"
OLD_HOME = "/portal?tiles=1"
ATT_DIR = os.environ.get("CONSOLE_ATT_DIR", "/root")


def init(app, db_getter, require_fn, current_user_fn, unit="medical"):
    """Mount the blueprint and the bar hook. Called once by finance_app (guarded there)."""
    global _db, _require, _current_user, UNIT
    _db, _require, _current_user, UNIT = db_getter, require_fn, current_user_fn, unit
    app.register_blueprint(bp)
    f = home_foot.frame()
    if f is not None:
        app.after_request(lambda resp: f.after(resp, request, _login, "finance"))
        app.before_request(_before)


def _s1443():
    """NK's lab_bhawna_pages when this login has the new home, else None."""
    try:
        import lab_bhawna_pages as bp_                   # noqa: PLC0415 -- the finance app's own folder
        him = _login() == "manoj"
        return bp_ if (him and not request.args.get("old")) or (bp_.live() and not him) else None
    except Exception:                                    # noqa: BLE001
        return None


def _before():
    a = home_foot.frame().before(request, _login, "finance")
    return None if a is None else jsonify(**a)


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


def _staff():
    """(the home's module, its login, preview) for a staff login or the owner's ?as=<login>; (None, None, False): not a staff home."""
    f = home_foot.frame()
    lg, pv = f.whose(_login(), request.args.get("as")) if f else (None, False)
    return (importlib.import_module(f.HOMES[lg]["module"]) if lg else None), lg, pv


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
    f = home_foot.frame()
    if f is None:
        return redirect(OLD_HOME)
    try:
        m, sl, pv = _staff()
        if m is not None:
            return redirect(OLD_HOME) if (f.off(f.HOMES[sl]["off"]) and not pv) else Response(m.page(sl, preview=pv), mimetype="text/html")
    except Exception:                                    # noqa: BLE001 -- their tile home, as before
        return redirect(OLD_HOME)
    nh = _s1397_no_home()
    if nh is not None:
        return nh
    if f.off(f.HOMES["bhawna"]["off"]):
        return redirect(OLD_HOME)
    lg, err = _me()
    if err:
        return err
    new = _s1443()
    if new is not None:
        try:
            return Response(new.home_page(lg, home_foot.foot("en", lg != "bhawna", OLD_HOME, f.HOMES["bhawna"]["help"]), VERSION + "+S1443"), mimetype="text/html")
        except Exception:                                # noqa: BLE001 -- the home below
            pass
    page = HOME_HTML.replace("__PREVIEW__", "" if lg == "bhawna" else PREVIEW_LINE)
    page = page.replace("__LAB_API__", LAB_API).replace("__LAB_DESK__", LAB_DESK).replace("__SCAN__", SCAN_URL)
    page = page.replace("__FOOT__", home_foot.foot("en", lg != "bhawna", OLD_HOME, f.HOMES["bhawna"]["help"])).replace("__VERSION__", VERSION)
    return Response(page, mimetype="text/html")


@bp.route("/finance/mine/api", methods=["GET", "POST"])
def api():
    try:
        m, sl, _pv = _staff()
        if request.method == "POST":                     # S1421: 'done' on a line of her own evening list (reception_home.tick); never from a preview
            if m is None or _pv or not hasattr(m, "tick") or not isinstance(request.get_json(silent=True), dict):
                return jsonify(ok=False, error="not_this_login"), 403
            return jsonify(m.tick(sl, request.get_json(silent=True), _now()))
        if m is not None:
            return jsonify(m.api(sl, _now().date()))
    except Exception as ex:                              # noqa: BLE001 -- the page says which part is missing
        return jsonify(ok=False, error=type(ex).__name__), 503
    lg, err = _me()
    if err:
        return jsonify(ok=False, error="not_this_login"), 403
    d = build(_db(), lg, _now().date())
    if _s1443() is not None:
        d["version"] += "+S1443"                         # a home left open renews itself when the switch moves
    return jsonify(d)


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
*{box-sizing:border-box}body{margin:0;background:#E3EBE8;font-family:-apple-system,system-ui,Inter,sans-serif;color:#101C19;-webkit-text-size-adjust:100%}
main{max-width:480px;margin:0 auto;padding:14px 12px calc(20px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:10px}
a{text-decoration:none;color:inherit}.hd{display:flex;align-items:baseline;justify-content:space-between;padding:0 2px}
.hd h1{margin:0;font-size:18px}.mut{font-size:12px;font-weight:600;color:#2C3A36}
.t{display:flex;flex-direction:column;gap:6px;border-radius:12px;padding:10px 12px;border:1px solid}
.lab{background:#fff;border-color:#A9BAB3;border-left:6px solid #0B5F5F;gap:8px}
.att{background:#EEF4FB;border-color:#CFE0F2;border-left:6px solid #1D5B8C}
.pet{background:#FBF5E8;border-color:#EEDDB8;border-left:6px solid #A9730E}
.scn{background:#F3EFFA;border-color:#DED3F0;border-left:6px solid #5B3E96;flex-direction:row;align-items:center;gap:8px}
.snj{background:#EDF6EE;border-color:#CDE5D0;border-left:6px solid #2E7D3A;flex-direction:row;align-items:center;justify-content:space-between}
.ttl{font-size:14px;font-weight:800}.row2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.ps{background:#D5E5F8;color:#17487F;font-size:11px;font-weight:700;border-radius:6px;padding:2px 6px;white-space:nowrap}
.cnt{display:flex;gap:12px;font-size:12px;font-weight:700;color:#101C19;flex-wrap:wrap}.cnt b{font-size:14px}
.box{border-radius:8px;padding:6px 8px;display:flex;flex-direction:column;gap:6px}.box.u{background:#FBDDD8}.box.p{background:#FFEFCB}
.cap{font-size:10px;font-weight:800;letter-spacing:.1em;text-transform:uppercase}
.pt{display:flex;flex-direction:column;gap:1px}.l1,.l2{display:flex;justify-content:space-between;gap:6px}.l1{font-size:13px}.l2{font-size:12px;font-weight:600;color:#2C3A36}
.dth{color:#17487F;font-weight:700}.stp{font-size:11px;font-weight:700;border:1px solid;border-radius:4px;padding:0 5px;white-space:nowrap}
.crit{background:#9E2318;color:#fff;border-radius:8px;padding:6px 8px;display:flex;align-items:center;justify-content:space-between;gap:6px}
.crit button{background:#fff;color:#9E2318;font-size:12px;font-weight:800;border:0;border-radius:6px;padding:8px 10px;min-height:36px}
.mini{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;font-size:11px;line-height:1.3}.mini a{border:1px solid;border-radius:8px;padding:4px 6px}
.gr{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:18px;row-gap:3px;font-size:13px}.gr div{display:flex;justify-content:space-between}
#labbody{display:flex;flex-direction:column;gap:8px}.rows{background:#fff;border:1px solid #A9BAB3;border-radius:10px;overflow:hidden;display:flex;flex-direction:column}.rows .pt{padding:7px 10px}.rows .pt+.pt{border-top:1px solid #A9BAB3}.pt b{font-weight:800}.ln2{font-size:12px;font-weight:700;color:#2C3A36}.ln3{font-size:12px;font-weight:600;color:#2C3A36}.tags{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end;align-items:center}
.sg{flex:1;background:#fff;border:1px solid #7FA5D3;border-radius:10px;padding:7px 10px;display:flex;align-items:center;gap:10px;font-size:13px;line-height:1.3}.sg>b{font-size:24px;line-height:1;font-weight:800;color:#17487F}
.foot{font-size:12px;font-weight:600;color:#2C3A36;text-align:center;padding-top:4px}.foot a{color:#0E6E5C;font-weight:600}
</style></head><body><main>
__PREVIEW__
<div class=hd><h1>Dr Bhawna</h1><div class=mut id=clock></div></div>

<div class="t lab" id=lab>
 <div class=l1 style="align-items:center"><div><div class=ttl style="font-size:15px;color:#0B5F5F">NK Lab — today</div>
 <div id=lablg style="font-size:10px;font-weight:600;color:#2C3A36">time = report promised by · tag = where it is now</div></div><span class=ps id=ps hidden></span></div>
 <div id=labbody><a href="__LAB_DESK__" class=mut>Lab data coming — open the lab desk →</a></div>
</div>

<a class="t" href="/finance/lab/activity" id=lact style="background:#fff;border-color:#A9BAB3;border-left:6px solid #0B5F5F;flex-direction:row;align-items:center;justify-content:space-between;min-height:44px"><span class=ttl style="color:#0B5F5F">Labmate activity</span><span class=mut>discounts · bills changed · open →</span></a>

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
/* S1409: a date reads '14 Dec' -- a lab field that begins with one, a date with its time, a '14-Dec'; a range such as 10-12 is never touched */
var MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function dd(d,m){return Number(d)+' '+MN[Number(m)-1];}
function nd(s,field){s=String(s==null?'':s);var D='(0?[1-9]|[12]\\d|3[01])-(0[1-9]|1[0-2])';
 if(field)s=s.replace(new RegExp('^'+D+'(?=$|[\\s,])'),function(_,d,m){return dd(d,m);});
 return s.replace(new RegExp('(^|[^\\d-])'+D+'(?=,? \\d\\d:\\d\\d)','g'),function(_,p,d,m){return p+dd(d,m);}).replace(/\b(\d{1,2})-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b/g,function(_,d,m){return Number(d)+' '+m;});}
function agl(s){return String(s==null?'':s).replace(/\bSRL\b/g,'Agilus');}
function tag(t,c,bg){var s=el('span','stp',t);s.style.color=c;s.style.background=bg;s.style.borderColor=c;return s;}
function lateTag(n){n=Number(n);return tag(n>=60?(Math.round(n/60)+' h late'):(n+' min late'),'#FFFFFF','#9E2318');}
/* name + tag . Lab No. and date, once . tests and the doctor (his 14:08: keep the doctor) */
function strip(r,stepTag){var a=el('a','pt');var l=el('div','l1'),g=el('span','tags');l.appendChild(el('b',null,r.name||''));
 if(Number(r.late_min)>0)g.appendChild(lateTag(r.late_min));if(r.dth&&!/DTH/.test(r.strip_line))g.appendChild(tag('DTH','#17487F','#D5E5F8'));if(stepTag)g.appendChild(stepTag);l.appendChild(g);a.appendChild(l);
 a.appendChild(el('div','ln2',agl(nd(r.strip_line))));var t3=[agl(r.tests),r.doctor||''].filter(Boolean).join(' · ');if(t3)a.appendChild(el('div','ln3',t3));return a;}
function step(r){var t=agl(r.step),c='#2C3A36',bg='#fff';if(/running/i.test(t)){c='#17487F';bg='#D5E5F8';}else if(/not printed/i.test(t)){c='#9E2318';bg='#FBDDD8';}else if(/sent out/i.test(t)){c='#5B3E96';bg='#F3EFFA';}
 var s=el('span','stp',t);s.style.color=c;s.style.background=bg;s.style.borderColor=c;return s;}
function prow(r,urgent){if(r.strip_line){var q=strip(r,r.step?step(r):null);q.href=sh(r.url);return q;}
 var a=el('a','pt');a.href=sh(r.url);var l1=el('div','l1'),n=el('span');n.appendChild(el('b',null,r.name||''));
 n.appendChild(document.createTextNode(' '));var no=el('span',null,'#'+(r.lab_no||''));no.style.cssText='color:#2C3A36;font-weight:600';n.appendChild(no);l1.appendChild(n);
 var tm;if(r.late_min>0){tm=el('span',null,'late '+r.late_min+'m');tm.style.cssText='color:#fff;background:#9E2318;border-radius:4px;padding:0 4px;font-weight:800;font-size:12px';}
 else{tm=el('span',null,nd(r.due,true));tm.style.cssText='font-weight:'+(urgent?'800':'700')+';color:'+(urgent?'#9E2318':'#6B4200');}l1.appendChild(tm);a.appendChild(l1);
 var l2=el('div','l2'),w=el('span');w.appendChild(document.createTextNode(agl(r.tests)+' · '));if(r.dth){w.appendChild(el('span','dth','DTH'));w.appendChild(document.createTextNode(' · '));}
 w.appendChild(document.createTextNode(r.doctor||''));l2.appendChild(w);if(r.step)l2.appendChild(step(r));a.appendChild(l2);return a;}
function lab(){fetch('__LAB_API__',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){
 if(!j||!j.ok)return;var b=document.getElementById('labbody');b.textContent='';
 document.getElementById('lablg').style.display=(j.urgent||[]).concat(j.pending||[]).some(function(r){return r.strip_line;})?'none':'';   /* the two words it explains are gone from the rows */
 var ps=document.getElementById('ps');if(j.ps){ps.textContent='(PS: Lab '+(j.ps.lab||0)+' · DTH '+(j.ps.dth||0)+')';ps.hidden=false;}
 var c=j.counts||{},cn=el('div','cnt');[['samples','#101C19'],['reported','#1B5E38'],['pending','#6B4200'],['urgent','#9E2318']].forEach(function(k){var s=el('span');var v=el('b',null,String(c[k[0]]||0));v.style.color=k[1];s.appendChild(v);s.appendChild(document.createTextNode(' '+k[0]));cn.appendChild(s);});b.appendChild(cn);
 (j.critical||[]).forEach(function(x){var d=el('div','crit'),t=el('div');t.style.cssText='display:flex;flex-direction:column;gap:1px';t.appendChild(el('span','cap','Critical · call now'));
  var l=el('span');l.style.fontSize='13px';l.appendChild(el('b',null,agl(x.test)+' '+(x.value||'')));l.appendChild(document.createTextNode(' · '));var cn1=el('b',null,x.name||'');cn1.style.fontWeight='800';l.appendChild(cn1);
  l.appendChild(document.createTextNode((x.strip_line?'':(' #'+(x.lab_no||'')))+' · '+(x.doctor||'')));t.appendChild(l);if(x.strip_line){var cl=el('span',null,nd(x.strip_line));cl.style.cssText='font-size:12px;font-weight:700';t.appendChild(cl);}
  if(x.corrected!==null&&typeof x.corrected!=='undefined'){var co=el('span',null,'now '+x.corrected+', not printed again yet');co.style.cssText='font-size:12px;font-weight:700';t.appendChild(co);}d.appendChild(t);   /* S1414 */
  var bt=el('button',null,'Approve'),sure=0,hs;bt.type='button';bt.onclick=function(){if(!(typeof j.called_url==='string'&&j.called_url.indexOf('/finance/lab/')===0))return;   /* S1414: NK's door records her approval */
   if(!sure){sure=1;bt.textContent='Sure? Approve';hs=setTimeout(function(){sure=0;bt.textContent='Approve';},6000);return;}clearTimeout(hs);bt.disabled=true;bt.textContent='Saving…';
   fetch(j.called_url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:x.id})}).then(function(r){return r.ok?r.json():null;}).then(function(k){if(k&&k.ok){bt.textContent='Approved ✓';setTimeout(function(){d.remove();},1200);}else{bt.disabled=false;bt.textContent='Not saved — tap again';}}).catch(function(){bt.disabled=false;bt.textContent='Not saved — tap again';});};
  d.appendChild(bt);b.appendChild(d);});
 function dm(v){var m=/^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d:\d\d))?/.exec(String(v));return m?dd(m[3],m[2])+(m[4]?', '+m[4]:''):nd(v,true);} /* S1358 */
 /* S1354: NK's alerts (S1348) -- red first, a row with a url opens it, 'Open all' */
 var al=j.alerts||{},ai=(al.items||[]).slice();if(Number(al.n||0)>0&&ai.length){var LV={red:['#9E2318','#FBDDD8'],amber:['#6B4200','#FFEFCB'],blue:['#17487F','#D5E5F8'],green:['#1B5E38','#D9EFE2']};
  ai.sort(function(x,y){return (x.level==='red'?0:1)-(y.level==='red'?0:1);});var rc=Number(al.red_n||0)>0?'#9E2318':'#6B4200';
  var ab=el('div','box');ab.style.cssText='border-radius:8px;padding:6px 8px;display:flex;flex-direction:column;gap:6px;background:'+(Number(al.red_n||0)>0?'#FBDDD8':'#FFEFCB');
  var ac=el('div','cap','Alerts · '+Number(al.n)+(Number(al.red_n||0)?(' · '+Number(al.red_n)+' red'):''));ac.style.color=rc;ab.appendChild(ac);var aw=el('div','rows');ab.appendChild(aw);
  ai.slice(0,5).forEach(function(x){var t=LV[x.level]||LV.amber;
   if(x.name&&x.strip_line){var sp=strip({name:x.name,strip_line:x.strip_line,tests:x.tests||''},tag(agl(nd(x.tag||x.title)),t[0],t[1]));if(x.url)sp.href=sh(x.url);sp.style.borderLeft='4px solid '+t[0];aw.appendChild(sp);return;}   /* S1409: an alert NK sends as a patient */
   var a=el(x.url?'a':'div','pt');if(x.url)a.href=sh(x.url);a.style.borderLeft='4px solid '+t[0];
   var l1=el('div');l1.style.cssText='display:flex;justify-content:space-between;gap:6px;font-size:13px';var tt=el('b',null,agl(nd(x.title)));tt.style.color=t[0];l1.appendChild(tt);if(x.at){var w=el('span',null,dm(x.at));w.style.cssText='font-size:11px;font-weight:600;color:#2C3A36;white-space:nowrap';l1.appendChild(w);}a.appendChild(l1);
   if(x.text){var tx=el('span',null,agl(nd(x.text)));tx.style.cssText='font-size:12px;font-weight:600;color:#2C3A36';a.appendChild(tx);}aw.appendChild(a);});
  var oa=el('a',null,'Open all alerts →');oa.href=sh(al.url||'/finance/lab/alerts');oa.style.cssText='font-size:12px;font-weight:700;color:'+rc;ab.appendChild(oa);b.appendChild(ab);}
 var m=el('div','mini');function mi(href,col,big,txt,sub){var a=el('a');a.href=sh(href);a.style.borderColor=col;var v=el('b',null,big);v.style.cssText='font-size:14px;color:'+col;a.appendChild(v);a.appendChild(document.createTextNode(' '+txt));if(sub){a.appendChild(el('br'));var s=el('span',null,sub);s.style.color=col;a.appendChild(s);}m.appendChild(a);}
 mi(j.to_sign_url,'#0B5F5F',String(j.to_sign||0),'to sign');var ag=j.agilus||{};mi(ag.url,'#5B3E96',String(ag.n||0),'at Agilus',ag.n?('oldest '+(ag.oldest_days||0)+' days'):'');
 var mo=j.money||{};mi(mo.url,'#1B5E38',rs(mo.total_p),'yesterday',mo.matches===true?'matches bills ✓':(mo.matches===false?'does not match':''));b.appendChild(m);
 function sec(cls,cap,col,list,more,urgent){if(!list||!list.length)return;var bx=el('div','box '+cls);var cp=el('div','cap',cap);cp.style.color=col;bx.appendChild(cp);var rw=el('div','rows');list.forEach(function(r){rw.appendChild(prow(r,urgent));});bx.appendChild(rw);
  if(more){var mm=el('a',null,'+ '+more+' more · open lab desk →');mm.href='__LAB_DESK__';mm.style.cssText='font-size:12px;font-weight:600;color:'+col;bx.appendChild(mm);}b.appendChild(bx);}
 sec('u','Urgent · '+(j.urgent||[]).length,'#9E2318',j.urgent,0,true);sec('p','Pending today · '+((j.pending||[]).length+(j.pending_more||0)),'#6B4200',j.pending,j.pending_more||0,false);
 /* S1409: NK's sugar counts, at the foot */
 var sg=j.sugar||{},sv=[['Today so far',sg.today],['Yesterday',sg.yesterday]].filter(function(x){return x[1]&&typeof x[1]==='object';});
 if(sv.length){var sh1=el('div',null,'Sugar tests');sh1.style.cssText='font-size:14px;font-weight:800;color:#17487F;margin:8px 0 4px';b.appendChild(sh1);var sr=el('div');sr.id='sugar';sr.style.cssText='display:flex;gap:8px';
  sv.forEach(function(x){var l=Number(x[1].lab||0),d=Number(x[1].dth||0),c=el('div','sg'),t=el('div');c.appendChild(el('b',null,String(l+d)));var n=el('div',null,x[0]);n.style.fontWeight='800';t.appendChild(n);
   var m=el('div',null,'Lab '+l+' · DTH '+d);m.style.cssText='font-weight:700;color:#2C3A36';t.appendChild(m);c.appendChild(t);sr.appendChild(c);});b.appendChild(sr);}
}).catch(function(){});}
/* S1331: Sanjeevni's cash card -- its height from its own message; if it does not load, the old link instead */
(function(){var f=document.getElementById('cashf'),o=document.getElementById('snjold');if(!f)return;
 window.addEventListener('message',function(e){if(e.origin!==location.origin||e.source!==f.contentWindow)return;var d=e.data||{};
  if(d.kind==='s1328_height'){var h=Math.round(+d.h||0);if(h>20)f.style.height=Math.min(h+4,1400)+'px';}});
 f.addEventListener('load',function(){var ok=false;try{ok=/sanjeevni cash/i.test((f.contentDocument&&f.contentDocument.title)||'');}catch(x){}
  if(!ok){f.hidden=true;if(o)o.hidden=false;}});})();
tick();mine();lab();setInterval(function(){tick();mine();lab();},60000);
})();</script><script src="/portal/push/lab.js" defer></script></body></html>"""
