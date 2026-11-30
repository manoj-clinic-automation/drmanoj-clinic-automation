"""purchase_return.py -- kit S1014_RETURNS_DESK (30-Nov-2026, Sanjeevni session 570; D1155 a, his "all good, proceed" 15:50 on mock-up v1
https://claude.ai/artifact/NiDXtGiVqDn8AbxTTwZhLZ, and his word 15:51: the slip prints on A5, by reception AND Darpan).

PURCHASE RETURNS -- THE PHYSICAL SIDE, PART 1: SET ASIDE AND THE SLIP.
  * Darpan (his order tab, a fold "डीलर को वापसी") or the owner (his Purchase orders page, "Returns to dealers") sets a medicine aside
    for return: the item, the batch it came in (from the shop's own purchase lines -- the dealer is that batch's dealer), a quantity in
    whole packs, one reason (expiry near · not selling · wrong goods · broken · excess). The value is the batch's own bill rate (Marg's
    PURC.); nobody types a rate.
  * One OPEN return per dealer gathers its lines and carries one number R-nnnn. Its slip -- "GOODS RETURN SLIP", A5 portrait, items, batch,
    expiry, quantity, rate, value, reason, two signature lines -- is printed by Darpan (his tab), reception (a fold on the order screen)
    or the owner: GET /finance/porders/preturn/<rno>/slip (?print=1 opens the print dialog). Printing changes nothing but the print stamp.
  * The owner withdraws a return (two taps); a line is taken off by Darpan or the owner (two taps). No confirm dialog anywhere.
  * NOT in this kit (S1014 is part 1): the signed slip read from its scan (picked up), Amir's card, Marg's purchase return claimed, the credit
    (S740's roads), the month rule (his "all good" = B on the mock: a credit still awaited does not hold the month's NEFT), the return box on
    Stock check and the order engine. The columns for them exist (picked_at, scan_ref, marg_ref, credit_ref, closed_at) and stay empty.
Doors (porders._auth -> (u, con, kind, err); kind owner | sender | viewer):
  GET  /finance/porders/api/preturn             the state (owner + sender)              ?lang=en for English words
  GET  /finance/porders/api/preturn/items?q=    medicines bought in the last 900 days with their batches (owner + sender)
  POST /finance/porders/api/preturn/act         {do: add | remove | withdraw}            (owner + sender; withdraw: owner only)
  GET  /finance/porders/preturn/<rno>/slip      the A5 slip (owner + sender)
  GET  /finance/porders/api/preturn/healthz
Switch: setting preturn.on (1); 0 = no section drawn, every door 409. No phone number, no patient detail is read or printed here."""
import datetime as dt
import html as H
import json
import re
import sqlite3
import sys

KIT = "S1014_RETURNS_DESK"
VERSION = "1.0"
P = "/finance/porders/api/preturn"
SLIP = "/finance/porders/preturn"
LOOKBACK_DAYS = 900
MAX_QTY = 500

DDL = (
    "CREATE TABLE IF NOT EXISTS preturn (id INTEGER PRIMARY KEY AUTOINCREMENT, rno TEXT UNIQUE, sup TEXT NOT NULL, supplier TEXT, "
    "status TEXT NOT NULL DEFAULT 'open', created_by TEXT, created_at TEXT NOT NULL, slip_at TEXT, slip_by TEXT, prints INTEGER NOT NULL DEFAULT 0, "
    "picked_at TEXT, scan_ref TEXT, marg_ref TEXT, credit_ref TEXT, closed_at TEXT, close_road TEXT, withdrawn_at TEXT, withdrawn_by TEXT, note TEXT)",
    "CREATE TABLE IF NOT EXISTS preturn_line (id INTEGER PRIMARY KEY AUTOINCREMENT, rid INTEGER NOT NULL, item TEXT NOT NULL, packing TEXT, "
    "batch TEXT, expiry TEXT, qty INTEGER NOT NULL, unit TEXT, rate_p INTEGER, value_p INTEGER, reason TEXT NOT NULL, src_bill TEXT, src_date TEXT, "
    "by TEXT, at TEXT NOT NULL, removed_at TEXT, removed_by TEXT)",
    "CREATE TABLE IF NOT EXISTS preturn_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, who TEXT, action TEXT NOT NULL, ref TEXT, detail TEXT)",
    "CREATE INDEX IF NOT EXISTS preturn_line_rid ON preturn_line (rid)",
    "CREATE UNIQUE INDEX IF NOT EXISTS preturn_one_open ON preturn (sup) WHERE status='open' AND slip_at IS NULL",
)
DEFAULTS = (("preturn.on", "1", "S1014: purchase returns -- set aside and the A5 slip (0 = nothing drawn, doors 409)"),)
REASONS = (("expiry", "एक्सपायरी पास", "Near expiry", "Expiry pass"),
           ("slow", "नहीं बिकती", "Not selling", "Nahi bikti"),
           ("wrong", "गलत माल आया", "Wrong goods", "Galat maal"),
           ("broken", "टूटी / ख़राब", "Broken / damaged", "Tooti / kharab"),
           ("excess", "ज़्यादा आ गया", "Came in excess", "Zyada aa gaya"))
