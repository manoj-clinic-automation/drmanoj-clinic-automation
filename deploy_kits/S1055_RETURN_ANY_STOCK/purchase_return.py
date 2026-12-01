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
Switch: setting preturn.on (1); 0 = no section drawn, every door 409. No phone number, no patient detail is read or printed here.

PART 2 -- kit S1017_RETURNS_PICKED (30-Nov-2026, Sanjeevni session 572; D1167, his "Yes" 16:50 IST): PICKED UP, IN MARG, THE CREDIT.
  * PICKED UP: the signed slip scanned on the pharmacy lane (reception, with the evening bills) is read by the Scan App's reader as a stock
    voucher of type RETURN with its number R-nnnn (the Scan App's claude_reader S1017 block) and filed kind 'Stock voucher'. sweep() reads
    those scans (assets.db, READ ONLY) and marks the return 'picked' (compare-and-set) -- no staff tap: the scan is the event -- only when
    the return was PRINTED, the scan is not older than the print (SCAN_EARLY_H hours of clock slack) and at least one medicine read on it
    is one of the return's lines; otherwise a note on his section, nothing picked. A printed slip not scanned in SLIP_STALE_DAYS days is
    told on his section only.
  * IN MARG: on pickup ONE S740 row (s740_own, source 'slip') is written for the return, so Amir's "Wapsi baaki" card and Marg's purchase
    return claim (by the item on it in about that quantity, or about the value) run on S740's own roads; scan_register's S1017 block words
    them as the slip (its number and lines). Proved by his next purchase export, as every S740 return.
  * THE CREDIT: closed by S740's roads (the credit note scanned and agreeing, or the dealer taking it off a later bill). A picked return
    whose credit is not in by preturn.credit_days (30) is red on his section: Ask the dealer (a line on reception's fold; "Poochh liya"
    clears it) . Wait 15 days. There is NO loss road (his word 18:03 30-Nov: the dealer has to send credit against every return) --
    a return stays open, and red when late, until its credit is in.
  * THE MONTH RULE (his choice B, from 1st November -- his word 17:49 30-Nov: October is settled and paid): a credit still awaited does
    not hold the month's NEFT; it stays on his list and on that dealer's line of
    the payment sheet (scan_register / purchase_app S1017 blocks). Setting preturn.month_rule = A puts S740's old hold back.
  * F-1843: (a) a line added in the same moment as the print never lands on the printed return; (b) printed returns leave the lists once
    picked up; (c) the slip's Back goes to the Purchase orders page when the slip was opened directly.
Doors added: POST act {do: ask | wait | take} (owner) and {do: asked} (owner + sender); GET /finance/porders/preturn/<rno>/scan (owner: the
signed slip's scan)."""
import datetime as dt
import html as H
import json
import os
import re
import sqlite3
import sys

KIT = "S1014_RETURNS_DESK"
VERSION = "1.1"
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
                   "पर्ची छप चुकी है — लाइन नहीं हटेगी । पूरी वापसी डॉक्टर साहब हटा सकते हैं ।"),
       "owner_decides": ("Only the owner decides this.", "यह डॉक्टर साहब तय करते हैं।"),
       "not_picked": ("That return is not waiting for its credit.", "यह वापसी क्रेडिट के इंतज़ार में नहीं है।"),
       "not_asked": ("Nothing to ask the dealer for this return.", "इस वापसी के लिए डीलर से कुछ पूछना नहीं है।"),
       "not_takeable": ("That scan cannot be taken for this return (not printed, an older scan, or already picked up).",
                        "यह स्कैन इस वापसी के लिए नहीं लिया जा सकता।"),
       "no_loss": ("Every return waits for the dealer's credit -- there is no 'accept the loss'.", "हर वापसी का क्रेडिट डीलर देगा।")}


# ------------------------------------------------------------------ helpers
def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone())


S1017_COLS = (("scan_id", "INTEGER"), ("own_id", "INTEGER"), ("ask_at", "TEXT"), ("asked_at", "TEXT"), ("asked_by", "TEXT"),
              ("wait_until", "TEXT"), ("loss_at", "TEXT"), ("loss_by", "TEXT"))


