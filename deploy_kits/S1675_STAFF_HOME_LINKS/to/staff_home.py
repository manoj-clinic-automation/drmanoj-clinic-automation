"""staff_home.py -- S1332_LAB_STAFF_HOMES (the parent, S704, 14-Dec-2026; the owner's FINAL 12:49 IST on the LAB STAFF row of mock-up
M2RCeCApPEmLUaUe96GUxZ rev 10; his 'yes' 13:52 to build). The lab staff's own home, batch 1: Sukhveer and Ranjit.

  /finance/mine        for the logins sukhveer and ranjit (bhawna_home.py hands these logins here; the path is already identity-only)
  /finance/mine/api    their JSON: own attendance today (the first punch), read only from att_core's files.
  The page itself asks, from the staff member's own browser:
    NK's  /finance/lab/api/staff_home   (counts, kal se baaki, urgent, baaki, lab desk, subah, DTH off time lines) -- NK's data
    NK's  /finance/lab/api/offtime      (POST {ipd}: the 'DTH off time sample' box, Sukhveer)                      -- NK's door
    the   /finance/aaj/api/list         ('Aaj ka kaam . N baaki'; S1369, counts only)
    the   /finance/slips/api/pending-blood   ('Report baaki (clinic)', Sukhveer; S1369)
  Until NK's two routes are built they answer 404: the page then shows the lab card's link only and no off-time box.
  The big Home bar: on the HTML pages these two logins open in this finance app (lab pages, Report baaki, Aaj ka kaam), a fixed
  green bar with one large 'Home' button (-> /portal). Display only.
  OFF: the file /root/finance/_off/S1332 -- they go to the old tile home and the bar is not drawn (the portal checks the same file).
No data written here. No patient data in this file (the lab rows go from NK's route straight to their browser).

S1353_SHAVEZ_HOME (the parent, S710, 15-Dec-2026; his FINAL 16:40 14-Dec, D1423; his 'Yes, build now' 15-Dec): the login shavez
is one of these homes too -- his page and its JSON come from shavez_home.py beside this file; on EVERY finance page he opens
(but his home and the frames) the hook draws shavez_home's sticky '<- Portal' bar and the 'Upar' button. His own off file
/root/finance/_off/S1353 (his tile home, no bar); the lab staff keep /root/finance/_off/S1332. shavez_home.py missing or faulty:
his tile home, his pages without the bar.

S1354_LAB_HOME_TAPS (the parent, S710, 15-Dec-2026; his 'Go' 07:03): Sukhveer's off-time rows open their own page on tap (NK S1348's
url); F-2180 -- NK's staff_home route takes ~11 s, so the lab card says it is coming (it fills when the route answers).

S1378 (the parent, S716, 15-Dec-2026; NK's S1376 counts.to_ok + to_ok_url): the lab card says 'N print baaki . M OK baaki' and opens the
page where both are done -- the home said 2 while that page listed 17. Without NK's count the card is as before.

S1401_HOME_FRAME (the parent, S722, 16-Dec-2026): who has a home, the bars and the foot are the common frame's (/root/portal/home_frame.py, through
home_foot.py). This file is the lab staff's page: page(login, preview) and api(login, today), and own_punch() for every staff home.

S1409_LAB_HOMES_LOOK (the parent, S723, 16-Dec-2026; NK S721's list, the owner's go on canvas SX6VfhWkgaZDzfodpmxVgF v3): darker words on stronger colours (no text
size changed); patients as rows of one box, with NK's `strip_line` name + tag / Lab No. and date / tests; dates '14 Dec'; 'pending' for 'baaki' in the lab card (S1418: never 'balance', which is money);
'Centres' (it opens all four); 'Agilus' for SRL. Without NK's field a row says what it said before.

S1675_STAFF_HOME_LINKS (the parent, S792, 26-Dec-2026; the login walk's calibrated run + NK S790's answer): the Centres / DTH row and
the DTH card are SENT only to the logins whose CFG shows them (Ranjit's places; Sandeep's and Surendra's DTH card). Before, they were
in every lab home's markup, hidden, so the page carried links its reader can never open (Sukhveer: /finance/lab/c and /finance/lab/dth;
Sandeep: /finance/lab/c). What each person sees is unchanged."""
import datetime as dt
import os
import re
import sys