R_HI = {k: hi for k, hi, _en, _ro in REASONS}
R_EN = {k: en for k, _hi, en, _ro in REASONS}
R_RO = {k: ro for k, _hi, _en, ro in REASONS}
MSG = {"off": ("Returns are switched off.", "वापसी अभी बंद है।"),
       "no_item": ("Pick a medicine from the list.", "सूची से दवा चुनिए।"),
       "no_batch": ("That batch is not among this medicine's bills.", "यह batch इस दवा के बिलों में नहीं है।"),
       "bad_qty": ("Write the quantity in whole packs (1 to 500).", "पूरे पत्ते/नग लिखिए (1 से 500)।"),
       "bad_reason": ("Pick a reason.", "कारण चुनिए।"),
       "no_line": ("That line is not on an open return.", "यह लाइन किसी खुली वापसी में नहीं है।"),
       "no_return": ("No such open return.", "ऐसी कोई खुली वापसी नहीं।"),
       "owner_only": ("Only the owner withdraws a whole return.", "पूरी वापसी डॉक्टर साहब ही हटाते हैं।"),
       "view_only": ("You can only look here.", "आप सिर्फ़ देख सकते हैं।"),
       "bad_do": ("Unknown action.", "यह काम नहीं पहचाना।"),
       "printed": ("This slip is already printed -- its lines stay as printed; the owner can withdraw the whole return.",
                   "पर्ची छप चुकी है — लाइन नहीं हटेगी । पूरी वापसी डॉक्टर साहब हटा सकते हैं ।")}


# ------------------------------------------------------------------ helpers
def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone())


def ensure(con):
    for d in DDL:
        con.execute(d)
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    have = {r[0] for r in con.execute("SELECT key FROM setting WHERE key LIKE 'preturn.%'")}
    if any(k not in have for k, _v, _n in DEFAULTS):
        for k, v, n in DEFAULTS:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
        con.commit()


def on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='preturn.on'").fetchone()
    except sqlite3.Error:
        return True
    return str(r[0]).strip() != "0" if r and r[0] is not None else True


def audit(con, who, action, ref="", detail=None):
    con.execute("INSERT INTO preturn_audit (at, who, action, ref, detail) VALUES (?,?,?,?,?)",
                (now_iso(), who, action, str(ref), json.dumps(detail, ensure_ascii=False) if detail is not None else None))