def ensure(con):
    for d in DDL:
        con.execute(d)
    have_c = {r[1] for r in con.execute("PRAGMA table_info(preturn)")}
    if any(c not in have_c for c, _t in S1017_COLS):                 # S1017: part 2's columns, once
        for c, t in S1017_COLS:
            if c not in have_c:
                try:
                    con.execute("ALTER TABLE preturn ADD COLUMN %s %s" % (c, t))
                except sqlite3.OperationalError as ex:              # another worker added it a moment ago
                    if "duplicate column" not in str(ex).lower():
                        raise
        con.commit()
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
    try:                                                          # S1017: a signed slip scanned since the last look is picked up now
        sweep(con)
    except Exception as ex:                                       # noqa: BLE001 -- the lists stand without it
        print("S1017 sweep failed: %r" % (ex,), file=sys.stderr)
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    opens = [_ret_out(con, r, lang) for r in con.execute("SELECT * FROM preturn WHERE status='open' ORDER BY id")]
    opens = [o for o in opens if o["n"]]
    for o in opens:
        o["stale"] = bool(o["slip_at"]) and _age(o["slip_at"]) >= SLIP_STALE_DAYS
    prow = con.execute("SELECT * FROM preturn WHERE status='picked' ORDER BY id").fetchall()
    by = _model_by_key(con) if prow else None
    cdays = credit_days(con)
    picked = [_picked_out(con, r, lang, viewer, by, cdays) for r in prow]
    since = (dt.date.today() - dt.timedelta(days=60)).isoformat()
    past = []
    for r in con.execute("SELECT * FROM preturn WHERE status IN ('withdrawn','closed') AND COALESCE(withdrawn_at, closed_at, created_at)>=? "
                         "ORDER BY id DESC LIMIT 20", (since,)):
        p = _ret_out(con, r, lang)
        p["ended"] = _ended(r)
        past.append(p)
    notes, takes = [], []
    if viewer == "owner":
        for r in con.execute("SELECT rno, supplier, sup, scan_ref, withdrawn_at FROM preturn WHERE status='withdrawn' AND scan_id IS NOT NULL "
                             "AND withdrawn_at>=? ORDER BY id", (since,)):
            notes.append("%s was withdrawn on %s, but its signed slip was scanned (%s) — were the goods picked up after all?" % (
                r["rno"], ddmm(r["withdrawn_at"]), r["scan_ref"] or "scan"))
        for a in con.execute("SELECT a.ref, a.action, a.detail FROM preturn_audit a JOIN preturn p ON p.rno=a.ref WHERE p.status='open' "
                             "AND a.action IN ('scan_before_print','scan_lines_differ') AND a.at>=? ORDER BY a.id", (since,)):
            try:
                dj = json.loads(a["detail"] or "{}")
            except ValueError:
                dj = {}
            sc_ = dj.get("scan") or "a scan"
            if a["action"] == "scan_lines_differ" and dj.get("id"):
                takes.append(dict(rno=a["ref"], scan=int(dj["id"]), stamp=sc_))
            notes.append(("Scan %s reads slip %s, but it is older than the slip's print (or the slip was never printed) — not taken as picked up. Was an old paper scanned?"
                          if a["action"] == "scan_before_print" else
                          "Scan %s reads slip %s, but its medicines are not that return's — not taken as picked up. Check the paper.") % (sc_, a["ref"]))
    return dict(ok=True, on=True, kit=KIT, version=VERSION, kit2=KIT_S1017, viewer=viewer, lang=lang, open=opens, picked=picked,
                past=past, notes=notes, takes=takes, credit_days=cdays, stale_days=SLIP_STALE_DAYS,
                counts=dict(set_aside=len([o for o in opens if not o["slip_at"]]), slip=len([o for o in opens if o["slip_at"]]),
                            stale=len([o for o in opens if o["stale"]]), picked=len([p for p in picked if not p["in_marg"]]),
                            in_marg=len([p for p in picked if p["in_marg"]]), overdue=len([p for p in picked if p["overdue"]]),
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
        val = int(bt["rate_p"]) * qty
        for attempt in (0, 1):                                   # S1017 (F-1843 a): a print in the same moment never takes this line
            t = now_iso()
            rid = _open_for(con, sup)
            if rid is None:
                try:
                    cur = con.execute("INSERT INTO preturn (sup, supplier, status, created_by, created_at) VALUES (?,?,?,?,?)",
                                      (sup, bt["supplier"], "open", who, t))
                    rid = cur.lastrowid
                    con.execute("UPDATE preturn SET rno=? WHERE id=?", (_rno(con, rid), rid))
                except sqlite3.IntegrityError:                   # two adds at once: the other one opened it (cold review S7)
                    con.rollback()
                    rid = _open_for(con, sup)
                    if rid is None:
                        raise
            cur = con.execute("INSERT INTO preturn_line (rid, item, packing, batch, expiry, qty, unit, rate_p, value_p, reason, src_bill, src_date, by, at) "
                              "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                              (rid, item, bt["packing"], bt["batch"], bt["expiry"], qty, unit_word(bt["packing"], "en"), int(bt["rate_p"]), val,
                               reason, bt["bill_no"], bt["bill_date"], who, t))
            st = con.execute("SELECT status, slip_at FROM preturn WHERE id=?", (rid,)).fetchone()   # this connection now holds the write lock:
            if st is not None and st[0] == "open" and not st[1]:                                    # what it reads is what stands
                break
            con.rollback()                                       # printed (or picked) between the look and the write: a fresh return
            if attempt:
                return _msg("printed", lang, 409)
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
    if do == "take":                                             # S1017: he takes a scan the reader garbled as the slip's pickup
        if kind != "owner":
            return _msg("owner_decides", lang, 403)
        rno = str(b.get("rno") or "")
        try:
            sid = int(b.get("scan"))
        except (TypeError, ValueError):
            sid = 0
        r = con.execute("SELECT * FROM preturn WHERE rno=? AND status='open' AND slip_at IS NOT NULL", (rno,)).fetchone()
        s = next((x for x in (slip_scans() or []) if x["id"] == sid and x["rno"] == rno), None)
        if not r or s is None or not _after_print(s["at"], r["slip_at"]):
            return _msg("not_takeable", lang, 409)
        _pick(con, r, s, who)
        con.commit()
        return dict(ok=True, rno=rno), 200
    if do == "loss":                                             # his word 18:03 30-Nov: the dealer sends credit against EVERY return
        return _msg("no_loss", lang, 409)
    if do in ("ask", "wait", "asked"):                           # S1017: a picked return whose credit is late
        if do in ("ask", "wait") and kind != "owner":
            return _msg("owner_decides", lang, 403)
        rno = str(b.get("rno") or "")
        r = con.execute("SELECT * FROM preturn WHERE rno=? AND status='picked'", (rno,)).fetchone()
        if not r:
            return _msg("not_picked", lang, 409)
        t = now_iso()
        if do == "ask":
            con.execute("UPDATE preturn SET ask_at=?, asked_at=NULL, asked_by=NULL WHERE id=?", (t, r["id"]))
        elif do == "asked":
            if not r["ask_at"] or r["asked_at"]:
                return _msg("not_asked", lang, 409)
            con.execute("UPDATE preturn SET asked_at=?, asked_by=? WHERE id=? AND asked_at IS NULL", (t, who, r["id"]))
        else:
            con.execute("UPDATE preturn SET wait_until=? WHERE id=?", ((dt.date.today() + dt.timedelta(days=WAIT_DAYS)).isoformat(), r["id"]))
        audit(con, who, do, rno)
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
    if auto_print and r["status"] == "open" and _lines(con, r["id"]):
        t = now_iso()
        con.execute("UPDATE preturn SET prints=prints+1, slip_at=COALESCE(slip_at, ?), slip_by=COALESCE(slip_by, ?) WHERE id=? AND status='open'",
                    (t, who, r["id"]))
        audit(con, who, "print", rno)
        con.commit()
        r = con.execute("SELECT * FROM preturn WHERE rno=?", (rno,)).fetchone()   # S1017 (F-1843 a): the lines read AFTER the stamp --
    o = _ret_out(con, r, "en")                                       # an add in the same moment is either on this paper or on a new return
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
            "<button type=button style='background:#fff;color:#0F5F5F;border:1px solid #0F5F5F' onclick='if(history.length>1&&document.referrer){history.back();}else{location.href=\"/finance/porders\";}'>&larr; Back</button></div><div class=pg>"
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
    """A fold on reception's order screen: the open returns, each with its slip to print; S1017: a dealer to ask for a late credit note
    ("Poochh liya" clears it). '' when there is none (or switched off)."""
    try:
        s = state(con, "sender", "ro")
    except Exception as ex:                                      # noqa: BLE001
        print("S1014 reception fold failed: %r" % (ex,), file=sys.stderr)
        return ""
    asks = [p for p in (s.get("picked") or []) if p.get("ask_open")] if s.get("on") else []
    if not s.get("on") or not (s.get("open") or asks):
        return ""
    e = H.escape
    rows = "".join("<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 0;border-top:1px solid #E3E6EA'>"
                   "<span><b>%s</b> · %s · %d dawa · ₹%s%s</span><a href='%s?print=1' "
                   "style='min-height:40px;display:inline-flex;align-items:center;padding:0 14px;border-radius:10px;background:#0F5F5F;color:#fff;"
                   "text-decoration:none;font-weight:700'>Parchi print (A5)</a></div>"
                   % (e(o["rno"]), e(o["supplier"]), o["n"], e(o["value"]), (" · <span style='color:#5B6168'>print %s</span>" % e(o["slip"])) if o["slip"] else "",
                      e(o["slip_url"])) for o in s.get("open") or [])
    arows = "".join("<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 0;border-top:1px solid #E3E6EA'>"
                    "<span><b style='color:#B42318'>Credit note maangiye</b> · %s · %s · ₹%s · maal %s ko gaya</span>"
                    "<button type=button onclick=\"s1017asked(this,'%s')\" style='min-height:40px;padding:0 14px;border-radius:10px;border:0;"
                    "background:#0F5F5F;color:#fff;font-weight:700;font:inherit'>Poochh liya</button></div>"
                    % (e(p["supplier"]), e(p["rno"]), e(p["value"]), e(p["picked"]), e(p["rno"])) for p in asks)
    js = ("<script>function s1017asked(b,r){b.disabled=true;fetch('%s/act?lang=ro',{method:'POST',credentials:'same-origin',"
          "headers:{'Content-Type':'application/json'},body:JSON.stringify({do:'asked',rno:r})}).then(function(x){return x.json();})"
          ".then(function(j){if(j&&j.ok){b.parentNode.style.display='none';}else{b.disabled=false;b.textContent='Nahi hua - phir dabaiye';}})"
          ".catch(function(){b.disabled=false;b.textContent='Nahi hua - phir dabaiye';});}</script>" % P) if asks else ""
    return ("<details id='s1014rec'%s style='margin:14px 0;background:#fff;border:1px solid #D7DBDF;border-radius:12px;padding:10px 12px'>"
            "<summary style='font-weight:700;cursor:pointer;min-height:32px'>Dealer ko wapsi — parchi (%d)%s</summary>"
            "<div style='font-size:13px;color:#5B6168;margin:4px 0'>Dealer ka aadmi maal le jaaye to parchi par uska naam aur sign karaayein; "
            "phir shaam ke bilon ke saath scan karein.</div>%s%s</details>%s"
            % (" open" if asks else "", len(s.get("open") or []), (" · credit maangna %d" % len(asks)) if asks else "", arows, rows, js))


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
 '<span class="chip">Open value <b>₹'+esc(c.open_value||"0")+'</b></span>'+(c.stale?'<span class="chip" style="border-color:#B42318;color:#B42318">Printed, not scanned '+(S.stale_days||3)+'+ days <b>'+c.stale+'</b></span>':'')+
 '<span class="chip">2 · Picked up, Amir to enter <b>'+(c.picked||0)+'</b></span><span class="chip">3 · In Marg, credit awaited <b>'+(c.in_marg||0)+'</b></span>'+
 (c.overdue?'<span class="chip" style="border-color:#B42318;color:#B42318">Credit late ('+(S.credit_days||30)+'+ days) <b>'+c.overdue+'</b></span>':'')+'</div>'+
 '<div class="add" id="s1014add"></div>';
 if(!S.open.length){h+='<div class="mu" style="padding:6px 0">Nothing set aside for return.</div>';}
 else{h+='<table><tr><th>Slip</th><th>Dealer</th><th>Medicine · batch · exp</th><th>Qty</th><th>Value</th><th>Reason</th><th>By</th><th></th></tr>';
  S.open.forEach(o=>{o.lines.forEach((l,i)=>{h+='<tr>'+(i===0?'<td rowspan="'+o.lines.length+'"><b>'+esc(o.rno)+'</b><div class="mu">'+(o.slip?'printed '+esc(o.slip)+(o.stale?' · <b style="color:#B42318">not scanned yet</b>':''):'not printed')+'</div>'+
   '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px"><a class="b bp" style="display:inline-flex;align-items:center;text-decoration:none" href="'+esc(o.slip_url)+'?print=1">Print slip</a>'+
   '<button type="button" class="b" onclick=\'s1014two(this,{do:"withdraw",rno:"'+esc(o.rno)+'"})\'>Withdraw</button></div></td><td rowspan="'+o.lines.length+'">'+esc(o.supplier)+'<div class="mu">₹'+esc(o.value)+' · '+o.n+' item'+(o.n>1?'s':'')+'</div></td>':'')+
   '<td><b>'+esc(l.item)+'</b> '+esc(l.packing)+'<div class="mu">'+esc(l.batch)+' · '+esc(l.expiry)+' · bill '+esc(l.src_bill)+' '+esc(l.src_date)+'</div></td><td>'+l.qty+' '+esc(l.unit)+'</td><td>₹'+esc(l.value)+'</td><td>'+esc(l.reason_label)+'</td><td>'+esc(l.by)+' '+esc(l.at)+'</td>'+
   '<td>'+(o.slip?'':'<button type="button" class="b" onclick=\'s1014two(this,{do:"remove",line:'+l.id+'})\'>✕</button>')+'</td></tr>';});});h+='</table>';}
 if(S.picked&&S.picked.length){h+='<div style="margin-top:14px;font-weight:700">Picked up — until the dealer\'s credit</div><table><tr><th>Slip</th><th>Dealer</th><th>Goods</th><th>Where it stands</th><th></th></tr>';
  S.picked.forEach(o=>{h+='<tr><td><b>'+esc(o.rno)+'</b><div class="mu">picked '+esc(o.picked)+'</div>'+(o.scan_url?'<a class="mu" href="'+esc(o.scan_url)+'" target="_blank" rel="noopener">signed slip</a>':'')+'</td>'+
   '<td>'+esc(o.supplier)+'<div class="mu">₹'+esc(o.value)+' · '+o.n+' item'+(o.n>1?'s':'')+'</div></td><td>'+o.lines.map(l=>esc(l.item)+' · '+l.qty+' '+esc(l.unit)).join('<br>')+'</td>'+
   '<td'+(o.overdue?' style="color:#B42318;font-weight:600"':'')+'>'+esc(o.words)+(o.overdue?'<div>Credit not in after '+o.age+' days.</div>':'')+(o.asked?'<div class="mu">reception asked the dealer '+esc(o.asked)+'</div>':(o.ask_open?'<div class="mu">with reception to ask</div>':''))+
   (o.wait?'<div class="mu">waiting till '+esc(o.wait)+'</div>':'')+(o.loss?'<div class="mu">loss accepted '+esc(o.loss)+'</div>':'')+'</td><td>'+(o.overdue?
   '<div style="display:flex;gap:6px;flex-wrap:wrap"><button type="button" class="b" onclick=\'s1014two(this,{do:"ask",rno:"'+esc(o.rno)+'"})\'>Ask the dealer</button>'+
   '<button type="button" class="b" onclick=\'s1014two(this,{do:"wait",rno:"'+esc(o.rno)+'"})\'>Wait 15 days</button></div>':'')+'</td></tr>';});h+='</table>';}
 if(S.takes&&S.takes.length)h+=S.takes.map(t=>'<div style="margin:4px 0"><button type="button" class="b" onclick=\'s1014two(this,{do:"take",rno:"'+esc(t.rno)+'",scan:'+(+t.scan)+'})\'>Take scan '+esc(t.stamp)+' as '+esc(t.rno)+' picked up</button></div>').join("");
 if(S.notes&&S.notes.length)h+=S.notes.map(t=>'<div style="background:#FBE7E5;color:#8C1D18;padding:6px 10px;border-radius:8px;margin:6px 0">'+esc(t)+'</div>').join("");
 if(S.past&&S.past.length)h+='<details style="margin-top:8px"><summary class="mu">Closed or withdrawn in the last 60 days ('+S.past.length+')</summary>'+S.past.map(o=>'<div class="mu">'+esc(o.rno)+' · '+esc(o.supplier)+' · ₹'+esc(o.value)+' · '+esc(o.ended)+'</div>').join("")+'</details>';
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


# ------------------------------------------------------------------ S1017: picked up, in Marg, the credit (part 2)
KIT_S1017 = "S1017_RETURNS_PICKED"
SLIP_STALE_DAYS = 3
WAIT_DAYS = 15
S1017_DEFAULTS = (("preturn.month_rule", "B", "S1017: B = a credit still awaited does not hold the month's NEFT (his choice, D1167); A = S740's hold"),
                  ("preturn.month_rule_from", "2026-11", "S1017: rule B from this month on (his word 30-Nov: October settled and paid)"),
                  ("preturn.credit_days", "30", "S1017: a picked return's credit not in after this many days is red on his section"))
ROAD_EN = {"credit": "credit note", "adjusted": "taken off a later bill", "revised": "revised bill", "loss": "loss accepted",
           "withdrawn": "withdrawn on the purchase check"}


def ensure_s1017(con):
    have = {r[0] for r in con.execute("SELECT key FROM setting WHERE key IN (%s)" % ",".join("?" * len(S1017_DEFAULTS)), tuple(k for k, _v, _n in S1017_DEFAULTS))}
    if len(have) < len(S1017_DEFAULTS):
        for k, v, n in S1017_DEFAULTS:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
        con.commit()


def _setting(con, key, default):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        return default
    return str(r[0]).strip() if r and r[0] is not None and str(r[0]).strip() else default


def credit_days(con):
    try:
        return max(1, min(365, int(_setting(con, "preturn.credit_days", "30"))))
    except ValueError:
        return 30


def _age(iso):
    try:
        return (dt.date.today() - dt.date.fromisoformat(str(iso)[:10])).days
    except (TypeError, ValueError):
        return 0


def rno_of(s):
    """A printed slip number -> 'R-0012'; '' when it is not one."""
    t = re.sub(r"[\s/.]", "", str(s or "").upper())
    m = re.fullmatch(r"R-?0*(\d{1,6})", t)
    return ("R-%04d" % int(m.group(1))) if m and int(m.group(1)) > 0 else ""


def _scan_time(s):
    """assets.db's time of a scan -> 'YYYY-MM-DDTHH:MM:SS' (its own clock, IST on the box); '' when it cannot be read."""
    t = str(s or "").strip().replace(" ", "T")[:19]                 # the Scan App writes 'YYYY-MM-DD HH:MM' (no seconds)
    try:
        return dt.datetime.fromisoformat(t).isoformat(timespec="seconds")
    except ValueError:
        return ""


def slip_scans(path=None):
    """READ ONLY: the signed return slips scanned -> [dict(id, stamp, rno, at)], oldest first; None when assets.db cannot be read. A slip is
    a scan the reader read as doc_kind 'stock_voucher', voucher_type 'RETURN', with an R-number; filed 'Stock voucher' (S973) -- or still
    'Pharmacy' while the Scan App's marking is off."""
    try:
        import voucher_scan as VS                                 # noqa: PLC0415
        p, kinds = path or VS._assets_path(), (VS.SV_KIND, "Pharmacy")
    except Exception:                                             # noqa: BLE001
        p, kinds = path or os.environ.get("ASSETS_DB") or "/root/assetapp/assets.db", ("Stock voucher", "Pharmacy")
    if not p or not os.path.exists(p):
        return None
    try:
        a = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=5)
    except sqlite3.Error:
        return None
    out = []
    try:
        if not _has(a, "claude_reading") or not _has(a, "bills"):
            return []
        cols = {r[1] for r in a.execute("PRAGMA table_info(bills)")}
        sel = [c for c in ("id", "stamp_no", "submitted_at", "created_at", "status", "dup_of") if c in cols]
        q = ("SELECT %s, c.data FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND b.kind IN (?,?) AND c.data LIKE ? "
             "ORDER BY b.id" % ", ".join("b." + c for c in sel))
        for row in a.execute(q, kinds + ("%RETURN%",)):
            r = dict(zip(sel, row[:len(sel)]))
            if str(r.get("status") or "") == "rejected" or r.get("dup_of"):
                continue
            try:
                d = json.loads(row[len(sel)] or "{}")
            except ValueError:
                continue
            if not isinstance(d, dict) or str(d.get("doc_kind") or "") != "stock_voucher" or str(d.get("voucher_type") or "").upper() != "RETURN":
                continue
            no = rno_of(d.get("bill_no"))
            if not no:
                continue
            names = [_nm(i.get("name")) for i in (d.get("items") or []) if isinstance(i, dict) and _nm(i.get("name"))]
            out.append(dict(id=int(r["id"]), stamp=str(r.get("stamp_no") or "#%d" % int(r["id"])), rno=no,
                            at=_scan_time(r.get("submitted_at") or r.get("created_at")), names=names))
    except sqlite3.Error:
        return None
    finally:
        a.close()
    return out


