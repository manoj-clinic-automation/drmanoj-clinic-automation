"""darpan_home.py -- S1476_DARPAN_HOME (the parent, S736, 18-Dec-2026; the owner's 'ok' 18:57 IST on mock-up v4, canvas M2RCeCApPEmLUaUe96GUxZ, board
DarpanMorning). Darpan's own home at /finance/mine: the work is done on the page itself, line by line, without leaving it.

  Top       name . day . own first punch . how many of today's jobs are done.
  Red bar   ONLY what is extra and needs him: an older day's cash, cash a doctor has not received, a medicine alert, the owner's bill question, an order
            sheet that was refused, a returned bill to explain. Nothing waits: no bar.
  Tiles     Subah / Aaj / Mahine ka kaam side by side (count, bar, arrow); the one he taps opens full width under them.
              Subah   the day's shelf counts (Stock milaan's roster) and any line of his 'first' section.
              Aaj     Amir's supplier claims, the work given to him by name, his day / week lines.
              Mahine  the home medicines' count in place; the other monthly lines open their page.
  Sanjeevni Kal ka cash (how much, to whom, the reason when short) . Pichhle din ka cash . Aaj ka hisaab (the evening sheet, S1755) . Order . Orthotic kam hai (only when asked) . Pehle bechiye.
  Tiles     Scan karein . Vaapsi Desk . Meri attendance; everything else under 'Saare tiles'.

WHAT IT READS: api() below, in one answer, through the owning modules' own readers (darpan_kal, stock_watch, month_jobs, pharm_alert, expiry_watch,
order_d1053, order_sheet -- Sanjeevni's; no table of theirs is read here except the last handovers and their audit), each part alone: one that fails says so
on its line and the others stand. The list itself is the one Aaj ka kaam door, /finance/aaj/api/list.
WHAT IT WRITES: nothing of its own. Every save goes to the door that already takes it (the cash, the count, the claim, the tick, the month's count, the
alert, the orthotic answer), from his login; in the owner's preview no button saves.
THE ORDER is only named here and opened on its own page; the card with its lines comes when Sanjeevni's read door is there (agreed on the board, 18-Dec).
Off: touch /root/finance/_off/S1476 -- the old tiles and the old bar on three pages, as before. No patient name or number in this file or on this page."""
import datetime as dt
import sys

import home_foot

KIT = "S1476_DARPAN_HOME"
VERSION = "S1789"                                          # S1755: his evening sheet; S1789: the month's list in his red box (Sanjeevni S830)
LOGIN = "darpan"
UNIT = "medical"
PARTY = {"dr_manoj": "Dr Manoj", "dr_bhawna": "Dr Bhawna"}
EOD_FROM = "18:00"                                          # S1755: from this hour the day sheet is one of his open jobs
LATE_DAYS = 30                                             # how far back a short day without its reason, or cash not received, is still asked


def _con():
    bh = sys.modules.get("bhawna_home")
    if bh is None or getattr(bh, "_db", None) is None:
        raise RuntimeError("no_db")
    return bh._db()


# ------------------------------------------------------------------ the cash
def _sum(K, con, iso):
    """One day's arithmetic in four figures; what is neither sale, home / procedure nor online stands as 'other'."""
    c = K.compute_day(con, iso)
    if not c.get("applied") or c.get("expected_p") is None:
        return dict(applied=False)
    s, h, o, x = (int(c.get(k) or 0) for k in ("net_sale_p", "home_p", "online_p", "expected_p"))
    h += int(c.get("proc_p") or 0)
    return dict(applied=True, sale_p=s, home_p=h, online_p=o, other_p=x - (s - h - o), expected_p=x, prov=bool(c.get("online_provisional")))


def _again(con, a):
    """Has Darpan written the day again since the doctor said it was not received?"""
    return bool(con.execute("SELECT 1 FROM darpan_kal_audit WHERE action='handover' AND at>? AND detail LIKE ? LIMIT 1",
                            (str(a["at"]), '%"date": "' + a["date"] + '"%')).fetchone())


def cash(con, today):
    import darpan_kal as K                                 # noqa: PLC0415 -- the finance app's own module, already mounted
    y = (today - dt.timedelta(days=1)).isoformat()
    since = (today - dt.timedelta(days=LATE_DAYS)).isoformat()
    tol = K._int_setting(con, "darpan_kal.tolerance_p", 5000)
    new = {d["date"]: d for d in K.s1370_mine(con)}
    back = {a["date"]: a for a in K.s1328_asks(con) if a["kind"] == "not_received" and not _again(con, a)}
    rows = [dict(r) for r in con.execute(
        "SELECT business_date, handed_p, handed_to, expected_p, diff_p, reason, state, owner_decision, received_at, updated_at FROM darpan_kal_day "
        "WHERE unit=? AND handed_p IS NOT NULL AND business_date>=? ORDER BY business_date DESC", (UNIT, since))]
    by = {r["business_date"]: r for r in rows}

    def short(r):
        return bool(r["state"] == "open" and not r["received_at"] and not r["owner_decision"] and (r["reason"] or "none") == "none"
                    and r["diff_p"] is not None and int(r["diff_p"]) < -tol)

    def shown(iso, kind):
        r = by.get(iso)
        out = dict(date=iso, kind=kind, **_sum(K, con, iso))
        if r:
            out.update(handed_p=int(r["handed_p"]), to=r["handed_to"], at=str(r["updated_at"] or "")[:16], received=bool(r["received_at"]),
                       can_fix=not r["received_at"] and r["owner_decision"] not in ("accept", "reject"))
        if iso in new:
            out["reminded"] = bool(new[iso].get("reminded"))
        return out

    def kind_of(iso):
        r = by.get(iso)
        return "back" if iso in back else ("new" if iso in new else ("short" if r and short(r) else None))

    e = con.execute("SELECT status FROM day_entry WHERE unit=? AND business_date=?", (UNIT, y)).fetchone()
    k = kind_of(y)
    if k:
        kal = dict(shown(y, k), due=True)
    elif y in by:
        kal = dict(shown(y, "done"), due=False)
    elif e is None:                                        # the day's sale report has not come: he may write, he is not yet asked
        kal = dict(date=y, kind="wait", due=False, applied=False)
    else:
        kal = dict(date=y, kind="none", due=False, closed=(e["status"] == "closed_holiday"))
    old = sorted({d for d in list(new) + list(back) + [r["business_date"] for r in rows if short(r)] if d != y})
    last = [dict(date=r["business_date"], handed_p=int(r["handed_p"]), to=r["handed_to"], received=bool(r["received_at"]), back=r["business_date"] in back)
            for r in rows if r["business_date"] != y][:7]
    return dict(kal=kal, old=[shown(d, kind_of(d)) for d in old][:8], last=last, tol_p=tol,
                owed=[dict(date=o["business_date"], amount_p=int(o["amount_p"])) for o in K._owed(con)][:5])