def rupees(p):
    try:
        v = int(round(int(p or 0) / 100.0))
    except (TypeError, ValueError):
        return "0"
    s = str(abs(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if v < 0 else "") + s


def rs2(p):
    try:
        return "%.2f" % (int(p or 0) / 100.0)
    except (TypeError, ValueError):
        return "0.00"


def ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s


def dmy(iso):
    s = str(iso or "")[:10]
    return "%s-%s-%s" % (s[8:10], s[5:7], s[:4]) if len(s) == 10 else s


def pack_of(packing):
    """Units in one pack from Marg's packing text ('1*10' -> 10, '10S' -> 10, '200ML' -> 1)."""
    s = str(packing or "").upper().replace(" ", "")
    m = re.match(r"^(\d+)\*(\d+)", s)
    if m:
        return max(1, int(m.group(1)) * int(m.group(2)))
    m = re.match(r"^(\d+)(S|TAB|TABS|CAP|CAPS)$", s)
    if m:
        return max(1, int(m.group(1)))
    return 1


def unit_word(packing, lang):
    many = pack_of(packing) > 1
    if lang == "hi":
        return "पत्ते" if many else "नग"
    if lang == "ro":
        return "patte" if many else "nag"
    return "strips" if many else "pcs"


def who_label(who, lang):
    w = str(who or "").strip()
    lw = w.lower()
    if lw == "manoj":
        return {"hi": "डॉक्टर साहब", "ro": "Doctor sahab"}.get(lang, "you")
    if lw == "darpan":
        return {"hi": "दर्पण"}.get(lang, "Darpan")
    return w


_SUP = {}


def _supplier_name(con, sn):
    if sn in _SUP:
        return _SUP[sn]
    try:
        r = con.execute("SELECT supplier FROM purchase_bill WHERE supplier_norm=? ORDER BY bill_date DESC LIMIT 1", (sn,)).fetchone()
    except sqlite3.Error:
        r = None
    v = (re.sub(r"\s{2,}.*$", "", str(r[0]).strip()) or sn) if r and r[0] else sn
    if len(_SUP) > 500:
        _SUP.clear()
    _SUP[sn] = v
    return v


def _shelf(con, item):
    """The stock of record's shelf figure, strips:tabs (his convention), or '' when the record does not hold the item."""
    if not _has(con, "stock_of_record"):
        return ""
    try:
        r = con.execute("SELECT pack, shelf_units FROM stock_of_record WHERE item=?", (item,)).fetchone()
    except sqlite3.Error:
        return ""
    if not r or r[1] is None:
        return ""
    pk, u = int(r[0] or 1), int(round(float(r[1])))
    if u < 0:
        return ""
    return "%d:%d" % (u // pk, u % pk) if pk > 1 else str(u)


# ------------------------------------------------------------------ the medicines and their batches
def _lines_table(con):
    return "purchase_line_now" if _has(con, "purchase_line_now") else ("purchase_line" if _has(con, "purchase_line") else "")


def items(con, q):
    """Medicines bought in the last LOOKBACK_DAYS whose name starts with (then contains) q; each with its batches, newest bill first."""
    q = re.sub(r"\s+", " ", str(q or "")).strip().upper()
    t = _lines_table(con)
    if len(q) < 2 or not t:
        return dict(ok=True, q=q, hits=[])
    since = (dt.date.today() - dt.timedelta(days=LOOKBACK_DAYS)).isoformat()
    cur = " AND cur=1" if t == "purchase_line_now" else ""
    sql = ("SELECT DISTINCT item FROM %s WHERE UPPER(item) LIKE ? AND bill_date>=? AND COALESCE(direction,'PURCHASE')='PURCHASE'%s "
           "ORDER BY item LIMIT 12" % (t, cur))
    names = [r[0] for r in con.execute(sql, (q + "%", since))]
    if len(names) < 12:
        names += [r[0] for r in con.execute(sql, ("%" + q + "%", since)) if r[0] not in names][:12 - len(names)]
    return dict(ok=True, q=q, hits=[dict(item=n, packing=(b[0]["packing"] if b else ""), shelf=_shelf(con, n), batches=b)
                                    for n in names for b in [batches(con, n)] if b])


def batches(con, item):
    t = _lines_table(con)
    if not t:
        return []
    since = (dt.date.today() - dt.timedelta(days=LOOKBACK_DAYS)).isoformat()
    cur = " AND cur=1" if t == "purchase_line_now" else ""
    rows = con.execute("SELECT supplier_norm, packing, batch, expiry, bill_no, bill_date, purchase_rate_p, rate_p FROM %s WHERE item=? AND "
                       "bill_date>=? AND COALESCE(direction,'PURCHASE')='PURCHASE' AND COALESCE(qty,0)>0 AND COALESCE(purchase_rate_p,0)>0%s "
                       "ORDER BY bill_date DESC, id DESC" % (t, cur),
                       (item, since)).fetchall()
    out, seen = [], set()
    for r in rows:
        key = (str(r[0] or ""), str(r[2] or "").strip().upper())
        if key in seen or not r[0]:
            continue
        seen.add(key)
        rate = r[6]                                              # Marg's PURC. per pack -- never the gross rate (cold review S5)
        out.append(dict(sup=r[0], supplier=_supplier_name(con, r[0]), packing=str(r[1] or ""), batch=str(r[2] or "").strip(),
                        expiry=str(r[3] or "").strip(), bill_no=str(r[4] or ""), bill_date=str(r[5] or ""), rate_p=int(rate or 0)))
        if len(out) >= 8:
            break
    return out


# ------------------------------------------------------------------ the model
def _rno(con, rid):
    return "R-%04d" % int(rid)


def _open_for(con, sup):
    """The dealer's open return that is NOT yet printed: a printed slip is a paper that may already be signed, so it takes no new line."""
    r = con.execute("SELECT id FROM preturn WHERE sup=? AND status='open' AND slip_at IS NULL ORDER BY id DESC LIMIT 1", (sup,)).fetchone()
    return int(r[0]) if r else None


def _lines(con, rid):
    return [dict(r) for r in con.execute("SELECT * FROM preturn_line WHERE rid=? AND removed_at IS NULL ORDER BY id", (rid,))]


def _ret_out(con, r, lang):
    ls = _lines(con, r["id"])
    out = dict(id=r["id"], rno=r["rno"], sup=r["sup"], supplier=r["supplier"] or r["sup"], status=r["status"],
               created_at=r["created_at"], created=ddmm(r["created_at"]), created_by=who_label(r["created_by"], lang),
               slip_at=r["slip_at"] or "", slip=("%s %s" % (ddmm(r["slip_at"]), str(r["slip_at"])[11:16])) if r["slip_at"] else "",
               prints=int(r["prints"] or 0), withdrawn=ddmm(r["withdrawn_at"]) if r["withdrawn_at"] else "",
               slip_url="%s/%s/slip" % (SLIP, r["rno"]), n=len(ls), value_p=sum(int(l["value_p"] or 0) for l in ls), value=rupees(sum(int(l["value_p"] or 0) for l in ls)))
    out["lines"] = [dict(id=l["id"], item=l["item"], packing=l["packing"] or "", batch=l["batch"] or "", expiry=l["expiry"] or "",
                         qty=int(l["qty"]), unit=unit_word(l["packing"], lang), rate=rs2(l["rate_p"]), value=rupees(l["value_p"]), value_p=int(l["value_p"] or 0),
                         reason=l["reason"], reason_label=(R_HI if lang == "hi" else R_RO if lang == "ro" else R_EN).get(l["reason"], l["reason"]),
                         by=who_label(l["by"], lang), at=ddmm(l["at"]), src_bill=l["src_bill"] or "", src_date=dmy(l["src_date"]))
                    for l in ls]
    return out


def _rowed(fn):
    """Run fn with sqlite3.Row on the shared connection and put the caller's row_factory back after (cold review S8)."""
    def w(con, *a, **k):
        rf = con.row_factory
        con.row_factory = sqlite3.Row
        try:
            return fn(con, *a, **k)
        finally:
            con.row_factory = rf
    w.__name__ = fn.__name__
    w.__doc__ = fn.__doc__
    return w


@_rowed
def state(con, viewer="owner", lang="en"):
    ensure(con)
    if not on(con):
        return dict(ok=True, on=False, kit=KIT, version=VERSION)
    opens = [_ret_out(con, r, lang) for r in con.execute("SELECT * FROM preturn WHERE status='open' ORDER BY id")]
    opens = [o for o in opens if o["n"]]
    past = [_ret_out(con, r, lang) for r in con.execute(
        "SELECT * FROM preturn WHERE status<>'open' AND COALESCE(withdrawn_at, closed_at, created_at)>=? ORDER BY id DESC LIMIT 20",
        ((dt.date.today() - dt.timedelta(days=60)).isoformat(),))]
    return dict(ok=True, on=True, kit=KIT, version=VERSION, viewer=viewer, lang=lang, open=opens,
                past=[p for p in past if p["status"] == "withdrawn"],
                counts=dict(set_aside=len([o for o in opens if not o["slip_at"]]), slip=len([o for o in opens if o["slip_at"]]),
                            open_value=rupees(sum(o["value_p"] for o in opens))),
                reasons=[dict(k=k, label=(hi if lang == "hi" else ro if lang == "ro" else en)) for k, hi, en, ro in REASONS])


def _msg(code, lang, status):
    en, hi = MSG.get(code, (code, code))
    return dict(ok=False, error=code, message=hi if lang == "hi" else en), status


@_rowed
def act(con, kind, who, b, lang="en"):
    """One action. kind: owner | sender (viewer refused by the door). Returns (body, status)."""
    ensure(con)
    if not on(con):
        return _msg("off", lang, 409)
    if kind not in ("owner", "sender"):
        return _msg("view_only", lang, 403)
    do = str(b.get("do") or "")
    if do == "add":
        item = str(b.get("item") or "").strip()
        batch = str(b.get("batch") or "").strip().upper()
        sup = str(b.get("sup") or "").strip()
        try:
            qty = int(b.get("qty"))
        except (TypeError, ValueError):
            qty = 0
        reason = str(b.get("reason") or "")
        if not item:
            return _msg("no_item", lang, 400)
        if not (1 <= qty <= MAX_QTY):
            return _msg("bad_qty", lang, 400)
        if reason not in R_EN:
            return _msg("bad_reason", lang, 400)
        bt = next((x for x in batches(con, item) if x["sup"] == sup and x["batch"].upper() == batch), None)
        if bt is None:
            return _msg("no_batch", lang, 400)
        t = now_iso()
        rid = _open_for(con, sup)
        if rid is None:
            try:
                cur = con.execute("INSERT INTO preturn (sup, supplier, status, created_by, created_at) VALUES (?,?,?,?,?)",
                                  (sup, bt["supplier"], "open", who, t))
                rid = cur.lastrowid
                con.execute("UPDATE preturn SET rno=? WHERE id=?", (_rno(con, rid), rid))
            except sqlite3.IntegrityError:                       # two adds at once: the other one opened it (cold review S7)
                con.rollback()
                rid = _open_for(con, sup)
                if rid is None:
                    raise
        val = int(bt["rate_p"]) * qty
        cur = con.execute("INSERT INTO preturn_line (rid, item, packing, batch, expiry, qty, unit, rate_p, value_p, reason, src_bill, src_date, by, at) "
                          "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (rid, item, bt["packing"], bt["batch"], bt["expiry"], qty, unit_word(bt["packing"], "en"), int(bt["rate_p"]), val,
                           reason, bt["bill_no"], bt["bill_date"], who, t))
        audit(con, who, "add", _rno(con, rid), dict(line=cur.lastrowid, item=item, batch=bt["batch"], qty=qty, reason=reason, value_p=val))
        con.commit()
        return dict(ok=True, rno=_rno(con, rid), line=cur.lastrowid), 200
    if do == "remove":
        try:
            lid = int(b.get("line"))
        except (TypeError, ValueError):
            lid = 0
        r = con.execute("SELECT l.id, l.rid, p.rno, p.slip_at FROM preturn_line l JOIN preturn p ON p.id=l.rid WHERE l.id=? AND l.removed_at IS NULL "
                        "AND p.status='open'", (lid,)).fetchone()
        if not r:
            return _msg("no_line", lang, 409)
        if r["slip_at"]:                                         # the paper is printed (maybe signed): only the owner withdraws it whole
            return _msg("printed", lang, 409)
        con.execute("UPDATE preturn_line SET removed_at=?, removed_by=? WHERE id=?", (now_iso(), who, lid))
        audit(con, who, "remove", r["rno"], dict(line=lid))
        if not _lines(con, r["rid"]):
            con.execute("UPDATE preturn SET status='withdrawn', withdrawn_at=?, withdrawn_by=? WHERE id=?", (now_iso(), who, r["rid"]))
            audit(con, who, "withdraw_empty", r["rno"])
        con.commit()
        return dict(ok=True, rno=r["rno"]), 200
    if do == "withdraw":
        if kind != "owner":
            return _msg("owner_only", lang, 403)
        rno = str(b.get("rno") or "")
        r = con.execute("SELECT id FROM preturn WHERE rno=? AND status='open'", (rno,)).fetchone()
        if not r:
            return _msg("no_return", lang, 409)
        con.execute("UPDATE preturn SET status='withdrawn', withdrawn_at=?, withdrawn_by=? WHERE id=?", (now_iso(), who, r["id"]))
        audit(con, who, "withdraw", rno)
        con.commit()
        return dict(ok=True, rno=rno), 200
    return _msg("bad_do", lang, 400)


# ------------------------------------------------------------------ the A5 slip
@_rowed
def slip_html(con, rno, who="", auto_print=False):
    """The A5 slip. Only a print (auto_print, ?print=1) stamps the first print and counts -- opening it to look changes nothing."""
    ensure(con)
    r = con.execute("SELECT * FROM preturn WHERE rno=?", (rno,)).fetchone()
    if not r:
        return None
    o = _ret_out(con, r, "en")
    if auto_print and r["status"] == "open" and o["n"]:
        t = now_iso()
        con.execute("UPDATE preturn SET prints=prints+1, slip_at=COALESCE(slip_at, ?), slip_by=COALESCE(slip_by, ?) WHERE id=?", (t, who, r["id"]))
        audit(con, who, "print", rno)
        con.commit()
    e = H.escape
    rows = "".join("<tr><td><b>%s</b> %s</td><td>%s</td><td>%s</td><td class=n>%d %s</td><td class=n>%s</td><td class=n>%s</td><td>%s</td></tr>"
                   % (e(l["item"]), e(l["packing"]), e(l["batch"]), e(l["expiry"]), l["qty"], e(l["unit"]), e(l["rate"]),
                      e(rs2(l["value_p"])), e(l["reason_label"]))
                   for l in o["lines"])
    refs = sorted({"%s dt %s" % (l["src_bill"], l["src_date"]) for l in o["lines"] if l["src_bill"]})
    stamp = "WITHDRAWN — not to be used" if r["status"] == "withdrawn" else ""
    return ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'>"
            "<title>Return slip %s</title><style>"
            "@page{size:A5 portrait;margin:8mm}"
            "body{font-family:Arial,Helvetica,sans-serif;color:#111;margin:0;padding:10px;font-size:11pt}"
            ".pg{max-width:148mm;margin:0 auto}"
            ".hd{display:flex;justify-content:space-between;align-items:flex-start}"
            ".no{border:3px solid #111;padding:4px 10px;font-size:20pt;font-weight:bold;letter-spacing:1px}"
            "h1{font-size:14pt;margin:10px 0 6px;border-bottom:2px solid #111;padding-bottom:4px}"
            ".kv{display:grid;grid-template-columns:1fr 1fr;gap:3px 12px;font-size:10.5pt;margin-bottom:8px}"
            "table{border-collapse:collapse;width:100%%}td,th{border:1px solid #111;padding:4px 5px;font-size:9.5pt;text-align:left;vertical-align:top}"
            "th{background:#eee}td.n{text-align:right;white-space:nowrap}"
            ".sg{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:26px;font-size:10pt}.sg div div{border-top:1px solid #111;margin-top:30px;padding-top:3px}"
            ".ft{font-size:8.5pt;color:#444;border-top:1px dashed #888;margin-top:12px;padding-top:4px}"
            ".wd{color:#a00;font-weight:bold;font-size:13pt;border:2px solid #a00;padding:4px;text-align:center;margin:6px 0}"
            ".bar{margin:0 auto 10px;max-width:148mm}.bar button{font-size:15px;padding:10px 18px;border-radius:8px;border:0;background:#0F5F5F;color:#fff}"
            "@media print{.bar{display:none}body{padding:0}}"
            "</style></head><body><div class=bar><button type=button onclick='window.print()'>Print (A5)</button> "
            "<button type=button style='background:#fff;color:#0F5F5F;border:1px solid #0F5F5F' onclick='history.back()'>&larr; Back</button></div><div class=pg>"
            "<div class=hd><div><div style='font-size:14pt;font-weight:bold'>SANJEEVNI MEDICOS</div><div style='font-size:9.5pt'>G 15 Rampur Garden, Bareilly</div></div>"
            "<div class=no>%s</div></div>%s"
            "<h1>GOODS RETURN SLIP · वापसी पर्ची</h1>"
            "<div class=kv><div>To: <b>%s</b></div><div>Date: <b>%s</b></div><div>Our bill ref: %s</div><div>Items: %d</div></div>"
            "<table><tr><th>Item</th><th>Batch</th><th>Exp</th><th>Qty</th><th>Rate</th><th>Value</th><th>Reason</th></tr>%s"
            "<tr><td colspan=5 style='text-align:right;font-weight:bold'>Total at purchase rate</td><td class=n style='font-weight:bold'>%s</td><td></td></tr></table>"
            "<div style='font-size:9.5pt;margin-top:6px'>Please send a credit note for these goods, or take them off your next bill.</div>"
            "<div class=sg><div>Handed over by (Sanjeevni)<div>Sign</div></div><div>Received by (dealer's man) — name<div>Sign · date</div></div></div>"
            "<div class=ft>After signing, this slip is scanned on the pharmacy lane with the evening bills. %s · printed %s</div>"
            "</div>%s</body></html>"
            % (e(rno), e(rno), ("<div class=wd>%s</div>" % stamp) if stamp else "", e(o["supplier"]), dmy(r["slip_at"] or now_iso()),
               e("; ".join(refs)) or "—", o["n"], rows, rs2(o["value_p"]), e(rno), dt.datetime.now().strftime("%d-%m-%Y %H:%M"),
               "<script>window.addEventListener('load',function(){setTimeout(function(){window.print();},300);});</script>" if auto_print else ""))