def _nm(s):
    return re.sub(r"[^A-Z0-9]+", " ", str(s or "").upper()).strip()


def _fits(names, lines):
    """At least one medicine read on the scan is one of the return's own lines (the reader may print the name longer or shorter)."""
    have = [_nm(l["item"]) for l in lines if _nm(l["item"])]
    for n in names or []:
        for h in have:
            if n == h or (len(min(n, h, key=len)) >= 4 and (n.startswith(h) or h.startswith(n))):
                return True
    return False


SCAN_EARLY_H = 6                                                 # a scan's clock may be UTC where the print's is IST: this much slack


def _after_print(scan_at, slip_at):
    try:
        return dt.datetime.fromisoformat(str(scan_at)[:19]) >= dt.datetime.fromisoformat(str(slip_at)[:19]) - dt.timedelta(hours=SCAN_EARLY_H)
    except (TypeError, ValueError):
        return False


def _note_once(con, rno, action, s):
    if not con.execute("SELECT 1 FROM preturn_audit WHERE action=? AND ref=? AND detail LIKE ?", (action, rno, '%%"%s"%%' % s["stamp"])).fetchone():
        audit(con, "server (S1017 scan)", action, rno, dict(scan=s["stamp"], id=s["id"]))


def _pick(con, r, s, who):
    """The pick itself (compare-and-set): 'picked' + ONE S740 row. -> True when this call picked it."""
    cur = con.execute("UPDATE preturn SET status='picked', picked_at=?, scan_id=?, scan_ref=? "
                      "WHERE id=? AND status='open' AND picked_at IS NULL AND slip_at IS NOT NULL", (s["at"] or now_iso(), s["id"], s["stamp"], r["id"]))
    if cur.rowcount != 1:
        return False
    r2 = con.execute("SELECT * FROM preturn WHERE id=?", (r["id"],)).fetchone()
    own = _own_put(con, r2, r2["slip_at"])
    con.execute("UPDATE preturn SET own_id=? WHERE id=?", (own, r["id"]))
    audit(con, who, "picked", r["rno"], dict(scan=s["stamp"], own=own))
    return True


