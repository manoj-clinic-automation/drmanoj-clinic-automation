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
/portal/console/api/mynetmissed; the owner's preview ?as=shavez now asks every per-login door for HIS answers.

S1367_SHAVEZ_HOME_CLEAR (the parent, S712, 15-Dec-2026; his 16:01: the Call Console button gives an error, clear the app out):
read from his own login. (1) 'poora console' opened the OWNER's console (403) -> his own, /portal/console/staff. (2) The card said
'sab se baat ho gayi' from his personal card while the console's lists held missed calls and WhatsApps -> the console's own lists and
counts (/portal/console/staff/api/lists). (3) 'Subah ki entries' never read the morning card (/finance/subah/api/card) and (4) 'Aaj ka
kaam' never drew the work given to him by name (tasks) -> both drawn and counted. (5) A list that cannot be read says so; it is never
a green tick. (6) Staff Register says how many days' entry is left. (7) Stock milaan threw him back here: REQUIRED (his 16:17),
so his counting is switched on by the kit and the line opens the count page. (8) The red Check karein strip is gone when nothing waits (it stayed, empty). (9) On the pages he opens, links that are the owner's only are taken off (display only).

S1401_HOME_FRAME (the parent, S722, 16-Dec-2026): the bar, the 'Upar' button and the foot are the common frame's (/root/portal/home_frame.py, through
home_foot.py); this file is his page and his counts: page(login, preview) and api(login, today).

S1407_HOME_ROWS_OWN_PAGE (the parent, S723, 16-Dec-2026; F-2230 - F-2232, D1469): each morning line opens its own page; work without a page has 'Ho gaya' in the
row; the owner's preview does not ask his own-name doors; his phone alert renews itself here; Staff Ledger in the Staff box.

S1411_HOME_TICK_WORDS (the parent, S723, 16-Dec-2026; his 14:18): a waiting tick says 'baaki' beside its button 'Tick karein'.