# ------------------------------------------------------------------ reception's fold (Roman Hindi, server-drawn) and his section
def reception_html(con):
    """A fold on reception's order screen: the open returns, each with its slip to print. '' when there is none (or switched off)."""
    try:
        s = state(con, "sender", "ro")
    except Exception as ex:                                      # noqa: BLE001
        print("S1014 reception fold failed: %r" % (ex,), file=sys.stderr)
        return ""
    if not s.get("on") or not s.get("open"):
        return ""
    e = H.escape
    rows = "".join("<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 0;border-top:1px solid #E3E6EA'>"
                   "<span><b>%s</b> · %s · %d dawa · ₹%s%s</span><a href='%s?print=1' "
                   "style='min-height:40px;display:inline-flex;align-items:center;padding:0 14px;border-radius:10px;background:#0F5F5F;color:#fff;"
                   "text-decoration:none;font-weight:700'>Parchi print (A5)</a></div>"
                   % (e(o["rno"]), e(o["supplier"]), o["n"], e(o["value"]), (" · <span style='color:#5B6168'>print %s</span>" % e(o["slip"])) if o["slip"] else "",
                      e(o["slip_url"])) for o in s["open"])
    return ("<details id='s1014rec' style='margin:14px 0;background:#fff;border:1px solid #D7DBDF;border-radius:12px;padding:10px 12px'>"
            "<summary style='font-weight:700;cursor:pointer;min-height:32px'>Dealer ko wapsi — parchi (%d)</summary>"
            "<div style='font-size:13px;color:#5B6168;margin:4px 0'>Dealer ka aadmi maal le jaaye to parchi par uska naam aur sign karaayein; "
            "phir shaam ke bilon ke saath scan karein.</div>%s</details>" % (len(s["open"]), rows))


