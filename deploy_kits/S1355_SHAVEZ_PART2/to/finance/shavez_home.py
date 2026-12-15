"""shavez_home.py -- S1353_SHAVEZ_HOME (the parent, S710, 15-Dec-2026; the owner's FINAL 16:40 IST 14-Dec on mock-up
M2RCeCApPEmLUaUe96GUxZ, boards ShavezLaptop v7 / ShavezMobile / ShavezInnerLaptop / ShavezInnerMobile, D1423; his 'Yes, build now'
06:5x 15-Dec). Shavez's own home, served at /finance/mine through staff_home.py (which bhawna_home.py already hands his login to).

  Laptop first; on a phone the same in one column.
  Top: the Check karein strip (its own door /finance/checks/api/bar; each chip opens Check karein) -- the injected red bar is not
       drawn on this page (window.__ckbar), the strip replaces it.
  Name . day . own first punch . progress 'x/y ho gaye' (his Aaj ka kaam list).
  Subah ki entries . Aaj ka kaam . Mahine ka kaam side by side ('+ N aur' opens in place, 'kholiye' goes to the page):
       /finance/aaj/api/list (sections first | day comeup night week | month) and /finance/packs/api/checklist (the month's jobs).
  My Call Console: net missed (patients) and missed calls today from his own card /portal/console/api/mycard?span=today.
       (The per-patient rows with the console's icons come with the console's own door -- part 2.)
  OPD & X-ray/Proc Slips (today's counts) . IPD cases (admitted) . Online booking (today) -- counted here, read only.
  NK Pathology: Balance baaki (/finance/lab/api/balance_line) . Adhoore kaam (/finance/lab/api/adhoore) . Lab reception entry.
  Docterz & clinic day . Sanjeevni Medicos . Assets & papers . Staff -- count lines where a door exists, else the page link.
  Not on it (his FINAL): Call Tracker; the Check karein and Mahine ka kaam tiles (not repeated).
  The '<- Portal' bar and the 'Upar' button on the finance pages he opens: bar_html(), drawn by staff_home's hook.
No data written. No patient name or number in this file; the page draws counts only.

S1355_SHAVEZ_PART2 (the parent, S710, 15-Dec-2026; his 'Go' 07:03): the Call Console rows -- his net missed patients today as
the console's own Needs-you lines (icons, times, who has not been answered, how long waiting, Call back), from
/portal/console/api/mynetmissed; the owner's preview ?as=shavez now asks every per-login door for HIS answers."""
import datetime as dt
import re
import sys

KIT = "S1353_SHAVEZ_HOME"
VERSION = "S1355"
LOGIN = "shavez"
BAR_ID = "s1353bar"
UP_ID = "s1353up"
SLIP_SERIES = ("opd", "xp")
IPD_SQL = ("SELECT COUNT(*) FROM surg_case c WHERE COALESCE(c.voided_at,'')='' AND NOT (COALESCE(c.discharge_date,'')<>'' "
           "OR c.stage IN ('discharged','billed','closed') OR COALESCE(c.backfill,0)=1) "
           "AND (COALESCE(c.admit_date,'')<>'' OR c.stage IN ('admitted','operated'))")


def _con():
    bh = sys.modules.get("bhawna_home")
    if bh is None or getattr(bh, "_db", None) is None:
        raise RuntimeError("no_db")
    return bh._db()


def _one(con, sql, args=()):
    r = con.execute(sql, args).fetchone()
    return int(r[0] or 0) if r else 0


def counts(con, today):
    """Today's counts, each alone (a part that cannot be read is None, and the page shows the link only)."""
    d = today.isoformat()
    out = {}
    try:
        rows = dict(con.execute("SELECT series, COUNT(*) FROM slip WHERE day=? AND state='ok' GROUP BY series", (d,)).fetchall())
        out["slips"] = {s: int(rows.get(s, 0) or 0) for s in SLIP_SERIES}
    except Exception:                                    # noqa: BLE001
        out["slips"] = None
    for k, sql, args in (("ipd_in", IPD_SQL, ()),
                         ("online_today", "SELECT COUNT(*) FROM online_booking WHERE substr(COALESCE(appt_at,''),1,10)=?", (d,)),
                         ("physio_today", "SELECT COUNT(*) FROM physio_session WHERE day=? AND COALESCE(voided_at,'')=''", (d,))):
        try:
            out[k] = _one(con, sql, args)
        except Exception:                                # noqa: BLE001
            out[k] = None
    return out