import home_foot

KIT = "S1332_LAB_STAFF_HOMES"
VERSION = "S1414"      # S1414 (a critical value: approve in two taps, a corrected value not yet printed) + S1397 (his 20:49): Log out beside the old tiles, at the foot
STAFF = {
    "sukhveer": {"name": "Sukhveer", "places": False, "subah": False, "report": True, "offtime": True},
    "ranjit": {"name": "Ranjit", "att": ("ranjit", "ranjeet"), "places": True, "subah": True, "report": False, "offtime": False},
    # S1566_DTH_STAFF_HOMES (NK Pathology S759, 23-Dec-2026, his 11:56/11:57): the DTH lab's two, the same home, DTH work only --
    # the DTH lab's entry and their pending page; no NK lab card, no Scan Purchase, no Forms, no way to the old tiles.
    # Subah ki list HELD for the two (his 12:09: "hold the morning list from these two for now"): "subah": True gives it back.
    "sandeep": {"name": "Sandeep", "att": ("sandeep", "sandip"), "places": False, "subah": False, "report": False, "offtime": False, "dth": True},
    "surendra": {"name": "Surendra", "att": ("surendra", "surender", "surinder"), "places": False, "subah": False, "report": False, "offtime": False, "dth": True},
}
LAB_API = "/finance/lab/api/staff_home"
OFFTIME_API = "/finance/lab/api/offtime"
LAB_DESK = "/finance/lab/pending"                                           # S1369: the staff's own page (/finance/lab/desk is Dr Bhawna's)
SUBAH = "/finance/lab/subah"
PLACE_BHATIA = "/finance/lab/c"
PLACE_DTH = "/finance/lab/dth"
AAJ = "/finance/aaj"
REPORT = "/finance/slips/pending"
ATT_PAGE = "/register/me"
SCAN = "/scanapp/intake"
FORMS = "/portal/forms"
OLD_HOME = "/portal?tiles=1"
ATT_DIR = os.environ.get("CONSOLE_ATT_DIR", "/root")


def _now():
    return dt.datetime.now()


# ------------------------------------------------------------------ own attendance (read only, att_core)
def read_own_att(login, today):
    """The login's own first punch today, by the same rule the staff register uses for a login with no username mapping:
    the first word of the machine name equals the login, accepted only when exactly one person matches."""
    if ATT_DIR not in sys.path:
        sys.path.append(ATT_DIR)
    import att_core                                      # noqa: PLC0415
    d = att_core.compute_day(today)
    lg = str(login or "").strip().lower()
    names = set(STAFF.get(lg, {}).get("att") or (lg,))       # S1333: the machine's own spelling too
    def first(r):
        w = str(r.get("name") or "").split()
        return w[0].lower() if w else ""
    pres = [r for r in (d.get("present") or []) if first(r) in names]
    absn = [r for r in (d.get("absent") or []) if first(r) in names]
    if len(pres) == 1 and not absn:
        r = pres[0]
        return dict(ok=True, inn=True, at=r["first"].strftime("%H:%M"), late=bool(r.get("late")))
    if len(absn) == 1 and not pres:
        return dict(ok=True, inn=False)
    return dict(ok=False, error="not_matched")


def own_punch(login, today):
    out = dict(ok=True, version=VERSION, login=login, now=_now().strftime("%Y-%m-%dT%H:%M"))
    try:
        out["att"] = read_own_att(login, today)
    except Exception as ex:                              # noqa: BLE001 -- this part says so
        out["att"] = dict(ok=False, error=type(ex).__name__)
    return out