OWNER_HTML = r'''<div id="s1014" style="margin:14px 0;font-size:13.5px;line-height:1.4;color:#1F2328"></div>
<style>
#s1014 .h{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;border-bottom:2px solid #0F5F5F;padding-bottom:4px}
#s1014 .t{font-size:17px;font-weight:700}#s1014 .mu{color:#5B6168;font-size:12.5px}
#s1014 .chips{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}#s1014 .chip{background:#fff;border:1px solid #D7DBDF;border-radius:12px;padding:6px 10px}
#s1014 .chip b{font-size:16px}#s1014 table{border-collapse:collapse;width:100%;background:#fff;border-radius:10px}
#s1014 th,#s1014 td{padding:7px 8px;border-bottom:1px solid #E3E6EA;text-align:left;vertical-align:top}#s1014 th{font-size:12px;color:#5B6168}
#s1014 .b{min-height:36px;border:1px solid #C9CED4;background:#fff;border-radius:8px;padding:0 10px;cursor:pointer;font:inherit}
#s1014 .bp{background:#0F5F5F;color:#fff;border:0}#s1014 .arm{background:#B4561B;color:#fff;border:0}
#s1014 .add{background:#fff;border:2px solid #0F5F5F;border-radius:12px;padding:10px;margin:8px 0;display:none}
#s1014 input{min-height:38px;border:1px solid #C9CED4;border-radius:8px;padding:0 10px;font:inherit}
#s1014 .hit{padding:6px 8px;border-bottom:1px solid #E3E6EA;cursor:pointer}#s1014 .hit:hover{background:#F1F4F8}
#s1014 .bt{display:block;padding:6px 8px;border:1px solid #D7DBDF;border-radius:8px;margin:4px 0;cursor:pointer}
#s1014 .bt.on,#s1014 .rs.on{border:2px solid #0F5F5F;background:#E8F1F0}#s1014 .rs{display:inline-block;padding:6px 10px;border:1px solid #D7DBDF;border-radius:8px;margin:3px;cursor:pointer}
</style>
<script>
(function(){
const U="/finance/porders/api/preturn"; let S=null, ARM=null, PICK=null, BATCH=null, REASON=null, T=null;
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function el(i){return document.getElementById(i);}
async function load(){try{const r=await fetch(U+"?lang=en",{credentials:"same-origin"});S=await r.json();}catch(e){S=null;}draw();}
async function post(b,btn){if(btn)btn.disabled=true;try{const r=await fetch(U+"/act?lang=en",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)});
 const j=await r.json().catch(()=>({}));if(!r.ok||!j.ok){alertMsg(j.message||("HTTP "+r.status));if(btn)btn.disabled=false;return false;}await load();return true;}catch(e){alertMsg(""+e);if(btn)btn.disabled=false;return false;}}
function alertMsg(t){const m=el("s1014m");if(m){m.textContent=t;m.style.display="block";setTimeout(()=>{m.style.display="none";},5000);}}
window.s1014two=function(b,body){if(ARM!==b){if(ARM&&ARM.isConnected){ARM.textContent=ARM.dataset.t;ARM.classList.remove("arm");}b.dataset.t=b.dataset.t||b.textContent;b.textContent="Tap again to confirm";b.classList.add("arm");ARM=b;
 setTimeout(()=>{if(ARM===b){b.textContent=b.dataset.t;b.classList.remove("arm");ARM=null;}},4000);return;}ARM=null;post(body,b);};
function draw(){const box=el("s1014");if(!box)return;if(!S||!S.ok||!S.on){box.innerHTML="";return;}
 const c=S.counts||{};let h='<div class="h"><span class="t">Returns to dealers</span><button type="button" class="b bp" onclick="s1014open()">+ Record a return</button></div>'+
 '<div id="s1014m" style="display:none;background:#FBE7E5;color:#8C1D18;padding:6px 10px;border-radius:8px;margin:6px 0"></div>'+
 '<div class="chips"><span class="chip">1 · Set aside <b>'+(c.set_aside||0)+'</b></span><span class="chip">Slip printed <b>'+(c.slip||0)+'</b></span>'+
 '<span class="chip">Open value <b>₹'+esc(c.open_value||"0")+'</b></span><span class="chip mu">Picked up · In Marg · Credit — come with the next step (the signed slip read from its scan)</span></div>'+
 '<div class="add" id="s1014add"></div>';
 if(!S.open.length){h+='<div class="mu" style="padding:6px 0">Nothing set aside for return.</div>';}
 else{h+='<table><tr><th>Slip</th><th>Dealer</th><th>Medicine · batch · exp</th><th>Qty</th><th>Value</th><th>Reason</th><th>By</th><th></th></tr>';
  S.open.forEach(o=>{o.lines.forEach((l,i)=>{h+='<tr>'+(i===0?'<td rowspan="'+o.lines.length+'"><b>'+esc(o.rno)+'</b><div class="mu">'+(o.slip?'printed '+esc(o.slip):'not printed')+'</div>'+
   '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px"><a class="b bp" style="display:inline-flex;align-items:center;text-decoration:none" href="'+esc(o.slip_url)+'?print=1">Print slip</a>'+
   '<button type="button" class="b" onclick=\'s1014two(this,{do:"withdraw",rno:"'+esc(o.rno)+'"})\'>Withdraw</button></div></td><td rowspan="'+o.lines.length+'">'+esc(o.supplier)+'<div class="mu">₹'+esc(o.value)+' · '+o.n+' item'+(o.n>1?'s':'')+'</div></td>':'')+
   '<td><b>'+esc(l.item)+'</b> '+esc(l.packing)+'<div class="mu">'+esc(l.batch)+' · '+esc(l.expiry)+' · bill '+esc(l.src_bill)+' '+esc(l.src_date)+'</div></td><td>'+l.qty+' '+esc(l.unit)+'</td><td>₹'+esc(l.value)+'</td><td>'+esc(l.reason_label)+'</td><td>'+esc(l.by)+' '+esc(l.at)+'</td>'+
   '<td>'+(o.slip?'':'<button type="button" class="b" onclick=\'s1014two(this,{do:"remove",line:'+l.id+'})\'>✕</button>')+'</td></tr>';});});h+='</table>';}
 if(S.past&&S.past.length)h+='<details style="margin-top:8px"><summary class="mu">Withdrawn in the last 60 days ('+S.past.length+')</summary>'+S.past.map(o=>'<div class="mu">'+esc(o.rno)+' · '+esc(o.supplier)+' · withdrawn '+esc(o.withdrawn)+'</div>').join("")+'</details>';
 box.innerHTML=h;}
window.s1014open=function(){const a=el("s1014add");if(!a)return;PICK=null;BATCH=null;REASON=null;a.style.display="block";
 a.innerHTML='<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><b>Record a return</b><input id="s1014q" placeholder="First letters of the medicine" autocomplete="off" style="min-width:260px">'+
 '<button type="button" class="b" onclick="document.getElementById(\'s1014add\').style.display=\'none\'">Close</button></div><div id="s1014hits"></div><div id="s1014f"></div>';
 el("s1014q").addEventListener("input",function(){clearTimeout(T);const q=this.value;T=setTimeout(()=>find(q),250);});el("s1014q").focus();};
async function find(q){if(q.trim().length<2){el("s1014hits").innerHTML="";return;}const r=await fetch(U+"/items?q="+encodeURIComponent(q),{credentials:"same-origin"});const j=await r.json().catch(()=>({hits:[]}));
 window.S1014H=j.hits||[];el("s1014hits").innerHTML=(j.hits||[]).map((x,i)=>'<div class="hit" onclick="s1014pick('+i+')"><b>'+esc(x.item)+'</b> '+esc(x.packing)+(x.shelf?' <span class="mu">· shelf '+esc(x.shelf)+'</span>':'')+'</div>').join("")||'<div class="mu">No medicine bought in the last 900 days by that name.</div>';}
window.s1014pick=function(i){PICK=window.S1014H[i];BATCH=PICK.batches.slice().sort((a,b)=>(ym(a.expiry)-ym(b.expiry)))[0];REASON=null;el("s1014hits").innerHTML="";form();};
function ym(e){const m=String(e||"").match(/(\d{1,2})\/(\d{2,4})/);if(!m)return 999999;let y=+m[2];if(y<100)y+=2000;return y*100+(+m[1]);}
function form(){const f=el("s1014f");let h='<div style="margin-top:8px"><b>'+esc(PICK.item)+'</b> '+esc(PICK.packing)+(PICK.shelf?' <span class="mu">· shelf '+esc(PICK.shelf)+'</span>':'')+'<div class="mu">Batch (the dealer is the one who sent it):</div>';
 PICK.batches.forEach((b,i)=>{h+='<span class="bt'+(b===BATCH?' on':'')+'" onclick="s1014bt('+i+')">'+esc(b.batch||"—")+' · exp '+esc(b.expiry)+' · <b>'+esc(b.supplier)+'</b> · bill '+esc(b.bill_no)+' '+esc(b.bill_date.slice(8,10)+"-"+b.bill_date.slice(5,7))+' · ₹'+(b.rate_p/100).toFixed(2)+'</span>';});
 h+='<div style="margin-top:6px">Quantity (whole packs): <input id="s1014n" inputmode="numeric" style="width:90px"></div><div style="margin-top:6px">'+
 (S.reasons||[]).map(r=>'<span class="rs'+(REASON===r.k?' on':'')+'" onclick="s1014rs(\''+r.k+'\')">'+esc(r.label)+'</span>').join("")+'</div>'+
 '<button type="button" class="b bp" style="margin-top:8px" onclick="s1014save(this)">Set aside for return</button></div>';f.innerHTML=h;}
window.s1014bt=function(i){const n=el("s1014n")?el("s1014n").value:"";BATCH=PICK.batches[i];form();el("s1014n").value=n;};
window.s1014rs=function(k){const n=el("s1014n")?el("s1014n").value:"";REASON=k;form();el("s1014n").value=n;};
window.s1014save=async function(b){const q=parseInt((el("s1014n")||{}).value,10);
 const ok=await post({do:"add",item:PICK.item,batch:BATCH.batch,sup:BATCH.sup,qty:q,reason:REASON},b);if(ok)s1014open();};
load();
})();
</script>'''


