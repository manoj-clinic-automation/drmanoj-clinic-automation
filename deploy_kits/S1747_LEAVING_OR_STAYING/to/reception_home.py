"""reception_home.py -- S1403_SHIVANI_HOME (the parent, S722, 16-Dec-2026; the owner's FINAL 10:46 IST on mock-up M2RCeCApPEmLUaUe96GUxZ, boards
ShivaniMobile / ShivaniMobileOpen / ShivaniLaptop v11). RECEPTION'S OWN HOME, served at /finance/mine for the logins home_frame.HOMES names with this
module (Shivani; Alisha's is the same page with her own row in WHO). Phone first: about one screen; on the laptop the same parts in columns.

  Check karein strip (only when something waits)            /finance/checks/api/bar
  Call Console line: today's and grace period's follow-up calls as connected / called / total, the time; it opens her console
                                                            /portal/console/staff/api/line
  Missed calls, one narrow strip each (today red, an earlier day yellow with its date); WhatsApp, one folded line
                                                            /portal/console/staff/api/lists (the console's own lines)
  Subah ki entries . Aaj ka kaam . Mahine ka kaam (only while something of the month is open): one line each, the list opens under it
                                                            /finance/subah/api/card . /finance/aaj/api/list and the doors its rows name
  Lab: the Lab daily statement (Today / Yesterday) as a band of its own, then the reception page's own words with their counts
                                                            /finance/lab/api/reception_card . /finance/lab/api/balance_line . this page's api
  Sanjeevni order, one closed line with its three counts    /finance/porders/api/reception_card
  Scan . Slips . nine pages with their state . the rest under 'Aur'
Not on it: follow-ups 4 days late and older (her console has them); the lab staff's morning list.
A part that cannot be read says so; it is never a tick. No data written here (a tick goes to the list's own door). No patient name or number in this file.

S1407_HOME_ROWS_OWN_PAGE (the parent, S723, 16-Dec-2026; his 12:23, F-2230, F-2231): every row opens its own job -- a morning line its own page (morning_entry.LINES, through
home_foot.doors), the late order and the bill scan their own lists; work without a page has 'Ho gaya' in the row. In the owner's preview her own-name doors are not asked
(they would answer for him), the phone-alert bar is not drawn, and a tap keeps her name or says what she would see.

S1411_HOME_TICK_WORDS (the parent, S723, 16-Dec-2026; his 14:18 and 14:19): a waiting tick says 'baaki' beside its button 'Tick karein' (the button 'Ho gaya' read as done);
one late line is '1 baaki (late)', no longer counted twice; Subah ki entries has a colour of its own, not the missed calls' red.

S1421_ALISHA_HOME (the parent, S726, 16-Dec-2026; the owner's 17:11, 17:20 and 17:37 on mock-up v3): ALISHA'S HOME = this page with her own row in WHO.
  . Call Console: her own follow-ups (the grace period nobody has reached + overdue) as connected / called / total;
  . Shaam ka kaam, from 17:00 (Sunday 12:00): those calls, the X-ray photos of the morning and any earlier one still open (slip_log.xray_pending: a morning
    X-ray is due the same day at 15:00, an evening one the next day, which is Shivani's), the blood reports the lab has not emailed, the tubes and syringes of
    reception, the mobiles on charge, and the Sanjeevni order card, which moves in here;
  . Jaane se pehle, from 20:00 (Sunday 13:30): the lab statement's print and the two Docterz reports (no report is made on a Sunday);
  . Subah ki entries only while something of it is open, without the X-ray line (it is in her evening); no 'Aaj ki reports' (she has no such page).
Three lines have no other record, so a tap is kept: table home_tick (day, login, line, time), written by tick() alone, through POST /finance/mine/api.
For Shivani nothing changes."""
import datetime as dt
import sqlite3

import home_foot

KIT = "S1403_SHIVANI_HOME"
VERSION = "S1747"
WHO = {"shivani": {"name": "Shivani"}, "alisha": {"name": "Alisha", "evening": True}}
SHAAM, NIGHT = ("17:00", "12:00"), ("20:00", "13:30")     # S1421: (Monday to Saturday, Sunday) -- closing is 21:00, on a Sunday 14:30 to 15:00
TICKS = ("tubes", "charge", "stmt")
OLD_HOME = "/portal?tiles=1"


def _home_collection(today):
    """(today's, earlier ones still open) home collections, by the lab's own reader (its Home collection page); the lab's store opened read only."""
    import lab_collect as C                              # noqa: PLC0415 -- NK Pathology's file
    c = sqlite3.connect("file:%s?mode=ro" % C.J.LAB_DB, uri=True, timeout=5)
    try:
        a, d = C.home_bookings(c, C.since(7), today.isoformat()), today.isoformat()
        n = len(C.home_bookings(c, d, d))
        return dict(today=n, older=len(a) - n)
    finally:
        c.close()


def api(login, today):
    """/finance/mine/api: her own punch, and the counts no other door gives her. Each alone: one that cannot be read is null."""
    import shavez_home                                   # noqa: PLC0415 -- the same slips / online counts as his home
    import staff_home                                    # noqa: PLC0415 -- the own-punch reader of every staff home
    out = staff_home.own_punch(login, today)
    out["version"] = VERSION
    try:
        out["counts"] = shavez_home.counts(shavez_home._con(), today)
    except Exception as ex:                              # noqa: BLE001
        out["counts"] = dict(error=type(ex).__name__)
    try:
        out["home_collection"] = _home_collection(today)
    except Exception:                                    # noqa: BLE001
        out["home_collection"] = None
    if WHO[login].get("evening"):                        # S1421
        try:
            import sys                                   # noqa: PLC0415
            out["evening"] = evening(shavez_home._con(), login, sys.modules["bhawna_home"]._now())
        except Exception:                                # noqa: BLE001
            out["evening"] = None
    y = today - dt.timedelta(days=1)
    out["yesterday"] = y.isoformat()
    return out


def phase(now):
    """'day', 'shaam' or 'night' of her duty."""
    s, t = int(now.weekday() == 6), now.strftime("%H:%M")
    return "night" if t >= NIGHT[s] else ("shaam" if t >= SHAAM[s] else "day")


def ticks(con, login, day):
    """{line: 'HH:MM'} of today's taps; {} when none was ever made (no table yet)."""
    try:
        return {r[0]: str(r[1])[11:16] for r in con.execute("SELECT key, at FROM home_tick WHERE day=? AND login=?", (day, login))}
    except sqlite3.OperationalError:
        return {}