api = own_punch                                          # the lab staff's JSON is their own punch alone


# ------------------------------------------------------------------ the page
def page(login, preview=False):
    cfg = STAFF[login]
    f = home_foot.frame()
    p = HOME_HTML
    for k, v in (("__NAME__", cfg["name"]), ("__LAB_API__", LAB_API), ("__OFFTIME_API__", OFFTIME_API), ("__LAB_DESK__", LAB_DESK),
                 ("__SUBAH__", SUBAH), ("__BHATIA__", PLACE_BHATIA), ("__DTH__", PLACE_DTH), ("__AAJ__", AAJ), ("__REPORT__", REPORT),
                 ("__ATT__", ATT_PAGE), ("__SCAN__", SCAN), ("__FORMS__", FORMS), ("__FOOT__", home_foot.foot("hi", preview, OLD_HOME, f.HOMES[login]["help"] if f else "")), ("__VERSION__", VERSION),
                 ("__API__", "/finance/mine/api" + ("?as=" + login if preview else "")),
                 ("__CFG__", '{"places":%s,"subah":%s,"report":%s,"offtime":%s,"dth":%s}' % tuple(
                     "true" if cfg.get(x) else "false" for x in ("places", "subah", "report", "offtime", "dth"))),
                 ("__PREVIEW__", PREVIEW_LINE % cfg["name"] if preview else "")):
        p = p.replace(k, v)
    if cfg.get("dth"):                                   # S1566 (his 12:06): no way to the old tiles from their home
        p = re.sub(r'<a href="%s"[^>]*>[^<]*</a>' % re.escape(OLD_HOME), "", p)
    if not cfg.get("places"):                            # S1675: a row this person never sees is not sent
        p = re.sub(r'<div class=places id=places hidden>.*?</div>\n', "", p, count=1, flags=re.S)
    if not cfg.get("dth"):                               # S1675: the DTH card only to the DTH lab's two
        a, b = p.find('<div class="card lab" id=dthc hidden>'), p.find('<div class="card lab" id=nkc>')
        if 0 <= a < b:
            p = p[:a] + p[b:]
    return p


PREVIEW_LINE = ('<div style="background:#FFF4D6;color:#7A520A;font-size:12px;padding:6px 10px;border-radius:8px">'
                'Preview of %s&#39;s home (his lab data shows as the owner sees it).</div>')