def insert_owner(html):
    """His section under the system order's section on his Purchase orders page (the S1005 section's end marker), else right before
    the page's last </body>; the page unchanged when neither is found once."""
    if not isinstance(html, str) or 'id="s1014"' in html:
        return html
    try:
        import order_today                                        # noqa: PLC0415
        oh = order_today.OWNER_HTML
    except Exception:                                             # noqa: BLE001
        oh = ""
    if oh and html.count(oh) == 1:
        return html.replace(oh, oh + OWNER_HTML, 1)
    if html.count("</body>") == 1:
        return html.replace("</body>", OWNER_HTML + "</body>", 1)
    return html


def insert_reception(html, con):
    if not isinstance(html, str) or "s1014rec" in html:
        return html
    add = reception_html(con)
    if not add:
        return html
    if html.count("</div></body>") == 1:
        return html.replace("</div></body>", add + "</div></body>", 1)
    if html.count("</body>") == 1:
        return html.replace("</body>", add + "</body>", 1)
    return html


# ------------------------------------------------------------------ the doors
def init(app, auth):
    """Mount the doors. auth = porders._auth -> (u, con, kind, err)."""
    from flask import Blueprint, Response, jsonify, request      # noqa: PLC0415
    bp = Blueprint("purchase_return_s1014", __name__)

    def _who(u):
        return str(u.get("user") or u.get("login") or "").strip()

    def _gate(write=False):
        u, con, kind, err = auth()
        if err:
            return None, None, None, err
        if kind not in ("owner", "sender"):
            return None, None, None, (jsonify(ok=False, error="view_only", message=MSG["view_only"][0]), 403)
        return u, con, kind, None

    def _lang():
        lg = (request.args.get("lang") or "").strip().lower()
        return lg if lg in ("en", "hi", "ro") else "en"

    @bp.route(P)
    def s1014_state():
        u, con, kind, err = _gate()
        if err:
            return err
        try:
            return jsonify(**state(con, kind, _lang()))
        except Exception as e:                                    # noqa: BLE001
            print("S1014 state failed: %r" % (e,), file=sys.stderr)
            return jsonify(ok=False, error="unavailable"), 503

    @bp.route(P + "/items")
    def s1014_items():
        u, con, kind, err = _gate()
        if err:
            return err
        if not on(con):
            return jsonify(ok=False, error="off", hits=[]), 409
        try:
            return jsonify(**items(con, request.args.get("q") or ""))
        except Exception as e:                                    # noqa: BLE001
            print("S1014 items failed: %r" % (e,), file=sys.stderr)
            return jsonify(ok=False, hits=[]), 503

    @bp.route(P + "/act", methods=["POST"])
    def s1014_act():
        u, con, kind, err = _gate(True)
        if err:
            return err
        lg = _lang()
        try:
            body, code = act(con, kind, _who(u), request.get_json(silent=True) or {}, lg)
        except Exception as e:                                    # noqa: BLE001
            print("S1014 act failed: %r" % (e,), file=sys.stderr)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return jsonify(ok=False, error="unavailable", message=("अभी नहीं हुआ — थोड़ी देर में फिर" if lg == "hi" else "Not done just now -- try again.")), 503
        return jsonify(**body), code

    @bp.route(SLIP + "/<rno>/slip")
    def s1014_slip(rno):
        u, con, kind, err = _gate()
        if err:
            return err
        if not on(con):
            return Response("<p>Returns are switched off.</p>", status=409, mimetype="text/html")
        if not re.match(r"^R-\d{4,6}$", str(rno or "")):
            return Response("<p>No such slip.</p>", status=404, mimetype="text/html")
        try:
            h = slip_html(con, rno, _who(u), request.args.get("print") == "1")
        except Exception as e:                                    # noqa: BLE001
            print("S1014 slip failed: %r" % (e,), file=sys.stderr)
            return Response("<p>The slip is not available just now.</p>", status=503, mimetype="text/html")
        if h is None:
            return Response("<p>No such slip.</p>", status=404, mimetype="text/html")
        return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})

    @bp.route(P + "/healthz")
    def s1014_healthz():
        return jsonify(ok=True, module="purchase_return", kit=KIT, version=VERSION)

    app.register_blueprint(bp)