def staff_in(today, att_dir):
    if att_dir not in sys.path:
        sys.path.append(att_dir)
    import att_core                                      # noqa: PLC0415
    d = att_core.compute_day(today)
    p, a = len(d.get("present") or []), len(d.get("absent") or [])
    return dict(ok=True, n_in=p, total=p + a)


def build(own_att, today, att_dir):
    """/finance/mine/api for his login (staff_home.build hands it here with his own attendance already read)."""
    out = dict(ok=True, version=VERSION, login=LOGIN, now=dt.datetime.now().strftime("%Y-%m-%dT%H:%M"), att=own_att)
    try:
        out["counts"] = counts(_con(), today)
    except Exception as ex:                              # noqa: BLE001 -- this part says so
        out["counts"] = dict(error=type(ex).__name__)
    try:
        out["staff"] = staff_in(today, att_dir)
    except Exception as ex:                              # noqa: BLE001
        out["staff"] = dict(ok=False, error=type(ex).__name__)
    return out


# ------------------------------------------------------------------ the '<- Portal' bar + 'Upar' (his pages, display only)
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;"))


def bar_html(page_html, portal="/portal"):
    m = _TITLE.search(page_html or "")
    t = re.sub(r"\s+", " ", m.group(1)).strip()[:60] if m else ""
    t = t.replace("&amp;", "&")
    return ('<div id="' + BAR_ID + '" style="position:sticky;top:0;left:0;right:0;z-index:9990;display:flex;align-items:center;gap:12px;'
            'background:#161C1A;color:#fff;padding:8px 14px;min-height:56px;box-sizing:border-box;font-family:Inter,system-ui,sans-serif">'
            '<a href="' + portal + '" style="display:inline-flex;align-items:center;gap:6px;background:#fff;color:#161C1A;font-weight:800;'
            'font-size:16px;border-radius:8px;padding:9px 14px;min-height:42px;box-sizing:border-box;text-decoration:none">&#8592; Portal</a>'
            '<span style="font-size:15px;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1;min-width:0">'
            + _esc(t) + '</span><span style="font-size:12px;color:#C9D1CD">Shavez</span></div>' + up_html())


def up_html():
    return ('<a id="' + UP_ID + '" href="#" aria-label="Upar" style="position:fixed;right:20px;bottom:20px;z-index:9991;width:52px;height:52px;'
            'border-radius:999px;background:#1D5B8C;color:#fff;display:none;flex-direction:column;align-items:center;justify-content:center;'
            'font:800 18px/1 Inter,system-ui,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.25);text-decoration:none">&#8593;'
            '<span style="font-size:10px;font-weight:600">Upar</span></a>'
            '<script>(function(){var u=document.getElementById("' + UP_ID + '");if(!u)return;'
            'function s(){u.style.display=(window.pageYOffset||document.documentElement.scrollTop||0)>300?"flex":"none";}'
            'u.addEventListener("click",function(e){e.preventDefault();window.scrollTo(0,0);});'
            'window.addEventListener("scroll",s,{passive:true});s();})();</script>')


# ------------------------------------------------------------------ the page
def page_html(preview_line="", portal="/portal", old_home="/portal?tiles=1"):
    return (HOME_HTML.replace("__PREVIEW__", preview_line).replace("__OLD_HOME__", old_home)
            .replace("__UP__", up_html()).replace("__VERSION__", VERSION))


