#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_sale.py -- S1810_LIVE_SALE (Sanjeevni session 830, 02-Jan-2027; D1786, D1787, D1793): THE SALE OF THE DAY FROM THE BILLS AS THEY ARE PRINTED.

  THE PC    print_watch.py (S1811) posts each printed bill within seconds (marg_door, header X-Marg-Note: printed, the PC's own key): Marg's own small
            table of the bill (medicines, units, rate, amount, discount) and the top band of Marg's bill screen.
  THE BAND  says the bill number and the name.  live_sale_read.py reads it with the server's own reader, a few seconds later; then the band is
            thrown away.  A number that cannot be read stays empty and is said so; the bill counts all the same.
  ONE BILL  = one entry in Marg (VOUCHER).  Printed again: the last print counts, once.
  THE PAGE  /finance/live-sale (the medical unit's checker -- the owner).  Today: the sale so far, by the hour, the bills, what wants a look.
            The last sale day: the printed bills against Marg's bill-wise report (sale_bill), as soon as that report is in.
It writes only its own table live_sale_print.  No figure of the cash, the bank or the stock is taken from here.  Off: /root/finance/_off/LIVE_SALE_OFF
or ALL_OFF: the door says so, the page too, and the PC keeps its bills."""
import base64
import datetime as dt
import fcntl
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import threading
import zlib

from flask import Blueprint, Response, jsonify, request

KIT = "S1810_LIVE_SALE"
HERE = os.path.dirname(os.path.abspath(__file__))
IST = dt.timedelta(hours=5, minutes=30)
OCR_PY = os.environ.get("LIVE_SALE_OCR_PY", "/root/xray_ocr/venv/bin/python3")
LOCK = os.environ.get("LIVE_SALE_LOCK", os.path.join(tempfile.gettempdir(), "live_sale_read.lock"))
MAX_BODY, MAX_TABLE, TRIES = 1500000, 3 * 1024 * 1024, 3
QUIET_MIN = 15                                                    # the medical PC not heard for this long: said on the page
AGAIN_S = 60                                                      # printed again this much later: said, once a bill
bp = Blueprint("live_sale", __name__)
_db = _require = None
DDL = ("CREATE TABLE IF NOT EXISTS live_sale_print (id INTEGER PRIMARY KEY, k TEXT NOT NULL UNIQUE, day TEXT NOT NULL, at TEXT NOT NULL, voucher TEXT NOT NULL, "
       "kind TEXT NOT NULL, bill_no TEXT NOT NULL DEFAULT '', who TEXT NOT NULL DEFAULT '', gross_p INTEGER NOT NULL, net_p INTEGER NOT NULL, lines TEXT NOT NULL, "
       "band BLOB, tries INTEGER NOT NULL DEFAULT 0, came TEXT NOT NULL)",
       "CREATE INDEX IF NOT EXISTS live_sale_print_day ON live_sale_print (day)")


def now():
    return dt.datetime.utcnow().replace(microsecond=0) + IST


def off():
    return any(os.path.exists(os.path.join(HERE, "_off", n)) for n in ("LIVE_SALE_OFF", "ALL_OFF"))


def ensure(cx):
    for d in DDL:
        cx.execute(d)


# ------------------------------------------------------------------------------------------------ Marg's small table of a bill
def table(b):
    """The rows of Marg's table (the old dBase / FoxPro layout): [{field: text}]; deleted rows left out."""
    n, head, size = struct.unpack("<IHH", b[4:12])
    if not (0 < n <= 500 and 32 < head < 20000 and 1 < size < 20000 and len(b) >= head + n * size):
        raise ValueError("not a table of a bill")
    F, i, at = [], 32, 1
    while i + 32 <= head and b[i] != 13:
        F.append((b[i:i + 11].split(b"\0")[0].decode("ascii", "replace"), at, b[i + 16]))
        at += b[i + 16]
        i += 32
    return [{k: b[head + q * size + o:head + q * size + o + w].decode("latin-1").strip() for k, o, w in F} for q in range(n) if b[head + q * size:head + q * size + 1] != b"*"]


def num(s):
    try:
        return float(s or 0)
    except ValueError:
        return 0.0


def rupee(p):
    """Marg rounds the bill to the rupee, half upwards."""
    return int((int(p) + 50) // 100 * 100)


def bill(rows):
    """dict(voucher, kind 'S'|'R'|'', day, gross_p, net_p, lines [[medicine, quantity in words, paise]]) of one printed bill."""
    V = {r.get("VOUCHER", "") for r in rows}
    if len(V) != 1 or not re.match(r"^\d{4,12}$", next(iter(V))):
        raise ValueError("not one bill")
    d = rows[0].get("DATE", "")
    if not re.match(r"^20\d{6}$", d):
        raise ValueError("no date")
    kind = (rows[0].get("USERDETAIL", "")[-1:] or "").upper()
    L = []
    for r in rows:
        rate, amt, pack = num(r.get("RATE")), num(r.get("RATEACT")), num(r.get("PACK")) or 1.0
        q = amt / rate * pack if rate else 0.0
        L.append([re.sub(r"\s+\d+\*\d+\.?$", "", r.get("ITEMNAM", ""))[:45], "%g" % round(q, 2 if abs(q - round(q)) > 0.05 else 0), int(round(amt * 100))])
    return dict(voucher=next(iter(V)), kind=kind if kind in ("S", "R") else "", day="%s-%s-%s" % (d[:4], d[4:6], d[6:]), lines=L,
                gross_p=int(round(sum(num(r.get("RATEACT")) for r in rows) * 100)), net_p=rupee(round(sum(num(r.get("GTOTAL")) for r in rows) * 100)))


# ------------------------------------------------------------------------------------------------ the door (marg_door hands over; the key is proven there)
def note(connect):
    if off():
        return jsonify(ok=False, status="OFF", message="the live sale is switched off"), 503
    if request.files or (request.content_length or 0) > MAX_BODY:
        return jsonify(ok=False, status="REFUSED", message="too much at once"), 413
    b = request.get_json(silent=True)
    try:
        k, at = str(b["k"]), str(b["at"])[:19]
        dt.datetime.strptime(at, "%Y-%m-%d %H:%M:%S")
        z = zlib.decompressobj()
        x = bill(table(z.decompress(base64.b64decode(b["table"]), MAX_TABLE)))
        band = base64.b64decode(b["band"]) if b.get("band") else None
        if not re.match(r"^\d{8}-\d{6}-\d{1,9}$", k) or (band is not None and band[:8] != b"\x89PNG\r\n\x1a\n"):
            raise ValueError("the key or the picture")
    except Exception as e:                                        # noqa: BLE001 -- said to the PC; it does not send this one again
        return jsonify(ok=False, status="REFUSED", message="not a printed bill: %s" % str(e)[:100]), 400
    cx = connect()
    try:
        ensure(cx)
        n = cx.execute("INSERT OR IGNORE INTO live_sale_print (k, day, at, voucher, kind, gross_p, net_p, lines, band, came) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (k, x["day"], at, x["voucher"], x["kind"], x["gross_p"], x["net_p"], json.dumps(x["lines"], ensure_ascii=False), band, now().isoformat(sep=" "))).rowcount
        cx.commit()
    finally:
        cx.close()
    if n and band:
        later(connect)
    return jsonify(ok=True, status="NOTED", new=n), 200


def on_beat(connect):
    """The PC's five-minute beat: a band not read yet is tried again."""
    if off():
        return
    cx = connect()
    try:
        ensure(cx)
        w = cx.execute("SELECT 1 FROM live_sale_print WHERE band IS NOT NULL LIMIT 1").fetchone()
    finally:
        cx.close()
    if w:
        later(connect)


def later(connect):
    threading.Thread(target=read_all, args=(connect,), daemon=True).start()


def read_band(png):
    """The reader's own answer on one band: dict(bill_no, who)."""
    fd, p = tempfile.mkstemp(suffix=".png")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(png)
        r = subprocess.run([OCR_PY, "-B", os.path.join(HERE, "live_sale_read.py"), p], capture_output=True, timeout=90)
        return json.loads(r.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
    finally:
        os.remove(p)


def read_all(connect):
    """Every waiting band, newest first, by one reader at a time over all the server's workers."""
    with open(LOCK, "w") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return                                                # another is reading; it takes this one too
        done = set()
        while True:
            cx = connect()
            try:
                r = cx.execute("SELECT id, band, tries, day, voucher FROM live_sale_print WHERE band IS NOT NULL AND id NOT IN (%s) ORDER BY id DESC LIMIT 1"
                               % (",".join(map(str, done)) or "0")).fetchone()
            finally:
                cx.close()
            if not r:
                return
            done.add(r[0])
            try:
                a = read_band(r[1])
            except Exception as e:                                # noqa: BLE001 -- tried again at the next beat
                print("live_sale: a band was not read: %s" % str(e)[:160], file=sys.stderr)
                a = {}
            no, who, t = str(a.get("bill_no") or ""), str(a.get("who") or "")[:60], int(r[2]) + 1
            cx = connect()
            try:
                if no and cx.execute("SELECT 1 FROM live_sale_print WHERE bill_no=? AND voucher<>? LIMIT 1", (no, r[4])).fetchone():
                    no = ""                                       # two bills never share a number: a doubtful reading is no reading
                cx.execute("UPDATE live_sale_print SET bill_no=?, who=?, tries=?, band=CASE WHEN ? THEN NULL ELSE band END WHERE id=?", (no, who, t, 1 if no or t >= TRIES else 0, r[0]))
                cx.commit()
            finally:
                cx.close()


# ------------------------------------------------------------------------------------------------ the bills of a day
def bills(cx, day):
    """One row a bill, newest first: dict(at, no, who, kind, net_p, gross_p, lines, prints [(at, net_p)])."""
    G = {}
    for at, v, kind, no, who, g, n, L in cx.execute("SELECT at, voucher, kind, bill_no, who, gross_p, net_p, lines FROM live_sale_print WHERE day=? ORDER BY at, id", (day,)):
        b = G.setdefault(v, dict(first=at, no="", who="", kind="", prints=[]))
        b["prints"].append((at, n))
        b.update(at=b["first"], net_p=n, gross_p=g, lines=json.loads(L), no=no or b["no"], who=who or b["who"], kind=b["kind"] or kind)
    for b in G.values():
        b["kind"] = "R" if b["no"].startswith("CN") else "S" if b["no"] else b["kind"] or "S"
    return sorted(G.values(), key=lambda b: b["at"], reverse=True)


def serial(no):
    m = re.match(r"^A(\d{6})$", no or "")
    return int(m.group(1)) if m else None


def look(cx, day, B):
    """What wants a look: [[words, more]]."""
    out = []
    S = sorted((b for b in B if b["kind"] == "S"), key=lambda b: b["at"])
    last = cx.execute("SELECT MAX(bill_no) FROM sale_bill WHERE unit='medical' AND business_date<? AND bill_no LIKE 'A______'", (day,)).fetchone()[0]
    seen = [(serial(b["no"]), b) for b in S]
    have = {n for n, _b in seen if n}
    if have:
        lo = min(have)
        if serial(last) and 0 < lo - serial(last) <= 30:
            lo = serial(last)
        gone = [n for n in range(lo + 1, max(have)) if n not in have and not cx.execute("SELECT 1 FROM sale_bill WHERE unit='medical' AND business_date<? AND bill_no=?", (day, "A%06d" % n)).fetchone()]
        blind = sum(1 for n, _b in seen if not n)                 # a bill whose number was not read may be the missing one
        if gone and len(gone) > blind:
            g = ["A%06d" % n for n in gone]
            out.append(["Bill %s %s not printed" % (", ".join(g[:5]) + (" and %d more" % (len(g) - 5) if len(g) > 5 else ""), "was" if len(g) == 1 else "were"),
                        "the numbers before and after were" + ("; %d printed bill%s no readable number" % (blind, " has" if blind == 1 else "s have") if blind else "")])
    for b in B:
        p = b["prints"]
        t = [x for x in p[1:] if (dt.datetime.fromisoformat(x[0]) - dt.datetime.fromisoformat(p[0][0])).total_seconds() >= AGAIN_S]
        ch = [n for _a, n in p]
        name = ("Return " if b["kind"] == "R" else "Bill ") + (b["no"] or "of %s, number not read" % b["at"][11:16])
        if len(set(ch)) > 1:
            out.append(["%s was changed after printing" % name, "%s at %s, then %s at %s" % (rs(ch[0]), p[0][0][11:16], rs(ch[-1]), p[-1][0][11:16])])
        elif t:
            out.append(["%s was printed again" % name, ", ".join(dict.fromkeys(a[11:16] for a, _n in p))])
    return out


def rs(p):
    n = int(round(abs(int(p or 0)) / 100.0))
    s = str(n)
    if len(s) > 3:
        a, c = s[:-3], s[-3:]
        s = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", a) + "," + c
    return ("−" if int(p or 0) < 0 else "") + "₹" + s


def net(b):
    return -b["net_p"] if b["kind"] == "R" else b["net_p"]


def last_day(cx, today):
    """The last sale day before today: by Marg's report or by the printed bills, whichever is later."""
    a = cx.execute("SELECT MAX(business_date) FROM sale_bill WHERE unit='medical' AND business_date<?", (today,)).fetchone()[0]
    b = cx.execute("SELECT MAX(day) FROM live_sale_print WHERE day<?", (today,)).fetchone()[0]
    return max(a or "", b or "")


def whole(cx, day):
    """Marg's own figure of a day from the bill-wise report: dict(net_p, n, r) or None when it is not in."""
    r = cx.execute("SELECT SUM(net_p), SUM(CASE WHEN is_credit_note=0 THEN 1 ELSE 0 END), SUM(CASE WHEN is_credit_note=1 THEN 1 ELSE 0 END) FROM sale_bill WHERE unit='medical' AND business_date=?", (day,)).fetchone()
    return dict(net_p=int(r[0]), n=int(r[1] or 0), r=int(r[2] or 0)) if r and r[0] is not None else None


def check(cx, day):
    """The day's printed bills against Marg's report: dict(ok, diff [[no, at, words, printed, marg]], never [[no, words, net]], marg) -- marg None: the report is not in."""
    B = bills(cx, day)
    W = whole(cx, day)
    if not W:
        return dict(day=day, marg=None, printed=len(B))
    M = {no: int(n or 0) for no, n in cx.execute("SELECT bill_no, net_p FROM sale_bill WHERE unit='medical' AND business_date=?", (day,))}
    left, ok, diff, unread = dict(M), 0, [], []
    for b in sorted(B, key=lambda b: b["at"]):
        if not b["no"]:
            unread.append(b)
        elif b["no"] in left:
            m = left.pop(b["no"])
            if m == net(b):
                ok += 1
            else:
                diff.append([b["no"], b["at"][11:16], what(cx, day, b), rs(net(b)), "Marg " + rs(m)])
        else:
            diff.append([b["no"], b["at"][11:16], "The bill is not in Marg's report", rs(net(b)), "not in Marg"])
    for b in unread:                                              # no number: the same amount, if exactly so many bills of it are left
        same = [no for no, m in left.items() if m == net(b)]
        twins = [x for x in unread if net(x) == net(b)]
        if same and len(same) >= len(twins):
            left.pop(same[0])
            ok += 1
            continue
        diff.append(["Number not read", b["at"][11:16], "No bill of this amount is left in Marg's report", rs(net(b)), "not found"])
    home = {no: h for no, h in cx.execute("SELECT bill_no, head FROM day_noncash_bill WHERE unit='medical' AND bill_date=?", (day,)) if no}
    nm = {"home_medicine": "Home medicine", "procedure_medicine": "Procedure medicine"}
    return dict(day=day, marg=W, printed=len(B), ok=ok, diff=diff, never=[[no, nm.get(home.get(no), "Return" if no.startswith("CN") else ""), rs(m)] for no, m in sorted(left.items())])


def what(cx, day, b):
    """Which medicine differs between the printed bill and Marg's report, in words."""
    try:
        P, M = {}, {}
        for n, q, _a in b["lines"]:
            P[key(n)] = P.get(key(n), 0) + float(q)
        R = cx.execute("SELECT item_name, pack, qty_raw FROM sale_line_item WHERE unit='medical' AND business_date=? AND bill_no=?", (day, b["no"])).fetchall()
        for n, pack, q in R:
            m, s = re.search(r"\*(\d+)", str(pack or "")), str(q or "0").split(":")
            u = int(m.group(1)) if m else 1
            M[key(n)] = M.get(key(n), 0) + (float(s[0] or 0) * u + float(s[1] or 0) if len(s) == 2 else float(s[0] or 0) * u)
        if not M:
            return "The amount differs"
        d = ["%s %g on the bill, %g in Marg" % (n, P.get(n, 0), M.get(n, 0)) for n in sorted(set(P) | set(M)) if abs(P.get(n, 0) - M.get(n, 0)) > 0.05]
        return " · ".join(d[:3]) or "The same medicines; the discount or the rate differs"
    except Exception:                                             # noqa: BLE001
        return "The amount differs"


def key(n):
    return re.sub(r"\s+", " ", re.sub(r"\s+\d+\*\d+\.?$", "", str(n or ""))).strip().upper()


# ------------------------------------------------------------------------------------------------ the page
def heard(cx):
    try:
        import anydesk_book                                       # noqa: PLC0415 -- beside this file: when the medical PC was last heard
        return anydesk_book.heard(cx)
    except Exception:                                             # noqa: BLE001
        return ""


def model(cx):
    ensure(cx)
    t = now()
    day = t.date().isoformat()
    B = bills(cx, day)
    H = {}
    for b in B:
        H[int(b["at"][11:13])] = H.get(int(b["at"][11:13]), 0) + net(b)
    y = last_day(cx, day)
    h = heard(cx)
    quiet = (not h) or (t - dt.datetime.fromisoformat(h)).total_seconds() > QUIET_MIN * 60
    R = [b for b in B if b["kind"] == "R"]
    return dict(ok=True, kit=KIT, day=day, day_text=t.strftime("%a %d-%b"), last=B[0]["at"][11:16] if B else "", sum=rs(sum(net(b) for b in B)), n=len(B) - len(R), r=len(R), rsum=rs(sum(b["net_p"] for b in R)),
                hours=[[i, max(0, H.get(i, 0)), rs(H.get(i, 0))] for i in range(min([10] + list(H)), max([18] + list(H)) + 1)],
                look=look(cx, day, B), quiet=(h[11:16] if h[:10] == day else h[:16]) if quiet and h else "never" if quiet else "",
                bills=[dict(at=b["at"][11:16], no=b["no"], who=b["who"], ret=b["kind"] == "R", net=rs(net(b)), disc=rs(b["gross_p"] - b["net_p"]) if b["gross_p"] - b["net_p"] >= 100 else "",
                            lines=[[n, q, rs(-p if b["kind"] == "R" else p)] for n, q, p in b["lines"]]) for b in B],
                prev=dict(check(cx, y), text=dt.date.fromisoformat(y).strftime("%a %d-%b")) if y else None, first=cx.execute("SELECT MIN(day) FROM live_sale_print").fetchone()[0] or "")


PAGE = r"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Sanjeevni live sale</title><style>
body{color-scheme:light;margin:0;background:#fff;color:#14181c;font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}*{box-sizing:border-box;min-width:0}[hidden]{display:none!important}
.hd{background:#0b5cad;color:#fff}.in{max-width:1080px;margin:0 auto;padding:0 16px}.t{font-variant-numeric:tabular-nums}.m{color:#5b646d;font-size:14px}button{font:inherit;color:inherit;cursor:pointer}:focus-visible{outline:3px solid #f0a202;outline-offset:2px}
h2{font-size:18px;margin:28px 0 8px}.top{display:flex;align-items:center;gap:10px;padding:6px 0 0}.top a{color:#fff;text-decoration:none;font-size:26px;min-width:44px;min-height:44px;display:flex;align-items:center}.top b{font-size:18px;flex:1}.top span{font-size:14px}
.tabs{display:flex;gap:4px;padding-top:6px}.tabs button{border:0;background:none;color:#fff;min-height:44px;padding:8px 16px;border-radius:8px 8px 0 0;font-weight:600}.tabs button[aria-selected=true]{background:#fff;color:#0b5cad}
.hero{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:32px;align-items:end;padding:24px 0 8px}.big{font-size:52px;line-height:1.05;font-weight:700;margin:2px 0 6px}
.hrs{display:flex;align-items:flex-end;gap:6px;height:150px}.hrs div{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;font-size:13px;color:#5b646d}.hrs i{display:block;width:100%;background:#0b5cad;border-radius:4px 4px 0 0}.hrs span{padding-top:4px}
.live{color:#157347;font-weight:600}.live.q{color:#a50e0e}.look{border-left:5px solid #b7791f;background:#fff8e8;border-radius:8px;padding:10px 14px;margin:8px 0;display:flex;justify-content:space-between;gap:4px 12px;flex-wrap:wrap}
.bill{border-top:1px solid #e2e7eb}.bill>button{width:100%;background:none;border:0;padding:12px 0;min-height:52px;display:grid;grid-template-columns:56px minmax(0,1fr) auto;gap:12px;text-align:left;align-items:baseline}.bill b{font-size:17px}.ret b{color:#a50e0e}
.meds{padding:0 0 14px 68px;display:grid;gap:4px}.meds div{display:flex;justify-content:space-between;gap:12px}
.ch{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding:22px 0 4px}.ch div{border-top:4px solid #0b5cad;padding-top:8px}.ch .w{border-color:#b7791f}.ch b{display:block;font-size:34px;line-height:1.1}
.row{border-top:1px solid #e2e7eb;padding:12px 0;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px}.row>:last-child{text-align:right}.bad{color:#a50e0e;font-weight:700}.end{margin:18px 0 48px}
@media(max-width:700px){.hero{grid-template-columns:minmax(0,1fr);gap:18px}.big{font-size:46px}.hrs{height:110px}.ch b{font-size:28px}.ch{gap:10px}.ch div{font-size:14px}.meds{padding-left:0}}
</style></head><body><header class=hd><div class=in><div class=top><a href="/portal" aria-label=Back>‹</a><b>Sanjeevni live sale</b><span id=d></span></div>
<div class=tabs role=tablist><button id=t1 role=tab aria-selected=true>Today</button><button id=t2 role=tab aria-selected=false></button></div></div></header>
<main class=in id=p1></main><main class=in id=p2 hidden></main><script>{
let D=__DATA__;const $=i=>document.getElementById(i),e=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>"&#"+c.charCodeAt(0)+";"),s=(n,w)=>n+" "+w+(n==1?"":"s"),open=new Set();let touched=false;
const draw=()=>{const P=D.prev,mx=Math.max(1,...D.hours.map(h=>h[1]));$("d").textContent=D.day_text;$("t2").textContent=P?P.text+", checked":"Last day";
if(D.bills.length&&!touched&&!open.size)open.add(D.bills[0].at+D.bills[0].no);
$("p1").innerHTML=`<div class=hero><div><span class="live ${D.quiet?"q":""}">${D.quiet?"The medical PC is not answering"+(D.quiet=="never"?"":" since "+e(D.quiet)):D.last?"Live, last bill "+e(D.last):"Live, no bill printed yet today"}</span><div class="big t">${e(D.sum)}</div><div class=m>${s(D.n,"bill")}${D.r?", "+s(D.r,"return")+" of "+e(D.rsum):""}</div>${P&&P.marg?`<div class=m>${e(P.text)}, the whole day: ${e(P.marg.net)} in ${s(P.marg.n,"bill")}</div>`:""}</div>
<div><div class="hrs t" aria-label="Sale by the hour">${D.hours.map(h=>`<div title="${e(h[2])}"><i style="height:${h[1]?Math.max(3,h[1]/mx*82):0}%"></i><span>${h[0]>12?h[0]-12:h[0]}</span></div>`).join("")}</div><div class=m>Sale by the hour</div></div></div>`
+(D.look.length?"<h2>Look at these</h2>"+D.look.map(x=>`<div class=look><b>${e(x[0])}</b><span class=m>${e(x[1])}</span></div>`).join(""):"")
+(D.bills.length?"<h2>Bills, newest first</h2>"+D.bills.map(b=>{const k=b.at+b.no,o=open.has(k);return `<div class="bill ${b.ret?"ret":""}"><button data-k="${e(k)}" aria-expanded=${o}><span class=t>${e(b.at)}</span><span>${e(b.who||"No name")}<br><span class=m>${e(b.no||"number not read")}, ${b.ret?"return, ":""}${s(b.lines.length,"medicine")}</span></span><b class=t>${e(b.net)}</b></button><div class="meds t" ${o?"":"hidden"}>${b.lines.map(m=>`<div><span>${e(m[0])} × ${e(m[1])}</span><span>${e(m[2])}</span></div>`).join("")}${b.disc?`<div class=m><span>Discount</span><span>${e(b.disc)}</span></div>`:""}</div></div>`}).join(""):"")
+"<p class='m end'>The printed bill does not say cash or UPI. That split comes with Darpan's evening report, as now. A bill saved in Marg but not printed is not seen here until then.</p>";
$("p2").innerHTML=!P?"<p class=end>No sale day before today.</p>":!P.marg?`<h2>${e(P.text)}</h2><p>${s(P.printed,"bill")} printed. Marg's bill-wise report of this day is not in yet; the check is made by itself when it comes.</p>`
:!P.printed?`<h2>${e(P.text)}</h2><p>The printed bills of this day were not kept. In Marg: ${e(P.marg.net)} in ${s(P.marg.n,"bill")}.</p>`
:`<div class="ch t"><div><b>${P.ok}</b>printed bills agree with Marg</div><div class="${P.diff.length?"w":""}"><b>${P.diff.length}</b>printed, but different in Marg</div><div><b>${P.never.length}</b>in Marg, never printed</div></div>`
+(P.diff.length?"<h2>Printed, but different in Marg</h2>"+P.diff.map(r=>`<div class=row><span><b>${e(r[0])}</b>, printed ${e(r[1])}<br><span class=m>${e(r[2])}</span></span><span class=t>printed ${e(r[3])}<br><span class=bad>${e(r[4])}</span></span></div>`).join(""):"")
+(P.never.length?"<h2>In Marg, never printed</h2>"+P.never.map(r=>`<div class=row><span><b>${e(r[0])}</b><br><span class=m>${e(r[1])}</span></span><span class=t>${e(r[2])}</span></div>`).join(""):"")+"<p class='m end'>Checked by itself every morning, when the bill-wise report arrives.</p>"};
$("p1").addEventListener("click",x=>{const b=x.target.closest("button[data-k]");if(!b)return;touched=true;const k=b.dataset.k;open.has(k)?open.delete(k):open.add(k);b.nextElementSibling.hidden=!open.has(k);b.setAttribute("aria-expanded",open.has(k))});
const show=n=>{for(const i of[1,2]){$("p"+i).hidden=i!=n;$("t"+i).setAttribute("aria-selected",i==n)}};$("t1").onclick=()=>show(1);$("t2").onclick=()=>show(2);draw();
const get=()=>{if(document.hidden)return;fetch("/finance/live-sale/api/day",{credentials:"same-origin"}).then(r=>r.ok?r.json():null).then(j=>{if(j&&j.ok){D=j;draw()}}).catch(()=>{})};setInterval(get,30000);document.addEventListener("visibilitychange",get);
}</script></body></html>"""


def _may():
    return _require("checker", unit="medical")


def _out(cx):
    m = model(cx)
    if m["prev"] and m["prev"].get("marg"):
        m["prev"]["marg"]["net"] = rs(m["prev"]["marg"]["net_p"])
    return m


@bp.route("/finance/live-sale")
def page():
    u, err = _may()
    if err:
        return err
    if off():
        return Response("<p>The live sale is switched off.</p>", mimetype="text/html")
    d = json.dumps(_out(_db()), ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", " ").replace("\u2029", " ")
    return Response(PAGE.replace("__DATA__", d, 1), mimetype="text/html", headers={"Cache-Control": "no-store"})


@bp.route("/finance/live-sale/api/day")
def api_day():
    u, err = _may()
    if err:
        return err
    if off():
        return jsonify(ok=False, error="off"), 503
    r = jsonify(**_out(_db()))
    r.headers["Cache-Control"] = "no-store"
    return r


@bp.route("/finance/live-sale/api/healthz")
def healthz():
    u, err = _may()
    if err:
        return err
    cx = _db()
    ensure(cx)
    r = cx.execute("SELECT COUNT(*), SUM(CASE WHEN bill_no<>'' THEN 1 ELSE 0 END), SUM(CASE WHEN band IS NOT NULL THEN 1 ELSE 0 END), MIN(day), MAX(at) FROM live_sale_print").fetchone()
    return jsonify(ok=True, kit=KIT, off=off(), prints=r[0], read=r[1] or 0, waiting=r[2] or 0, since=r[3], last=r[4], reader=os.path.exists(OCR_PY))


def mount(app, db_getter, require_fn):
    global _db, _require
    _db, _require = db_getter, require_fn
    app.register_blueprint(bp)