# ------------------------------------------------------------------ the rest, each from its owner's reader
def ginti(con, today):
    import stock_watch as W                                # noqa: PLC0415
    return [dict(id=r["id"], item=r["item"], why=r["reason_hi"], pack=r["pack"], packing=r["packing"], whole=r["whole_hi"], done=bool(r["answered_at"]),
                 qty=r["qty_hi"], can_fix=bool(r["can_fix"] and r["by"] in ("", LOGIN))) for r in W.roster_view(con, today)["items"]]


def claims(con, _today):
    import darpan_kal as K                                 # noqa: PLC0415
    return [dict(id=c["id"], supplier=c["supplier"], bill=c["bill_no"], date=c["bill_date"], amount_p=c["amount_p"], reason=c["reason_hi"],
                 talked=c["state"] == "contacted") for c in K._s446_claims(con)]


def asks(con, _today):
    """What somebody asks him: the owner's bill question, and the steps of the medicine alerts."""
    import darpan_kal as K                                 # noqa: PLC0415
    import pharm_alert as P                                # noqa: PLC0415
    return dict(mw=[dict(id=a["id"], text=a["text"], answers=a["answers"]) for a in K._s815_mw_ask(con, ("staff", None))],
                alerts=[dict(id=s["id"], title=s["title_hi"], body=s["body_hi"], need=s["need"], btns=s["btns"]) for s in P.open_for(con, LOGIN)])


def wapsi(con, today):
    """Returned bills of yesterday that carry a flag and have no answer yet (answered on Kal ka hisaab)."""
    import darpan_kal as K                                 # noqa: PLC0415
    return dict(n=sum(1 for f in K._returns_for(con, (today - dt.timedelta(days=1)).isoformat())["flagged"] if not f["answered"]))


def ghar(con, today):
    import month_jobs as M                                 # noqa: PLC0415
    st = M.home_state(con, today)
    c = st["count"]
    return dict(month=st["month"], name=M.mname(st["month"]), due=bool(st["due"]), saved=str(c["saved_at"])[:16] if c is not None else "",
                items=[dict(id=i["id"], name=i["name"], need=M.qty(i["need"]), unit=i["unit"]) for i in st["items"]] if st["due"] else [])


def order(con, _today):
    """Only whether the newest sheet waits for his OK, and the day the OK was given -- Sanjeevni's own two functions."""
    import order_d1053 as O                                # noqa: PLC0415
    key, sheet = O.sheet_now(con)
    fr = O.final_row(con, key)
    return dict(wait=bool(O.locked(con)), sheet=str((sheet or {}).get("taken_at") or "")[:10], ok_at=str((fr or {}).get("at") or "")[:16])


def eod(con, today):
    """S1755: his end-of-day sheet (darpan_eod.py, Sanjeevni's): has the evening's Marg report come, is the sheet saved, and when."""
    import darpan_eod as E                                 # noqa: PLC0415 -- mounted by darpan_kal; absent or switched off = the line says so
    if E.is_off():
        return dict(off=True)
    iso = today.isoformat()
    s = E.final_sheet(con, iso)
    return dict(off=False, came=bool(E.export_state(con, iso)["came"]), saved=str((s or {}).get("printed_at") or "")[11:16],
                late=dt.datetime.now().strftime("%H:%M") >= EOD_FROM)


def ortho(con, _today):
    import darpan_kal as K                                 # noqa: PLC0415
    o = K._ortho_short_safe(con)
    if not o.get("ok"):
        if o.get("error"):
            raise RuntimeError(o["error"])
        return dict(items=[], yes_at="", no_at="")
    return dict(items=[dict(item=i["item"], short=i["short"], approx=i["approx"]) for i in o.get("items") or []], who=o.get("who") or "",
                yes_at=o.get("yes_at") or "", no_at=o.get("no_at") or "")


def bechiye(con, today):
    import expiry_watch as X                               # noqa: PLC0415
    return [dict(label=g["label"], rows=[dict(item=r["item"], batch=r["batch"], stock=r["stock"]) for r in g["rows"]]) for g in X.darpan_groups(con, today)]


def jobs(con, today):
    """S1789: the pharmacy work that stands in his red box until it is done (staff_jobs.py, Sanjeevni's)."""
    import staff_jobs as J                                 # noqa: PLC0415
    return [dict(key=j["key"], text=j["text"], sub=" · ".join(x for x in (j["sub"], J.age(j["since"], today, True)) if x), href=j["href"]) for j in J.jobs(con, LOGIN)]


PARTS = (("jobs", jobs), ("cash", cash), ("ginti", ginti), ("claims", claims), ("asks", asks), ("wapsi", wapsi), ("ghar", ghar), ("order", order), ("eod", eod), ("ortho", ortho),
         ("bechiye", bechiye))


def api(login, today):
    """/finance/mine/api for his login (and the owner's preview of it): everything the page draws, each part alone."""
    import staff_home                                      # noqa: PLC0415 -- the own-punch reader of every staff home
    out = staff_home.own_punch(login, today)
    out.update(version=VERSION, today=today.isoformat(), fail=[])
    try:
        con = _con()
    except Exception:                                      # noqa: BLE001
        out["fail"] = [k for k, _f in PARTS]
        return out
    for key, fn in PARTS:
        try:
            out[key] = fn(con, today)
        except Exception as ex:                            # noqa: BLE001 -- this line says so; the others stand
            out["fail"].append(key)
            print("S1476 %s: %r" % (key, ex), file=sys.stderr)
            try:
                if con.in_transaction:
                    con.rollback()
            except Exception:                              # noqa: BLE001
                pass
    return out


# ------------------------------------------------------------------ the page
def page(login, preview=False):
    f = home_foot.frame()
    return (HOME_HTML.replace("__PREVIEW__", home_foot.preview("Darpan", LOGIN) if preview else "")
            .replace("__PUSH__", "" if preview else '<script src="/portal/push/lab.js" defer></script>')
            .replace("__FOOT__", home_foot.foot("hi", preview, "/portal?tiles=1", f.HOMES[login]["help"] if f else ""))
            .replace("__VERSION__", VERSION))