def tick(login, body, now):
    """A line of hers is done: one row per day, login and line; the first tap stands. Only her lines, only from her evening on."""
    k = str(body.get("tick") or "")
    if not WHO[login].get("evening") or k not in TICKS or phase(now) == "day":
        return dict(ok=False, error="not_now")
    import shavez_home                                   # noqa: PLC0415
    con = shavez_home._con()
    con.execute("CREATE TABLE IF NOT EXISTS home_tick (day TEXT NOT NULL, login TEXT NOT NULL, key TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (day, login, key))")
    con.execute("INSERT OR IGNORE INTO home_tick (day, login, key, at) VALUES (?,?,?,?)", (now.strftime("%Y-%m-%d"), login, k, now.strftime("%Y-%m-%d %H:%M:%S")))
    con.commit()
    return dict(ok=True)


def night_reports(con, day):
    """{'consultation': on the server, 'followup': on the server} for the evening of `day`. S1548: a consultation report exported in the afternoon (for the new patients'
    names) is not the evening's, unless no slip was written after it -- the missing-export alert's own rule (S1096)."""
    got = {r[0] for r in con.execute("SELECT DISTINCT kind FROM docterz_export e WHERE e.business_date=? AND (e.kind<>'consultation' OR e.drive_id LIKE 'offday:%' "
                                     "OR e.taken_at >= e.business_date || ' 17:00' OR NOT EXISTS (SELECT 1 FROM slip s WHERE s.day=e.business_date AND s.state='ok' "
                                     "AND s.logged_at > e.taken_at))", (day,))}
    return {k: k in got for k in ("consultation", "followup")}


def evening(con, login, now):
    """Her evening, by the clock: each part alone; one that cannot be read is null, and the page says so."""
    day, out = now.strftime("%Y-%m-%d"), dict(phase=phase(now))
    if out["phase"] == "day":
        return out
    out["ticks"] = ticks(con, login, day)
    try:
        import slip_log                                  # noqa: PLC0415 -- Report baaki's own lists
        x = [r for r in slip_log.xray_pending(con) if r["st"] != "mailed"]
        out["xray"] = dict(today=sum(1 for r in x if str(r["day"]) == day), older=sum(1 for r in x if str(r["day"]) < day))
    except Exception:                                    # noqa: BLE001
        out["xray"] = None
    try:
        out["blood"] = sum(1 for r in slip_log.blood_pending(con)[0] if r["st"] != "later")
    except Exception:                                    # noqa: BLE001
        out["blood"] = None
    if out["phase"] == "night" and now.weekday() != 6:
        try:
            out["docterz"] = night_reports(con, day)
        except sqlite3.Error:
            out["docterz"] = None
    return out


def page(login, preview=False):
    f = home_foot.frame()
    name = WHO[login]["name"]
    h = HOME_HTML
    for k, v in (("__PREVIEW__", home_foot.preview(name, "reception") if preview else ""), ("__NAME__", name), ("__DOORS__", home_foot.doors_js()),
                 ("__PUSH__", "" if preview else '<script src="/portal/push/lab.js" defer></script>'),   # F-2231: the bar speaks of the browser it is in
                 ("__FOOT__", home_foot.foot("hi", preview, OLD_HOME, f.HOMES[login]["help"] if f else "")),
                 ("__UP__", f.up_html() if f else ""), ("__VERSION__", VERSION)):
        h = h.replace(k, v)
    if WHO[login].get("evening"):                        # S1421: her parts are told by one word of the page's script; a page she does not have is left out
        h = h.replace("var EV=0;", "var EV=1;").replace('<a class=tl href="/finance/reports/aaj"><span>Aaj ki reports</span></a>', "").replace("Aur 8 page", "Aur 7 page")
    return h