HOME_HTML = r"""<!doctype html><html lang=hi><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name=apple-mobile-web-app-capable content=yes>
<title>__NAME__</title>
<style>
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:#E3EBE8;font-family:-apple-system,system-ui,Inter,sans-serif;color:#101C19;-webkit-text-size-adjust:100%}
main{max-width:480px;margin:0 auto;padding:14px 12px calc(20px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:10px}
a{text-decoration:none;color:inherit}.mut{font-size:12px;font-weight:600;color:#2C3A36}
.hd{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:0 2px}.hd .nm{font-size:14px;font-weight:700}
.kaam{font-size:12px;font-weight:700;color:#fff;background:#1D5B8C;border-radius:8px;padding:7px 10px;white-space:nowrap}
.places{display:flex;gap:6px}.places a{flex:1;text-align:center;font-size:13px;font-weight:800;border-radius:999px;padding:11px 0;background:#fff;color:#2C3A36;border:1px solid #D9DFDB}
.places a.on{background:#101C19;color:#fff;border-color:#101C19}
.card{display:flex;flex-direction:column;gap:8px;border-radius:12px;padding:10px 12px 12px;border:1px solid}
.lab{background:#fff;border-color:#A9BAB3;border-left:6px solid #0B5F5F}.sub{background:#FFEFCB;border-color:#CFA24A;border-left:6px solid #6B4200}
.h2{display:flex;justify-content:space-between;align-items:center}.h2 .t{font-size:15px;font-weight:800}.h2 a{font-size:12px;font-weight:700}
.cnt{display:flex;gap:12px;font-size:12px;font-weight:700;color:#101C19;flex-wrap:wrap}.cnt b{font-size:14px}
.box{border-radius:8px;padding:6px 8px;display:flex;flex-direction:column;gap:6px}.box.k{background:#F3EFFA;border:1px solid #DED3F0}.box.u{background:#FBDDD8}.box.p{background:#FFEFCB}
.cap{font-size:10px;font-weight:800;letter-spacing:.1em;text-transform:uppercase}
.pt{display:flex;flex-direction:column;gap:1px}.l1,.l2{display:flex;justify-content:space-between;gap:6px}.l1{font-size:13px}.l2{font-size:12px;font-weight:600;color:#2C3A36}
.stp{font-size:11px;font-weight:700;border:1px solid;border-radius:4px;padding:0 5px;white-space:nowrap}
.off{background:#fff;border:2px solid #9E2318;border-radius:12px;padding:8px 12px 10px;display:flex;flex-direction:column;gap:8px}
.off>button{font-family:inherit;display:flex;justify-content:space-between;align-items:center;width:100%;min-height:44px;background:transparent;border:0;padding:0;color:#9E2318;font-size:15px;font-weight:800}
.ofrm{display:flex;gap:8px;align-items:flex-end}.ofrm label{flex:1;display:flex;flex-direction:column;gap:2px;font-size:11px;font-weight:600;color:#2C3A36}
.ofrm input{font:inherit;font-size:17px;font-weight:700;border:1px solid #C9D2CC;border-radius:8px;padding:10px;width:100%}
.ofrm button{font-family:inherit;flex:none;min-width:110px;min-height:46px;border-radius:10px;background:#9E2318;color:#fff;font-size:15px;font-weight:800;border:0}
.ofrm button:disabled{opacity:.7}.oln{display:flex;flex-direction:column;gap:3px;border-top:1px solid #F0E2E0;padding-top:6px}
.say{font-size:12px;font-weight:700;border-radius:6px;padding:4px 8px}
.crit{background:#9E2318;color:#fff;border-radius:8px;padding:6px 8px;display:flex;flex-direction:column;gap:1px;font-size:13px}
.rep{display:flex;justify-content:space-between;align-items:center;background:#fff;border:1px solid #D9DFDB;border-left:6px solid #A9730E;border-radius:12px;padding:12px}
.row3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.row3 a{display:flex;flex-direction:column;gap:1px;border-radius:12px;padding:8px 10px;border:1px solid;min-height:58px}
#labbody{display:flex;flex-direction:column;gap:8px}.rows{background:#fff;border:1px solid #A9BAB3;border-radius:10px;overflow:hidden;display:flex;flex-direction:column}.rows .pt{padding:7px 10px}.rows .pt+.pt{border-top:1px solid #A9BAB3}.pt b{font-weight:800}.ln2{font-size:12px;font-weight:700;color:#2C3A36}.ln3{font-size:12px;font-weight:600;color:#2C3A36}.tags{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end;align-items:center}
.foot{font-size:12px;font-weight:600;color:#2C3A36;text-align:center;padding-top:4px}.foot a{color:#0E6E5C;font-weight:600}
</style></head><body><main>
__PREVIEW__
<div class=hd><span class=nm>__NAME__ <span class=mut id=day></span></span><a class=kaam id=kaam href="__AAJ__">Aaj ka kaam</a></div>

<div class=places id=places hidden><a class=on href="#" onclick="return false">NK lab</a><a href="__BHATIA__">Centres</a><a href="__DTH__">DTH lab</a></div>

<div class="card sub" id=subah hidden><div class=h2><span class=t style="color:#6B4200">Subah ki list</span><a id=subahl href="__SUBAH__" style="color:#6B4200">kholiye &rarr;</a></div>
 <div class=mut id=subahn></div></div>

<div class="card lab" id=dthc hidden><div class=h2><span class=t style="color:#0B5F5F">DTH lab</span><a href="__DTH__" style="color:#0B5F5F">kholiye &rarr;</a></div>
 <a href="__DTH__" style="display:flex;justify-content:space-between;align-items:center;min-height:46px;border-radius:10px;background:#0B5F5F;color:#fff;padding:0 14px;font-size:15px;font-weight:800">Sample entry — NK ko bhejein<span aria-hidden=true>&rarr;</span></a>
 <a href="__LAB_DESK__" style="display:flex;justify-content:space-between;align-items:center;min-height:46px;border-radius:10px;background:#fff;color:#0B5F5F;border:1px solid #A9BAB3;padding:0 14px;font-size:14px;font-weight:800">Pending · report · discharge<span aria-hidden=true>&rarr;</span></a></div>

<div class="card lab" id=nkc><div class=h2><span class=t style="color:#0B5F5F">NK lab — aaj</span><a id=deskl href="__LAB_DESK__" style="color:#0B5F5F">Lab desk &rarr;</a></div>
 <div id=labbody><span class=mut>Lab ki list aa rahi hai… (thoda samay lagta hai) — <a href="__LAB_DESK__" style="color:#0B5F5F;font-weight:600">Lab desk</a></span></div></div>

<div class=off id=off hidden><button type=button id=offt>DTH off time sample<span aria-hidden=true id=offs style="font-size:20px;line-height:1">+</span></button>
 <div id=offb hidden><div class=ofrm><label>IPD no.<input id=ipd inputmode=numeric autocomplete=off maxlength=12></label><button type=button id=osave>Save</button></div>
 <div class=mut id=omsg style="margin-top:4px"></div></div><div id=olines></div></div>

<a class=rep id=rep href="__REPORT__" hidden><span style="font-size:14px;font-weight:800;color:#7A520A">Report baaki (clinic)</span><span id=repn style="background:#A9730E;color:#fff;font-size:12px;font-weight:700;border-radius:999px;padding:2px 9px" hidden></span></a>

<div class=row3>
 <a id=attc href="__ATT__" style="background:#EEF4FB;border-color:#CFE0F2;border-left:6px solid #1D5B8C"><span style="font-size:12px;font-weight:800;color:#1D5B8C">Meri attendance</span><span style="font-size:14px;font-weight:800" id=att>…</span></a>
 <a id=scan href="__SCAN__" style="background:#F3EFFA;border-color:#DED3F0;border-left:6px solid #5B3E96"><span style="font-size:12px;font-weight:800;color:#5B3E96">Scan Purchase</span><span class=mut style="font-size:11px">bill ki photo</span></a>
 <a id=forms href="__FORMS__" style="background:#fff;border-color:#D9DFDB;border-left:6px solid #9AA49F"><span style="font-size:12px;font-weight:800;color:#2C3A36">Forms</span><span class=mut style="font-size:11px">downloads</span></a>
</div>
__FOOT__
</main>
<script>/* __VERSION__ */(function(){
var CFG=__CFG__;
function $(i){return document.getElementById(i);}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function sh(u,d){return (typeof u==='string'&&/^\/(?!\/)/.test(u))?u:d;}
function j(u,o){return fetch(u,Object.assign({credentials:'same-origin',cache:'no-store'},o||{})).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;});}
var M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function p2(n){return ('0'+n).slice(-2);}
function day(){var d=new Date();$('day').textContent='· '+['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][d.getDay()]+' '+p2(d.getDate())+'-'+M[d.getMonth()];}
if(CFG.places)$('places').hidden=false;
if(CFG.subah)$('subah').hidden=false;
if(CFG.report)$('rep').hidden=false;
if(CFG.dth){$('nkc').hidden=true;$('dthc').hidden=false;$('scan').hidden=true;$('forms').hidden=true;$('attc').style.gridColumn='1 / -1';}   /* S1566: the DTH lab's two */
if(CFG.offtime)$('off').hidden=false;   /* S1369: his box is there at once, not only when the lab list has come */
function fresh(v){if(!v||v==='__VERSION__'||$('ipd').value)return;try{if(sessionStorage.getItem('s1373v')===v)return;sessionStorage.setItem('s1373v',v);}catch(e){return;}location.reload();}
function mine(){j('__API__').then(function(d){fresh(d&&d.version);var a=(d&&d.att)||{},t=$('att');
 if(a.ok&&a.inn){t.textContent='in '+a.at+' ✓';t.style.color=a.late?'#A9730E':'#101C19';}else if(a.ok){t.textContent='abhi nahi';t.style.color='#B23A2E';}else t.textContent='dekhiye →';});}
function kaam(){j('/finance/aaj/api/list').then(function(d){var k=$('kaam');   /* S1369: counted from his own list; a tick only when every part was read and nothing is left */
 k.style.background='#1D5B8C';var off=!!d&&(d.error==='off'||(d.ok&&!d.person_on));k.hidden=off;if(off)return;   /* S1375: a list never started (Ranjit) has no button */
 if(!d||!d.ok){k.textContent='Aaj ka kaam \u2192';return;}
 var n=Number(d.open||0),wait=0,bad=!!d.partial;function dr(){k.textContent='Aaj ka kaam'+(n?' \u00b7 '+n+' baaki':((wait||bad)?' \u2192':' \u2713'));if(n)k.style.background='#B23A2E';}
 (d.sections||[]).forEach(function(s){(s.rows||[]).forEach(function(r){var f=r.kind==='fetch'&&r.fetch;if(!f||!f.url)return;wait++;
  j(f.url).then(function(x){wait--;if(!x)bad=true;else if((!f.only_if||x[f.only_if])&&Number(x[f.field]||0)>0)n+=1;dr();});});});dr();});}
function rep(){if(!CFG.report)return;j('/finance/slips/api/pending-blood').then(function(d){var n=$('repn');if(!d||!d.ok){n.hidden=true;return;}
 var c=Number(d.blood||0);n.textContent=String(c);n.hidden=!c;});}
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
function step(t){t=agl(t).replace(/\bprint baaki\b/i,'print pending');var c='#2C3A36',bg='#fff';if(/running|sample in/i.test(t)){c='#17487F';bg='#D5E5F8';}else if(/print pending|not printed/i.test(t)){c='#9E2318';bg='#FBDDD8';}else if(/sent out|bahar/i.test(t)){c='#5B3E96';bg='#F3EFFA';}
 var s=el('span','stp',t);s.style.color=c;s.style.background=bg;s.style.borderColor=c;return s;}
/* S1369: a patient row opens the staff's own list; NK's row url is Dr Bhawna's report check (403 for them) */
function rh(u){u=sh(u,'__LAB_DESK__');return /^\/finance\/lab\/(report|desk)([\/?#]|$)/.test(u)?'__LAB_DESK__':u;}
function prow(r,kind){if(r.strip_line){var q=strip(r,r.step?step(String(r.step)):null);q.href=rh(r.url);return q;}
 var a=el('a','pt');a.href=rh(r.url);var l1=el('div','l1'),n=el('span');n.appendChild(el('b',null,r.name||''));
 n.appendChild(document.createTextNode(' '));var no=el('span',null,r.lab_no?('#'+r.lab_no):'');no.style.cssText='color:#2C3A36;font-weight:600';n.appendChild(no);l1.appendChild(n);
 var tm;if(kind==='k'){tm=el('span',null,nd(r.since||r.due,true));tm.style.cssText='font-weight:800;font-size:12px;white-space:nowrap;color:#5B3E96';}
 else if(Number(r.late_min)>0){tm=el('span',null,'late '+r.late_min+'m');tm.style.cssText='color:#fff;background:#9E2318;border-radius:4px;padding:0 4px;font-weight:800;font-size:12px;white-space:nowrap';}
 else{tm=el('span',null,nd(r.due,true));tm.style.cssText='font-weight:800;font-size:12px;white-space:nowrap';}l1.appendChild(tm);a.appendChild(l1);
 var l2=el('div','l2'),w=el('span',null,[agl(r.tests),r.dth?'DTH':(r.doctor||'')].filter(Boolean).join(' · '));l2.appendChild(w);if(r.step)l2.appendChild(step(String(r.step)));a.appendChild(l2);return a;}
function sec(b,cls,cap,col,list,more,kind){if(!list||!list.length)return;var bx=el('div','box '+cls),cp=el('div','cap',cap);cp.style.color=col;bx.appendChild(cp);
 var rw=el('div','rows');list.forEach(function(r){rw.appendChild(prow(r,kind));});bx.appendChild(rw);
 if(more){var m=el('a',null,'+ '+more+' aur · lab desk →');m.href=$('deskl').getAttribute('href');m.style.cssText='font-size:12px;font-weight:600;color:'+col;bx.appendChild(m);}b.appendChild(bx);}
var TONE={amber:['#6B4200','#FFEFCB'],blue:['#17487F','#D5E5F8'],red:['#FFFFFF','#9E2318'],green:['#1B5E38','#D9EFE2']};
var offOpen=null;
function setOff(o){offOpen=o;$('offb').hidden=!o;$('offs').textContent=o?'−':'+';}
var labSeen=false;
function lab(){j('__LAB_API__').then(function(d){var b=$('labbody');
 if(!d||!d.ok){if(labSeen)return;b.textContent='';b.appendChild(el('span','mut','Lab ki list abhi nahi aayi \u2014 '));   /* S1369: say so, never 'aa rahi hai' for ever */
  var q=el('a',null,'Lab ki list kholiye \u2192');q.href='__LAB_DESK__';q.style.cssText='font-size:13px;font-weight:700;color:#0B5F5F';b.appendChild(q);return;}
 labSeen=true;b.textContent='';
 $('deskl').href=rh(d.desk_url);
 var c=d.counts||{},cn=el('div','cnt'),np=Number(c.pending||0),nk=(typeof c.to_ok==='number')?c.to_ok:null;   /* S1378: printed, waiting for the lab's OK */
 [['samples','samples','#101C19'],['reported','report ho gayi','#1B5E38'],['pending','pending','#6B4200'],['carried','pehle se','#5B3E96'],['urgent','urgent','#9E2318']].forEach(function(k){if(k[0]==='pending'&&nk!==null)return;
  var s=el('span'),v=el('b',null,String(c[k[0]]||0));v.style.color=k[2];s.appendChild(v);s.appendChild(document.createTextNode(' '+k[1]));cn.appendChild(s);});b.appendChild(cn);
 if(nk!==null){var wk=el('a',null,(np||nk)?(np+' print pending \u00b7 '+nk+' OK pending \u2192'):'Sab print aur OK ho gaya \u2713');wk.id='okn';wk.href=rh(d.to_ok_url);
  wk.style.cssText='display:flex;align-items:center;min-height:44px;font-size:15px;font-weight:800;border-radius:8px;padding:6px 10px;margin:6px 0;'+((np||nk)?'color:#6B4200;background:#FFEFCB;border:1px solid #CFA24A':'color:#1B5E38;background:#D9EFE2;border:1px solid #A9BAB3');b.appendChild(wk);}
 /* S1409 (his 14:08): the critical values come to the lab staff too; NK sends `critical` as on Dr Bhawna's home, and takes a value off when the corrected report is printed or the doctor approves it (S1414: no button here) */
 var ch=el('div');ch.style.cssText='display:flex;flex-direction:column;gap:6px';(d.critical||[]).forEach(function(x){var c1=el('a','crit');c1.href=rh(x.url);c1.appendChild(el('span','cap','Critical value'));var l=el('span');l.appendChild(el('b',null,agl(x.test)+' '+(x.value||'')));l.appendChild(document.createTextNode(' · '));
  var cn1=el('b',null,x.name||'');cn1.style.fontWeight='800';l.appendChild(cn1);l.appendChild(document.createTextNode((x.strip_line?'':(' #'+(x.lab_no||'')))+(x.doctor?(' · '+x.doctor):'')));c1.appendChild(l);
  if(x.strip_line){var cl=el('span',null,nd(x.strip_line));cl.style.cssText='font-size:12px;font-weight:700';c1.appendChild(cl);}
  if(x.corrected!==null&&typeof x.corrected!=='undefined'){var co=el('span',null,'अब '+x.corrected+', रिपोर्ट दोबारा नहीं छपी');co.style.cssText='font-size:12px;font-weight:700';c1.appendChild(co);}ch.appendChild(c1);});if(ch.firstChild)b.insertBefore(ch,cn.nextSibling);
 sec(b,'k','Pehle se pending · '+(d.carried||[]).length,'#5B3E96',d.carried,0,'k');
 sec(b,'u','Urgent · '+(d.urgent||[]).length,'#9E2318',d.urgent,0,'u');
 sec(b,'p','Pending · '+((d.pending||[]).length+Number(d.pending_more||0)),'#6B4200',d.pending,Number(d.pending_more||0),'p');
 if(CFG.subah&&d.subah){$('subahl').href=sh(d.subah.url,'__SUBAH__');$('subahn').textContent=Number(d.subah.n||0)?('Subah ki list: '+d.subah.n+' pending'):'Subah ki list mein kuch pending nahi ✓';}
 if(CFG.offtime&&d.offtime){var box=$('off');box.hidden=false;var L=$('olines');L.textContent='';var rows=d.offtime.rows||[];
  if(offOpen===null)setOff(true);
  rows.forEach(function(r){var w=el(r.url?'a':'div','oln'),h=el('div');if(r.url)w.href=sh(r.url,'__LAB_DESK__');   /* S1354: the row opens its page */h.style.fontSize='13px';h.appendChild(el('b',null,'IPD '+(r.ipd||'')));
   var s=el('span',null,[r.at,r.tests].filter(Boolean).length?(' · '+[nd(r.at,true),agl(r.tests)].filter(Boolean).join(' · ')):'');s.style.cssText='color:#2C3A36;font-weight:600';h.appendChild(s);w.appendChild(h);
   if(r.say){var t=TONE[r.tone]||TONE.amber,y=el('div','say',agl(nd(r.say)));y.style.color=t[0];y.style.background=t[1];w.appendChild(y);}L.appendChild(w);});}
});}
$('offt').onclick=function(){setOff(!offOpen);};
$('osave').onclick=function(){var b=$('osave'),v=($('ipd').value||'').trim(),m=$('omsg');
 if(!/^[0-9A-Za-z\/-]{1,12}$/.test(v)){m.textContent='IPD no. likhiye';return;}
 b.disabled=true;b.textContent='Saving…';m.textContent='';
 fetch('__OFFTIME_API__',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({ipd:v})})
 .then(function(r){return r.ok?r.json():null;}).then(function(k){if(k&&k.ok){b.textContent='Saved ✓';$('ipd').value='';setTimeout(function(){b.disabled=false;b.textContent='Save';setOff(false);},1500);lab();}
  else{b.disabled=false;b.textContent='Save';m.textContent='Save nahi hua — dobara dabaiye';}})
 .catch(function(){b.disabled=false;b.textContent='Save';m.textContent='Save nahi hua — dobara dabaiye';});};
day();mine();kaam();rep();lab();
setInterval(function(){if(document.hidden)return;day();mine();kaam();rep();if(document.activeElement!==$('ipd'))lab();},60000);
})();</script><script src="/portal/push/lab.js" defer></script><script src="/register/nopunch.js" defer></script></body></html>"""