HOME_HTML = r"""<!doctype html><html lang=hi><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name=apple-mobile-web-app-capable content=yes>
<title>Darpan</title>
<script>window.__ckbar=1;/* this page has its own red bar */</script>
<style>
*{box-sizing:border-box}body{margin:0;background:#F4F6F5;font-family:Inter,-apple-system,system-ui,sans-serif;color:#161C1A;-webkit-text-size-adjust:100%}
a{text-decoration:none;color:inherit}button{font-family:inherit;cursor:pointer}[hidden]{display:none!important}
main{max-width:1180px;margin:0 auto;padding:10px 10px calc(24px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:8px}
.hd{display:flex;align-items:center;justify-content:space-between;gap:8px}h1{margin:0;font-size:18px;font-weight:800;min-width:0}h1 span{font-weight:400;color:#5B6661;font-size:14px}
.pg{display:inline-flex;align-items:center;gap:6px;font-size:13px;white-space:nowrap}.tr{display:inline-block;width:54px;height:8px;background:#DCE3DF;border-radius:4px;overflow:hidden}.tr i{display:block;height:100%;width:0;background:#0E6E5C}
.red{background:#B3261E;color:#fff;border-radius:12px;padding:9px 10px 10px;display:flex;flex-direction:column;gap:8px}.pl{display:flex;flex-wrap:wrap;align-items:center;gap:7px}
.pill{min-height:42px;border:0;border-radius:10px;background:#fff;color:#8E1B14;font-size:13.5px;font-weight:800;padding:0 6px 0 12px;display:inline-flex;align-items:center;gap:8px;text-align:left}
.rf{background:#fff;color:#161C1A;border-radius:10px;padding:10px;display:flex;flex-direction:column;gap:8px}.rf>b{font-size:14px}
.t3{display:flex;gap:6px}.t3 button{flex:1 1 0;min-width:0;text-align:left;color:#161C1A;border-radius:11px;border:2px solid;padding:8px 7px 9px 8px;display:flex;flex-direction:column;gap:8px}
.t3 .a{display:flex;align-items:center;justify-content:space-between;gap:4px;width:100%}.t3 .n{font-size:13.5px;font-weight:800;line-height:1.2;white-space:nowrap}
.t3 .b{display:flex;align-items:center;gap:7px;width:100%;min-height:17px}.t3 .br{flex:1;height:8px;background:rgba(22,28,26,.14);border-radius:4px;overflow:hidden}.t3 .br i{display:block;height:100%;border-radius:4px}.t3 .b b{font-size:13px}.t3 .b span.k{font-size:12px;color:#5B6661}
.pan{border-radius:11px;border:2px solid;padding:0 10px 2px;overflow:hidden}.pan>div,.box>div{margin-top:-1px}
.it{border-top:1px solid rgba(22,28,26,.12)}.ln{width:100%;background:transparent;border:0;padding:5px 0;color:#161C1A;text-align:left;display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:14px;min-height:48px}
.ln .x{flex:1 1 0;min-width:0;overflow-wrap:anywhere}.ln .x small{font-size:13px;color:#5B6661}.ln .w{font-weight:800;font-size:12.5px;white-space:nowrap}
.bd{display:flex;flex-direction:column;gap:8px;padding:2px 0 12px}.nt{font-size:12.5px;color:#3B4642;line-height:1.4}.er{font-size:12.5px;font-weight:800;color:#B23A2E}
.c{flex:0 0 auto;border-radius:99px;display:inline-flex;align-items:center;justify-content:center;color:#fff;font-weight:800}.c svg{display:block}
.fx{display:flex;gap:8px;align-items:flex-end}.fx>*{flex:1 1 0;min-width:0}.fx>.s{flex:0 0 auto}
.btn{min-height:44px;border-radius:9px;font-size:13.5px;font-weight:800;padding:0 14px;border:1px solid #0E6E5C;background:#0E6E5C;color:#fff;display:inline-flex;align-items:center;justify-content:center;text-align:center}
.btn.alt{background:#fff;border-color:#B9C4BE;color:#161C1A}.btn.l{justify-content:flex-start;text-align:left;font-weight:600}.btn.sure{background:#B23A2E;border-color:#B23A2E;color:#fff}.btn:disabled{opacity:.55}
.btn.who{border:2px solid #1D5B8C;background:#fff;color:#1D5B8C}.btn.who.on{background:#1D5B8C;color:#fff}
label.f{display:flex;flex-direction:column;gap:3px;font-size:12px;color:#5B6661}input{font-family:inherit;width:100%;min-width:0;min-height:44px;border:1px solid #A9B5AF;border-radius:9px;background:#fff;color:#161C1A;font-size:17px;font-weight:700;padding:0 10px}input::placeholder{color:#98A29D;font-weight:400}
.sj{background:#EAF5F2;border:1px solid #C6E3DA;border-radius:12px;padding:8px;display:flex;flex-direction:column;gap:7px}.sh{display:flex;align-items:center;justify-content:space-between;min-height:26px;padding:0 4px}.sh h2{margin:0;font-size:15.5px;font-weight:800;color:#0E6E5C}.sh span{font-size:12.5px;font-weight:800}
.box{background:#fff;border:1px solid #C6E3DA;border-radius:10px;padding:0 10px;overflow:hidden}.r2{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:38px;border-top:1px solid #EEF2F0;font-size:13px}.r2 span:last-child{font-weight:800;font-size:12.5px;white-space:nowrap}.gh{font-size:13px;font-weight:800;color:#0E6E5C;padding:6px 0 4px}
.md{display:flex;align-items:center;gap:8px;font-size:13px}.md span{flex:1;min-width:0}.md small{font-size:13px;color:#5B6661}.md input{width:84px;flex:0 0 auto;font-size:15px}
.tl{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.tl a{display:flex;align-items:center;min-height:44px;padding:2px 8px;background:#fff;border:1px solid #D9DFDB;border-radius:9px;font-size:11.5px;font-weight:800;line-height:1.25}
.g{color:#0E6E5C}.am{color:#A9730E}.rd{color:#B23A2E}.gy{color:#5B6661}.bl{color:#1D5B8C}
.two{display:flex;flex-direction:column;gap:8px}.two>div{display:flex;flex-direction:column;gap:8px;min-width:0}
#say{position:fixed;left:12px;right:12px;bottom:14px;z-index:60;max-width:520px;margin:0 auto;background:#161C1A;color:#fff;border-radius:12px;padding:12px 14px;font-size:14px;line-height:1.4;font-weight:600}#say.bad{background:#8E1B14}
@media (min-width:860px){main{padding:14px 20px 24px;gap:10px}.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start}}
</style></head><body><main>
__PREVIEW__
<div class=hd><h1>Darpan <span id=day></span></h1><span class=pg id=pg hidden><span class=tr><i id=pgf></i></span><b id=pgn></b></span></div>
<section class=red id=red hidden aria-label="Dhyan dijiye"></section>
<div class=two><div><div class=t3 id=t3></div><div id=pan></div></div>
<div><section class=sj><div class=sh><h2>Sanjeevni</h2><span id=sjn></span></div><div class=box id=bcash hidden><div></div></div><div class=box id=border><div></div></div><div class=box id=bsell hidden><div></div></div></section>
<div class=tl><a href="/scanapp/intake">Scan karein</a><a href="/finance/returns/desk">Vaapsi Desk</a><a href="/register/me">Meri attendance</a></div></div></div>
__FOOT__
</main><div id=say role=status hidden></div>
<script>/* __VERSION__ */(function(){
function $(i){return document.getElementById(i);}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function sh(u,d){return (typeof u==='string'&&/^\/(?!\/)/.test(u))?u:d;}
function get(u){return fetch(u,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;});}
var AS=(function(){try{return new URLSearchParams(location.search).get('as')||'';}catch(e){return '';}})(),Q=AS?('?as='+encodeURIComponent(AS)):'';
var MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],WD=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
function dm(s){var m=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(s||''));return m?(Number(m[3])+' '+MON[Number(m[2])-1]):'';}
function rs(p){var n=Math.round(Number(p||0)/100);return (n<0?'−':'')+'₹'+Math.abs(n).toLocaleString('en-IN');}
var WHO={dr_manoj:'Dr Manoj',dr_bhawna:'Dr Bhawna'};
/* S: what is open on the screen, and what he has typed; it stays through every refresh */
var D=null,L=null,FE={},CK=0,S={sec:null,item:'',ex:'',f:{},to:{},less:{},msg:{},re:{},arm:'',fold:{}},BUSY=false;
function say(t,bad){var s=$('say');s.textContent=t;s.className=bad?'bad':'';s.hidden=false;clearTimeout(say.h);say.h=setTimeout(function(){s.hidden=true;},bad?7000:4500);}
/* every save goes through here: one at a time, never from the owner's preview */
function send(u,body,then,form){if(AS){say('Preview only. Darpan saves this from his own login.');return;}if(BUSY)return;BUSY=true;draw();say('Save ho raha hai…');
 var o={method:'POST',credentials:'same-origin'};if(form)o.body=new URLSearchParams(body);else{o.headers={'Content-Type':'application/json'};o.body=JSON.stringify(body);}
 fetch(u,o).then(function(r){if(form)return {ok:r.ok,url:r.url};return r.json().catch(function(){return null;}).then(function(j){return j?j:{ok:false};});}).catch(function(){return {ok:false,net:1};}).then(function(j){BUSY=false;S.arm='';
  if(j&&j.ok)then(j);else{say(j&&j.net?'Internet nahi mila. Save nahi hua, dobara dabaiye.':((j&&j.message)||'Save nahi hua. Dobara dabaiye.'),1);load();}draw();});}
/* ---------------------------------------------------------------- pieces */
var CV='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>';
function circ(k,col,z){var c=el('span','c');z=z||32;c.style.width=c.style.height=z+'px';c.setAttribute('aria-hidden','true');if(k==='ok'){c.style.background='#DDEFE4';c.style.color='#1E7A45';c.style.fontSize=(z/2)+'px';c.textContent='✓';return c;}
 c.style.background=col||'#0E6E5C';c.innerHTML=CV;c.firstChild.style.transform=k==='up'?'rotate(180deg)':(k==='go'?'rotate(-90deg)':'');return c;}
function btn(t,fn,c){var b=el('button','btn '+(c||''),t);b.type='button';b.disabled=BUSY;b.onclick=fn;return b;}
function sure(id,t,fn,c){var on=S.arm===id,b=btn(on?'Pakka? Dobara dabaiye':t,function(){if(S.arm!==id){S.arm=id;clearTimeout(sure.h);sure.h=setTimeout(function(){S.arm='';draw();},5000);draw();return;}fn();},on?'sure':c);return b;}
function inp(k,lab,ph,txt){var l=el('label','f',lab),i=el('input');i.type='text';i.inputMode=txt?'text':'numeric';i.autocomplete='off';i.placeholder=ph||'';i.value=S.f[k]||'';i.dataset.k=k;
 i.oninput=function(){if(!txt)i.value=i.value.replace(/[^0-9]/g,'');S.f[k]=i.value;if(S.msg[k])delete S.msg[k];};l.appendChild(i);return l;}
function row(){var d=el('div','fx');for(var i=0;i<arguments.length;i++)if(arguments[i])d.appendChild(arguments[i]);return d;}
function nt(t,c){return el('span',c||'nt',t);}
function link(t,u,c){var a=el('a','btn '+(c||'alt'),t);a.href=u;return a;}
/* a job: {k, t (words), s (grey words), w (state), c (its colour), done, href, body(box)} */
function drawJob(j,open,tap){var w=el('div','it'),h=el(j.href?'a':'button','ln'),x=el('span','x');if(j.href)h.href=j.href;else{h.type='button';h.setAttribute('aria-expanded',open?'true':'false');h.onclick=tap;}
 x.appendChild(j.b?el('b',null,j.t):document.createTextNode(j.t));if(j.a)x.appendChild(document.createTextNode(j.a));if(j.s){x.appendChild(document.createTextNode(' '));x.appendChild(el('small',null,j.s));}h.appendChild(x);
 if(j.w)h.appendChild(el('span','w '+(j.c||'am'),j.w));h.appendChild(j.href?circ('go'):((j.done&&!open)?circ('ok'):circ(open?'up':'down')));if(j.href||j.body)w.appendChild(h);else{h.disabled=true;w.appendChild(h);}
 if(open&&j.body){var b=el('div','bd');j.body(b);w.appendChild(b);}return w;}
/* ---------------------------------------------------------------- the forms */
var WHY=[['home_not_in_print','Ghar ya procedure ki dawa printout mein nahi thi'],['online_not_on_pos','UPI par aaya, par dikha nahi'],['return_cash','Vaapsi nakad di'],['carried','Baaki kal dunga']];
function party(id,x){return S.to[id]||x.to||'dr_bhawna';}
function saveCash(id,x,amt,to,why,note){var b={date:x.date,handed_p:amt,handed_to:to};if(why)b.reason=why;if(note)b.reason_note=note;
 send('/finance/darpan/kal/api/handover',b,function(j){if(j.needs_reason&&!why){S.less[id]=[amt,to,Math.abs(Number(j.diff_p||0))];load();return;}
  delete S.less[id];delete S.re[id];delete S.f[id];delete S.f[id+'n'];var d=Number(j.diff_p||0);
  say(dm(x.date)+' ka cash likh diya: '+rs(amt)+', '+WHO[to]+(d>((D&&D.cash)||{}).tol_p?('. '+rs(d)+' zyada hai, hisaab mein aa gaya.'):''));done(id);});}
function cashForm(id,x){return function(b){
 var T=((D&&D.cash)||{}).tol_p||5000;
 if(x.kind==='back')b.appendChild(nt('Aapne likha tha: '+rs(x.handed_p)+', '+WHO[x.to]+' ko. Wahan se kaha gaya hai ki yeh cash nahi mila. Dobara dekh kar likhiye.'));
 if(x.applied){var s='Bikri '+rs(x.sale_p)+(x.home_p?(' − ghar / procedure '+rs(x.home_p)):'')+' − online '+rs(x.online_p)+(x.other_p?((x.other_p<0?' − aur ':' + aur ')+rs(Math.abs(x.other_p))):'')+' = ',n=nt(s);n.appendChild(el('b',null,rs(x.expected_p)));n.appendChild(document.createTextNode(' hona chahiye'));b.appendChild(n);}
 else b.appendChild(nt('Is din ki bikri ki report abhi nahi aayi. Cash likh sakte hain, hisaab report aate hi milega.'));
 var L3=S.less[id];if(!L3&&x.kind==='short'&&!S.re[id])L3=[x.handed_p,x.to,x.expected_p-x.handed_p];
 if(L3){b.appendChild(nt(rs(L3[2])+' kam. Wajah chuniye:','er'));WHY.forEach(function(w){b.appendChild(btn(w[1],function(){saveCash(id,x,L3[0],L3[1],w[0]);},'alt l'));});
  b.appendChild(row(inp(id+'n','Kuch aur','do shabd likhiye',1),(function(){var q=btn('Save',function(){var t=(S.f[id+'n']||'').trim();if(!t){say('Do shabd likhiye, kya hua?',1);return;}saveCash(id,x,L3[0],L3[1],'other',t);});q.className+=' s';return q;})()));
  b.appendChild(btn('Amount galat likha, badlo',function(){delete S.less[id];S.f[id]=String(Math.round(L3[0]/100));S.re[id]=1;draw();},'alt'));return;}
 b.appendChild(inp(id,'Kitna cash diya?','₹'));var p=party(id,x),r=el('div','fx');[['dr_bhawna','Dr Bhawna'],['dr_manoj','Dr Manoj']].forEach(function(q){var z=btn(q[1],function(){S.to[id]=q[0];draw();},'who'+(p===q[0]?' on':''));z.setAttribute('aria-pressed',p===q[0]?'true':'false');r.appendChild(z);});b.appendChild(r);
 b.appendChild(btn('Likh dijiye',function(){var v=(S.f[id]||'').trim();if(v===''){S.msg[id]='Cash ka amount likhiye';draw();return;}var a=Number(v)*100,d=x.applied?x.expected_p-a:0;
  if(d>T){S.less[id]=[a,p,d];draw();return;}saveCash(id,x,a,p);}));
 if(S.msg[id])b.appendChild(nt(S.msg[id],'er'));};}
function gintiForm(g){var id='g'+g.id;return function(b){if(g.done&&!g.can_fix){b.appendChild(nt('Likha hai: '+g.qty));return;}
 b.appendChild(nt(g.done?('Likha hai: '+g.qty+'. Galat ho to sahi ginti likhiye.'):('Shelf par gin kar likhiye.'+(g.pack>1?(' 1 strip = '+g.pack+'.'):''))));
 var s=btn(g.done?'Badal do':'Save',function(){var o={roster_id:g.id},a=S.f[id+'s']||'',t=S.f[id+'t']||'';if(a===''&&t===''){S.msg[id]='Ginti likhiye. Ek bhi nahi hai to 0.';draw();return;}
  if(g.pack>1){o.strips=a;o.loose=t;}else o.pcs=a;send('/finance/stockmatch/api/spot'+(g.done?'/fix':''),o,function(j){delete S.f[id+'s'];delete S.f[id+'t'];say((j.saved&&j.saved.message)||'Likh liya');done();});});s.className+=' s';
 b.appendChild(g.pack>1?row(inp(id+'s','Strip','0'),inp(id+'t','Khuli tablet','0'),s):row(inp(id+'s',g.whole||'nag','0'),s));if(S.msg[id])b.appendChild(nt(S.msg[id],'er'));};}
function claimForm(c){return function(b){b.appendChild(nt([c.supplier,c.bill?('bill '+c.bill):'',c.amount_p?rs(c.amount_p):'',c.reason].filter(Boolean).join(' · ')));
 function a(w,t){return function(){send('/finance/darpan/kal/api/claim-answer',{id:c.id,answer:w},function(){say(t);done();});};}
 b.appendChild(row(c.talked?null:btn('Baat ho gayi',a('baat_hui','Likh liya: supplier se baat ho gayi')),sure('cl'+c.id,'Credit mil gaya',a('mil_gaya','Likh liya: credit mil gaya'),'alt')));};}
function taskForm(t){return function(b){if(t.text.length>60)b.appendChild(nt(t.text));(t.notes||[]).slice(-2).forEach(function(n){if(n.note)b.appendChild(nt(n.by_name+': '+n.note));});
 b.appendChild(row(btn('Tick karein',function(){send('/finance/aaj/api/tick',{task:t.id,act:'done'},function(){say('Tick lag gaya');done();});}),link('Nahi ho paya','/finance/aaj'+Q)));};}
function tickForm(r){return function(b){if(r.how)b.appendChild(nt(r.how));b.appendChild(btn('Tick karein',function(){send('/finance/aaj/api/tick',{id:r.id},function(){say('Tick lag gaya');done();});}));};}
function gharForm(g){return function(b){b.appendChild(nt('Ghar mein kitni bachi hai, likhiye.'));g.items.forEach(function(i){var d=el('div','md'),s=el('span');s.appendChild(el('b',null,i.name));s.appendChild(el('small',null,' chahiye '+i.need+(/^[A-Za-z ]+$/.test(i.unit||'')?(' '+i.unit.toLowerCase()):'')));
  var q=inp('h'+i.id,'','bachi').lastChild;q.setAttribute('aria-label',i.name+', kitni bachi');d.appendChild(s);d.appendChild(q);b.appendChild(d);});
 b.appendChild(btn('Save',function(){var o={m:g.month},miss=0;g.items.forEach(function(i){var v=(S.f['h'+i.id]||'').trim();if(v==='')miss++;o['left_'+i.id]=v;});if(miss){say('Har dawa ke aage likhiye. Kuch nahi bacha to 0.',1);return;}
  send('/finance/monthjobs/home',o,function(j){if(!/msg=saved/.test(j.url||'')){say('Save nahi hua. Dobara dabaiye.',1);return;}g.items.forEach(function(i){delete S.f['h'+i.id];});say('Home medicines ki ginti save ho gayi');done();},1);}));};}
function orthoForm(o){return function(b){b.appendChild(nt('Yeh kam hai'+(o.who?(', '+o.who+' se'):'')+'. Mangwana hai?'));
 function it(x){return {item:x.item,qty:x.short};}function go(a,xs,t){send('/finance/darpan/kal/api/ortho',{action:a,items:xs.map(it)},function(){say(t);if(a!=='remove')done('ot');else load();});}
 o.items.forEach(function(x){var d=el('div','r2'),s=el('span');s.appendChild(el('b',null,x.item));s.appendChild(document.createTextNode(' · '+(x.approx?'lagbhag ':'')+x.short));d.appendChild(s);if(o.items.length>1){var z=sure('or'+x.item,'Hatao',function(){go('remove',[x],x.item+' hata diya');},'alt');d.appendChild(z);}b.appendChild(d);});
 b.appendChild(row(btn('Haan, mangwaiye',function(){go('yes',o.items,'Reception ko bhej diya');}),btn('Is baar nahi',function(){go('no',o.items,'Theek hai, is baar nahi');},'alt')));};}
/* ---------------------------------------------------------------- the jobs of every part */
function failed(k){return !D||(D.fail||[]).indexOf(k)>=0;}
function FAIL(k,t,u){return {k:k,t:t,w:'abhi nahi khula',c:'rd',href:u};}
var NAME={'darpan.gaadiyan':'Gaadiyan','darpan.paper_renewal':'Kaagaz ki yaad','darpan.bws_check':'Mahine ke bill: reception ka milan dekhiye','darpan.vehicle_check':'Gaadi ki jaanch','darpan.home_meds':'Home medicines'};
/* drawn from their own reader above, not from the list's line */
var OWN={'darpan.cash_handover':'cash','darpan.pharm_alerts':'asks','darpan.amir_claims':'claims','darpan.home_meds':'ghar','darpan.order_review':'order','darpan.spot_count':'ginti'};
var MONTHLY={'darpan.gaadiyan':1,'darpan.paper_renewal':1,'darpan.bws_check':1};
function parts(){var P={ex:[],subah:[],aaj:[],mah:[],sj:[]},T=(D&&D.today)||'';
 /* red: extra only */
 if(!failed('jobs'))(D.jobs||[]).forEach(function(x){P.ex.push({k:x.key,t:x.text,body:function(b){if(x.sub)b.appendChild(nt(x.sub));b.appendChild(link('List kholiye',sh(x.href,'/finance/porders')));}});});
 if(!failed('cash'))D.cash.old.forEach(function(x){var id='o'+x.date;P.ex.push({k:id,t:dm(x.date)+(x.kind==='back'?' ka cash nahi mila':(x.kind==='short'?' ka cash kam: wajah':' ka cash')),body:cashForm(id,x)});});
 if(!failed('asks')){D.asks.mw.forEach(function(a){P.ex.push({k:'m'+a.id,t:'Dr Manoj ka sawaal',body:function(b){b.appendChild(nt(a.text));var r=el('div','fx');a.answers.forEach(function(q){r.appendChild(sure('m'+a.id+q.code,q.label,function(){send('/finance/darpan/kal/api/mw-ask-answer',{id:a.id,answer:q.code},function(){say('Jawab bhej diya');S.ex='';load();});},'alt'));});b.appendChild(r);}});});
  D.asks.alerts.forEach(function(a){P.ex.push({k:'a'+a.id,t:a.title,body:function(b){String(a.body||'').split('\n').forEach(function(z){if(z)b.appendChild(nt(z));});
   if(a.need==='tap'){var r=el('div','fx');(a.btns||[]).forEach(function(q){r.appendChild(btn(q[1],function(){send('/finance/sanjeevni/alerts/api/tap',{step:a.id,how:q[0]},function(){say('Likh liya: '+q[1]);S.ex='';load();});},q[2]==='main'?'':'alt'));});b.appendChild(r);}else b.appendChild(nt('Kaam hote hi yeh apne aap hat jayega.'));}});});}
 else P.ex.push({k:'asks',t:'Dawa alert',href:'/finance/sanjeevni/alerts'});
 if(!failed('wapsi')&&D.wapsi.n)P.ex.push({k:'w',t:'Vaapsi: '+D.wapsi.n+' bill ka jawab',href:'/finance/darpan/kal'});
 if(CK)P.ex.push({k:'ck',t:'Check karein · '+CK,href:'/finance/checks'});
 /* Subah */
 if(failed('ginti'))P.subah.push(FAIL('g','Aaj ki ginti','/finance/stockmatch'));else D.ginti.forEach(function(g){P.subah.push({k:'g'+g.id,t:'Ginti: '+g.item,w:g.done?g.qty:'baaki',c:g.done?'g':'am',done:g.done,body:gintiForm(g)});});
 /* Aaj */
 if(failed('claims'))P.aaj.push(FAIL('cl','Amir ke claim','/finance/darpan/kal'));else D.claims.forEach(function(c){P.aaj.push({k:'c'+c.id,t:'Amir ka claim: '+(c.supplier||'supplier')+(c.talked?'':' se baat'),w:c.talked?'credit aana hai':'baaki',c:c.talked?'bl':'am',done:c.talked,body:claimForm(c)});});
 /* the list */
 if(L===false)P.aaj.push(FAIL('l','Aaj ka kaam ki list','/finance/aaj'+Q));
 if(L){(L.tasks||[]).forEach(function(t){if(t.state==='closed')return;var op=t.state==='open',u=String(t.due||'').slice(0,10),late=op&&u&&u<T;if(!op&&String(t.state_at||'').slice(0,10)!==T)return;
   P.aaj.push({k:'t'+t.id,t:(t.by_name?(t.by_name+': '):'')+String(t.text||'').split('\n')[0].slice(0,90),w:op?(late?('baaki (late) '+dm(u)):(u&&u>T?(dm(u)+' tak'):'baaki')):(t.state==='done'?'':'nahi ho paya'),c:late?'rd':(op?'am':'gy'),done:!op,body:op&&(t.can_answer||AS)?taskForm(t):null});});
  (L.sections||[]).forEach(function(s){var g=s.key==='month'?'mah':(s.key==='first'?'subah':'aaj');(s.rows||[]).forEach(function(r){
   if(OWN[r.id]&&!failed(OWN[r.id])){if(r.id!=='darpan.spot_count'||D.ginti.some(function(x){return !x.done;}))return;r=Object.assign({},r,{text:'Abhi ginti: Dr Manoj ne poochha hai'});}
   else if(OWN[r.id])return;   /* its own line already says it could not be read */
   if(r.id==='darpan.bws_check'&&!failed('jobs')&&(D.jobs||[]).length)return;   /* S1789: it stands in the red box, once */
   if(r.id==='darpan.order_sheet'){P.ex.push({k:'os',t:'Order sheet dobara save kijiye',body:function(b){b.appendChild(nt('Pichhli sheet padhi nahi gayi. Marg mein order sheet TEXT mein dobara save kijiye.'));}});return;}
   var q=MONTHLY[r.id]?'mah':g,u=sh(r.door,'/finance/aaj'+Q),t=NAME[r.id]||r.text;
   if(r.kind==='tick'){if(r.later)return;var dn=!!r.done;P[q].push({k:r.id,t:t,w:dn?'':'baaki',done:dn,body:dn?null:(sh(r.door,'')?null:tickForm(r)),href:(!dn&&sh(r.door,''))||''});return;}
   if(r.kind==='done'){P[q].push({k:r.id,t:t,done:true});return;}
   if(r.kind==='job'){P[q].push({k:r.id,t:t,w:'baaki',href:u});return;}
   if(AS&&r.preview)return;var x=FE[r.id],f=r.fetch||{};if(x===undefined)return;if(x===null){P[q].push(FAIL(r.id,t,u));return;}
   if(f.only_if&&!x[f.only_if])return;var n=Number(x[f.field]||0);if(!(n>0))return;var gr=x.green&&x.green.indexOf&&x.green.indexOf(f.field)>=0,tx=String(x[f.text_field]||'');
   if(!tx||/[\u0900-\u097F]/.test(tx))tx=t;P[q].push({k:r.id,t:tx,w:gr?'':'baaki',done:gr,href:u});});});}
 /* Mahine */
 if(failed('ghar'))P.mah.push(FAIL('h','Home medicines','/finance/monthjobs/home'));else if(D.ghar.due&&D.ghar.items.length)P.mah.unshift({k:'h',t:'Home medicines ki ginti',s:'· '+D.ghar.name,w:'baaki',body:gharForm(D.ghar)});
 else if(D.ghar.saved.slice(0,10)===T)P.mah.unshift({k:'h',t:'Home medicines ki ginti',s:'· '+D.ghar.name,done:true});
 /* Sanjeevni */
 if(failed('cash'))P.sj.push(FAIL('kal','Kal ka cash','/finance/darpan/kal'));else{var x=D.cash.kal,j={k:'kal',b:1,t:'Kal ka cash',due:x.due};
  if(x.kind==='none'){j.s=x.closed?'· kal dukaan band thi':'· kuch nahi likhna';j.done=true;j.skip=1;}
  else if(x.kind==='done'){j.s='· '+rs(x.handed_p)+', '+WHO[x.to];j.w=x.received?'mil gaya':'likha';j.c='g';j.done=true;j.body=x.can_fix?cashForm('kal',x):null;}
  else{if(S.item==='kal')j.s='· '+dm(x.date);else j.a=': kitna diya, kisko diya';j.w=x.kind==='wait'?'report ka intezaar':(x.kind==='back'?'nahi mila':(x.kind==='short'?'wajah baaki':'baaki'));j.c=x.kind==='wait'?'gy':(x.kind==='back'?'rd':'am');j.skip=!x.due;j.body=cashForm('kal',x);}P.sj.push(j);}
 /* S1755: the evening sheet -- Marg's sale report saved, the UPI typed, the cash to hand over; opens its own page */
 var ed={k:'eod',b:1,t:'Aaj ka hisaab',href:'/finance/darpan/eod',skip:1};if(failed('eod')){ed.w='kholiye';ed.c='gy';P.sj.push(ed);}else if(!D.eod.off){var e5=D.eod;
  if(e5.saved){ed.skip=0;ed.done=true;ed.w='✓ save '+e5.saved;ed.c='g';}else if(e5.came){ed.skip=0;ed.s='· report aa gayi';ed.w='baaki';}else if(e5.late){ed.skip=0;ed.s='· Marg se sale report save karein';ed.w='baaki';}else{ed.w='shaam ko';ed.c='gy';}P.sj.push(ed);}
 var od={k:'od',b:1,t:'Order',href:'/finance/darpan/kal#order'};if(failed('order')){od.w='kholiye';od.c='gy';od.skip=1;}else{var o=D.order;if(o.wait){od.s=o.sheet?('· '+dm(o.sheet)+' ki sheet'):'';od.w='OK baaki';}else{od.skip=1;od.s=o.ok_at?('· OK '+dm(o.ok_at)+', '+o.ok_at.slice(11,16)):'';od.w=o.ok_at?'':'kholiye';od.c='gy';}}P.sj.push(od);
 if(failed('ortho'))P.sj.push(Object.assign(FAIL('ot','Orthotic kam hai','/finance/darpan/kal'),{skip:1}));else if(D.ortho.items.length){var an=D.ortho.yes_at||D.ortho.no_at;P.sj.push({k:'ot',b:1,t:'Orthotic kam hai',s:'· '+D.ortho.items.length,w:an?(D.ortho.yes_at?'mangwaya':'is baar nahi'):'baaki',c:an?'g':'am',done:!!an,body:orthoForm(D.ortho)});}
 return P;}
var TN=[['subah','Subah','#0B6B7D','#DDF1F4','#A6D3DA'],['aaj','Aaj','#1D5B8C','#EEF4FB','#CFE0F2'],['mah','Mahine','#5B3E96','#F3EFFA','#DED3F0']],LAST=null;
/* after a save: the next open line of the same tile, else the next tile with work; Sanjeevni's line simply closes */
function done(id){if(id){if(S.item===id)S.item='';else S.ex='';}else{S.item='';S.want=true;}load();}
function step(P){if(!S.next)return;S.next=false;var a=S.sec&&P[S.sec].filter(function(j){return !j.done&&j.body;})[0];if(a){S.item=a.k;return;}if(S.sec&&P[S.sec].some(function(j){return !j.done;}))return;
 var n=TN.filter(function(t){return P[t[0]].some(function(j){return !j.done;});})[0];S.sec=n?n[0]:'';}
function draw(){var f=document.activeElement,fk=f&&f.dataset&&f.dataset.k,at=fk?f.selectionStart:0;if(!D)return;var P=parts();step(P);
 if(S.sec===null){var n0=TN.filter(function(t){return P[t[0]].some(function(j){return !j.done;});})[0];S.sec=n0?n0[0]:'';}
 /* the red bar */
 var R=$('red');R.textContent='';R.hidden=!P.ex.length;if(P.ex.length){var pl=el('div','pl'),ic=el('span');ic.setAttribute('aria-hidden','true');ic.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#fff" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" style="display:block"><path d="M12 3.5 2.5 20h19z"/><line x1="12" y1="10" x2="12" y2="14.5"/><line x1="12" y1="17.3" x2="12" y2="17.4"/></svg>';pl.appendChild(ic);R.appendChild(pl);
  P.ex.forEach(function(j){var o=S.ex===j.k,b=el(j.href?'a':'button','pill',j.t);if(j.href)b.href=j.href;else{b.type='button';b.setAttribute('aria-expanded',o?'true':'false');b.onclick=function(){S.ex=o?'':j.k;S.arm='';draw();};}b.appendChild(circ(j.href?'go':(o?'up':'down'),'#B3261E',28));pl.appendChild(b);
   if(o&&j.body){var x=el('div','rf');x.appendChild(el('b',null,j.t));j.body(x);R.appendChild(x);}});}
 /* the three tiles and the open one */
 var t3=$('t3'),pan=$('pan'),all=P.ex.length,ok=0;t3.textContent='';pan.textContent='';
 TN.forEach(function(t){var js=P[t[0]],n=js.length,d=js.filter(function(j){return j.done;}).length,o=S.sec===t[0]&&n>0;all+=n;ok+=d;
  var b=el('button');b.type='button';b.style.background=t[3];b.style.borderColor=o?t[2]:t[4];b.setAttribute('aria-expanded',o?'true':'false');b.setAttribute('aria-label',t[1]+' ka kaam, '+(n?(d+' / '+n+' ho gaye'):'kuch nahi'));
  var a=el('span','a'),m=el('span','n');m.style.color=t[2];m.appendChild(document.createTextNode(t[1]));m.appendChild(el('br'));m.appendChild(document.createTextNode('ka kaam'));a.appendChild(m);a.appendChild(n&&d<n||o?circ(o?'up':'down',t[2],30):circ('ok',null,30));b.appendChild(a);
  var c=el('span','b');if(n){var r=el('span','br'),i=el('i');i.style.width=Math.round(100*d/n)+'%';i.style.background=t[2];r.appendChild(i);c.appendChild(r);c.appendChild(el('b',null,d+'/'+n));}else c.appendChild(el('span','k','kuch nahi'));b.appendChild(c);
  if(n)b.onclick=function(){S.sec=o?'':t[0];S.item='';S.arm='';draw();};else b.disabled=true;t3.appendChild(b);
  if(o){var s=el('section','pan'),w=el('div');s.style.borderColor=t[2];s.style.background=t[3];js.forEach(function(j){w.appendChild(drawJob(j,S.item===j.k,function(){S.item=S.item===j.k?'':j.k;S.arm='';draw();}));});s.appendChild(w);pan.appendChild(s);}});
 /* Sanjeevni */
 var C=$('bcash').firstChild,O=$('border').firstChild,left=0;C.textContent='';O.textContent='';$('bcash').hidden=false;
 P.sj.forEach(function(j){if(!j.skip){all++;if(j.done)ok++;else left++;}(j.k==='kal'?C:O).appendChild(drawJob(j,S.item===j.k,function(){S.item=S.item===j.k?'':j.k;S.arm='';draw();}));});
 if(!failed('cash')&&(D.cash.last.length||D.cash.owed.length))C.appendChild(fold('last','Pichhle din ka cash','',function(b){D.cash.last.forEach(function(x){var d=el('div','r2'),s=el('span');s.appendChild(el('b',null,dm(x.date)));s.appendChild(document.createTextNode(' · '+rs(x.handed_p)+' · '+(WHO[x.to]||'')));d.appendChild(s);d.appendChild(el('span',x.received?'g':(x.back?'rd':'am'),x.received?'✓ mil gaya':(x.back?'nahi mila':'diya, baaki hai')));b.appendChild(d);});
   D.cash.owed.forEach(function(x){b.appendChild(nt(dm(x.date)+' ko '+rs(x.amount_p)+' zyada diya tha, aapko wapas milna hai.'));});}));
 var N=$('sjn');N.textContent=left?(left+' baaki'):'✓';N.className=left?'am':'g';
 var B=$('bsell');B.firstChild.textContent='';B.hidden=true;if(!failed('bechiye')&&D.bechiye.length){B.hidden=false;var cn=D.bechiye.reduce(function(a,g){return a+g.rows.length;},0);B.firstChild.appendChild(fold('sell','Pehle bechiye',D.bechiye[0].rows.length+' dawa · '+D.bechiye[0].label,function(b){D.bechiye.forEach(function(g){if(D.bechiye.length>1)b.appendChild(el('div','gh',g.label+' · '+g.rows.length));
   g.rows.forEach(function(r){var d=el('div','r2'),s=el('span');s.appendChild(el('b',null,r.item));s.appendChild(document.createTextNode(r.batch?(' · batch '+r.batch):''));d.appendChild(s);d.appendChild(el('span','am',r.stock+' bachi'));b.appendChild(d);});});}));}
 $('pg').hidden=!all;$('pgn').textContent=ok+'/'+all;$('pgf').style.width=(all?Math.round(100*ok/all):0)+'%';
 if(fk){var k=document.querySelector('input[data-k="'+fk+'"]');if(k){k.focus();try{k.setSelectionRange(at,at);}catch(e){}}}}
function fold(id,t,s,fn){var o=!!S.fold[id];return drawJob({t:t,b:1,s:s,body:fn},o,function(){S.fold[id]=!o;draw();});}
/* ---------------------------------------------------------------- reading */
function head(){var d=D&&D.today?new Date(D.today+'T12:00:00'):new Date(),a=(D&&D.att)||{};$('day').textContent='· '+WD[d.getDay()]+' '+d.getDate()+'-'+MON[d.getMonth()]+(a.ok&&a.inn?(' · in '+a.at+' ✓'):'');}
function fresh(v){if(!v||v==='__VERSION__')return;try{if(sessionStorage.getItem('s1476v')===v)return;sessionStorage.setItem('s1476v',v);}catch(e){return;}location.reload();}
function load(){var A=get('/finance/mine/api'+Q).then(function(d){if(!d||!d.version){if(!D){D={fail:['cash','ginti','claims','asks','wapsi','ghar','order','eod','ortho','bechiye']};}}else{fresh(d.version);D=d;}head();draw();});
 var B=get('/finance/aaj/api/list'+Q).then(function(d){if(!d||!d.ok){L=(d&&d.error==='off')?null:false;draw();return;}L=d;draw();
  (d.sections||[]).forEach(function(s){(s.rows||[]).forEach(function(r){if(r.kind!=='fetch'||OWN[r.id]||(AS&&r.preview)||!r.fetch||!r.fetch.url)return;get(r.fetch.url).then(function(x){FE[r.id]=x;draw();});});});});
 if(!AS)get('/finance/checks/api/bar').then(function(d){CK=(d&&d.ok&&d.bar&&Number(d.open))||0;draw();});
 Promise.all([A,B]).then(function(){if(S.want){S.want=false;S.next=true;draw();}});}   /* the next line opens only when the fresh answers are in */
head();load();
/* a form he is filling is never pulled from under him: the values stay in S, the refresh waits while a box is in use */
function again(){var a=document.activeElement;if(document.hidden||BUSY||(a&&a.tagName==='INPUT'))return;load();}
setInterval(again,90000);document.addEventListener('visibilitychange',again);
})();</script>__PUSH__<script src="/register/nopunch.js" defer></script></body></html>"""