HOME_HTML = r"""<!doctype html><html lang=hi><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name=apple-mobile-web-app-capable content=yes>
<title>__NAME__</title>
<script>window.__ckbar=1;/* this page draws its own Check karein strip */</script>
<style>
*{box-sizing:border-box}body{margin:0;background:#F4F6F5;font-family:Inter,-apple-system,system-ui,sans-serif;color:#161C1A;-webkit-text-size-adjust:100%}
a{text-decoration:none;color:inherit}[hidden]{display:none!important}.mut{color:#5B6661}
main{max-width:1280px;margin:0 auto;padding:10px 10px calc(14px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:7px}
.hd{display:flex;align-items:center;justify-content:space-between;gap:8px}.hd .nm{font-size:18px;font-weight:800}.hd .nm span{font-weight:400;color:#5B6661;font-size:14px}
.pg{display:inline-flex;align-items:center;gap:6px;font-size:12px;white-space:nowrap}.pg i{display:inline-block;width:60px;height:7px;background:#E3E8E5;border-radius:4px;overflow:hidden}.pg i b{display:block;height:100%;width:0;background:#0E6E5C}
.strip{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:36px;background:#B23A2E;color:#fff;border-radius:10px;padding:4px 12px;font-size:13px}.strip span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.calls{display:flex;flex-direction:column;gap:6px}
.cl{display:flex;align-items:center;gap:10px;min-height:44px;padding:0 10px 0 5px;background:#EEF4FB;border:1px solid #CFE0F2;border-radius:10px;font-size:13px;white-space:nowrap;overflow:hidden}
.cl .b{display:flex;align-items:center;gap:6px;height:34px;padding:0 10px;border-radius:7px;background:#1D5B8C;color:#fff;font-weight:700;flex:none}.cl .b svg{width:16px;height:16px}
.cl .l{color:#5B6661}.cl .g{color:#0E6E5C}.cl .s{color:#9AA49F}.cl .t{margin-left:auto;font-size:12px;color:#5B6661}
.ms{display:flex;align-items:center;gap:8px;height:38px;padding-left:8px;border-radius:8px;border:1px solid #EFC3BE;border-left:4px solid #B3261E;background:#FBE1DE;overflow:hidden;font-size:13px}
.ms .n{flex:1;min-width:0;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.ms .ch{display:inline-flex;align-items:center;gap:6px;flex:none}.ms .ch span{display:inline-flex;align-items:center;gap:2px;font:12px ui-monospace,SFMono-Regular,Menlo,monospace}.ms .ic{width:13px;height:13px;display:block}
.ms .w{flex:none;font-size:12px;font-weight:700;color:#B3261E;white-space:nowrap}.ms .x{flex:none;width:46px;height:100%;display:flex;align-items:center;justify-content:center;background:#B3261E;color:#fff}.ms .x svg{width:16px;height:16px}
.ms .d{flex:none;background:#8A5A00;color:#fff;border-radius:4px;padding:1px 6px;font-size:11px;font-weight:700}.ms.old{background:#FFF1D2;border-color:#EBD3A0;border-left-color:#C98A12}.ms.old .w{color:#8A5A00}.ms.old .x{background:#8A5A00}
.more{font:inherit;font-size:12px;font-weight:700;color:#1D5B8C;background:none;border:0;text-align:left;padding:6px 8px;min-height:34px;cursor:pointer}
.say{font-size:12.5px;font-weight:700;color:#8A5A00;padding:4px 8px}
details{border-radius:10px}summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:10px;min-height:38px;padding:0 10px;font-size:13px;white-space:nowrap}summary::-webkit-details-marker{display:none}
summary .c{margin-left:auto;color:#5B6661}details[open]>summary .c{transform:rotate(180deg)}
.wa{background:#F1F8F3;border:1px solid #CBE3D3}.wa summary b{color:#1E7A45}.wa .in{padding:0 10px 8px}
.wr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 8px;align-items:center;border-top:1px solid #DCEBE0;padding:7px 0}.wr .a1{display:flex;justify-content:space-between;gap:8px;font-size:13.5px;font-weight:700}.wr .a1 span:first-child{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.wr .wt{white-space:nowrap;font-size:12px}.wt.rose{color:#B3261E}.wt.amber{color:#8A5A00}.wr .a2{font-size:12px;color:#4A5562;overflow-wrap:anywhere}.wr .a3{font-size:13px;overflow-wrap:anywhere;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
.wr .g{display:flex;gap:6px}.wr .g a{min-height:40px;padding:0 10px;border:1px solid #1F5FBF;border-radius:8px;background:#fff;color:#1F5FBF;font-size:12.5px;font-weight:700;display:flex;align-items:center}.wr .g a:first-child{background:#1F5FBF;color:#fff}
.wk{border:1px solid;border-left:5px solid}.wk summary .t{font-size:14px;font-weight:800}.wk .in{display:flex;flex-direction:column;gap:3px;padding:2px 10px 8px}
.k1{background:#DDF1F4;border-color:#A6D3DA;border-left-color:#0B6B7D}.k1 .t{color:#0B6B7D}.k2{background:#EEF4FB;border-color:#CFE0F2;border-left-color:#1D5B8C}.k2 .t{color:#1D5B8C}.k3{background:#F3EFFA;border-color:#DED3F0;border-left-color:#5B3E96}.k3 .t{color:#5B3E96}
.k4{background:#E6E7F6;border-color:#C3C6EA;border-left-color:#2F357F}.k4 .t{color:#2F357F}.k5{background:#F8ECE3;border-color:#E6CFBF;border-left-color:#8A3F14}.k5 .t{color:#8A3F14}.k5 .or .t{color:#0E6E5C}.k5 .or{margin-top:2px}.wk.ok{background:#E9F4F0;border-color:#CFE3DD;border-left-color:#0E6E5C}.wk.ok .t{color:#0E6E5C}
.ln{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:13px;min-height:36px}.ln span:first-child{min-width:0}.ln .s{font-weight:800;font-size:12px;white-space:nowrap}
.tk{flex:none;font:inherit;font-size:12px;font-weight:800;min-height:36px;padding:0 12px;border:1px solid #0E6E5C;border-radius:8px;background:#fff;color:#0E6E5C;cursor:pointer;white-space:nowrap}.tk.on{background:#0E6E5C;color:#fff}
.am{color:#A9730E!important}.rd{color:#B23A2E!important}.gr{color:#0E6E5C!important}.bl{color:#1D5B8C!important}.gy{color:#5B6661!important}
.lab{background:#F4EEF9;border:1px solid #D9CBE6;border-radius:11px}
.st{display:flex;align-items:center;gap:7px;background:#4B2A6B;color:#fff;border-radius:10px 10px 0 0;padding:7px 8px 7px 11px}.st .h{flex:1;min-width:0;display:flex;align-items:center;gap:7px;font-size:14px;font-weight:800;white-space:nowrap}.st .h svg{width:15px;height:15px;flex:none}
.st a{flex:none;display:flex;align-items:center;min-height:36px;padding:0 11px;border-radius:8px;background:#fff;color:#2B1640;font-size:13px;font-weight:800;white-space:nowrap}.st a.y{background:#FFD76A}
.g3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.lab .g3{padding:8px}
.tl{display:flex;flex-direction:column;justify-content:center;min-height:42px;padding:2px 5px;background:#fff;border:1px solid #D9DFDB;border-radius:8px;font-size:11.5px;font-weight:700;line-height:1.25}.tl span{white-space:nowrap}.lab .tl{font-size:12px;padding:2px 6px;border-color:#D9CBE6}.tl.go{background:#7A4E9E;border-color:#7A4E9E;color:#fff}.tl.go .n{color:#fff!important}
.or{background:#EAF5F2;border:1px solid #C6E3DA;border-left:5px solid #0E6E5C}.or summary .t{font-size:14px;font-weight:800;color:#0E6E5C}.or .in{display:flex;flex-direction:column;gap:8px;padding:2px 10px 10px}
.sp{display:flex;flex-direction:column;gap:6px;background:#fff;border:1px solid #C6E3DA;border-radius:10px;padding:8px 10px}.sp .h{display:flex;justify-content:space-between;gap:8px;font-size:13.5px;font-weight:700}.sp .r{display:flex;gap:8px}
.bt{flex:1;display:flex;align-items:center;justify-content:center;min-height:44px;border:2px solid #0E6E5C;border-radius:10px;background:#fff;color:#0E6E5C;font-size:13px;font-weight:800;text-align:center;padding:4px 6px}.bt.f{background:#0E6E5C;color:#fff}.bt.d{border:1px dashed #0E6E5C;min-height:40px;font-size:12px}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.sc,.sl{display:flex;flex-direction:column;justify-content:center;min-height:50px;padding:0 12px;border-radius:10px}.sc{background:#0F6B6B;color:#fff}.sc b{font-size:15px}.sl{background:#fff;border:2px solid #1D5B8C}.sl b{font-size:13.5px}.sc span,.sl span{font-size:11.5px}
.au{background:#F9FAF9;border:1px solid #D9DFDB}.au .in{padding:0 6px 6px}.au summary{font-weight:700;color:#5B6661}.au .g3{grid-template-columns:repeat(2,minmax(0,1fr))}
.foot{font-size:12px;color:#5B6661;text-align:center}
@media (min-width:900px){main{padding:14px 24px 20px;gap:10px}.top3{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) minmax(0,1fr);gap:12px;align-items:start}.lab .g3,.tiles,.au .g3{grid-template-columns:repeat(6,minmax(0,1fr))}.tl,.lab .tl{font-size:13px;padding:4px 10px;min-height:48px}.st .h{font-size:16px}.pg i{width:90px}.au{background:none;border:0}.au summary{display:none}.au .in{padding:0}.or .in{flex-direction:row;align-items:stretch}.or .sp{flex:1}}
@media (max-width:375px){.tl,.lab .tl{font-size:10.5px;padding:2px 4px}}
@media (max-width:899px){.top3{display:flex;flex-direction:column;gap:7px}.top3>div{display:flex;flex-direction:column;gap:7px}}
@media (min-width:900px){.top3>div{display:flex;flex-direction:column;gap:8px}}
</style></head><body><main>
__PREVIEW__
<div class=hd><span class=nm>__NAME__ <span id=day></span></span><span class=pg id=pg hidden><i><b id=pgf></b></i><b id=pgn></b></span></div>
<div class=strip id=lv style="background:#8A5A00;flex-wrap:wrap" hidden><b id=lvt>Jaane se pehle punch karein</b><span id=lvb style="display:flex;gap:6px;overflow:visible"></span></div>
<a class=strip id=ck href="/finance/checks" hidden><b id=ckb></b><span id=cks></span></a>
<div class=top3>
<div class=calls>
 <a class=cl id=cl href="/portal/console/staff"><span class=b><svg viewBox="0 0 24 24" fill=none stroke=currentColor stroke-width=2.2 stroke-linecap=round stroke-linejoin=round><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>Call Console</span><span id=ct></span><span id=cg></span><span class=t id=cw></span></a>
 <div class=say id=cs hidden></div><div class=calls id=cm></div>
 <details class=wa id=wa hidden><summary><b id=wab></b><span class=c>&#9662;</span></summary><div class=in id=wal></div></details>
</div>
<div><details class="wk k4" id=w4 hidden><summary><span class=t>Jaane se pehle</span><b id=n4></b><span class=c>&#9662;</span></summary><div class=in id=b4></div></details>
 <details class="wk k5" id=w5 hidden><summary><span class=t>Shaam ka kaam</span><b id=n5></b><span class=c>&#9662;</span></summary><div class=in><div id=b5></div></div></details>
 <details class="wk k1" id=w1 data-wide><summary><span class=t>Subah ki entries</span><b id=n1>&hellip;</b><b class=rd id=l1></b><span class=c>&#9662;</span></summary><div class=in id=b1></div></details></div>
<div><details class="wk k2" id=w2 data-wide><summary><span class=t>Aaj ka kaam</span><b id=n2>&hellip;</b><span class=c>&#9662;</span></summary><div class=in id=b2></div></details>
 <details class="wk k3" id=w3 hidden><summary><span class=t>Mahine ka kaam</span><b id=n3></b><span class=c>&#9662;</span></summary><div class=in id=b3></div></details></div>
</div>
<div class=lab><div class=st><span class=h><svg viewBox="0 0 24 24" fill=none stroke=currentColor stroke-width=2.2 stroke-linecap=round stroke-linejoin=round><polyline points="6 9 6 2 18 2 18 9"/><rect x=6 y=14 width=12 height=8 /><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/></svg>Lab daily statement</span><a class=y href="/finance/lab/statement">Today</a><a id=sy href="/finance/lab/statement">Yesterday</a></div>
 <div class=g3><a class="tl go" id=t_lab href="/finance/lab/r"><span>Lab entry &rarr;</span></a><a class=tl id=t_rep href="/finance/lab/r/reports"><span>Reports</span></a><a class=tl id=t_bal href="/finance/lab/r/balance"><span>Balance</span></a>
 <a class=tl href="/finance/lab/c"><span>Doctor centres</span></a><a class=tl id=t_hc href="/finance/lab/r/home"><span>Home collection</span></a><a class=tl href="/finance/lab/r/estimate"><span>Estimate</span></a></div></div>
<details class=or id=or><summary><span class=t>Sanjeevni order</span><span id=ot class=mut>&hellip;</span><span class=c>&#9662;</span></summary><div class=in id=ob></div></details>
<div class=two id=two><a class=sc id=sc href="/scanapp/intake"><b>Scan karein</b><span>bill, kaagaz</span></a><a class=sl id=sla href="/finance/slips"><b>OPD &amp; X-ray Slips</b><span id=sl>aaj ki parchi</span></a></div>
<div class="g3 tiles"><a class=tl id=t_rb href="/finance/slips/pending"><span>Report baaki</span></a><a class=tl id=t_on href="/portal/booking"><span>Online booking</span></a><a class=tl id=t_sr href="/register/review"><span>Staff Register</span></a>
 <a class=tl id=t_dc href="/finance/clinic/register"><span>Docterz collection</span></a><a class=tl href="/finance/clinic/match"><span>Morning match</span></a><a class=tl href="/finance/physio"><span>Physiotherapy</span></a>
 <a class=tl href="/portal/ring/list"><span>Call ke baad</span></a><a class=tl href="/portal/forms"><span>Forms</span></a><a class=tl id=t_at href="/register/me"><span>Meri attendance</span></a></div>
<details class=au id=au data-wide><summary><span>Aur 8 page</span><span class=c>&#9662;</span></summary><div class=in><div class=g3>
 <a class=tl id=t_dy href="/finance/clinic/check/mine"><span>Day check</span></a><a class=tl href="/finance/clinic/day"><span>Docterz Revenue</span></a><a class=tl href="/finance/petty"><span>Bhati aaj</span></a><a class=tl href="/finance/returns/desk"><span>Vaapsi Desk</span></a>
 <a class=tl href="/finance/stockmatch"><span>Stock milaan</span></a><a class=tl href="/finance/reports/aaj"><span>Aaj ki reports</span></a><a class=tl href="/finance/checks"><span>Check karein</span></a><a class=tl href="/portal/go/call-tracker"><span>Call Tracker</span></a></div></div></details>
__FOOT__
</main>
__UP__
<script>/* __VERSION__ */(function(){
function $(i){return document.getElementById(i);}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function sh(u,d){return (typeof u==='string'&&/^\/(?!\/)/.test(u))?u:d;}
function j(u){return fetch(u,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;});}
/* the owner's preview ?as=<login> asks each per-login door for that person's answers; the morning card is reception's */
var AS=(function(){try{return new URLSearchParams(location.search).get('as')||'';}catch(e){return '';}})(),Q=AS?('?as='+encodeURIComponent(AS)):'';
var M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],W=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
function p2(n){return ('0'+n).slice(-2);}
function dm(s){var m=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(s||''));return m?(Number(m[3])+'-'+M[Number(m[2])-1]):'';}
function iso(d){return d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate());}
/* a tile's second line: its state; nothing when it is not known */
function tile(i,t,c){var e=$(i),n=e.querySelector('.n');if(t==null||t===''){if(n)n.remove();return;}if(!n){n=el('span','n');e.appendChild(n);}n.className='n '+(c||'gy');n.textContent=t;}
var ATT='';function head(){var d=new Date();$('day').textContent='· '+W[d.getDay()]+' '+p2(d.getDate())+'-'+M[d.getMonth()]+(ATT?(' · '+ATT):'');}
var EV=0;   /* S1421: 1 on Alisha's page */
/* ---- Check karein */
function ck(){if(AS)return;j('/finance/checks/api/bar').then(function(d){var s=$('ck');if(!d||!d.ok){s.hidden=false;$('ckb').textContent='Check karein';$('cks').textContent='abhi nahi khula — kholiye';return;}
 if(!d.bar||!Number(d.open)){s.hidden=true;return;}s.hidden=false;s.href=sh(d.go,'/finance/checks');$('ckb').textContent='Check karein · '+Number(d.open);$('cks').textContent=String(d.small||'').split(' · ')[0]+' →';});}
/* ---- calls */
function cu(t){return '/portal/console/staff?tab='+t+(AS?('&as='+encodeURIComponent(AS)):'');}
function tri(e,l,x){e.textContent='';e.appendChild(el('span','l',l+' '));[['b','g',x[0]],['span','s','/'],['b','',x[1]],['span','s','/'],['b','',x[2]]].forEach(function(p){e.appendChild(el(p[0],p[1],String(p[2])));});}
function cline(){if(AS)$('cl').href='/portal/console/staff?as='+encodeURIComponent(AS);j('/portal/console/staff/api/line'+Q).then(function(d){
 if(!d||!d.ok){$('ct').textContent='';$('cg').textContent='';$('cw').textContent='kholiye →';return;}
 if(EV){CF=d;$('cg').textContent='';$('cw').textContent=d.at||'';if(FZ==='day'&&d.grace&&d.overdue)tri($('ct'),'follow-up',['reached','called','due'].map(function(k){return (d.grace_left||d.grace)[k]+d.overdue[k];}));else $('ct').textContent='';eve();return;}
 if(d.today)tri($('ct'),'aaj',[d.today.reached,d.today.called,d.today.due]);else $('ct').textContent='';
 if(d.grace)tri($('cg'),'grace',[d.grace.reached,d.grace.called,d.grace.due]);else $('cg').textContent='';$('cw').textContent=d.at||'';});}
var PH='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>';
function miss(r,old){var l=r.line||{who:r.name||r.phone_h||'',chain:[],sub:'',n:1},w=el('div','ms'+(old?' old':''));
 if(old)w.appendChild(el('span','d',dm(r.day)));w.appendChild(el('span','n',l.who||''));
 var c=el('span','ch');(l.chain||[]).slice(-2).forEach(function(i){var s=el('span');s.innerHTML=String(i.svg||'');s.appendChild(document.createTextNode(i.t_h||''));c.appendChild(s);});w.appendChild(c);
 if(!old)w.appendChild(el('span','w',String(l.sub||'').replace(/^waiting\s+/,'')));else if(Number(l.n)>1)w.appendChild(el('span','w','×'+l.n));
 var x=el('a','x');x.href=cu('missed');x.setAttribute('aria-label','Call back');x.innerHTML=PH;w.appendChild(x);return w;}
function chat(r){var k=r.card||{who:r.name||r.phone_h||'',phone_h:r.phone_h||'',last_h:'',n:1,text:'',media:r.msg||r.sub||''},w=el('div','wr'),t=el('div'),a=el('div','a1');t.style.minWidth='0';
 a.appendChild(el('span',null,k.who||''));a.appendChild(el('span','wt '+(k.tone||''),k.wait_h||''));t.appendChild(a);
 t.appendChild(el('div','a2',[k.phone_h||'',k.last_h||'',Number(k.n)>1?(k.n+' messages'):''].filter(Boolean).join(' · ')));
 var m=[k.media||'',k.text?('“'+k.text+'”'):''].filter(Boolean).join(' · ');if(m)t.appendChild(el('div','a3',m));w.appendChild(t);
 var g=el('div','g');['Reply','Call'].forEach(function(b){var q=el('a',null,b);q.href=cu('wa');g.appendChild(q);});w.appendChild(g);return w;}
var MORE=false,MAX=4;
function calls(){j('/portal/console/staff/api/lists'+Q).then(function(d){var B=$('cm'),s=$('cs');B.textContent='';$('wal').textContent='';
 if(!d||!d.ok||!d.tabs){s.hidden=false;s.textContent='Call ki list abhi nahi khuli — Call Console kholiye';$('wa').hidden=true;return;}
 var bad=d.fu_ok===false||d.wa_ok===false||d.carry_ok===false;s.hidden=!bad;if(bad)s.textContent='Kuch list abhi nahi khuli — Call Console kholiye';
 var T=String(d.now||'').slice(0,10),ms=d.tabs.missed||[],wa=d.tabs.wa||[];function old(r){return !!(r.day&&T&&r.day<T);}
 var L=ms.filter(function(r){return !old(r);}).reverse().concat(ms.filter(old).sort(function(a,b){return a.day<b.day?1:(a.day>b.day?-1:0);}));
 L.forEach(function(r,i){var x=miss(r,old(r));if(i>=MAX&&!MORE)x.hidden=true;B.appendChild(x);});
 if(L.length>MAX&&!MORE){var b=el('button','more','+ '+(L.length-MAX)+' aur missed call');b.type='button';b.onclick=function(){MORE=true;Array.prototype.forEach.call(B.children,function(x){x.hidden=false;});b.remove();};B.appendChild(b);}
 $('wa').hidden=!wa.length;$('wab').textContent='WhatsApp · '+wa.length;wa.slice().sort(function(a,b){return a.day<b.day?1:(a.day>b.day?-1:0);}).forEach(function(r){$('wal').appendChild(chat(r));});});}
/* ---- the three lists: one line each, opening under itself */
var D=__DOORS__,OWN={'reception.order_arrival':'/finance/porders/s454/late','reception.bill_scan':'/finance/porders/s454/scan'};   /* S1407: each row its own page */
function dr(k){return k==='docterz'?'':sh(D[k],'/finance/subah');}   /* the Docterz reports are made in Docterz on the reception PC: no page here */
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
function line(t,s,c,href){var a=el(href?'a':'div','ln');if(href)a.href=href;a.appendChild(el('span',null,t));a.appendChild(el('span','s '+(c||''),s));return a;}
function FAIL(t,href){return {o:0,f:1,n:line(t,'abhi nahi khula — kholiye','am',href)};}
var S={a:[],m:[],s:[],e:[],n:[]},OK={a:false,s:false};
function fill(b,R){b.textContent='';R.slice().sort(function(x,y){return x.o-y.o;}).forEach(function(r){b.appendChild(r.n);});if(!R.length)b.appendChild(el('span','mut','Kuch baaki nahi ✓'));}
function left(R){return R.filter(function(x){return x.o<2;}).length;}function tot(R){return R.filter(function(x){return x.o<3;}).length;}
function say(R,o){return R.length&&R.every(function(x){return x.f;})?'abhi nahi khula':(o?(o+' baaki'):'✓');}   /* a list that could not be read is never a number and never a tick */
function paint(){var o1=left(S.s),o2=left(S.a),o3=left(S.m),lt=S.s.filter(function(x){return x.late;}).length;
 if(OK.s){$('n1').textContent=say(S.s,o1);$('l1').textContent=!lt?'':(lt===o1?'(late)':('· '+lt+' late'));   /* S1411: all that waits is late = said once */
  $('w1').classList.toggle('ok',!o1);if(EV)$('w1').hidden=!o1;fill($('b1'),EV?S.s.filter(function(x){return x.o<2;}):S.s);card();}
 if(OK.a){$('n2').textContent=say(S.a,o2);$('w2').classList.toggle('ok',!o2);fill($('b2'),S.a);$('w3').hidden=!o3;$('n3').textContent=o3+' baaki';fill($('b3'),S.m);}
 var all=S.s.concat(S.a,S.m,S.e,S.n),al=tot(all),dn=al-left(all);if(OK.s&&OK.a&&al&&!all.some(function(x){return x.f;})){$('pg').hidden=false;$('pgn').textContent=dn+'/'+al;$('pgf').style.width=Math.round(100*dn/al)+'%';}}
/* S1486: the petrol lines open their own card and answer there; the whole morning card stands at the end once nothing waits */
function card(){if(!S.s.length||left(S.s))return;var a=line('Subah ka card','→','bl','/finance/subah');a.id='sk';$('b1').appendChild(a);}
var VN={scooty:'Scooty',bike:'Bike'};
function veh(s){var w=String(s.words||''),r=/^Rs [\d,]+/.exec(w),t=/\d\d:\d\d/.exec(w);return {t:VN[s.key]+(r?(' — petrol '+r[0]):' — petrol nahi bhara')+(s.carried?' ('+dm(s.day)+')':''),s:'✓'+(t?' '+t[0]:'')};}
/* S1421: what her bands and the order card already say is not said again in the list */
var MINE=/^reception\.(order_arrival|bill_scan|medicine_orders|night_exports|night_counter_sheet)$/;
var FZ='day',EVD=null,CF=null,ORD=0,P0='';
/* a line of hers with no other record: two taps (the print: one, it opens the page) */
function done(k,f){fetch('/finance/mine/api',{method:'POST',credentials:'same-origin',keepalive:true,headers:{'Content-Type':'application/json'},body:JSON.stringify({tick:k})}).then(function(x){return x.json();}).catch(function(){return null;}).then(f);}
function own(k,t,go){var at=(EVD.ticks||{})[k];if(at)return {o:2,n:line(t,'✓ '+at,'gr',go||'')};
 var w=el('div','ln'),x=el('span',null,t);x.style.cssText='flex:1;min-width:0';w.appendChild(x);w.appendChild(el('span','s am','baaki'));
 var b=el('button','tk',go?'Print →':'Tick karein'),z=0,h;b.type='button';b.onclick=function(){if(AS){b.textContent='Preview only';setTimeout(function(){b.textContent=go?'Print →':'Tick karein';},2000);return;}
  if(go){b.disabled=true;done(k,function(){location.href=go;});return;}
  if(!z){z=1;b.textContent='Pakka?';b.classList.add('on');h=setTimeout(function(){z=0;b.textContent='Tick karein';b.classList.remove('on');},5000);return;}
  clearTimeout(h);b.disabled=true;b.textContent='…';done(k,function(r){if(r&&r.ok){mine();return;}z=0;b.disabled=false;b.classList.remove('on');b.textContent='Nahi hua — dobara';});};
 w.appendChild(b);return {o:0,n:w};}
function cnt(t,n,s,href){return n==null?FAIL(t,href):{o:n?0:2,n:line(t,n?s:'✓',n?'am':'gr',href)};}
function calls1(t,f){if(!f)return FAIL(t,'/portal/console/staff');var r={o:f.called<f.due?0:2,n:line(t,'','',cu('calls'))};if(!f.due){r.n.lastChild.textContent='✓';r.n.lastChild.className='s gr';return r;}r.n.lastChild.style.fontWeight='400';tri(r.n.lastChild,'',[f.reached,f.called,f.due]);r.n.lastChild.firstChild.remove();return r;}
function eve(){if(!EV||!EVD)return;var d=EVD;FZ=d.phase;if(FZ==='day'){$('w4').hidden=$('w5').hidden=true;S.e=[];S.n=[];return;}
 var x=d.xray,E=[calls1('Call karein — Grace, jo reh gaye',CF&&(CF.grace_left||CF.grace)),calls1('Call karein — Overdue',CF&&CF.overdue),
  cnt('X-ray file karein — aaj subah ke',x?x.today+x.older:null,x?(x.today?(x.today+(x.older?(' · pehle ka '+x.older):'')):('pehle ka '+x.older)):'','/finance/slips/pending?t=xray'),
  cnt('Blood report lab se email karwayein',d.blood,d.blood+' baaki','/finance/slips/pending?t=blood'),own('tubes','Reception mein tube, syringe poore karein'),own('charge','Mobile phone charge karein')];
 S.e=E;var N=[];if(FZ==='night'){N.push(own('stmt','Lab daily statement print karein','/finance/lab/statement'));
  if(d.docterz===null)N.push(FAIL('Docterz ki report','/finance/clinic/day'));else if(d.docterz)[['consultation','Docterz Consultation report'],['followup','Docterz Follow-up log']].forEach(function(k){N.push({o:d.docterz[k[0]]?2:0,n:line(k[1],d.docterz[k[0]]?'✓':'baaki',d.docterz[k[0]]?'gr':'am','')});});}
 S.n=N;var B=$('b5');if($('or').parentNode!==B.parentNode)B.parentNode.appendChild($('or'));
 band('5',S.e,ORD);band('4',S.n,0);$('w5').hidden=false;$('w4').hidden=FZ!=='night';
 if(P0!==FZ){P0=FZ;var big=window.matchMedia&&window.matchMedia('(min-width:900px)').matches;$('w5').open=FZ==='shaam'||big;$('w4').open=true;}paint();}
function band(i,R,more){var o=left(R)+(more?1:0);$('n'+i).textContent=say(R,o);$('w'+i).classList.toggle('ok',!o);fill($('b'+i),R);
 if(i==='4'&&R.some(function(r){return r.o===0&&/Docterz/.test(r.n.textContent);}))$('b4').appendChild(el('div','foot','Docterz report: reception PC par nikaliye'));}
var MON=/^\/(register\/attcorr|finance\/porders\/bws)/;
function aaj(){j('/finance/aaj/api/list'+Q).then(function(d){if(!d||!d.ok){S.a=[FAIL('Aaj ka kaam ki list','/finance/aaj')];S.m=[];OK.a=true;paint();return;}
 var A=[],G=[],wait=0,hid=0,memo={};function get(u){return memo[u]||(memo[u]=j(u));}
 function add(g,r){g.push(r);}
 (d.sections||[]).forEach(function(s){(s.rows||[]).forEach(function(r){if(EV&&MINE.test(r.id))return;var own=OWN[r.id]||sh(r.door,''),href=own||'/finance/aaj',g=(s.key==='month'||MON.test(href))?G:A;
  if(r.kind==='tick'){if(r.later)return;add(g,{o:r.done?2:1,n:tick(r,own)});}
  else if(AS&&r.preview){hid++;}   /* the door would answer for the owner, not for her */
  else if(r.kind==='done')add(g,{o:2,n:line(r.text,'✓','gr',href)});
  else if(r.kind==='job')add(g,{o:0,n:line(r.text,'baaki','am',href)});
  else if(r.kind==='fetch'&&r.fetch&&r.fetch.url){var f=r.fetch;if(/\/finance\/checks\//.test(f.url))return;wait++;   /* the strip carries it */
   get(f.url).then(function(x){wait--;if(!x)add(g,FAIL(r.text,href));
    else if(typeof x[f.field]!=='undefined'&&(!f.only_if||x[f.only_if])&&Number(x[f.field]||0)>0){var gr=x.green&&x.green.indexOf&&x.green.indexOf(f.field)>=0;
     add(g,{o:gr?2:0,n:line((f.text_field&&x[f.text_field])?String(x[f.text_field]):r.text,gr?'✓':'baaki',gr?'gr':'am',href)});}
    if(!wait)end();});}});});
 var T=iso(new Date());(d.tasks||[]).forEach(function(t){if(t.state==='closed')return;var u=String(t.due||'').slice(0,10),s,c,o;
  if(t.state==='done'){s='✓';c='gr';o=2;}else if(t.state!=='open'){s='nahin ho paaya';c='gy';o=2;}else if(u&&u<T){s=dm(u)+' · late';c='rd';o=0;}else if(!u||u===T){s=u?'aaj tak':'baaki';c='am';o=0;}else{s=dm(u)+' tak';c='bl';o=1;}
  A.push({o:o,n:line(String(t.text||'').split('\n')[0].slice(0,70),s,c,'/finance/aaj')});});
 function end(){if(hid)A.push({o:3,n:el('div','mut','Work in her own name ('+hid+') shows only on her own login')});if(d.partial)A.push(FAIL('Kuch kaam abhi nahi padhe gaye','/finance/aaj'));S.a=A;S.m=G;OK.a=true;paint();}
 if(!wait)end();});}
function subah(){j('/finance/subah/api/card'+(AS?'?as=reception':'')).then(function(d){if(!d||!d.ok){S.s=[FAIL('Subah ki entry','/finance/subah')];OK.s=true;paint();return;}
 var c=d.card,R=[],p=0;if(!c||c.on===false){S.s=[];OK.s=true;paint();return;}
 function add(s,ok,t){var lt=!ok&&!!(s.late||s.carried);var v=VN[s.key]?veh(s):null;R.push({o:ok?2:(lt?0:1),late:lt,n:line(v&&ok?v.t:(t||((s.hi||'')+(s.carried?' ('+dm(s.day)+')':'')))+(s.key==='docterz'&&!ok?' — reception PC par Docterz se nikaliye':''),ok?(v?v.s:'✓'):(lt?'late':(Number(s.n)>1?(s.n+' baaki'):'baaki')),ok?'gr':(lt?'rd':'am'),v?(dr(s.key)+(/\?/.test(dr(s.key))?'&':'?')+'v='+(s.carried?'':s.key)):dr(s.key))});}
 function end(){S.s=R;OK.s=true;paint();}
 (c.lines||[]).forEach(function(s){if(EV&&s.key==='xray')return;if(s.key==='register')tile('t_dc',s.done?'✓ kal ka':'kal ka baaki',s.done?'gr':'am');
  if(!s.done&&s.fetch){p++;j(s.fetch).then(function(x){p--;if(!x||typeof x.open==='undefined')R.push(FAIL(s.hi||'',dr(s.key)));else add(s,Number(x.open)===0,Number(x.open)?x.text:'');if(!p)end();});}else add(s,!!s.done);});
 if(!p)end();});}
/* ---- lab */
function lab(){j('/finance/lab/api/reception_card').then(function(d){if(!d||!d.ok){tile('t_lab','');tile('t_rep','');return;}tile('t_lab','today '+Number(d.samples_today||0),'');var n=Number(d.reports_waiting||0);tile('t_rep',n?(n+' to give'):'✓',n?'am':'gr');});
 j('/finance/lab/api/balance_line').then(function(d){if(!d||!d.ok){tile('t_bal','');return;}var n=Number(d.n||0);$('t_bal').href=sh(d.url_staff,'/finance/lab/r/balance');tile('t_bal',n?(n+' · Rs '+Math.round(Number(d.total_p||0)/100).toLocaleString('en-IN')):'✓',n?'rd':'gr');});}
/* ---- Sanjeevni order: only the steps that have something in them */
function ord(){j('/finance/porders/api/reception_card').then(function(d){var t=$('ot'),b=$('ob');b.textContent='';t.textContent='';t.className='';
 if(!d||!d.ok){t.className='am';t.textContent='abhi nahi khula';b.appendChild(line('Purchase orders','kholiye →','bl','/finance/porders'));return;}
 var nul=[d.send_wa,d.send_call,d.scan,d.late].some(function(x){return x===null||typeof x==='undefined';}),w=Number(d.send_wa||0),c=Number(d.send_call||0),s=Number(d.scan||0),l=Number(d.late||0),pr=Number(d.credit||0);   /* S1417: Sanjeevni's purchase returns whose paper is not scanned (S1413) */
 [['order',w+c,'rd'],['bill',s,'am'],['late',l,'rd'],['return',pr,'am']].forEach(function(p){if(!p[1])return;if(t.textContent)t.appendChild(document.createTextNode('  '));t.appendChild(document.createTextNode(p[0]+' '));t.appendChild(el('b',p[2],String(p[1])));});
 if(EV){ORD=w+c+s+l+pr;if(EVD)eve();}
 if(!t.textContent){t.className=nul?'am':'gr';t.textContent=nul?'kuch abhi nahi khula':'aaj koi order nahi ✓';}
 function step(h,n,cl,sub,rows){var x=el('div','sp'),y=el('div','h');y.appendChild(el('span',null,h));y.appendChild(el('span',cl,n));x.appendChild(y);x.appendChild(el('div','mut',sub));x.lastChild.style.fontSize='12px';
  rows.forEach(function(R){var r=el('div','r');R.forEach(function(q){var a=el('a','bt '+q[2],q[0]);a.href=q[1];r.appendChild(a);});x.appendChild(r);});b.appendChild(x);}
 var P='/finance/porders/s454/',o=sh(d.url_order,P+'order');
 if(d.frozen)b.appendChild(line('Dawa ka order abhi roka hua hai','','am',o));
 if(w+c)step('1 · Order karna hai',(w+c)+' supplier','rd',[w?(w+' ko WhatsApp'):'',c?(c+' ko call'):''].filter(Boolean).join(', '),[[w?['Sab ko WhatsApp bhejo',P+'order/whatsapp','f']:null,c?['Call karo · '+c,o,'']:null].filter(Boolean),[['Order sheet print',P+'sheet.pdf','d'],['Marg ka order (PDF)',P+'marg.pdf','d']]]);
 if(s)step('2 · Bill scan karna hai',s+' bill','am','ek scan mein ek bill',[[['Bill scan karein',sh(d.url_scan,P+'scan'),'f']]]);
 if(l)step('3 · Order late — supplier ko call',l+' order','rd','maal abhi nahi aaya',[[['Call karo',sh(d.url_late,P+'late'),'']]]);
 if(pr)step('4 · Purchase return',pr+' return','am','dealer ka return wala kaagaz scan kijiye',[[['Purchase return scan karein',sh(d.url_credit,P+'credit'),'']]]);
 b.appendChild(line('Purchase orders','kholiye →','bl',sh(d.url_home,'/finance/porders')));});}
/* ---- this page's own counts */
function fresh(v){if(!v||v==='__VERSION__')return;try{if(sessionStorage.getItem('s1403v')===v)return;sessionStorage.setItem('s1403v',v);}catch(e){return;}location.reload();}   /* F-2211: a home left open renews itself, once per version */
function mine(){j('/finance/mine/api'+Q).then(function(d){fresh(d&&d.version);if(!d)return;var a=d.att||{},c=d.counts||{};
 if(EV){if(d.evening){EVD=d.evening;FZ=EVD.phase;if(CF&&FZ!=='day')$('ct').textContent='';eve();}else if(d.evening===null){$('w5').hidden=false;$('n5').textContent='abhi nahi khula';}}
 if(a.ok&&a.inn){ATT='in '+a.at+' ✓';tile('t_at','in '+a.at+' ✓',a.late?'am':'gr');}else if(a.ok){ATT='';tile('t_at','abhi nahi','rd');}else{ATT='';tile('t_at','');}head();
 if(d.yesterday)$('sy').href='/finance/lab/statement?d='+encodeURIComponent(d.yesterday);
 var s=$('sl');if(c.slips){s.textContent='OPD ';s.appendChild(el('b',null,String(c.slips.opd||0)));s.appendChild(document.createTextNode(' · X-ray/Proc '));s.appendChild(el('b',null,String(c.slips.xp||0)));s.querySelectorAll('b').forEach(function(x){x.style.fontSize='12px';});}else s.textContent='aaj ki parchi';
 tile('t_on',c.online_today==null?'':('aaj '+c.online_today),'bl');var h=d.home_collection;tile('t_hc',!h?'':('today '+h.today+(h.older?(' \u00b7 '+h.older+' late'):'')),h&&h.older?'rd':(h&&h.today?'am':'gr'));});}
function leave(){if(AS||EV)return;j('/portal/phone/api/leave').then(function(d){$('lv').hidden=!(d&&d.show);if(d&&d.show)lvdraw(d);});}   /* S1533: from 15:45 until she punches out */
/* S1747: leaving or staying? Her answer moves the phone and the work, never the attendance */
function lvdraw(d){var b=$('lvb'),st=d.st||'';b.textContent='';$('lvt').textContent=st==='gone'?((d.to?'Phone '+d.to+' ke paas hai. ':'')+'Punch karna na bhoolein'):'Jaane se pehle punch karein';if(!st)return;
 (st==='gone'?[['stay','Main yahin hoon']]:st==='stay'?[['left','Ja rahi hoon']]:[['left','Ja rahi hoon'],['stay','Ruk rahi hoon']]).forEach(function(x){var e=el('button',null,x[1]);e.type='button';
  e.style.cssText='min-height:38px;border:0;border-radius:8px;padding:0 12px;font:700 13px inherit;font-family:inherit;background:#fff;color:#5A3A00;cursor:pointer';
  e.onclick=function(){e.disabled=true;fetch('/portal/phone/stay',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Desk':'1'},body:JSON.stringify({a:x[0]})}).then(function(r){if(!r.ok)throw 0;leave();}).catch(function(){e.disabled=false;$('lvt').textContent='Save nahi hua, dobara dabaiye';});};b.appendChild(e);});}
function misc(){j('/portal/review-counts').then(function(d){var n=d?Number(d.to_enter||0):-1;tile('t_sr',n<0?'':(n?(n+' din baaki'):'✓'),n?'am':'gr');});
 j('/finance/slips/api/pending-blood').then(function(d){tile('t_rb',!d||!d.ok||(EV&&FZ!=='day')?'':(Number(d.blood)?(d.blood+' blood'):'✓'),d&&Number(d.blood)?'am':'gr');});
 if(!AS)j('/finance/clinic/check/api/mine').then(function(d){var ok=d&&typeof d.open!=='undefined',n=ok?Number(d.open||0):0;tile('t_dy',ok?(n?(n+' baaki'):'✓'):'',n?'am':'gr');});}
/* the laptop: the lists open, the slips under the calls, the month beside the morning, Scan under the day's work -- as his laptop board */
if(window.matchMedia&&window.matchMedia('(min-width:900px)').matches){document.querySelectorAll('details[data-wide]').forEach(function(d){d.open=true;});
 var K=document.querySelectorAll('.top3>div');K[0].appendChild($('sla'));K[1].appendChild($('w3'));K[2].appendChild($('sc'));$('two').remove();}
function all(){head();ck();cline();calls();subah();aaj();lab();ord();mine();misc();leave();}
all();setInterval(function(){if(!document.hidden)all();},90000);setInterval(function(){if(!document.hidden)calls();},30000);
document.addEventListener('visibilitychange',function(){if(!document.hidden)all();});
})();</script>__PUSH__<script src="/register/nopunch.js" defer></script></body></html>"""