def _SR():
    import scan_register                                          # noqa: PLC0415 -- beside this file
    return scan_register


def _own_put(con, r, at):
    """ONE S740 row for a picked return (source 'slip'): the dealer, the line of the most value (S740 claims Marg's purchase return by its
    item in about that quantity, else by about the whole value) and the whole slip's value. -> its id."""
    SR = _SR()
    SR.s740_ensure(con)
    ls = _lines(con, r["id"])
    top = max(ls, key=lambda l: (int(l["value_p"] or 0), -int(l["id"])))
    try:
        sname = SR._pa().supplier_key(r["sup"])
    except Exception:                                             # noqa: BLE001
        sname = r["supplier"] or r["sup"]
    try:
        unit = SR._s740_unit(top["packing"])
    except Exception:                                             # noqa: BLE001
        unit = "pc"
    cur = con.execute("INSERT INTO s740_own (sup, supplier, item, qty, unit, est_p, source, loss_id, by, at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (r["sup"], sname, top["item"], float(top["qty"]), unit, sum(int(l["value_p"] or 0) for l in ls), "slip", None,
                       "server (S1017 %s)" % r["rno"], at))
    return int(cur.lastrowid)


def _close(con, r, road, ref=""):
    cur = con.execute("UPDATE preturn SET status='closed', closed_at=?, close_road=?, credit_ref=? WHERE id=? AND status='picked'",
                      (now_iso(), road, ref or None, r["id"]))
    if cur.rowcount:
        audit(con, "server (S1017)", "closed", r["rno"], dict(road=road, ref=ref))