S1568_SHAVEZ_OT_LINKS (the Scan App, S745, 23-Dec-2026; his 12:12 'nothing is showing in Shavez's portal page'): two links in the Assets &
papers box -- OT store (/scanapp/ot/store, kit S1564) and OT drums (/scanapp/ot/drums, kit S1562); each page checks its own door (its switch
on the owner's Switches card).

S1619_LAB_CENTRE_NO_LABNO (NK Pathology, S771, 25-Dec-2026, PLANNED planned_S771_shavez_home; his 16:14 'Portal flow required for Shavez
to view this report'): one link in the NK Pathology box -- Kal ka report (/finance/lab/check/report, opened to his login by S1617).
S1675_STAFF_HOME_LINKS (the parent, S792, 26-Dec-2026): the NK 'Balance baaki' link starts at his own tab /finance/lab/r/balance (NK S790:
/finance/lab/balances is the owner's and Dr Bhawna's alone); the balance line still swaps in url_staff when it answers.
S1718_SHAVEZ_DTHPAY_LINK (NK Pathology, S814, 29-Dec-2026, PLANNED planned_S814_shavez_home; his 18:30): one link in the NK Pathology box --
DTH payments (/finance/lab/dthpay), where he enters DTH's Ayushman and TPA statements; the page checks its own door."""
import sys

import home_foot

KIT = "S1353_SHAVEZ_HOME"
VERSION = "S1411"      # S1397 (his 20:49): Log out beside the old tiles, at the foot
# S1394 (his 20:33): the calls looked at again every 30 seconds (a call counts as it ends, calls_fresh.py)
# S1386 (his 18:53): "nobody has answered" off the line, the wait beside the icons
# S1385 (his 18:47): compact, for the phone; every WhatsApp under ONE line that opens in place
# S1382 (the parent, S716, 15-Dec-2026; his 18:28, 18:30): the Call Console card in the console's own lines -- today's
#                        missed calls and WhatsApps open, the earlier days' folded (calls_staff.py gives each row its day and line)
LOGIN = "shavez"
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


def api(login, today):
    """/finance/mine/api for his login: his own punch, today's counts, who is in."""
    import staff_home                                    # noqa: PLC0415 -- the own-punch reader of every staff home
    out = staff_home.own_punch(login, today)
    out["version"] = VERSION
    try:
        out["counts"] = counts(_con(), today)
    except Exception as ex:                              # noqa: BLE001 -- this part says so
        out["counts"] = dict(error=type(ex).__name__)
    try:
        out["staff"] = staff_in(today, staff_home.ATT_DIR)
    except Exception as ex:                              # noqa: BLE001
        out["staff"] = dict(ok=False, error=type(ex).__name__)
    return out


# ------------------------------------------------------------------ the page
def page(login, preview=False):
    f = home_foot.frame()
    return (HOME_HTML.replace("__PREVIEW__", home_foot.preview("Shavez", "shavez") if preview else "").replace("__DOORS__", home_foot.doors_js())
            .replace("__PUSH__", "" if preview else '<script src="/portal/push/lab.js" defer></script>')   # F-2232
            .replace("__FOOT__", home_foot.foot("hi", preview, "/portal?tiles=1", f.HOMES[login]["help"] if f else ""))
            .replace("__UP__", f.up_html() if f else "").replace("__VERSION__", VERSION))


HOME_HTML = r"""<!doctype html><html lang=hi><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name=apple-mobile-web-app-capable content=yes>
<title>Shavez</title>
<script>window.__ckbar=1;/* this page draws its own Check karein strip */</script>
<style>
*{box-sizing:border-box}body{margin:0;background:#F4F6F5;font-family:Inter,-apple-system,system-ui,sans-serif;color:#161C1A;-webkit-text-size-adjust:100%}
a{text-decoration:none;color:inherit}
main{max-width:1280px;margin:0 auto;padding:14px 24px calc(24px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:12px}
[hidden]{display:none!important}.mut{color:#5B6661}
#c1b,#c2b,#c3b{display:flex;flex-direction:column;gap:7px;font-size:13px}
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
.tk{flex:none;font:inherit;font-size:12px;font-weight:800;min-height:36px;padding:0 12px;border:1px solid #0E6E5C;border-radius:8px;background:#fff;color:#0E6E5C;cursor:pointer;white-space:nowrap}.tk.on{background:#0E6E5C;color:#fff}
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
.ny{display:flex;gap:10px;align-items:center;padding:9px 12px;margin:0;border-radius:8px;background:#fbe1de;border-left:3px solid #b3261e;color:#1d211f}
.ny .t{flex:1;min-width:0;font-size:14px;overflow-wrap:anywhere}.ny .t .sub{color:#3f4541;font-size:13px}.ny .n{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:15px;color:#b3261e}
.unk{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;padding:2px 8px;border-radius:999px;background:#fdf1c7;color:#7a5c00;white-space:nowrap}
.chain{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px 6px;vertical-align:middle;margin:0 6px}.chain .c{display:inline-flex;align-items:center;gap:3px}.chain .c span{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12.5px}.chain .arr{color:#3f4541;font-size:12px}
.chain .ic,#clegend .ic{width:17px;height:17px;flex:none;display:block}
.btn{font-weight:600;font-size:12.5px;white-space:nowrap;border-radius:6px;padding:9px 12px;color:#fff;background:#1f5f4a;border:1px solid #1f5f4a}
.wr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 8px;align-items:center;border-top:1px solid #E3E7EB;padding:7px 0}.wr:first-child{border-top:0}
.wr .a1{display:flex;justify-content:space-between;gap:8px;font-size:13.5px;font-weight:700;color:#1B1F24}.wr .nm{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.wr .wt{white-space:nowrap;font-size:12px}.wr .wt.rose{color:#B3261E}.wr .wt.amber{color:#8A5A00}
.wr .a2{font-size:12px;line-height:1.35;color:#4A5562;overflow-wrap:anywhere}.wr .a3{font-size:13px;line-height:1.35;color:#1B1F24;overflow-wrap:anywhere;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;cursor:pointer}.wr .a3.all{display:block}
.awg{display:flex;gap:6px}.awb{min-height:40px;padding:0 10px;border:1px solid #1F5FBF;border-radius:8px;background:#fff;color:#1F5FBF;font-size:12.5px;font-weight:700;display:flex;align-items:center;justify-content:center}.awb.pri{background:#1F5FBF;color:#fff}
.cgh{font-size:13px;font-weight:800;margin:4px 0 0}details.cold{border:1px solid #CFE0F2;border-radius:10px;background:#fff}details.cold>summary{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 10px;min-height:42px;font-size:13px;font-weight:800;color:#3B4642}
details.cold>div{display:flex;flex-direction:column;gap:6px;padding:0 10px 10px}
@media (max-width:640px){.calls{padding:8px;gap:5px}.ny{padding:6px 7px;gap:7px}.ny .t{font-size:13px;line-height:1.3}.ny .t>div{display:inline}.ny .unk{font-size:10.5px;padding:0 6px}.ny .chain{margin:0 5px;gap:2px 5px}.ny .chain .c span{font-size:12px}
.chain .ic,#clegend .ic{width:14px;height:14px}.ny .t .sub{font-size:12px}.ny .n{font-size:12.5px}.btn{font-size:12px;padding:0 9px;min-height:40px;display:inline-flex;align-items:center}
#clegend{font-size:11px!important;gap:2px 10px!important}.cchip{padding:3px 8px;font-size:11.5px}.cgh{font-size:12.5px;margin:2px 0 0}}
.cchip{border:1px solid #CFE0F2;background:#fff;border-radius:999px;padding:4px 10px;font-size:12px;color:#3B4642}.cchip b{margin-left:3px}.cchip.hot{border-color:#b3261e;color:#b3261e}
.cb{font-size:12px;font-weight:700;color:#fff;background:#1D5B8C;border-radius:6px;padding:6px 0;text-align:center}
.foot{font-size:12px;color:#5B6661;text-align:center}.foot a{color:#0E6E5C;font-weight:600}
@media (max-width:860px){main{padding:12px 12px calc(80px + env(safe-area-inset-bottom))}.g3,.g4{grid-template-columns:minmax(0,1fr)}.calls,.rt{grid-column:span 12}}
</style></head><body><main>
__PREVIEW__
<a class=strip id=dr href="/portal/console/staff" style="background:#8f1a12" hidden><span class=big id=drbig></span><span id=drchips style="display:contents"></span><span class=all>open &rarr;</span></a>
<div class=strip id=ck hidden><span class=big id=ckbig>Check karein</span><span id=ckchips style="display:contents"></span><a class=all id=ckall href="/finance/checks">sab kholiye &rarr;</a></div>
<div class=hd><span class=nm>Shavez <span class=sub id=day></span></span><span class=pg id=pg hidden><span class=tr><span class=fl id=pgf></span></span><b id=pgn></b> ho gaye</span></div>

<div class=g3>
 <div class="card c1" id=c1><div class=ch><span class=t id=c1t style="color:#B23A2E">Subah ki entries</span><a href="/finance/subah" style="color:#B23A2E">kholiye &rarr;</a></div><div id=c1b><span class=mut style="font-size:13px">…</span></div></div>
 <div class="card c2"><div class=ch><span class=t id=c2t style="color:#1D5B8C">Aaj ka kaam</span><a href="/finance/aaj" style="color:#1D5B8C">kholiye &rarr;</a></div><div id=c2b><span class=mut style="font-size:13px">…</span></div></div>
 <div class="card c3"><div class=ch><span class=t id=c3t style="color:#5B3E96">Mahine ka kaam</span><a href="/finance/packs/checklist" style="color:#5B3E96">kholiye &rarr;</a></div><div id=c3b><span class=mut style="font-size:13px">…</span></div></div>
</div>

<div class=g12>
 <div class=calls><div class=ch><span style="font-size:14px;font-weight:800">Call Console<span id=cnet></span> <span id=cmiss style="font-weight:500;font-size:12px;color:#5B6661"></span></span><a id=cgo href="/portal/console/staff" style="color:#1D5B8C">poora console &rarr;</a></div>
  <div id=clegend style="display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:#3B4642"></div>
  <div id=cchips style="display:flex;flex-wrap:wrap;gap:6px"></div>
  <div id=cbody style="font-size:13px" class=mut>…</div><div id=clist style="display:flex;flex-direction:column;gap:6px"></div></div>
 <div class=rt>
  <a class=slips href="/finance/slips"><span class=cap>Patients · din bhar</span><span style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:18px;font-weight:800">OPD &amp; X-ray/Proc Slips</span><span style="font-size:13px;font-weight:700;color:#1D5B8C">kholiye &rarr;</span></span>
   <span style="display:flex;gap:18px;font-size:13px" id=sl><span class=mut>aaj ki parchi</span></span></a>
  <div class=row2><a class=ipd href="/finance/surgery"><span><b>IPD cases</b> <span class=mut>· surgery</span></span><span class=bl id=ipd></span></a><a class=onl href="/portal/booking" id=onl>Online booking</a></div>
  <div class=nk><b style="color:#7A4E9E">NK Pathology</b><a class=u id=nkb href="/finance/lab/r/balance">Balance baaki</a><a class=u id=nka href="/finance/lab/r/reports">Adhoore kaam</a><a class=u id=nkr href="/finance/lab/check/report">Kal ka report</a><a class=u id=nkd href="/finance/lab/dthpay">DTH payments</a><a class=go href="/finance/lab/r">Lab reception entry &rarr;</a></div>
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
  <a href="/finance/stockmatch/count"><span>Stock milaan</span><span>orthotics</span></a>
  <a href="/finance/porders"><span>Purchase orders</span><span>order · aaya?</span></a>
  <a href="/finance/returns/desk"><span>Vaapsi Desk</span><span>vaapsi parchi</span></a>
  <a href="/finance/purchase/page/pay"><span>Vendor payments</span><span>NEFT · cheque</span></a>
  <a href="/finance/reports/aaj"><span>Aaj ki reports</span><span>Marg reports</span></a></div>
 <div class=bx><h2>Assets &amp; papers</h2>
  <a href="/portal/forms"><span>Forms &amp; Downloads</span><span>print</span></a>
  <a href="/scanapp"><span>Asset Register</span><span>saaman</span></a>
  <a href="/scanapp/intake"><span>Scan Purchase</span><span>bill ki photo</span></a>
  <a href="/scanapp/rm/log"><span>Repair &amp; maintenance</span><span id=rm>service</span></a>
  <a href="/scanapp/ot/store"><span>OT store</span><span>ginti · kits</span></a>
  <a href="/scanapp/ot/drums"><span>OT drums</span><span>bharein · autoclave</span></a></div>
 <div class=bx><h2>Staff</h2>
  <a href="/register/me"><span>Meri attendance</span><span id=att>…</span></a>
  <a href="/register/review"><span>Staff Register</span><span id=sr></span></a>
  <a href="/ledger"><span>Staff Ledger</span><span>entry</span></a></div>
</div>
__FOOT__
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
/* ---- S1455: the patients the doctor gave him, above everything until he has written back */
function dr(x){var s=$('dr'),C=$('drchips');C.textContent='';if(!x||!Number(x.n)){s.hidden=true;return;}
 s.hidden=false;s.href=sh(x.go,'/portal/console/staff');$('drbig').textContent=x.big||'';if(x.small)C.appendChild(el('span','',x.small));}
/* ---- Check karein strip */
var NP=[];   /* S1495: attendance requests waiting for him, answered in place */
function npBar(){var s=$('ck'),C=$('ckchips'),o=$('npchip');if(o)o.remove();if(!NP.length){if(s.dataset.np){s.hidden=true;delete s.dataset.np;}return;}
 if(s.hidden){s.hidden=false;s.dataset.np='1';C.textContent='';$('ckbig').textContent='Check karein';}
 var a=el('a','chip','Attendance ');a.id='npchip';a.href='#c2b';a.appendChild(el('b',null,String(NP.length)));C.insertBefore(a,C.firstChild);}
function np(){if(AS)return;j('/register/nopunch/api/waiting').then(function(d){NP=(d&&d.ok&&d.rows)||[];npBar();paint();});}
window.npReady=np;
function npRows(){return NP.map(function(w){return {o:0,n:window.npRow?window.npRow(w,np):line(w.name+' · '+w.day,'attendance','am','/register/review')};});}
function ck(){if(AS)return;j('/finance/checks/api/bar').then(function(d){ckDraw(d);npBar();});}
function ckDraw(d){var s=$('ck');delete s.dataset.np;dr(d&&d.dr);if(!d||!d.ok){s.hidden=false;$('ckbig').textContent='Check karein — abhi nahi khula';$('ckchips').textContent='';return;}if(!d.bar||!Number(d.open)){s.hidden=true;return;}
 s.hidden=false;$('ckbig').textContent='Check karein · '+Number(d.open)+' baaki';var go=sh(d.go,'/finance/checks');$('ckall').href=go;
 var C=$('ckchips');C.textContent='';String(d.small||'').split(' · ').forEach(function(p){p=p.trim();if(!p)return;var m=/^(.*?)\s*(\d+)$/.exec(p),a=el('a','chip');a.href=go;
  if(m){a.appendChild(document.createTextNode(m[1]+' '));a.appendChild(el('b',null,m[2]));}else a.textContent=p;C.appendChild(a);});}
/* ---- the three lists */
function line(t,s,c,href){var a=el(href?'a':'div','ln');if(href)a.href=href;a.appendChild(el('span',null,t));var x=el('span','s '+(c||''),s);a.appendChild(x);return a;}
function fill(box,rows,show,col){box.textContent='';if(!rows.length){box.appendChild(el('span','mut','Kuch baaki nahi ✓'));return;}
 rows.slice(0,show).forEach(function(r){box.appendChild(r);});
 if(rows.length>show){var dt=el('details'),su=el('summary',null,'+ '+(rows.length-show)+' aur ▾ ');su.style.color=col;var y=el('span','mut','(yahin khulega)');y.style.fontWeight='400';su.appendChild(y);dt.appendChild(su);
  var dl=el('div','dl');rows.slice(show).forEach(function(r){dl.appendChild(r);});dt.appendChild(dl);box.appendChild(dt);}}
var D=__DOORS__;   /* S1407: each morning line its own page */
/* S1407: work with no page of its own (or done on paper) is said done here: two taps, then the list's own door */
function tick(r,href){var w=el('div','ln'),t=el(href?'a':'span',null,r.text);if(href)t.href=href;w.appendChild(t);
 if(r.done){w.appendChild(el('span','s gr','✓'));return w;}
 if(!AS&&!r.can_tick){w.appendChild(el('span','s am','baaki'));return w;}
 w.appendChild(el('span','s am','baaki'));t.style.cssText='flex:1;min-width:0';   /* S1411: the row says it is waiting; the button is only the way to say it is done */
 var b=el('button','tk','Tick karein'),k=0,h;b.type='button';b.onclick=function(){if(AS){b.textContent='Preview only';setTimeout(function(){b.textContent='Tick karein';},2000);return;}
  if(!k){k=1;b.textContent='Pakka?';b.classList.add('on');h=setTimeout(function(){k=0;b.textContent='Tick karein';b.classList.remove('on');},5000);return;}
  clearTimeout(h);b.disabled=true;b.textContent='…';fetch('/finance/aaj/api/tick',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:r.id})})
   .then(function(x){return x.json();}).catch(function(){return null;}).then(function(x){if(x&&x.ok){aaj();return;}k=0;b.disabled=false;b.classList.remove('on');b.textContent='Nahi hua — dobara';});};
 w.appendChild(b);return w;}
var LIST={c1:[],c2:[],c3m:[]},PG={done:0,all:0};
function aaj(){j('/finance/aaj/api/list'+Q).then(function(d){
 if(!d||!d.ok){LIST={c1:[],c2:[FAIL('Aaj ka kaam ki list','/finance/aaj')],c3m:[]};PG={done:0,all:0};paint();return;}   /* S1367: never a tick */
 var by={};(d.sections||[]).forEach(function(s){by[s.key]=s.rows||[];});
 var G={c1:[],c2:[],c3m:[]},done=0,all=0,pend=0;
 function put(g,r){var own=sh(r.door,''),href=own||'/finance/aaj';
  if(r.kind==='tick'&&r.later)return;
  if(r.kind==='tick'||r.kind==='done'){all++;var ok=r.kind==='done'||!!r.done;if(ok)done++;G[g].push({o:ok?2:1,n:r.kind==='tick'?tick(r,own):line(r.text,'✓','gr',href)});return;}
  if(AS&&r.preview)return;   /* the door would answer for the owner, not for him */
  if(r.kind==='fetch'&&r.fetch&&r.fetch.url){if(/\/finance\/(packs|checks)\//.test(r.fetch.url))return;   /* the strip and the Mahine card carry these */pend++;
   j(r.fetch.url).then(function(x){pend--;var f=r.fetch;
    if(!x)G[g].push(FAIL(r.text,href));
    else if(typeof x[f.field]!=='undefined'&&(!f.only_if||x[f.only_if])&&Number(x[f.field]||0)>0){
     var gr=x.green&&x.green.indexOf&&x.green.indexOf(f.field)>=0;all++;if(gr)done++;
     G[g].push({o:gr?2:0,n:line((f.text_field&&x[f.text_field])?String(x[f.text_field]):r.text,gr?'✓':'baaki',gr?'gr':'am',href)});}
    if(!pend)draw();});}}
 (by.first||[]).forEach(function(r){put('c1',r);});
 ['day','comeup','night','week'].forEach(function(k){(by[k]||[]).forEach(function(r){put('c2',r);});});
 (by.month||[]).forEach(function(r){put('c3m',r);});
 /* S1367: the work given to him by name, as his Aaj ka kaam page shows it */
 var T=iso(new Date());(d.tasks||[]).forEach(function(t){if(t.state==='closed')return;all++;var op=t.state==='open',u=String(t.due||'').slice(0,10),s,c,o;if(!op)done++;
  if(t.state==='done'){s='✓';c='gr';o=2;}else if(!op){s='nahin ho paaya';c='gy';o=2;}else if(u&&u<T){s=dm(u)+' · late';c='rd';o=0;}else if(!u||u===T){s=u?'aaj tak':'baaki';c='am';o=0;}else{s=dm(u)+' tak';c='bl';o=1;}
  G.c2.push({o:o,n:line(String(t.text||'').split('\n')[0].slice(0,70),s,c,'/finance/aaj')});});
 function draw(){LIST=G;PG={done:done,all:all};paint();}
 if(!pend)draw();});}
function FAIL(t,href){return {o:0,n:line(t,'abhi nahi khula — kholiye','am',href)};}
/* S1367: Subah ki entries = the morning card itself (/finance/subah), the same lines, late in red */
/* S1486: the petrol lines say what was answered and when; they open the same card as reception's */
var VN={scooty:'स्कूटी',bike:'बाइक'};
function veh(s){var w=String(s.words||''),r=/^Rs [\d,]+/.exec(w),t=/\d\d:\d\d/.exec(w);return {t:VN[s.key]+(r?(' — पेट्रोल '+r[0]):' — पेट्रोल नहीं भरा'),s:'✓'+(t?' '+t[0]:'')};}
var SB={rows:[],all:0,done:0};
function subah(){j('/finance/subah/api/card'+Q).then(function(d){if(!d||!d.ok){SB={rows:[FAIL('Subah ki entry','/finance/subah')],all:0,done:0};paint();return;}
 var c=d.card,R=[],n=0,p=0;if(!c||c.on===false){SB={rows:[],all:0,done:0};paint();return;}
 function add(s,ok,t){if(ok)n++;var v=VN[s.key]?veh(s):null,u=sh(D[s.key],'/finance/subah');if(v)u+=(/\?/.test(u)?'&':'?')+'v='+(s.carried?'':s.key);R.push({o:ok?2:(s.late||s.carried?0:1),n:line((v&&ok&&v.t)||t||((s.hi||'')+(s.carried?' ('+dm(s.day)+')':'')),ok?(v?v.s:'✓'):(s.late||s.carried?'late':'baaki'),ok?'gr':(s.late||s.carried?'rd':'am'),u)});}
 function end(){SB={rows:R,all:R.length,done:n};paint();}
 (c.lines||[]).forEach(function(s){if(!s.done&&s.fetch){p++;j(s.fetch).then(function(x){p--;if(!x||typeof x.open==='undefined')R.push(FAIL(s.hi||'',sh(D[s.key],'/finance/subah')));else add(s,Number(x.open)===0,Number(x.open)?x.text:'');if(!p)end();});}else add(s,!!s.done);});
 if(!p)end();});}
function srt(a){return a.slice().sort(function(x,y){return x.o-y.o;}).map(function(x){return x.n;});}
function paint(){var a1=SB.rows.concat(LIST.c1),a2=npRows().concat(LIST.c2);
 var o1=a1.filter(function(x){return x.o<2;}).length,o2=a2.filter(function(x){return x.o<2;}).length;
 $('c1t').textContent='Subah ki entries'+(o1?(' · '+o1+' baaki'):' ✓');$('c1').className='card c1'+(o1?'':' ok');$('c1t').style.color=o1?'#B23A2E':'#0E6E5C';
 $('c2t').textContent='Aaj ka kaam'+(o2?(' · '+o2+' baaki'):' ✓');
 fill($('c1b'),srt(a1),6,'#B23A2E');fill($('c2b'),srt(a2),4,'#1D5B8C');mahDraw();
 var t=PG.all+MH.all+SB.all+NP.length,dn=PG.done+MH.done+SB.done;if(t){$('pg').hidden=false;$('pgn').textContent=dn+'/'+t;$('pgf').style.width=Math.round(100*dn/t)+'%';}}
var MH={rows:[],all:0,done:0,name:'',open:0};
function mahine(){j('/finance/packs/api/checklist').then(function(d){if(!d||!d.ok){MH={rows:[{o:0,d:'',n:line('Mahine ki list','abhi nahi khula — kholiye','am','/finance/packs/checklist')}],all:0,done:0,name:'',open:0};paint();return;}var T=iso(new Date()),R=[],all=0,done=0,op=0;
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
/* ---- calls (S1367 the console's own lists; S1382 the console's own LINES): today's missed calls and WhatsApps open, the earlier days' under
   one folded line; the other three lists as chips. A row without its line (an older answer) is drawn from its name and words. */
var CT=[['again','Dobara call'],['eve','Shaam ke call'],['due','Follow-up call']],cMore={};
var CL=[['in_ok','In'],['in_miss','Missed'],['out_ok','Out'],['out_miss','No answer'],['wa_in','WhatsApp aaya'],['wa_out','WhatsApp jawab']];
function cu(t){return '/portal/console/staff?tab='+t+(AS?('&as='+encodeURIComponent(AS)):'');}
function cMiss(r){var l=r.line||{who:r.name||r.phone_h||'',chain:[],text:'',sub:r.sub||'',n:1},w=el('div','ny'),t=el('div','t'),a=el('div');
 a.appendChild(el('b',null,l.who||''));if(l.unknown){a.appendChild(document.createTextNode(' '));a.appendChild(el('span','unk','unknown number'));}
 var ch=el('span','chain');(l.chain||[]).forEach(function(it,i){if(i)ch.appendChild(el('span','arr','→'));
  var c=el('span','c');c.innerHTML=String(it.svg||'');c.appendChild(el('span',null,it.t_h||''));ch.appendChild(c);});a.appendChild(ch);
 if(l.sub)a.appendChild(el('span','sub',l.sub));t.appendChild(a);w.appendChild(t);   /* S1386: the list itself says they were missed */
 w.appendChild(el('b','n',String(l.n||1)));var b=el('a','btn','Call back');b.href=cu('missed');w.appendChild(b);return w;}
function cChat(r){var k=r.card||{who:r.name||r.phone_h||'',phone_h:r.phone_h||'',last_h:'',n:1,text:'',media:r.msg||r.sub||''},w=el('div','wr'),t=el('div'),a=el('div','a1');t.style.minWidth='0';
 a.appendChild(el('span','nm',k.who||''));a.appendChild(el('span','wt '+(k.tone||''),k.wait_h||''));t.appendChild(a);
 t.appendChild(el('div','a2',[k.phone_h||'',k.last_h||'',Number(k.n)>1?(k.n+' messages'):''].filter(Boolean).join(' · ')));
 var m=[k.media||'',k.text?('“'+k.text+'”'):''].filter(Boolean).join(' · ');if(m){var x=el('div','a3',m);x.onclick=function(){x.classList.toggle('all');};t.appendChild(x);}if(k.tried)t.appendChild(el('div','a2',k.tried));w.appendChild(t);
 var g=el('div','awg');[['Reply','awb pri'],['Call','awb']].forEach(function(b){var q=el('a',b[1],b[0]);q.href=cu('wa');g.appendChild(q);});w.appendChild(g);return w;}
/* S1385: one line that opens in place and stays as he left it when the page refreshes itself */
var cF={};
function cFold(L,id,title,col){var D=el('details','cold'),S=el('summary'),t=el('span',null,title),q=el('span',null,cF[id]?'band karein':'dekhiye'),B=el('div');D.id='cf_'+id;D.open=!!cF[id];t.style.color=col;q.style.color='#1D5B8C';
 S.appendChild(t);S.appendChild(q);D.appendChild(S);D.addEventListener('toggle',function(){cF[id]=D.open;q.textContent=D.open?'band karein':'dekhiye';});D.appendChild(B);L.appendChild(D);return B;}
function cPut(box,id,list,fn,max){list.forEach(function(r,i){var w=fn(r);if(i>=max&&!cMore[id])w.hidden=true;box.appendChild(w);});
 if(list.length>max&&!cMore[id]){var s=el('button',null,'+ '+(list.length-max)+' aur');s.type='button';s.style.cssText='font:inherit;font-size:12px;font-weight:700;color:#1D5B8C;background:none;border:0;padding:8px 0;text-align:left;cursor:pointer';
  s.onclick=function(){cMore[id]=true;Array.prototype.forEach.call(box.children,function(x){x.hidden=false;});s.remove();};box.appendChild(s);}}
function cGroup(box,title,col,id,list,fn,max){if(!list.length)return;var h=el('div','cgh',title);h.style.color=col;box.appendChild(h);var g=el('div');g.style.cssText='display:flex;flex-direction:column;gap:6px';cPut(g,id,list,fn,max);box.appendChild(g);}
function calls(){if(AS)$('cgo').href='/portal/console/staff?as='+encodeURIComponent(AS);
 j('/portal/console/staff/api/lists'+Q).then(function(d){var b=$('cbody'),C=$('cchips'),L=$('clist'),G=$('clegend');C.textContent='';L.textContent='';G.textContent='';
 if(!d||!d.ok||!d.counts){$('cnet').textContent='';$('cmiss').textContent='';b.className='am';b.textContent='Call ki list abhi nahi khuli — poora console kholiye';return;}
 var k=d.counts,left=Number(k.missed||0)+Number(k.wa||0),T=d.tabs||{},ms=T.missed||[],wa=T.wa||[],today=String(d.now||'').slice(0,10);
 function now(r){return !r.day||!today||r.day>=today;}function old(r){return !now(r);}
 var m1=ms.filter(now).reverse(),w1=wa.filter(now).reverse(),m0=ms.filter(old),w0=wa.filter(old);   /* today's: the newest first */
 CT.forEach(function(x){var n=Number(k[x[0]]||0);if(x[0]==='eve'&&!d.evening)return;left+=n;if(!n)return;var a=el('a','cchip',x[1]);a.href=cu(x[0]);a.appendChild(el('b',null,String(n)));C.appendChild(a);});
 var s=$('cnet');s.textContent=(m1.length||w1.length)?(' · aaj '+[m1.length?(m1.length+' missed'):'',w1.length?(w1.length+' WhatsApp'):''].filter(Boolean).join(' · ')+' baaki'):'';s.style.color='#b3261e';
 $('cmiss').textContent=d.built_h?('· '+d.built_h+' tak ka'):'';
 var read=d.fu_ok!==false&&d.wa_ok!==false&&d.carry_ok!==false,ok=!left&&read;b.className=(ok||(read&&!m1.length&&!w1.length))?'gr':'mut';
 b.textContent=ok?'Sab se baat ho gayi ✓':(!read?'Kuch list abhi nahi khuli — poora console kholiye':((!m1.length&&!w1.length)?'Aaj ka koi missed call ya WhatsApp baaki nahi ✓':''));
 if(ms.length||wa.length){var sv={};ms.forEach(function(r){((r.line||{}).chain||[]).forEach(function(i){sv[i.kind]=i.svg;});});CL.forEach(function(x){if(!sv[x[0]])return;var g=el('span');g.style.cssText='display:inline-flex;align-items:center;gap:4px;white-space:nowrap';g.innerHTML=String(sv[x[0]]);g.appendChild(document.createTextNode(x[1]));G.appendChild(g);});}
 cGroup(L,'Aaj ke missed call · '+m1.length,'#b3261e','m1',m1,cMiss,5);
 if(wa.length)cPut(cFold(L,'wa','WhatsApp · '+[w1.length?('aaj '+w1.length):'',w0.length?('pichhle din '+w0.length):''].filter(Boolean).join(' · ')+' baaki','#1e7a45'),'wa',wa.slice().sort(function(a,b){return a.day<b.day?1:(a.day>b.day?-1:0);}),cChat,30);
 if(m0.length){var B=cFold(L,'m0','Pichhle din ke missed call · '+m0.length,'#b3261e'),days={};m0.forEach(function(r){(days[r.day]=days[r.day]||{h:r.day_h,m:[]}).m.push(r);});
  Object.keys(days).sort().reverse().forEach(function(y){cGroup(B,days[y].h||y,'#3B4642','m'+y,days[y].m,cMiss,20);});}
 });}
/* ---- his own counts (this page's api) */
function fresh(v){if(!v||v==='__VERSION__')return;try{if(sessionStorage.getItem('s1382v')===v)return;sessionStorage.setItem('s1382v',v);}catch(e){return;}location.reload();}   /* F-2211: a home left open renews itself, once per version */
function mine(){j('/finance/mine/api'+Q).then(function(d){fresh(d&&d.version);if(!d)return;var a=d.att||{},t=$('att');
 if(a.ok&&a.inn){ATT='in '+a.at+' ✓';st(t,'in '+a.at+' ✓',a.late?'am':'gr');}else if(a.ok){ATT='';st(t,'abhi nahi','rd');}else{ATT='';st(t,'dekhiye →','');}head();
 var c=d.counts||{},sl=$('sl');if(c.slips){sl.textContent='';[['OPD',c.slips.opd],['X-ray/Proc',c.slips.xp]].forEach(function(p){var s=el('span',null,p[0]+' ');s.appendChild(el('b',null,String(p[1]||0)));sl.appendChild(s);});}
 if(c.ipd_in!=null)st($('ipd'),c.ipd_in?(c.ipd_in+' bhartee'):'koi bhartee nahi','bl');
 if(c.online_today!=null)$('onl').textContent='Online booking · '+c.online_today;
 if(c.physio_today!=null)st($('bh'),c.physio_today+' patient','');
 var s=d.staff||{};if(s.ok)SR.att='aaj '+s.n_in+' / '+s.total+' aaye';srDraw();});}
var SR={att:'',appr:0,enter:0};
function srDraw(){var e=$('sr');if(SR.appr)st(e,SR.appr+' approve baaki','am');else if(SR.enter)st(e,SR.enter+' din ki entry baaki','am');else st(e,SR.att,'');}
function review(){j('/portal/review-counts').then(function(d){SR.appr=(d&&d.show_approve&&Number(d.to_approve||0))||0;SR.enter=(d&&Number(d.to_enter||0))||0;srDraw();});}
/* ---- other doors */
function lab(){j('/finance/lab/api/balance_line').then(function(d){var a=$('nkb');if(!d||!d.ok)return;a.href=sh(d.url_staff||d.url,'/finance/lab/r/balance');a.textContent='';
  a.appendChild(document.createTextNode('Balance baaki '));a.appendChild(el('b',null,String(d.n||0)));if(Number(d.total_p||0))a.appendChild(document.createTextNode(' · Rs '+Math.round(Number(d.total_p)/100).toLocaleString('en-IN')));});
 j('/finance/lab/api/adhoore').then(function(d){var a=$('nka');if(!d||!d.ok)return;a.href=sh(d.url,'/finance/lab/r/reports');a.textContent='';a.appendChild(document.createTextNode('Adhoore kaam '));a.appendChild(el('b',null,String(d.n||0)));});}
function daycheck(){if(AS)return;j('/finance/clinic/check/api/mine').then(function(d){var e=$('dc');if(!d||typeof d.open==='undefined'){st(e,'','');return;}var n=Number(d.open||0);st(e,n?(n+' baaki'):'✓ ho gaya',n?'am':'gr');});}
function rm(){j('/scanapp/rm/api/tile').then(function(d){if(d&&d.ok&&d.line)st($('rm'),String(d.line).slice(0,40),'');});}
function ev(){var d=new Date(),sun=d.getDay()===0,h=d.getHours()*60+d.getMinutes(),from=sun?720:1020;st($('ev'),h<from?(sun?'12 baje se':'shaam 5 baje se'):'abhi',h<from?'gy':'bl');}
function all(){head();ck();np();subah();aaj();mahine();calls();mine();review();lab();daycheck();rm();ev();}
all();setInterval(function(){if(!document.hidden)all();},90000);setInterval(function(){if(!document.hidden)calls();},30000);   /* S1394 */
document.addEventListener('visibilitychange',function(){if(!document.hidden)all();});
})();</script>__PUSH__<script src="/register/nopunch.js" defer></script></body></html>"""
