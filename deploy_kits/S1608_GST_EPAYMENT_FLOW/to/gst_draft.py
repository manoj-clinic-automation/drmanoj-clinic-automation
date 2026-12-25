# -*- coding: utf-8 -*-
"""gst_draft.py -- S1606_GST_DRAFT_GUIDE + S1607_GST_LOGIN_LINK (25-Dec 08:12: the GST login button) + S1608_GST_EPAYMENT_FLOW (08:21: pay on the portal by net banking first, NEFT/RTGS the other way) (the parent, S767, 25-Dec-2026; his words 06:03-07:21 IST).

Sanjeevni Medicos files CMP-08 every quarter under the composition scheme: 1% of the quarter's taxable turnover, 0.5% CGST + 0.5% SGST
(a trader pays on taxable supplies only). The owner now files and pays himself (logs in, makes the challan, pays it on the portal by net banking (or NEFT), files with
EVC). This module gives him, for each quarter's CMP-08 line of the packs page's GST section (packs.py S1103, untouched):

  * THE DRAFT -- from Marg's own sale bills already on the server (sale_bill, unit 'medical': net of discount, credit notes subtracted),
    worked out at 0.5% + 0.5% to whole rupees, with 18% a year interest from the 19th of the due month when it is paid late. Running
    through the quarter; final from the 1st of the due month. Days with no Marg bills read are listed, never guessed.
  * MARG'S CHECK -- when Marg's CMP-08 report is uploaded on the line (packs.py's upload), its text is read and the draft's figures looked
    for in it: found -> a tick; not found -> 'compare by eye' with the report's link. Nothing is ever changed from it.
  * THE PAYMENT -- a Yes Bank debit SMS (NEFT or net banking) of the draft's total, from the 1st of the due month, is shown; the GST department's 'filed'
    SMS (S1103) or his own mark closes the line.
  * THE GUIDE -- the six steps on the GST portal (log in, the challan by E-Payment, pay by net banking -- NEFT the other way --, the CIN, CMP-08 with EVC, close), each
    figure with a Copy button, each step ticked as he goes; a picture of each portal screen can be added to a step for the next time.
  * HEMANT, TOLD ONCE -- when the line is done (SMS or his mark), one WhatsApp to Hemant Maurya with the figures (the reception phone's
    supplier_msg queue, kind 'gst', ref 3, one row per quarter by the table's own UNIQUE), and his daily reminders have already stopped
    (S1103 sends only for open lines). Run by the crontab line # S1606_GST_TELL (python3 gst_draft.py --tell).

Doors (the owner's, unit 'packs' -- the packs page's own gate): /finance/packs/gst (the quarter to look at), /finance/packs/gst/q/<key>,
/finance/packs/gst/api/q/<key>, /finance/packs/gst/api/step, /finance/packs/gst/api/pic, /finance/packs/gst/pic/<id>. The packs page's
GST box gets one link (the response's HTML, after the app answers; the page as it was if the anchor is not found).
Reads Sanjeevni's sale_bill and bank_sms_yes read-only. Its own tables: gst_guide_step, gst_guide_pic, gst_draft_snap, gst_told.
Python 3.9. Any fault in this module: the packs page as it was.
"""
import datetime as dt
import html as _html
import os
import re
import sqlite3
import subprocess
import sys

KIT = "S1608"
HERE = os.path.dirname(os.path.abspath(__file__))
PIC_DIR = os.environ.get("GST_GUIDE_PICS", os.path.join(HERE, "gst_papers", "guide"))
PIC_MAX = 6 * 1024 * 1024
KEY_RE = re.compile(r"^cmp08:(\d{4})-(\d{2})$")
ANCHOR = '<div class="in"><div id="gst">loading…</div>'
STEPS = (
    ("login", "Log in to the GST portal"),
    ("challan", "Create the challan — E-Payment"),
    ("neft", "Pay on the portal by net banking"),
    ("cin", "The CIN — the challan shows Paid"),
    ("file", "File CMP-08 with EVC"),
    ("close", "Close the line"),
)
STEP_KEYS = tuple(s for s, _t in STEPS)


# ---------------------------------------------------------------- small things
def _today():
    v = os.environ.get("PACKS_TODAY", "")
    try:
        return dt.date.fromisoformat(v) if v else dt.date.today()
    except ValueError:
        return dt.date.today()


def _now():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def _setting(con, key, default=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return r[0] if r and r[0] is not None else default
    except sqlite3.Error:
        return default


def _rate(con, key, default):
    try:
        v = float(str(_setting(con, key, "") or default))
        return v if 0 < v < 5 else default
    except ValueError:
        return default


def _rs(p):
    """Whole rupees from paise, Indian grouping: 1234567 -> '12,34,567'."""
    n = int(round((p or 0) / 100.0))
    neg, s = n < 0, str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if neg else "") + s