def _model_by_key(con):
    """S740's model of the returns, by key ('own:<id>'); None when it cannot be read or the scans could not be (never close on an unread
    store)."""
    try:
        m = _SR().s740_model(con)
    except Exception as ex:                                       # noqa: BLE001
        print("S1017 S740 model failed: %r" % (ex,), file=sys.stderr)
        return None
    if not m.get("assets_ok", True):
        return None
    return {x["key"]: x for x in m.get("returns") or []}


def sweep(con, scans=None, force=False):
    """WRITES, compare-and-set, idempotent; commits when it wrote. (1) A signed slip scanned -> its return 'picked' + ONE S740 row. (2) A
    withdrawn return's slip scanned -> noted for him. (3) A picked return's S740 row resolved -> 'closed' with its road (an accepted
    loss resolves once Marg holds the purchase return: the stock stays right, no credit is expected). Once per request unless forced. -> number of rows changed."""
    # (porders' sign-in leaves an empty transaction open on every request -- ensure_schema's INSERT OR IGNORE -- and every module on this
    # connection commits its own writes at once, as part 1 does: the sweep commits only when it wrote)
    if not force:
        try:
            from flask import g, has_request_context             # noqa: PLC0415
            if has_request_context():
                seen = g.__dict__.setdefault("_s1017_swept", set())
                if id(con) in seen:
                    return 0
                seen.add(id(con))
        except Exception:                                         # noqa: BLE001
            pass
    ensure(con)
    ensure_s1017(con)
    if not on(con):
        return 0
    n0 = con.total_changes
    sc = slip_scans() if scans is None else scans
    for s in sc or []:
        r = con.execute("SELECT * FROM preturn WHERE rno=?", (s["rno"],)).fetchone()
        if r is None:
            continue
        if r["status"] == "open" and _lines(con, r["id"]):
            if not r["slip_at"] or not s["at"] or not _after_print(s["at"], r["slip_at"]):
                _note_once(con, r["rno"], "scan_before_print", s)   # a scan older than the print (or of a slip never printed)
                continue
            if not _fits(s.get("names"), _lines(con, r["id"])):
                _note_once(con, r["rno"], "scan_lines_differ", s)   # the number read, its medicines not this return's
                continue
            _pick(con, r, s, "server (S1017 scan)")
        elif r["status"] == "withdrawn" and r["scan_id"] is None:
            cur = con.execute("UPDATE preturn SET scan_id=?, scan_ref=? WHERE id=? AND scan_id IS NULL", (s["id"], s["stamp"], r["id"]))
            if cur.rowcount == 1:
                audit(con, "server (S1017 scan)", "scan_of_withdrawn", r["rno"], dict(scan=s["stamp"]))
    if con.total_changes != n0:
        con.commit()
    picked = con.execute("SELECT * FROM preturn WHERE status='picked' AND own_id IS NOT NULL ORDER BY id").fetchall()
    if picked:
        by = _model_by_key(con)
        if by is not None:
            for r in picked:
                o = con.execute("SELECT withdrawn_at FROM s740_own WHERE id=?", (r["own_id"],)).fetchone()
                if o is None or o[0]:                            # withdrawn on the purchase check
                    _close(con, r, "withdrawn")
                    continue
                x = by.get("own:%d" % int(r["own_id"]))
                if x is None:
                    continue
                mb = x.get("mb") or {}
                if mb.get("bill_no") and str(r["marg_ref"] or "") != str(mb["bill_no"]):
                    con.execute("UPDATE preturn SET marg_ref=? WHERE id=?", (str(mb["bill_no"]), r["id"]))
                if x.get("resolved"):
                    _close(con, r, str(x.get("road") or "credit"), str(x.get("ref") or ""))
    if con.total_changes != n0:
        con.commit()
    return con.total_changes - n0