HOME_HTML = r"""<!doctype html><html lang=hi><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name=apple-mobile-web-app-capable content=yes>
<title>Shavez</title>
<script>window.__ckbar=1;/* this page draws its own Check karein strip */</script>
<style>
*{box-sizing:border-box}body{margin:0;background:#F4F6F5;font-family:Inter,-apple-system,system-ui,sans-serif;color:#161C1A;-webkit-text-size-adjust:100%}
a{text-decoration:none;color:inherit}
main{max-width:1280px;margin:0 auto;padding:14px 24px calc(24px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:12px}
.mut{color:#5B6661}
.strip{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:#B23A2E;color:#fff;border-radius:10px;padding:9px 16px}
.strip .big{font-size:15px;font-weight:800}.strip .chip{background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.5);border-radius:999px;padding:3px 10px;font-size:13px;font-weight:600;color:#fff;text-decoration:underline;text-underline-offset:3px}
.strip .all{margin-left:auto;font-size:13px;font-weight:700;color:#fff}
.hd{display:flex;align-items:center;gap:14px;flex-wrap:wrap}.hd .nm{font-size:18px;font-weight:800}.hd .sub{font-weight:400;color:#5B6661;font-size:14px}
.pg{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:#3B4642}.pg .tr{display:inline-block;width:90px;height:7px;background:#E3E8E5;border-radius:4px}.pg .fl{display:block;height:100%;background:#0E6E5C;border-radius:4px;width:0}
.g3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;align-items:start}
.card{display:flex;flex-direction:column;gap:8px;border-radius:12px;padding:10px 12px 12px;border:1px solid}
.c1{background:#FBECEA;border-color:#F0CFCB;border-left:6px solid #B23A2E}.c1.ok{background:#E2F0EB;border-color:#CFE3DD;border-left-color:#0E6E5C}
.c2{background:#EEF4FB;border-color:#CFE0F2;border-left:6px solid #1D5B8C}.c3{background:#F3EFFA;border-color:#DED3F0;border-left:6px solid #5B3E96}
.ch{display:flex;justify-content:space-between;align-items:center;gap:8px}.ch .t{font-size:15px;font-weight:800}.ch a{font-size:12px;font-weight:700;white-space:nowrap}
.ln{display:flex;justify-content:space-between;gap:6px;font-size:13px}.ln .s{font-weight:800;font-size:12px;white-space:nowrap}
details{margin:0}summary{cursor:pointer;list-style:none;font-size:12px;font-weight:700}summary::-webkit-details-marker{display:none}
.dl{display:flex;flex-direction:column;gap:8px;margin-top:8px}
.g12{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:10px}
.calls{grid-column:span 7;background:#F7FAFD;border:1px solid #CFE0F2;border-radius:10px;padding:9px 12px;display:flex;flex-direction:column;gap:6px}
.rt{grid-column:span 5;display:flex;flex-direction:column;gap:8px}
.slips{background:#fff;border:2px solid #1D5B8C;border-radius:10px;padding:10px 14px;display:flex;flex-direction:column;gap:4px}
.cap{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#5B6661;font-weight:700}
.row2{display:flex;gap:8px;align-items:center}
.ipd{flex:1;background:#fff;border:1px solid #D9DFDB;border-radius:10px;padding:7px 12px;display:flex;justify-content:space-between;font-size:13px}
.onl{font-size:11px;color:#5B6661;border:1px solid #D9DFDB;border-radius:999px;padding:3px 9px;background:#fff;white-space:nowrap}
.nk{background:#fff;border:1px solid #D9DFDB;border-left:4px solid #7A4E9E;border-radius:10px;padding:7px 12px;display:flex;align-items:center;gap:12px;font-size:13px;flex-wrap:wrap}
.nk .u{text-decoration:underline;text-underline-offset:3px}.nk .go{margin-left:auto;font-size:12px;font-weight:700;color:#fff;background:#7A4E9E;border-radius:6px;padding:4px 10px}
.g4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;align-items:start}
.bx{background:#fff;border:1px solid #D9DFDB;border-radius:10px;padding:8px 12px}.bx h2{margin:0 0 4px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#5B6661;font-weight:700}
.bx a{display:flex;justify-content:space-between;gap:6px;padding:7px 0;border-top:1px solid #EEF1EF;font-size:13px;min-height:34px;align-items:center}
.bx a span:first-child{font-weight:600}.bx a span:last-child{white-space:nowrap;color:#5B6661}
.am{color:#A9730E!important;font-weight:700}.rd{color:#B23A2E!important;font-weight:700}.gr{color:#0E6E5C!important;font-weight:700}.bl{color:#1D5B8C!important;font-weight:700}.gy{color:#8A938F!important}
.nyr{display:grid;grid-template-columns:1fr 26px 84px;gap:8px;align-items:center;background:#FBEDEC;border-left:4px solid #b3261e;border-radius:6px;padding:6px 8px}
.nyr .ic,#clegend .ic{width:17px;height:17px;display:block}.chn{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px 6px}.chn .c{display:inline-flex;align-items:center;gap:3px}
.chn .c span{font-family:ui-monospace,Menlo,monospace;font-size:12.5px}.unk{font-size:11px;color:#6b716d;border:1px solid #D9DFDB;border-radius:999px;padding:0 6px}
.cb{font-size:12px;font-weight:700;color:#fff;background:#1D5B8C;border-radius:6px;padding:6px 0;text-align:center}
.foot{font-size:12px;color:#5B6661;text-align:center}.foot a{color:#0E6E5C;font-weight:600}
@media (max-width:860px){main{padding:12px 12px calc(80px + env(safe-area-inset-bottom))}.g3,.g4{grid-template-columns:minmax(0,1fr)}.calls,.rt{grid-column:span 12}}
</style></head><body><main>
__PREVIEW__
<div class=strip id=ck hidden><span class=big id=ckbig>Check karein</span><span id=ckchips style="display:contents"></span><a class=all id=ckall href="/finance/checks">sab kholiye &rarr;</a></div>
<div class=hd><span class=nm>Shavez <span class=sub id=day></span></span><span class=pg id=pg hidden><span class=tr><span class=fl id=pgf></span></span><b id=pgn></b> ho gaye</span></div>

<div class=g3>
 <div class="card c1" id=c1><div class=ch><span class=t id=c1t style="color:#B23A2E">Subah ki entries</span><a href="/finance/aaj" style="color:#B23A2E">kholiye &rarr;</a></div><div id=c1b><span class=mut style="font-size:13px">…</span></div></div>
 <div class="card c2"><div class=ch><span class=t id=c2t style="color:#1D5B8C">Aaj ka kaam</span><a href="/finance/aaj" style="color:#1D5B8C">kholiye &rarr;</a></div><div id=c2b><span class=mut style="font-size:13px">…</span></div></div>
 <div class="card c3"><div class=ch><span class=t id=c3t style="color:#5B3E96">Mahine ka kaam</span><a href="/finance/packs/checklist" style="color:#5B3E96">kholiye &rarr;</a></div><div id=c3b><span class=mut style="font-size:13px">…</span></div></div>
</div>

<div class=g12>
 <div class=calls><div class=ch><span style="font-size:14px;font-weight:800">My Call Console<span id=cnet></span> <span id=cmiss style="font-weight:500;font-size:12px;color:#5B6661"></span></span><a href="/portal/console" style="color:#1D5B8C">poora console &rarr;</a></div>
  <div id=clegend style="display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:#3B4642"></div>
  <div id=cbody style="font-size:13px" class=mut>…</div><div id=crows style="display:flex;flex-direction:column;gap:6px"></div></div>
 <div class=rt>
  <a class=slips href="/finance/slips"><span class=cap>Patients · din bhar</span><span style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:18px;font-weight:800">OPD &amp; X-ray/Proc Slips</span><span style="font-size:13px;font-weight:700;color:#1D5B8C">kholiye &rarr;</span></span>
   <span style="display:flex;gap:18px;font-size:13px" id=sl><span class=mut>aaj ki parchi</span></span></a>
  <div class=row2><a class=ipd href="/finance/surgery"><span><b>IPD cases</b> <span class=mut>· surgery</span></span><span class=bl id=ipd></span></a><a class=onl href="/portal/booking" id=onl>Online booking</a></div>
  <div class=nk><b style="color:#7A4E9E">NK Pathology</b><a class=u id=nkb href="/finance/lab/balances">Balance baaki</a><a class=u id=nka href="/finance/lab/r/reports">Adhoore kaam</a><a class=go href="/finance/lab/r">Lab reception entry &rarr;</a></div>
 </div>
</div>

<div class=g4>
 <div class=bx><h2>Docterz &amp; clinic day</h2>
  <a href="/finance/clinic/check/mine"><span>Day check</span><span id=dc></span></a>
  <a href="/finance/clinic/match"><span>Morning match</span><span>kal ka din</span></a>
  <a href="/finance/petty"><span>Bhati aaj</span><span id=bh></span></a>
  <a href="/finance/clinic/day"><span>Docterz Revenue</span><span>din ke hisaab se</span></a>
  <a href="/finance/clinic/register"><span>Docterz daily collection</span><span>cash · UPI · card</span></a>
  <a href="/finance/slips/desk"><span>Docterz evening check</span><span id=ev></span></a></div>
 <div class=bx><h2>Sanjeevni Medicos</h2>
  <a href="/finance/stockmatch"><span>Stock milaan</span><span>orthotics</span></a>
  <a href="/finance/porders"><span>Purchase orders</span><span>order · aaya?</span></a>
  <a href="/finance/returns/desk"><span>Vaapsi Desk</span><span>vaapsi parchi</span></a>
  <a href="/finance/purchase/page/pay"><span>Vendor payments</span><span>NEFT · cheque</span></a>
  <a href="/finance/reports/aaj"><span>Aaj ki reports</span><span>Marg reports</span></a></div>
 <div class=bx><h2>Assets &amp; papers</h2>
  <a href="/portal/forms"><span>Forms &amp; Downloads</span><span>print</span></a>
  <a href="/scanapp"><span>Asset Register</span><span>saaman</span></a>
  <a href="/scanapp/intake"><span>Scan Purchase</span><span>bill ki photo</span></a>
  <a href="/scanapp/rm/log"><span>Repair &amp; maintenance</span><span id=rm>service</span></a></div>
 <div class=bx><h2>Staff</h2>
  <a href="/register/me"><span>Meri attendance</span><span id=att>…</span></a>
  <a href="/register/review"><span>Staff Register</span><span id=sr></span></a></div>
</div>
<div class=foot><a href="__OLD_HOME__">Saare tiles</a></div>
</main>
__UP__
<script>/* __VERSION__ */(function(){
function $(i){return document.getElementById(i);}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function sh(u,d){return (typeof u==='string'&&/^\/(?!\/)/.test(u))?u:d;}
function j(u){return fetch(u,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;});}
function st(e,t,c){e.textContent=t;e.className=c||'';}
/* S1355: the owner's preview ?as=<login> asks each per-login door for that person's answers */
var AS=(function(){try{return new URLSearchParams(location.search).get('as')||'';}catch(e){return '';}})(),Q=AS?('?as='+encodeURIComponent(AS)):'';
var M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],W=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
function p2(n){return ('0'+n).slice(-2);}
function dm(s){var m=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(s||''));return m?(Number(m[3])+'-'+M[Number(m[2])-1]):'';}
function dd(a,b){return Math.round((Date.parse(a)-Date.parse(b))/864e5);}
function iso(d){return d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate());}
var ATT='';
function head(){var d=new Date();$('day').textContent='· '+W[d.getDay()]+' '+p2(d.getDate())+'-'+M[d.getMonth()]+(ATT?(' · '+ATT):'');}
/* ---- Check karein strip */
function ck(){j('/finance/checks/api/bar').then(function(d){var s=$('ck');if(!d||!d.ok||!d.bar||!Number(d.open)){s.hidden=true;return;}
 s.hidden=false;$('ckbig').textContent='Check karein · '+Number(d.open)+' baaki';var go=sh(d.go,'/finance/checks');$('ckall').href=go;
 var C=$('ckchips');C.textContent='';String(d.small||'').split(' · ').forEach(function(p){p=p.trim();if(!p)return;var m=/^(.*?)\s*(\d+)$/.exec(p),a=el('a','chip');a.href=go;
  if(m){a.appendChild(document.createTextNode(m[1]+' '));a.appendChild(el('b',null,m[2]));}else a.textContent=p;C.appendChild(a);});});}
/* ---- the three lists */
function line(t,s,c,href){var a=el(href?'a':'div','ln');if(href)a.href=href;a.appendChild(el('span',null,t));var x=el('span','s '+(c||''),s);a.appendChild(x);return a;}
function fill(box,rows,show,col){box.textContent='';if(!rows.length){box.appendChild(el('span','mut','Kuch baaki nahi ✓'));return;}
 rows.slice(0,show).forEach(function(r){box.appendChild(r);});
 if(rows.length>show){var dt=el('details'),su=el('summary',null,'+ '+(rows.length-show)+' aur ▾ ');su.style.color=col;var y=el('span','mut','(yahin khulega)');y.style.fontWeight='400';su.appendChild(y);dt.appendChild(su);
  var dl=el('div','dl');rows.slice(show).forEach(function(r){dl.appendChild(r);});dt.appendChild(dl);box.appendChild(dt);}}
var LIST={c1:[],c2:[],c3m:[]},PG={done:0,all:0};
function aaj(){j('/finance/aaj/api/list'+Q).then(function(d){
 if(!d||!d.ok){$('c1b').textContent='';$('c1b').appendChild(el('span','mut','Aaj ka kaam abhi nahi khula — kholiye'));$('c2b').textContent='';return;}
 var by={};(d.sections||[]).forEach(function(s){by[s.key]=s.rows||[];});
 var G={c1:[],c2:[],c3m:[]},done=0,all=0,pend=0;
 function put(g,r){var href=sh(r.door,'/finance/aaj');
  if(r.kind==='tick'&&r.later)return;
  if(r.kind==='tick'||r.kind==='done'){all++;var ok=r.kind==='done'||!!r.done;if(ok)done++;G[g].push({o:ok?2:1,n:line(r.text,ok?'✓':'baaki',ok?'gr':'am',href)});return;}
  if(r.kind==='fetch'&&r.fetch&&r.fetch.url){if(/\/finance\/(packs|checks)\//.test(r.fetch.url))return;   /* the strip and the Mahine card carry these */pend++;
   j(r.fetch.url).then(function(x){pend--;var f=r.fetch;
    if(x&&typeof x[f.field]!=='undefined'&&(!f.only_if||x[f.only_if])&&Number(x[f.field]||0)>0){
     var gr=x.green&&x.green.indexOf&&x.green.indexOf(f.field)>=0;all++;if(gr)done++;
     G[g].push({o:gr?2:0,n:line((f.text_field&&x[f.text_field])?String(x[f.text_field]):r.text,gr?'✓':'baaki',gr?'gr':'am',href)});}
    if(!pend)draw();});}}
 (by.first||[]).forEach(function(r){put('c1',r);});
 ['day','comeup','night','week'].forEach(function(k){(by[k]||[]).forEach(function(r){put('c2',r);});});
 (by.month||[]).forEach(function(r){put('c3m',r);});
 function draw(){LIST=G;PG={done:done,all:all};paint();}
 if(!pend)draw();});}
function srt(a){return a.slice().sort(function(x,y){return x.o-y.o;}).map(function(x){return x.n;});}
function paint(){var a1=LIST.c1,a2=LIST.c2;
 var o1=a1.filter(function(x){return x.o<2;}).length,o2=a2.filter(function(x){return x.o<2;}).length;
 $('c1t').textContent='Subah ki entries'+(o1?(' · '+o1+' baaki'):' ✓');$('c1').className='card c1'+(o1?'':' ok');
 $('c2t').textContent='Aaj ka kaam'+(o2?(' · '+o2+' baaki'):' ✓');
 fill($('c1b'),srt(a1),6,'#B23A2E');fill($('c2b'),srt(a2),4,'#1D5B8C');mahDraw();
 var t=PG.all+MH.all,dn=PG.done+MH.done;if(t){$('pg').hidden=false;$('pgn').textContent=dn+'/'+t;$('pgf').style.width=Math.round(100*dn/t)+'%';}}
var MH={rows:[],all:0,done:0,name:'',open:0};
function mahine(){j('/finance/packs/api/checklist').then(function(d){if(!d||!d.ok)return;var T=iso(new Date()),R=[],all=0,done=0,op=0;
 (d.items||[]).forEach(function(x){all++;var s,c,o;
  if(x.done){done++;s='✓ '+dm(x.done_at||x.due);c='gr';o=3;}
  else if(x.late){op++;s=dm(x.due)+' · late '+Math.max(1,dd(T,x.due))+' din';c='rd';o=0;}
  else if(x.due_today){op++;s='aaj';c='bl';o=1;}else{op++;s=dm(x.due);c='bl';o=2;}
  R.push({o:o,d:String(x.due||''),n:line(x.item,s,c,'/finance/packs/checklist')});});
 R.sort(function(a,b){return a.o-b.o||(a.d<b.d?-1:a.d>b.d?1:0);});
 MH={rows:R,all:all,done:done,name:d.month_name||'',open:op};paint();});}
function mahDraw(){var rows=MH.rows.map(function(x){return x.n;}).concat(srt(LIST.c3m));
 var o=MH.open+LIST.c3m.filter(function(x){return x.o<2;}).length;
 $('c3t').textContent='Mahine ka kaam'+(MH.name?(' · '+MH.name):'')+(o?(' · '+o+' baaki'):'');fill($('c3b'),rows,4,'#5B3E96');}
/* ---- calls */
function calls(){j(AS?('/portal/console/api/card/'+encodeURIComponent(AS)+'?span=today'):'/portal/console/api/mycard?span=today').then(function(d){var b=$('cbody');var c=d&&d.ok&&d.card;
 if(!c||!c.figs){b.textContent='Aaj ke calls poore console mein';b.className='mut';$('cnet').textContent='';$('cmiss').textContent='';return;}
 var f=c.figs,n=Number(f.net_missed||0),m=Number(f.missed||0),k=f.missed_known!==false;
 var s=$('cnet');s.textContent=' · net missed: '+n+' patient'+(n===1?'':'s');s.style.color=n?'#b3261e':'#0E6E5C';
 $('cmiss').textContent=k?('· '+m+' missed call'+(m===1?'':'s')+' aaj'):'';
 b.className='';b.textContent=n?'':'Aaj sab se baat ho gayi ✓';b.style.color=n?'#b3261e':'#0E6E5C';b.style.fontWeight='600';});
 /* S1355: the rows, as the console's Needs-you lines (its own icons) */
 j('/portal/console/api/mynetmissed'+Q).then(function(d){var R=$('crows'),L=$('clegend');R.textContent='';L.textContent='';if(!d||!d.ok)return;
  (d.legend||[]).forEach(function(x){if(!x||!x[0])return;var s=el('span');s.style.cssText='display:inline-flex;align-items:center;gap:4px;white-space:nowrap';s.innerHTML=String(x[0]);s.appendChild(document.createTextNode(String(x[1]||'')));L.appendChild(s);});
  (d.rows||[]).forEach(function(r){var w=el('div','nyr'),c1=el('div');c1.style.cssText='display:flex;flex-direction:column;gap:2px';var l1=el('div');l1.style.fontSize='13px';
   l1.appendChild(el('b',null,r.who||''));if(r.unknown){l1.appendChild(document.createTextNode(' '));l1.appendChild(el('span','unk','unknown number'));}
   l1.appendChild(document.createTextNode('  '));var ch=el('span','chn');(r.chain||[]).forEach(function(it,i){if(i){var ar=el('span',null,'→');ar.style.cssText='color:#6b716d;font-size:12px';ch.appendChild(ar);}
    var c=el('span','c');c.innerHTML=String(it.svg||'');c.appendChild(el('span',null,it.t_h||''));ch.appendChild(c);});l1.appendChild(ch);
   l1.appendChild(document.createTextNode('  '));var tx=el('b',null,r.text||'');tx.style.color='#b3261e';l1.appendChild(tx);c1.appendChild(l1);
   if(r.sub){var sb=el('span',null,r.sub);sb.style.cssText='font-size:11.5px;color:#5B6661';c1.appendChild(sb);}w.appendChild(c1);
   var nn=el('b',null,String(r.n||1));nn.style.cssText='font-size:15px;text-align:center';w.appendChild(nn);
   var ph=String(r.phone||'').replace(/[^0-9+]/g,'');if(ph){var cb=el('a','cb','Call back');cb.href='tel:'+ph;w.appendChild(cb);}else w.appendChild(el('span'));R.appendChild(w);});});}
/* ---- his own counts (this page's api) */
function mine(){j('/finance/mine/api'+Q).then(function(d){if(!d)return;var a=d.att||{},t=$('att');
 if(a.ok&&a.inn){ATT='in '+a.at+' ✓';st(t,'in '+a.at+' ✓',a.late?'am':'gr');}else if(a.ok){ATT='';st(t,'abhi nahi','rd');}else{ATT='';st(t,'dekhiye →','');}head();
 var c=d.counts||{},sl=$('sl');if(c.slips){sl.textContent='';[['OPD',c.slips.opd],['X-ray/Proc',c.slips.xp]].forEach(function(p){var s=el('span',null,p[0]+' ');s.appendChild(el('b',null,String(p[1]||0)));sl.appendChild(s);});}
 if(c.ipd_in!=null)st($('ipd'),c.ipd_in?(c.ipd_in+' bhartee'):'koi bhartee nahi','bl');
 if(c.online_today!=null)$('onl').textContent='Online booking · '+c.online_today;
 if(c.physio_today!=null)st($('bh'),c.physio_today+' patient','');
 var s=d.staff||{};if(s.ok)SR.att='aaj '+s.n_in+' / '+s.total+' aaye';srDraw();});}
var SR={att:'',appr:0};
function srDraw(){var e=$('sr');if(SR.appr)st(e,SR.appr+' approve baaki','am');else st(e,SR.att,'');}
function review(){j('/portal/review-counts').then(function(d){SR.appr=(d&&d.show_approve&&Number(d.to_approve||0))||0;srDraw();});}
/* ---- other doors */
function lab(){j('/finance/lab/api/balance_line').then(function(d){var a=$('nkb');if(!d||!d.ok)return;a.href=sh(d.url_staff||d.url,'/finance/lab/balances');a.textContent='';
  a.appendChild(document.createTextNode('Balance baaki '));a.appendChild(el('b',null,String(d.n||0)));if(Number(d.total_p||0))a.appendChild(document.createTextNode(' · Rs '+Math.round(Number(d.total_p)/100).toLocaleString('en-IN')));});
 j('/finance/lab/api/adhoore').then(function(d){var a=$('nka');if(!d||!d.ok)return;a.href=sh(d.url,'/finance/lab/r/reports');a.textContent='';a.appendChild(document.createTextNode('Adhoore kaam '));a.appendChild(el('b',null,String(d.n||0)));});}
function daycheck(){j('/finance/clinic/check/api/mine').then(function(d){var e=$('dc');if(!d||typeof d.open==='undefined'){st(e,'','');return;}var n=Number(d.open||0);st(e,n?(n+' baaki'):'✓ ho gaya',n?'am':'gr');});}
function rm(){j('/scanapp/rm/api/tile').then(function(d){if(d&&d.ok&&d.line)st($('rm'),String(d.line).slice(0,40),'');});}
function ev(){var d=new Date(),sun=d.getDay()===0,h=d.getHours()*60+d.getMinutes(),from=sun?720:1020;st($('ev'),h<from?(sun?'12 baje se':'shaam 5 baje se'):'abhi',h<from?'gy':'bl');}
function all(){head();ck();aaj();mahine();calls();mine();review();lab();daycheck();rm();ev();}
all();setInterval(function(){if(!document.hidden)all();},90000);
document.addEventListener('visibilitychange',function(){if(!document.hidden)all();});
})();</script></body></html>"""