def _dmy(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d-%b-%Y")
    except (TypeError, ValueError):
        return str(iso or "")


def _add_months(ym, n):
    y, m = int(ym[:4]), int(ym[5:7]) - 1 + n
    return "%04d-%02d" % (y + m // 12, m % 12 + 1)


def _mon(ym):
    return dt.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%b")


def ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS gst_guide_step (key TEXT NOT NULL, step TEXT NOT NULL, done_at TEXT, done_by TEXT, "
                "PRIMARY KEY (key, step))")
    con.execute("CREATE TABLE IF NOT EXISTS gst_guide_pic (id INTEGER PRIMARY KEY, step TEXT NOT NULL, name TEXT NOT NULL, path TEXT NOT NULL, "
                "bytes INTEGER, added_at TEXT, added_by TEXT, removed_at TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS gst_draft_snap (key TEXT PRIMARY KEY, value_p INTEGER, cgst_r INTEGER, sgst_r INTEGER, "
                "interest_r INTEGER, total_r INTEGER, bills INTEGER, through TEXT, why TEXT, at TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS gst_told (key TEXT PRIMARY KEY, at TEXT, status TEXT, body TEXT)")


def quarter_of(key):
    m = KEY_RE.match(key or "")
    if not m or int(m.group(2)) % 3 != 1:
        return None
    ym = "%s-%s" % (m.group(1), m.group(2))
    end_ym = _add_months(ym, 2)
    due_m = _add_months(ym, 3)
    first = dt.date.fromisoformat(ym + "-01")
    last = dt.date.fromisoformat(due_m + "-01") - dt.timedelta(days=1)
    return dict(key=key, ym=ym, first=first.isoformat(), last=last.isoformat(),
                period="%s–%s %s" % (_mon(ym), _mon(end_ym), end_ym[:4]),
                opens=due_m + "-01", due=due_m + "-18")


def _state(con, key):
    try:
        r = con.execute("SELECT state, source, state_by, state_at, note FROM gst_task WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return dict(zip(("state", "source", "by", "at", "note"), tuple(r))) if r else dict(state="open", source=None, by=None, at=None, note=None)


# ---------------------------------------------------------------- the draft
def draft(con, key, today=None, paid_on=None):
    """The quarter's CMP-08 figures from Marg's sale bills. Rupees are whole (the portal takes whole rupees)."""
    q = quarter_of(key)
    if not q:
        return None
    today = today or _today().isoformat()
    upto = min(q["last"], (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat())
    rows = []
    try:
        rows = con.execute("SELECT business_date, net_p, is_credit_note FROM sale_bill WHERE unit='medical' AND business_date BETWEEN ? AND ?",
                           (q["first"], q["last"])).fetchall()
    except sqlite3.Error:
        rows = []
    sales_p = sum(int(r[1] or 0) for r in rows if not r[2] and int(r[1] or 0) > 0)
    returns_p = sum(int(r[1] or 0) for r in rows if r[2] or int(r[1] or 0) < 0)
    value_p = sales_p + returns_p
    days = sorted(set(str(r[0])[:10] for r in rows))
    want, d = [], dt.date.fromisoformat(q["first"])
    while d.isoformat() <= upto:
        want.append(d.isoformat())
        d += dt.timedelta(days=1)
    missing = [x for x in want if x not in set(days)]
    rc, rs_ = _rate(con, "gst.rate_cgst", 0.5), _rate(con, "gst.rate_sgst", 0.5)
    taxable_p = max(value_p, 0)
    cgst_r = int(round(taxable_p / 100.0 * rc / 100.0 + 1e-9))
    sgst_r = int(round(taxable_p / 100.0 * rs_ / 100.0 + 1e-9))
    pay_day = dt.date.fromisoformat(paid_on or today)
    late = (pay_day - dt.date.fromisoformat(q["due"])).days
    int_c = int(round(cgst_r * 0.18 * late / 365.0)) if late > 0 else 0
    int_s = int(round(sgst_r * 0.18 * late / 365.0)) if late > 0 else 0
    interest_r = int_c + int_s
    final = today >= q["opens"]
    return dict(q, today=today, final=final, bills=len(rows), sales_p=sales_p, returns_p=returns_p, value_p=value_p, value_r=int(round(value_p / 100.0)),
                taxable_r=int(round(taxable_p / 100.0)), rate_c=rc, rate_s=rs_, cgst_r=cgst_r, sgst_r=sgst_r, int_c=int_c, int_s=int_s, interest_r=interest_r, late_days=max(late, 0),
                total_r=cgst_r + sgst_r + interest_r, days_read=len(days), first_day=days[0] if days else None, last_day=days[-1] if days else None,
                missing=missing, upto=upto, complete=final and not missing)


# ---------------------------------------------------------------- Marg's own report, read for the draft's figures
def _paper_text(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            r = subprocess.run(["pdftotext", "-layout", path, "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60)
            return r.stdout.decode("utf-8", "replace")
        if ext in (".txt", ".htm", ".html"):
            with open(path, encoding="utf-8", errors="replace") as fh:
                t = fh.read()
            return re.sub(r"<[^>]+>", " ", t) if ext != ".txt" else t
        if ext == ".xlsx":
            import openpyxl                                              # noqa: PLC0415
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            out = []
            for ws in wb.worksheets:
                for row in ws.iter_rows(values_only=True):
                    out.append(" ".join("" if v is None else str(v) for v in row))
            return "\n".join(out)
    except Exception:                                                    # noqa: BLE001 -- not readable: by eye
        return None
    return None


def _numbers(text):
    out = set()
    for m in re.finditer(r"(?<![\d.])(\d{1,3}(?:,\d{2,3})+|\d+)(?:\.(\d{1,2}))?(?![\d])", text or ""):
        try:
            whole = int(m.group(1).replace(",", ""))
        except ValueError:
            continue
        frac = int((m.group(2) or "0").ljust(2, "0"))
        out.add(whole * 100 + frac)
    return out


def marg_check(con, key, d):
    try:
        rows = con.execute("SELECT id, name, path FROM gst_paper WHERE key=? AND paper='marg_report' ORDER BY id DESC", (key,)).fetchall()
    except sqlite3.Error:
        rows = []
    if not rows:
        return dict(state="none")
    pid, name, path = rows[0]
    txt = _paper_text(path) if os.path.exists(str(path)) else None
    if not txt or not txt.strip():
        return dict(state="eye", id=pid, name=name, why="its text could not be read here")
    nums = _numbers(txt)

    def found(rupees, tol_p):
        return any(abs(n - rupees * 100) <= tol_p for n in nums)
    got = dict(value=found(d["value_r"], 150), cgst=found(d["cgst_r"], 150), sgst=found(d["sgst_r"], 150))
    if all(got.values()):
        return dict(state="match", id=pid, name=name, got=got)
    return dict(state="differ", id=pid, name=name, got=got)


# ---------------------------------------------------------------- the payment, as the bank's SMS saw it
def neft_seen(con, d):
    if not d or d["total_r"] <= 0:
        return None
    try:
        r = con.execute("SELECT sms_date, amount_p, acct_tail, kind FROM bank_sms_yes WHERE kind IN ('neft_debit','other_debit') AND sms_date>=? "
                        "AND ABS(amount_p - ?) <= 100 ORDER BY sms_date LIMIT 1", (d["opens"], d["total_r"] * 100)).fetchone()
    except sqlite3.Error:
        r = None
    return dict(date=str(r[0])[:10], amount_r=int(round((r[1] or 0) / 100.0)), tail=str(r[2] or "")[-4:],
                how=("NEFT" if r[3] == "neft_debit" else "net banking")) if r else None


# ---------------------------------------------------------------- the frozen figures and Hemant's one message
def snap(con, key, d, why):
    ensure(con)
    con.execute("INSERT OR IGNORE INTO gst_draft_snap (key, value_p, cgst_r, sgst_r, interest_r, total_r, bills, through, why, at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)", (key, d["value_p"], d["cgst_r"], d["sgst_r"], d["interest_r"], d["total_r"], d["bills"],
                                                 d["last_day"], why, _now()))
    r = con.execute("SELECT value_p, cgst_r, sgst_r, interest_r, total_r, bills, through, why, at FROM gst_draft_snap WHERE key=?", (key,)).fetchone()
    return dict(zip(("value_p", "cgst_r", "sgst_r", "interest_r", "total_r", "bills", "through", "why", "at"), tuple(r)))


def told_body(d, s, st, neft):
    how = "marked done by Dr Manoj Agarwal" if st.get("source") != "sms" else "confirmed by the GST department's SMS"
    paid = (" Payment of Rs %s seen on %s." % (_rs(neft["amount_r"] * 100), _dmy(neft["date"]))) if neft else ""
    intr = (" + interest Rs %s" % _rs(s["interest_r"] * 100)) if s["interest_r"] else ""
    return ("Sanjeevni Medicos, Bareilly: GST CMP-08 for %s is filed and paid (%s). Tax Rs %s (CGST Rs %s + SGST Rs %s%s) on sales of "
            "Rs %s.%s No more reminders for this quarter. -- Dr Manoj Agarwal"
            % (d["period"], how, _rs(s["total_r"] * 100), _rs(s["cgst_r"] * 100), _rs(s["sgst_r"] * 100), intr, _rs(s["value_p"]), paid))


def tell(con=None, today=None):
    """The crontab run (# S1606_GST_TELL): every CMP-08 line now done that Hemant has not been told of -> its figures frozen, one
    WhatsApp queued for him (once per quarter). Prints one line; never raises."""
    own = con is None
    try:
        if own:
            con = sqlite3.connect(os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db")), timeout=30)
        ensure(con)
        today = today or _today().isoformat()
        keys = [r[0] for r in con.execute("SELECT key FROM gst_task WHERE key LIKE 'cmp08:%' AND state IN ('done','done_prov')")]
        to = re.sub(r"\D", "", _setting(con, "gst.hemant_wa") or "")
        n = 0
        for key in keys:
            if con.execute("SELECT 1 FROM gst_told WHERE key=?", (key,)).fetchone() or not quarter_of(key):
                continue
            st = _state(con, key)
            d = draft(con, key, today, paid_on=str(st.get("at") or today)[:10])
            s = snap(con, key, d, "done")
            body = told_body(d, s, st, neft_seen(con, d))
            q = quarter_of(key)
            con.execute("INSERT OR IGNORE INTO supplier_msg (month, vendor_norm, vendor, kind, ref, to_number, body, status, queued_at, last_error) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?)", (q["ym"], "HEMANTGST", "Hemant Maurya (GST)", "gst", 3, to or None, body,
                                                         "queued" if to else "skipped", _now(), None if to else "number not set"))
            con.execute("INSERT OR REPLACE INTO gst_told (key, at, status, body) VALUES (?,?,?,?)", (key, _now(), "queued" if to else "skipped", body))
            try:
                con.execute("INSERT INTO gst_log (at, key, what, who) VALUES (?,?,?,?)", (_now(), key, "Hemant told (%s)" % ("queued" if to else "no number"), "S1606"))
            except sqlite3.Error:
                pass
            n += 1
        con.commit()
        print("GST %s %s: done lines %d . Hemant told now %d" % (KIT, today, len(keys), n))
        return n
    except Exception as ex:                                              # noqa: BLE001
        print("GST %s ERROR %s" % (KIT, type(ex).__name__))
        return -1
    finally:
        if own and con is not None:
            con.close()


# ---------------------------------------------------------------- which quarter to show
def quarters(con, today):
    """The CMP-08 quarters from the first one the GST section lists to the running one, newest first."""
    ym = (_setting(con, "gst.first_quarter") or "2026-10").strip()
    if not re.fullmatch(r"\d{4}-\d{2}", ym) or int(ym[5:7]) % 3 != 1:
        ym = "2026-10"
    out = []
    for _i in range(80):
        q = quarter_of("cmp08:" + ym)
        if q["first"] > today:
            break
        out.append(q)
        ym = _add_months(ym, 3)
    return list(reversed(out))


def pick(con, today):
    qs = quarters(con, today)
    for q in reversed(qs):                                               # the oldest open line whose due month has come
        if q["opens"] <= today and _state(con, q["key"])["state"] == "open":
            return q["key"]
    return qs[0]["key"] if qs else "cmp08:2026-10"


def view(con, key, today=None):
    ensure(con)
    today = today or _today().isoformat()
    st = _state(con, key)
    d = draft(con, key, today, paid_on=(str(st.get("at"))[:10] if st["state"] != "open" and st.get("at") else None))
    if d is None:
        return None
    s = None
    if st["state"] != "open":
        s = snap(con, key, d, "done")
        d.update(value_p=s["value_p"], value_r=int(round(s["value_p"] / 100.0)), cgst_r=s["cgst_r"], sgst_r=s["sgst_r"],
                 interest_r=s["interest_r"], total_r=s["total_r"])
        con.commit()
    steps = {r[0]: dict(at=r[1], by=r[2]) for r in con.execute("SELECT step, done_at, done_by FROM gst_guide_step WHERE key=?", (key,))}
    pics = {}
    for pid, step, name in con.execute("SELECT id, step, name FROM gst_guide_pic WHERE removed_at IS NULL ORDER BY id"):
        pics.setdefault(step, []).append(dict(id=pid, name=name))
    told = con.execute("SELECT at, status FROM gst_told WHERE key=?", (key,)).fetchone()
    return dict(ok=True, kit=KIT, key=key, draft=d, state=st, frozen=bool(s), marg=marg_check(con, key, d), neft=neft_seen(con, d),
                steps=steps, pics=pics, told=dict(at=told[0], status=told[1]) if told else None,
                quarters=[dict(key=q["key"], period=q["period"], state=_state(con, q["key"])["state"]) for q in quarters(con, today)],
                step_names=[dict(k=k, t=t) for k, t in STEPS])


# ---------------------------------------------------------------- the page
PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sanjeevni GST — CMP-08</title><style>
body{font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;background:#f3f5f7;color:#1d2730}
header{background:#1f3a52;color:#fff;padding:10px 14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
header a{color:#cfe3f5;text-decoration:none}header b{font-weight:600}header select{font:inherit;padding:3px 6px;border-radius:6px}
main{max-width:920px;margin:0 auto;padding:12px}
details.sec{background:#fff;border-radius:10px;margin:0 0 10px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
details.sec>summary{cursor:pointer;padding:10px 14px;font-weight:600;list-style:none}details.sec>summary::-webkit-details-marker{display:none}
details.sec>summary:before{content:"▸ ";color:#6b7a86}details.sec[open]>summary:before{content:"▾ "}
.in{padding:0 14px 12px}.sm{color:#5b6b78;font-size:13px}.chip{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12.5px;margin-left:6px}
.c-open{background:#fff3cd;color:#7a5a00}.c-done{background:#d7f0dd;color:#1d6b33}.c-red{background:#f8d7da;color:#8a1c25}.c-grey{background:#e9edf0;color:#44525e}
table.f{border-collapse:collapse;width:100%}table.f td{padding:6px 4px;border-bottom:1px solid #eef1f3;vertical-align:middle}
table.f td.v{text-align:right;font-variant-numeric:tabular-nums;font-weight:600;white-space:nowrap}table.f tr.tot td{border-top:2px solid #cfd8de;font-weight:700}.nw{white-space:nowrap}.step summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:8px;align-items:center;font-weight:600;font-size:14.5px}.step summary::-webkit-details-marker{display:none}.addpic{font-size:13px;color:#1f6fb2;cursor:pointer}.addpic input{display:none}.mute{color:#5b6b78}
button,.btn{font:inherit;font-size:13.5px;border:1px solid #b9c6cf;background:#fff;border-radius:7px;padding:3px 10px;cursor:pointer;color:#1d2730;text-decoration:none;display:inline-block}
button.on{background:#e3f1e6;border-color:#8cc59a}button.go{background:#1f6fb2;color:#fff;border-color:#1f6fb2}
.step{border:1px solid #e3e8ec;border-radius:9px;padding:8px 10px;margin:0 0 8px}.step.done{background:#f4faf5;border-color:#bfe0c7}
.step h4{margin:0 0 4px;font-size:14.5px;display:flex;justify-content:space-between;gap:8px;align-items:center}
.step ol{margin:4px 0 4px 18px;padding:0}.step li{margin:2px 0}.fig{font-weight:600;font-variant-numeric:tabular-nums}
.pics img{max-width:100%;border:1px solid #dde3e8;border-radius:6px;margin:6px 0 0}.warn{color:#8a1c25}.ok{color:#1d6b33}
code{background:#eef2f5;padding:0 4px;border-radius:4px}#msg{position:sticky;top:0;z-index:5}#msg div{margin:0 0 8px;padding:6px 10px;border-radius:8px;background:#d7f0dd}
</style></head><body>
<header><a href="/finance/packs">← Packs</a><b>Sanjeevni GST — CMP-08</b><select id="q" aria-label="quarter"></select><span id="st"></span><a class="btn" id="gstlogin" href="https://services.gst.gov.in/services/login" target="_blank" rel="noopener">GST login ↗</a></header>
<main><div id="msg"></div><div id="app">loading…</div><p class="sm">The draft is worked out from Marg's own sale bills on the server; Marg's CMP-08 report is the check. Nothing is filed or paid from here.</p></main>
<script>
(function(){
var KEY=__KEY__,D=null,armed={};
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function rs(n){n=Math.round(n||0);var neg=n<0,s=String(Math.abs(n));if(s.length>3){var h=s.slice(0,-3),t=s.slice(-3),p=[];while(h.length>2){p.unshift(h.slice(-2));h=h.slice(0,-2);}if(h)p.unshift(h);s=p.concat([t]).join(',');}return (neg?'-':'')+s;}
function dmy(s){if(!s)return '';var d=new Date(String(s).slice(0,10)+'T00:00:00');if(isNaN(d))return String(s).slice(0,10);return d.toLocaleDateString('en-GB',{day:'2-digit',month:'short',year:'numeric'}).replace(/ /g,'-');}
function dmyw(s){var d=new Date(s+'T00:00:00');return d.toLocaleDateString('en-GB',{weekday:'short'})+' '+dmy(s);}
function msg(t){$('msg').innerHTML='<div>'+esc(t)+'</div>';setTimeout(function(){$('msg').innerHTML='';},2500);}
function copyBtn(v){return '<button type="button" data-copy="'+esc(v)+'">Copy</button>';}
function fig(lbl,v){return '<span class="nw">'+lbl+'<b class="fig">₹ '+rs(v)+'</b> '+copyBtn(v)+'</span>';}
function api(p,b){var o=b?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b),credentials:'same-origin'}:{credentials:'same-origin'};
 return fetch(p,o).then(function(r){return r.json();}).catch(function(e){return {ok:false,error:String(e)};});}
function load(){api('/finance/packs/gst/api/q/'+encodeURIComponent(KEY)).then(function(r){if(!r.ok){$('app').textContent='Could not load: '+(r.message||r.error||'');return;}D=r;draw();});}
function stChip(){var s=D.state.state;if(s==='open'){var od=D.draft.today>D.draft.due;return '<span class="chip '+(od?'c-red':'c-open')+'">'+(od?'overdue':'open')+' · due '+dmy(D.draft.due)+'</span>';}
 return '<span class="chip c-done">done'+(D.state.source==='sms'?' · GST SMS':'')+'</span>';}
function figRow(lbl,val,sub){return '<tr><td>'+lbl+(sub?'<div class="sm">'+sub+'</div>':'')+'</td><td class="v">₹ '+rs(val)+'</td><td>'+copyBtn(val)+'</td></tr>';}
function draw(){var d=D.draft,h='';
 $('q').innerHTML=D.quarters.map(function(q){return '<option value="'+esc(q.key)+'"'+(q.key===KEY?' selected':'')+'>'+esc(q.period)+(q.state!=='open'?' — done':'')+'</option>';}).join('');
 $('st').innerHTML=stChip();
 var head=d.final?(D.frozen?'Final figures (kept as they were when the line was done)':'Final figures for the quarter'):'Running figures so far — final on '+dmy(d.opens);
 h+='<details class="sec" open><summary>The draft — '+esc(d.period)+'</summary><div class="in"><div class="sm">'+head+'</div><table class="f">';
 h+=figRow('Sales value <span class="sm">(row 1: goods, incl. exempt)</span>',d.value_r,d.bills+' Marg bills'+(d.first_day?' · '+dmy(d.first_day)+' to '+dmy(d.last_day):'')+(d.returns_p?' · returns of ₹ '+rs(-d.returns_p/100)+' taken off':''));
 h+=figRow('Central tax (CGST) — '+d.rate_c+'%',d.cgst_r);
 h+=figRow('State tax (SGST) — '+d.rate_s+'%',d.sgst_r);
 if(d.interest_r||d.today>d.due)h+=figRow('Interest — 18% a year, '+d.late_days+' day'+(d.late_days===1?'':'s')+' late',d.interest_r,'counted to '+(D.state.state==='open'?'today':dmy(D.state.at)));
 h+='<tr class="tot"><td>Total to pay on the challan</td><td class="v">₹ '+rs(d.total_r)+'</td><td>'+copyBtn(d.total_r)+'</td></tr></table>';
 h+='<p class="sm">All sales are counted as taxable (the server does not hold each medicine\'s GST rate), so the draft is never under. If Marg\'s report shows exempt sales, its tax figures are the ones to file.</p>';
 var sun=d.missing.filter(function(x){return new Date(x+'T00:00:00').getDay()===0;}),oth=d.missing.filter(function(x){return sun.indexOf(x)<0;});
 if(oth.length)h+='<p class="warn">No Marg bills read for '+oth.length+' working day'+(oth.length===1?'':'s')+': '+oth.map(dmyw).join(', ')+'. If the shop was open, Marg\'s report will be higher.</p>';
 if(sun.length)h+='<p class="sm">No bills on '+sun.length+' Sunday'+(sun.length===1?'':'s')+' (shop closed).</p>';
 else if(d.final)h+='<p class="ok">Every day of the quarter has Marg bills on the server.</p>';
 h+='</div></details>';
 var m=D.marg,mh;
 if(m.state==='none')mh='Upload Marg\'s CMP-08 report on its line in the <a href="/finance/packs#d_gst">packs page\'s GST section</a> — it is checked here against the draft by itself.';
 else if(m.state==='match')mh='<span class="ok">✓ Marg\'s report carries the same sales value, CGST and SGST.</span> <a href="/finance/packs/gst/file/'+m.id+'">'+esc(m.name)+'</a>';
 else if(m.state==='differ')mh='<span class="warn">Marg\'s report does not show '+['value','cgst','sgst'].filter(function(k){return !m.got[k];}).map(function(k){return {value:'the sales value',cgst:'the CGST',sgst:'the SGST'}[k];}).join(', ')+' of the draft — compare by eye before you pay:</span> <a href="/finance/packs/gst/file/'+m.id+'">'+esc(m.name)+'</a>';
 else mh='Marg\'s report is uploaded but '+esc(m.why)+' — compare by eye: <a href="/finance/packs/gst/file/'+m.id+'">'+esc(m.name)+'</a>';
 h+='<details class="sec" open><summary>Marg\'s check</summary><div class="in">'+mh+'</div></details>';
 var p=D.neft?'<span class="ok">Payment of ₹ '+rs(D.neft.amount_r)+' seen on '+dmy(D.neft.date)+' (Yes Bank ·'+esc(D.neft.tail)+', '+esc(D.neft.how||'')+').</span>':'No payment of ₹ '+rs(d.total_r)+' seen in the bank SMS yet (only Yes Bank SMS reach the server; from another bank, the portal\'s Paid and CIN are the proof).';
 if(D.state.state!=='open')p+='<br>Line done '+dmy(D.state.at)+(D.state.source==='sms'?' by the GST department\'s SMS':'')+'.';
 if(D.told)p+='<br>Hemant told '+(D.told.status==='queued'?'by WhatsApp':'— his number is not set')+' on '+dmy(D.told.at)+'.';
 else if(D.state.state!=='open')p+='<br>Hemant is told by WhatsApp at the next 10:20 or 19:20 run.';
 h+='<details class="sec" open><summary>The payment</summary><div class="in">'+p+'</div></details>';
 h+='<details class="sec" open><summary>The guide — on the GST portal</summary><div class="in">'+guide(d)+'</div></details>';
 $('app').innerHTML=h;}
function stepBox(k,title,body){var s=D.steps[k],pics=(D.pics[k]||[]),closed=D.state.state!=='open';
 var act=s?'<span class="sm">done '+dmy(s.at)+'</span>'+(closed?'':' <button type="button" data-undo="'+k+'">'+(armed['u'+k]?'Tap again to undo':'Undo')+'</button>'):(closed?'':'<button type="button" class="on" data-done="'+k+'">Done</button>');
 var b='<details class="step'+(s||closed?' done':'')+'" id="s_'+k+'"'+(s||closed?'':' open')+'><summary><span>'+esc(title)+'</span><span>'+act+'</span></summary>'+body;
 b+='<div class="pics">'+pics.map(function(x){return '<div><img alt="'+esc(x.name)+'" src="/finance/packs/gst/pic/'+x.id+'"><button type="button" data-rmpic="'+x.id+'">'+(armed['p'+x.id]?'Tap again to remove':'Remove picture')+'</button></div>';}).join('')+'</div>';
 b+='<label class="addpic">+ Add a picture of this portal screen<input type="file" accept="image/*" data-pic="'+k+'"></label></details>';return b;}
function guide(d){var C=fig('',d.cgst_r),S=fig('',d.sgst_r);

 var g='';
 g+=stepBox('login','1 · Log in to the GST portal','<ol><li>Open <a class="btn" href="https://services.gst.gov.in/services/login" target="_blank" rel="noopener">GST login ↗</a> — the portal\'s login page opens straight away (or the <b>GST login</b> button at the top of this page).</li><li>Your username and password, then the captcha.</li><li>The Dashboard opens (<i>Welcome MANOJ KUMAR AGARWAL HUF</i>) with the buttons <b>RETURN DASHBOARD</b>, <b>CREATE CHALLAN</b> and <b>ANNUAL RETURN</b>.</li></ol>');
 g+=stepBox('challan','2 · Create the challan — E-Payment','<ol><li>Press <b>CREATE CHALLAN</b> on the Dashboard (or <b>Services → Payments → Create Challan</b>).</li><li><b>Reason For Challan</b>: tick <b>Any other payment</b> — not "Monthly payment for quarterly return", which is for GSTR-3B filers → <b>PROCEED</b>.</li><li><b>Details of Deposit</b>, the <b>Tax (₹)</b> column: row <b>CGST(0005)</b> '+C+' · row <b>Uttar&nbsp;Pradesh&nbsp;SGST(0006)</b> '+S+'.'+(d.interest_r?' The <b>Interest (₹)</b> column: '+fig('CGST ',d.int_c)+', '+fig('SGST ',d.int_s)+'.':'')+' Leave IGST(0008) and CESS(0009) empty.</li><li><b>Total Challan Amount</b> must read '+fig('',d.total_r)+'.</li><li><b>Payment Modes</b>: <b>E-Payment</b> → <b>GENERATE CHALLAN</b>. The challan is made with its <b>CPIN</b> and the payment page opens.</li><li class="sm">Paying by NEFT from the bank instead? Choose <b>NEFT/RTGS</b> and the remitting bank here, then follow step 3\'s second part.</li></ol>');
 g+=stepBox('neft','3 · Pay on the portal by net banking','<ol><li>On the payment page: <b>Net Banking</b> → choose your bank → tick the <b>terms and conditions</b> → <b>MAKE PAYMENT</b>.</li><li>Your bank\'s net banking page opens with the amount filled in: '+fig('',d.total_r)+'. Log in and confirm (your bank\'s OTP). If the amount is wrong, cancel there and make a new challan.</li><li>The portal comes back with the <b>receipt</b>: <b>CIN</b>, date and time. Download it.</li></ol><p class="sm"><b>By NEFT instead</b> (a NEFT/RTGS challan): download the challan with its <b>mandate form</b>; in your bank add the beneficiary exactly as it says — name <b>GST</b>, account number = the <b>CPIN</b>, bank <b>Reserve Bank of India</b>, its IFSC — and send '+fig('',d.total_r)+'. Bank charges are separate. The challan lapses 15 days after it was made.</p>');
 g+=stepBox('cin','4 · The CIN — the challan shows Paid','<ol><li>Net banking: the <b>CIN</b> is on the receipt at once. NEFT: it comes once the RBI has the money, which can take hours.</li><li>To check: <b>Services → Payments → Challan History</b> — the challan reads <b>Paid</b> with its <b>CIN</b>.</li><li>The money is now in your <b>Electronic Cash Ledger</b>.</li></ol>');
 g+=stepBox('file','5 · File CMP-08 with EVC','<ol><li><b>Services → Returns → Returns Dashboard</b> → the financial year and the quarter <b>'+esc(d.period)+'</b> → <b>Search</b> → CMP-08 → <b>Prepare Online</b>.</li><li>Row 1, <b>Outward supplies of goods (including exempt supplies)</b>: '+fig('value ',d.value_r)+', '+fig('Central tax ',d.cgst_r)+', '+fig('State tax ',d.sgst_r)+'.</li><li>Services rows and row 2 (reverse charge): <b>0</b>.</li>'+(d.interest_r?'<li>Interest: as the portal works it out (the draft says ₹ '+rs(d.interest_r)+').</li>':'')+'<li><b>Save</b> → <b>Preview Draft</b> → <b>Proceed to File</b>; the tax is taken from the cash ledger your payment filled.</li><li>Tick the declaration, choose the authorised signatory → <b>File with EVC</b> → the OTP on the registered mobile and email → the <b>ARN</b>.</li></ol>');
 g+=stepBox('close','6 · Finish — after filing','<ol><li>The GST department\'s <b>filed</b> SMS marks this quarter done by itself; or mark it done on the packs page.</li><li>Upload the paid challan and the filed CMP-08 on its line when you like.</li><li>Hemant gets one WhatsApp with these figures; his reminders stop.</li></ol>');
 return g;}
document.addEventListener('click',function(e){var t=e.target,v;
 if((v=t.getAttribute('data-copy'))!=null){var done=function(){msg('Copied '+v);};
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(v).then(done,function(){prompt('Copy this:',v);});}else{var ta=document.createElement('textarea');ta.value=v;document.body.appendChild(ta);ta.select();try{document.execCommand('copy');done();}catch(x){}document.body.removeChild(ta);}return;}
 if((v=t.getAttribute('data-done'))){api('/finance/packs/gst/api/step',{key:KEY,step:v,done:true}).then(function(r){if(r.ok)load();else msg(r.message||'Not saved');});return;}
 if((v=t.getAttribute('data-undo'))){if(!armed['u'+v]){armed['u'+v]=1;draw();setTimeout(function(){delete armed['u'+v];},5000);return;}delete armed['u'+v];api('/finance/packs/gst/api/step',{key:KEY,step:v,done:false}).then(function(){load();});return;}
 if((v=t.getAttribute('data-rmpic'))){if(!armed['p'+v]){armed['p'+v]=1;draw();setTimeout(function(){delete armed['p'+v];},5000);return;}delete armed['p'+v];api('/finance/packs/gst/api/pic',{remove:+v}).then(function(){load();});return;}
});
document.addEventListener('change',function(e){var t=e.target,k=t.getAttribute('data-pic');if(t.id==='q'){location.href='/finance/packs/gst/q/'+encodeURIComponent(t.value);return;}
 if(!k||!t.files||!t.files[0])return;var fd=new FormData();fd.append('step',k);fd.append('file',t.files[0]);
 fetch('/finance/packs/gst/api/pic',{method:'POST',body:fd,credentials:'same-origin'}).then(function(r){return r.json();}).then(function(r){msg(r.ok?'Picture added':(r.message||'Not added'));load();}).catch(function(){msg('Not added');});});
load();})();
</script></body></html>"""

LINK = ('<div class="in"><p class="sm" style="margin:0 0 6px"><a href="/finance/packs/gst">The quarter\'s tax draft and the step-by-step filing '
        'guide →</a></p><div id="gst">loading…</div>')


# ---------------------------------------------------------------- mount
def init(app, db_getter, require_fn, current_user_fn=None):
    """Mount only; touches no database until a request (F-303)."""
    import json as _json                                                 # noqa: PLC0415
    from flask import Blueprint, Response, jsonify, redirect, request, send_file   # noqa: PLC0415
    bp = Blueprint("gst_draft", __name__)

    def owner():
        u, err = require_fn("checker", unit="packs")
        return u, err

    def who(u):
        try:
            return str((u or {}).get("user") or "owner")[:40]
        except AttributeError:
            return "owner"

    def ns(r):
        r.headers["Cache-Control"] = "no-store"
        return r

    @bp.route("/finance/packs/gst")
    def gst_home():
        u, err = owner()
        if err:
            return err
        con = db_getter()
        return redirect("/finance/packs/gst/q/" + pick(con, _today().isoformat()))

    @bp.route("/finance/packs/gst/q/<path:key>")
    def gst_page(key):
        u, err = owner()
        if err:
            return err
        if not quarter_of(key):
            return redirect("/finance/packs/gst")
        return ns(Response(PAGE.replace("__KEY__", _json.dumps(key)), mimetype="text/html"))

    @bp.route("/finance/packs/gst/api/q/<path:key>")
    def gst_api(key):
        u, err = owner()
        if err:
            return err
        if not quarter_of(key):
            return jsonify(ok=False, error="bad_key"), 400
        con = db_getter()
        return ns(jsonify(view(con, key)))

    @bp.route("/finance/packs/gst/api/step", methods=["POST"])
    def gst_step():
        u, err = owner()
        if err:
            return err
        b = request.get_json(silent=True) or {}
        key, step = str(b.get("key") or ""), str(b.get("step") or "")
        if not quarter_of(key) or step not in STEP_KEYS:
            return jsonify(ok=False, error="bad_request"), 400
        con = db_getter()
        ensure(con)
        if b.get("done"):
            con.execute("INSERT OR REPLACE INTO gst_guide_step (key, step, done_at, done_by) VALUES (?,?,?,?)", (key, step, _now(), who(u)))
        else:
            con.execute("DELETE FROM gst_guide_step WHERE key=? AND step=?", (key, step))
        con.commit()
        return jsonify(ok=True)

    @bp.route("/finance/packs/gst/api/pic", methods=["POST"])
    def gst_pic_add():
        u, err = owner()
        if err:
            return err
        con = db_getter()
        ensure(con)
        b = request.get_json(silent=True) if request.is_json else None
        if b and b.get("remove"):
            con.execute("UPDATE gst_guide_pic SET removed_at=? WHERE id=? AND removed_at IS NULL", (_now(), int(b.get("remove") or 0)))
            con.commit()
            return jsonify(ok=True)
        step = str(request.form.get("step") or "")
        f = request.files.get("file")
        if step not in STEP_KEYS or f is None or not f.filename:
            return jsonify(ok=False, error="bad_request", message="Choose a picture first."), 400
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            return jsonify(ok=False, error="bad_type", message="A PNG or JPG picture, please."), 400
        blob = f.read(PIC_MAX + 1)
        if not blob or len(blob) > PIC_MAX:
            return jsonify(ok=False, error="too_big", message="Empty or over 6 MB."), 400
        os.makedirs(PIC_DIR, exist_ok=True)
        path = os.path.join(PIC_DIR, "step_%s_%s%s" % (step, dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f"), ext))
        with open(path, "wb") as fh:
            fh.write(blob)
        name = re.sub(r"[^\w .()-]", "_", os.path.basename(f.filename))[:80]
        con.execute("INSERT INTO gst_guide_pic (step, name, path, bytes, added_at, added_by) VALUES (?,?,?,?,?,?)",
                    (step, name, path, len(blob), _now(), who(u)))
        con.commit()
        return jsonify(ok=True)

    @bp.route("/finance/packs/gst/pic/<int:pid>")
    def gst_pic(pid):
        u, err = owner()
        if err:
            return err
        con = db_getter()
        ensure(con)
        r = con.execute("SELECT path FROM gst_guide_pic WHERE id=? AND removed_at IS NULL", (pid,)).fetchone()
        if not r or not os.path.exists(str(r[0])) or not os.path.abspath(str(r[0])).startswith(os.path.abspath(PIC_DIR) + os.sep):
            return Response("not found", status=404)
        return ns(send_file(str(r[0])))

    @bp.after_app_request
    def _gst_link(resp):
        """The packs page's GST box gets one link; the page exactly as it was if anything is off."""
        try:
            if request.path == "/finance/packs" and resp.status_code == 200 and (resp.mimetype or "") == "text/html" and not resp.direct_passthrough:
                body = resp.get_data(as_text=True)
                if ANCHOR in body and "/finance/packs/gst\"" not in body:
                    resp.set_data(body.replace(ANCHOR, LINK, 1))
        except Exception:                                                # noqa: BLE001 -- the page as it was
            pass
        return resp

    app.register_blueprint(bp)
    return bp


if __name__ == "__main__":
    if "--tell" in sys.argv:
        sys.exit(0 if tell() >= 0 else 1)
    print("usage: gst_draft.py --tell")