def _picked_out(con, r, lang, viewer, by, cdays):
    o = _ret_out(con, r, lang)
    x = (by or {}).get("own:%d" % int(r["own_id"])) if r["own_id"] else None
    mb = (x or {}).get("mb") or {}
    age = _age(r["picked_at"])
    if r["loss_at"] and not mb:
        words = "Loss accepted %s — no credit expected; Amir still enters the purchase return in Marg (the goods did go)." % ddmm(r["loss_at"])
    elif x is None:
        words = "Picked up %s." % ddmm(r["picked_at"])
    elif not mb:
        words = "Picked up %s — Amir enters the purchase return in Marg." % ddmm(r["picked_at"])
    elif x.get("stage") == "paper":
        words = "In Marg as purchase return %s (₹%s) — waiting for the dealer's credit note · %d day%s since pickup." % (
            mb.get("bill_no"), rupees(mb.get("size")), age, "" if age == 1 else "s")
    else:
        words = str(x.get("en") or "") or ("In Marg as purchase return %s." % mb.get("bill_no"))
    wait = str(r["wait_until"] or "")
    overdue = bool(age >= cdays and not r["loss_at"] and (not wait or dt.date.today().isoformat() > wait))
    o.update(picked=ddmm(r["picked_at"]), picked_at=r["picked_at"], scan_ref=r["scan_ref"] or "", words=words, age=age, overdue=overdue,
             in_marg=bool(mb), marg_ref=str(mb.get("bill_no") or r["marg_ref"] or ""), asked=ddmm(r["asked_at"]) if r["asked_at"] else "",
             ask_open=bool(r["ask_at"] and not r["asked_at"]), wait=ddmm(wait) if wait else "", loss=ddmm(r["loss_at"]) if r["loss_at"] else "",
             scan_url=("%s/%s/scan" % (SLIP, r["rno"])) if (viewer == "owner" and r["scan_id"]) else "")
    return o


def _ended(r):
    if r["status"] == "withdrawn":
        return "withdrawn %s" % ddmm(r["withdrawn_at"])
    road = ROAD_EN.get(str(r["close_road"] or ""), str(r["close_road"] or "closed"))
    return "closed %s · %s%s" % (ddmm(r["closed_at"]), road, (" " + str(r["credit_ref"])) if r["credit_ref"] and road != "loss accepted" else "")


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

    @bp.route(SLIP + "/<rno>/scan")
    def s1017_scan(rno):                                          # S1017: the signed slip's scan -- the owner only, read only
        u, con, kind, err = _gate()
        if err:
            return err
        if kind != "owner":
            return Response("<p>Only the owner opens the signed slip here.</p>", status=403, mimetype="text/html")
        if not re.match(r"^R-\d{4,6}$", str(rno or "")):
            return Response("<p>No such slip.</p>", status=404, mimetype="text/html")
        try:
            ensure(con)
            r = con.execute("SELECT scan_id FROM preturn WHERE rno=?", (rno,)).fetchone()
            got = None
            if r is not None and r[0] is not None:
                import purchase_app                               # noqa: PLC0415
                got = purchase_app._s446_file_bytes(int(r[0]), ("Stock voucher", "Pharmacy"))
        except Exception as e:                                    # noqa: BLE001
            print("S1017 scan failed: %r" % (e,), file=sys.stderr)
            return Response("<p>The scan is not available just now.</p>", status=503, mimetype="text/html")
        if not got:
            return Response("<p>No scan of this slip yet.</p>", status=404, mimetype="text/html")
        data = got[1]
        mt = ("application/pdf" if data[:4] == b"%PDF" else "image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n"
              else "application/octet-stream")
        return Response(data, mimetype=mt, headers={"Content-Disposition": 'inline; filename="%s.scan"' % rno, "Cache-Control": "no-store",
                                                    "X-Content-Type-Options": "nosniff"})

    @bp.route(P + "/healthz")
    def s1014_healthz():
        return jsonify(ok=True, module="purchase_return", kit=KIT, version=VERSION, kit2=KIT_S1017)

    app.register_blueprint(bp)


# ---------------------------------------------------------------------------------------------- S1053_RETURN_BOX (purchase returns, part 3)
# 01-Dec-2026, Sanjeevni session 589; his "ok" 20:08 IST on boards 5 + 6 of https://claude.ai/artifact/NiDXtGiVqDn8AbxTTwZhLZ (the
# outline approved 30-Nov, D1167). THE RETURN BOX: a line of a return set aside (open, printed or not) or picked up whose purchase return
# Marg does not hold yet (no marg_ref) -- removed lines and withdrawn / closed returns are not in it. Read by three screens: the Expiry
# watch (its chips), Stock check (a shortfall the box explains is never a loss) and the order list (the box is not shelf stock).
# Switch: setting preturn.box = 0 -- the box reads empty everywhere (preturn.on = 0 does the same).
KIT_S1053 = "S1053_RETURN_BOX"


def box_on(con):
    try:
        return on(con) and str(_setting(con, "preturn.box", "1")).strip() != "0"
    except Exception:                                             # noqa: BLE001
        return False


def box_lines(con):
    """READ ONLY. [dict(item, qty, packing, batch, at, rno, supplier, status)] -- every line in the return box, oldest first; [] when the
    tables are not there or the box is switched off. qty is whole packs (strips) as the slip says; at is when the line was set aside."""
    try:
        if not (_has(con, "preturn") and _has(con, "preturn_line")) or not box_on(con):
            return []
        rows = con.execute("SELECT l.item, l.qty, l.packing, l.batch, l.at, p.rno, p.supplier, p.status FROM preturn_line l JOIN preturn p ON p.id=l.rid "
                           "WHERE l.removed_at IS NULL AND p.status IN ('open','picked') AND COALESCE(p.marg_ref,'')='' ORDER BY l.id").fetchall()
    except sqlite3.Error:
        return []
    return [dict(item=str(r[0] or ""), qty=int(r[1] or 0), packing=str(r[2] or ""), batch=str(r[3] or ""), at=str(r[4] or "").replace(" ", "T")[:19],
                 rno=str(r[5] or ""), supplier=str(r[6] or ""), status=str(r[7] or "")) for r in rows if int(r[1] or 0) > 0]


def box_by(con, keyfn):
    """{keyfn(item): [line, ...]} -- the return box keyed the reader's own way (its norm of a Marg name)."""
    out = {}
    for ln in box_lines(con):
        try:
            k = keyfn(ln["item"])
        except Exception:                                         # noqa: BLE001
            continue
        out.setdefault(k, []).append(ln)
    return out


def box_units(ln, pack=None):
    """A box line in units (tablets): whole packs x the record's pack (else the line's own packing)."""
    try:
        pk = int(pack or 0)
    except (TypeError, ValueError):
        pk = 0
    return int(ln["qty"]) * (pk if pk > 0 else pack_of(ln.get("packing")))


def box_words(lines):
    """'R-0007 to Kedar Pharmaceutical, set aside 30-11' (one per return)."""
    seen, out = set(), []
    for ln in lines:
        if ln["rno"] in seen:
            continue
        seen.add(ln["rno"])
        out.append("%s to %s, %s %s" % (ln["rno"], ln["supplier"] or "the dealer", "picked up" if ln["status"] == "picked" else "set aside",
                                        ddmm(ln["at"])))
    return "; ".join(out)
# ---- S1053 end --------------------------------------------------------------------------------------------------------------------------


# ---------------------------------------------------------------------------------------------- S1055_RETURN_ANY_STOCK (purchase returns)
# 01-Dec-2026, Sanjeevni session 589; his "YES" 20:55 IST after his live check of S1053_RETURN_BOX: of the Expiry watch's rows, 4 of 11
# Near expiry and 28 of 50 Dump items have no purchase bill since the system's history began (1-Apr) -- the add was a dead end -- and 4 of
# the 7 near batches are on no bill, so the slip would have printed the bill's batch, not the one going back. Two more kinds of add, on
# the same door (do=add) and into the same open-return-per-dealer:
#   * shelf_batch (+ shelf_expiry, bill_batch, sup): the line carries the SHELF's batch and expiry; the dealer and rate come from that
#     dealer's bill of this item (bill_batch), as before -- the bill stays the slip's reference.
#   * nobill (+ sup from ALL dealers, packing, shelf_batch/shelf_expiry when known): the dealer he picks; no rate, no value (NULL): the slip
#     and every list print a dash, and Amir's Marg purchase return sets the money (S740 claims it by the item and quantity).
# Every other action, and the plain add, exactly as before.
KIT_S1055 = "S1055_RETURN_ANY_STOCK"
MSG.setdefault("no_dealer", ("Pick the dealer from the list.", "सूची से डीलर चुनिए।"))
_act_before_s1055 = act
_ret_out_before_s1055 = _ret_out
_slip_html_before_s1055 = slip_html


def dealers(con):
    """[dict(sup, supplier)] -- every dealer on a purchase bill, by name; [] when there are no bills."""
    try:
        sups = [r[0] for r in con.execute("SELECT DISTINCT supplier_norm FROM purchase_bill WHERE COALESCE(supplier_norm,'')<>''")]
    except sqlite3.Error:
        return []
    out = [dict(sup=s, supplier=_supplier_name(con, s)) for s in sups]
    return sorted(out, key=lambda d: d["supplier"].upper())


def _s1055_txt(v, n):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


@_rowed
def _s1055_add(con, kind, who, b, lang):
    ensure(con)
    if not on(con):
        return _msg("off", lang, 409)
    if kind not in ("owner", "sender"):
        return _msg("view_only", lang, 403)
    item = _s1055_txt(b.get("item"), 80)
    try:
        qty = int(b.get("qty"))
    except (TypeError, ValueError):
        qty = 0
    reason = str(b.get("reason") or "")
    sup = str(b.get("sup") or "").strip()
    if not item:
        return _msg("no_item", lang, 400)
    if not (1 <= qty <= MAX_QTY):
        return _msg("bad_qty", lang, 400)
    if reason not in R_EN:
        return _msg("bad_reason", lang, 400)
    shelf_b = _s1055_txt(b.get("shelf_batch"), 30).upper()
    shelf_e = _s1055_txt(b.get("shelf_expiry"), 10)
    if b.get("nobill"):
        dl = {d["sup"]: d for d in dealers(con)}
        if sup not in dl:
            return _msg("no_dealer", lang, 400)
        supplier, packing, rate, val, sbill, sdate = dl[sup]["supplier"], _s1055_txt(b.get("packing"), 20), None, None, "", ""
        batch, expiry, kind_ = shelf_b, shelf_e, "nobill"
    else:
        bb = _s1055_txt(b.get("bill_batch"), 30).upper()
        bt = next((x for x in batches(con, item) if x["sup"] == sup and x["batch"].upper() == bb), None)
        if bt is None:
            return _msg("no_batch", lang, 400)
        supplier, packing, rate = bt["supplier"], bt["packing"], int(bt["rate_p"])
        val, sbill, sdate = rate * qty, bt["bill_no"], bt["bill_date"]
        batch, expiry, kind_ = (shelf_b or bt["batch"]), (shelf_e or bt["expiry"]), "shelf"
    for attempt in (0, 1):                                       # as part 1's add (F-1843 a): a print in the same moment never takes this line
        t = now_iso()
        rid = _open_for(con, sup)
        if rid is None:
            try:
                cur = con.execute("INSERT INTO preturn (sup, supplier, status, created_by, created_at) VALUES (?,?,?,?,?)",
                                  (sup, supplier, "open", who, t))
                rid = cur.lastrowid
                con.execute("UPDATE preturn SET rno=? WHERE id=?", (_rno(con, rid), rid))
            except sqlite3.IntegrityError:
                con.rollback()
                rid = _open_for(con, sup)
                if rid is None:
                    raise
        cur = con.execute("INSERT INTO preturn_line (rid, item, packing, batch, expiry, qty, unit, rate_p, value_p, reason, src_bill, src_date, by, at) "
                          "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (rid, item, packing, batch, expiry, qty, unit_word(packing, "en"), rate, val, reason, sbill, sdate, who, t))
        st = con.execute("SELECT status, slip_at FROM preturn WHERE id=?", (rid,)).fetchone()
        if st is not None and st[0] == "open" and not st[1]:
            break
        con.rollback()
        if attempt:
            return _msg("printed", lang, 409)
    audit(con, who, "add", _rno(con, rid), dict(line=cur.lastrowid, item=item, batch=batch, qty=qty, reason=reason, value_p=val, kind=kind_,
                                                bill_batch=(None if kind_ == "nobill" else b.get("bill_batch")), kit=KIT_S1055))
    con.commit()
    return dict(ok=True, rno=_rno(con, rid), line=cur.lastrowid, supplier=supplier), 200


def act(con, kind, who, b, lang="en"):                                # noqa: F811 -- S1055: the shelf's batch, or no bill at all
    if str((b or {}).get("do") or "") == "add" and ((b or {}).get("nobill") or (b or {}).get("shelf_batch") is not None):
        return _s1055_add(con, kind, who, b, lang)
    return _act_before_s1055(con, kind, who, b, lang)


def _ret_out(con, r, lang):                                           # noqa: F811 -- S1055: a line with no rate shows a dash
    o = _ret_out_before_s1055(con, r, lang)
    try:
        nr = {int(x[0]) for x in con.execute("SELECT id FROM preturn_line WHERE rid=? AND removed_at IS NULL AND rate_p IS NULL", (r["id"],))}
    except sqlite3.Error:
        nr = set()
    if nr:
        for ln in o.get("lines") or []:
            if int(ln["id"]) in nr:
                ln.update(rate="—", value="—", unpriced=True)
        o["unpriced"] = len(nr)
        o["value"] = (o["value"] + " + —") if o.get("value_p") else "—"
    return o


def slip_html(con, rno, who="", auto_print=False):                    # noqa: F811 -- S1055: the slip's dash for a line with no rate
    h = _slip_html_before_s1055(con, rno, who, auto_print)
    if not h:
        return h
    try:
        r = con.execute("SELECT id FROM preturn WHERE rno=?", (rno,)).fetchone()
        rows = con.execute("SELECT rate_p, value_p FROM preturn_line WHERE rid=? AND removed_at IS NULL", (r[0],)).fetchall() if r else []
        if any(x[0] is None for x in rows):
            vp = sum(int(x[1] or 0) for x in rows)
            h = h.replace("<td class=n>—</td><td class=n>0.00</td>", "<td class=n>—</td><td class=n>—</td>")
            old = "Total at purchase rate</td><td class=n style='font-weight:bold'>%s</td>" % rs2(vp)
            new = ("Total at purchase rate (lines with a rate)</td><td class=n style='font-weight:bold'>%s + —</td>" % rs2(vp)) if vp else \
                  "Total at purchase rate</td><td class=n style='font-weight:bold'>—</td>"
            h = h.replace(old, new, 1)
    except Exception:                                                # noqa: BLE001 -- the slip as part 1 drew it
        pass
    return h
# ---- S1055 end --------------------------------------------------------------------------------------------------------------------------
