#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
amir_visit.py -- kit S1048_AMIR_VISIT_REPORT (01-Dec-2026, Sanjeevni session 585).

THE OWNER, 01-Dec-2026 14:55-15:19 IST: "amir has left work unfinished today ... a way when he comes and what work done and left, in brief,
to keep me updated" -- for him only.  The mockups he approved (v4, 15:16): one WhatsApp to his own number, 15 minutes after Amir taps Band
(or 3 hours after his punch if he never taps it, headed "Band not tapped"); Done; Left, numbered, each item named in full with its report
and period, its dealer and bill, and the date it first appeared; then his last 7 visits.  15:18-15:19: no console card; the same report
also as a notification from our own server (owner_notice's road: the clinic app, else ntfy), whose tap opens the report page.

WHERE THE WORDS COME FROM -- Amir's own card, read through amir_day.state() (owner=True): every open item is the same row he sees, put into
English here.  Nothing of his card is changed.  "Done" = what the day's taps and the server's receipts record, plus the items that were on his
list when the visit began (a snapshot at the first five-minute tick after his first tap) and are gone at report time.

STORE: table amir_visit (one row per day).  The WhatsApp: one supplier_msg row of kind 'amir_visit' (the reception phone's road; UNIQUE per
day); the number = setting amir_visit.wa_to, else the owner's own test number (supplier_msg.test_to).  The notification: owner_notice key
amir_visit:<day> (owner_notice's tick delivers and retries it).  Switch: setting amir_visit.on ('on' / 'off').
Read by: owner_notice.collect (S1048 block) every five minutes; amir_day's page /finance/amir/visit (S1048 block), the owner only.
"""
import datetime as dt
import json
import re
import sqlite3

KIT = "S1048_AMIR_VISIT_REPORT"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PAGE = "/finance/amir/visit"
SITE = "https://followup.dr-manoj.in"
SETTINGS = (
    ("amir_visit.on", "on", "S1048: the owner's report of each Amir visit (WhatsApp + notification); 'off' stops it"),
    ("amir_visit.wa_to", "", "S1048: the WhatsApp number the visit report goes to; empty = the owner's own test number (supplier_msg.test_to)"),
    ("amir_visit.after_band_min", "15", "S1048: minutes after Amir taps Band that the report goes"),
    ("amir_visit.no_band_min", "180", "S1048: minutes after his punch that the report goes when he never taps Band"),
    ("amir_visit.owners", "manoj", "S1048: the logins that may open the visit report page (comma-separated)"),
)
SCHEMA = ("CREATE TABLE IF NOT EXISTS amir_visit (day TEXT PRIMARY KEY, start_at TEXT, snap_at TEXT, start_json TEXT, due_at TEXT, "
          "sent_at TEXT, band TEXT, left_n INTEGER, report_json TEXT, wa_msg_id INTEGER, title TEXT, body TEXT)")
UNITS = (("patte", "strips"), ("patta", "strip"), ("goli", "tabs"), ("nag", "pcs"))
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
DOW = "Mon Tue Wed Thu Fri Sat Sun".split()


# ------------------------------------------------------------------ small helpers
def now_ist():
    return dt.datetime.now(IST).replace(microsecond=0)


def stamp(t):
    return t.strftime("%Y-%m-%d %H:%M:%S")


def norm(s):
    """Any stored time -> 'YYYY-MM-DD HH:MM:SS' (a 'T' or a zone dropped); '' when none."""
    s = str(s or "").strip().replace("T", " ")
    m = re.match(r"^(\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2})(:\d{2})?)?", s)
    if not m:
        return ""
    return "%s %s%s" % (m.group(1), m.group(2) or "00:00", m.group(3) or ":00")


def hhmm(s):
    t = norm(s)
    return t[11:16] if t else ""


def ddmon(s):
    t = norm(s)
    if not t:
        return ""
    return "%s-%s" % (t[8:10], MON[int(t[5:7]) - 1])


def dowdd(day):
    d = dt.date.fromisoformat(str(day)[:10])
    return "%s %02d-%s" % (DOW[d.weekday()], d.day, MON[d.month - 1])


def dmy(day):
    d = str(day or "")[:10]
    return "%s-%s-%s" % (d[8:10], d[5:7], d[:4]) if re.match(r"^\d{4}-\d{2}-\d{2}$", d) else d


def rs(p):
    try:
        v = int(p) / 100.0
    except (TypeError, ValueError):
        return ""
    s = "{:,.2f}".format(v)
    return s[:-3] if s.endswith(".00") else s


def units(s):
    s = str(s or "")
    for a, b in UNITS:
        s = re.sub(r"\b%s\b" % a, b, s)
    return s


def strip_tags(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(h or "")).replace("&middot;", "·").replace("&mdash;", "—")
                  .replace("&nbsp;", " ").replace("&amp;", "&").replace("&#8377;", "₹")).strip()


def setting(con, key):
    default = next((d for k, d, _n in SETTINGS if k == key), "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        return default
    return default if r is None or r[0] is None else str(r[0])


def _int(con, key, default):
    try:
        return int(str(setting(con, key)).strip())
    except ValueError:
        return default


def ensure(con):
    con.execute(SCHEMA)
    for k, v, note in SETTINGS:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, note))


def _table(con, name):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None
    except sqlite3.Error:
        return False


def owners(con):
    return [x.strip().lower() for x in setting(con, "amir_visit.owners").split(",") if x.strip()]


# ------------------------------------------------------------------ one visit's times, from amir_step_log
def visit_times(con, day):
    """{start, punch_note, last, band} for a day -- band = the newest step-7 'close' row not replaced by a later 'reopen'."""
    out = dict(start="", punch="", last="", band="")
    if not _table(con, "amir_step_log"):
        return out
    rows = [dict(r) for r in con.execute("SELECT id, step, done_at, note, replaces FROM amir_step_log WHERE day=? ORDER BY done_at, id", (day,))]
    if not rows:
        r = con.execute("SELECT opened_at FROM amir_day WHERE day=?", (day,)).fetchone() if _table(con, "amir_day") else None
        out["start"] = norm(r[0]) if r and r[0] else ""
        return out
    p = [r for r in rows if int(r["step"]) == 1]
    out["start"] = norm((p[0] if p else rows[0])["done_at"])
    out["punch"] = str(p[0].get("note") or "") if p else ""
    out["last"] = norm(rows[-1]["done_at"])
    s7 = [r for r in rows if int(r["step"]) == 7]
    if s7 and str(s7[-1].get("note") or "") == "close":
        out["band"] = norm(s7[-1]["done_at"])
    return out


# ------------------------------------------------------------------ his open list, in English
def _since(at, day):
    t = norm(at)
    return t[:10] if t and t[:10] < str(day)[:10] else ""


def _item(items, key, text, since="", n=1):
    items.append(dict(key=key, text=text, since=since or "", n=int(n or 1)))


def _job_items(S, day, items):
    groups = {}
    for j in (getattr(S, "jobs", None) or {}).get("jobs") or []:
        key = str(j.get("key") or j.get("id"))
        m = re.match(r"^(S\d+:wo:\d{4}-\d{2}-\d{2}:\d+):", key)
        g = m.group(1) if m else key
        groups.setdefault(g, []).append(j)
    for g, js in groups.items():
        first = sorted(norm(j.get("show_from")) for j in js)[0] if js else ""
        hi = " ".join(str(j.get("text_hi") or "") for j in js)
        kind = "stock issue" if "STOCK ISSUE" in hi else ("stock receive" if "STOCK RECEIVE" in hi else "")
        if len(js) > 1 or re.search(r":wo:", g):
            m = re.search(r":wo:(\d{4}-\d{2}-\d{2})", g)
            names = ", ".join(str(j.get("subject") or "") for j in js[:3]) + (", …" if len(js) > 3 else "")
            _item(items, "job:" + g, "%s voucher of %s: %d medicine%s (%s)" % ((kind or "Marg").capitalize(), ddmon(m.group(1)) if m else ddmon(first),
                                                                         len(js), "" if len(js) == 1 else "s", names), _since(first, day), len(js))
            continue
        j = js[0]
        t = str(j.get("text_hi") or "")
        qty = units(t.split(":", 1)[1].strip()) if ":" in t else ""
        if kind:
            _item(items, "job:" + g, "%s: %s %s" % (j.get("subject") or "", kind, qty), _since(first, day))
        elif str(j.get("kind")) == "vendor_bill":
            _item(items, "job:" + g, "Bill of %s to enter in Marg" % (j.get("subject") or ""), _since(first, day))
        else:
            _item(items, "job:" + g, "%s%s" % (j.get("subject") or "One-time Marg job", (": " + t) if t and not j.get("subject") else ""), _since(first, day))


def _first_open_fix(con):
    try:
        r = con.execute("SELECT MIN(judged_at) FROM stock_batch_fix WHERE status IN ('open','receive_only','issue_only')").fetchone()
        return norm(r[0]) if r and r[0] else ""
    except sqlite3.Error:
        return ""


def open_items(con, day, S=None):
    """[{key, text, since, n}] -- what Amir's card holds open for him now, in English."""
    if S is None:
        import amir_day as AD                                     # noqa: PLC0415
        S = AD.state(con, day, "amir", owner=True)
    items = []
    first = "%s-01" % str(day)[:7]
    seen_exp = set()
    for e in getattr(S, "exports", None) or []:
        if e.get("have"):
            continue
        seen_exp.add(e.get("kind"))
        why = e.get("reason_en") or "not received"
        _item(items, "exp:%s" % e.get("kind"), "%s, %s to %s (%s)" % (e.get("label"), dmy(first), dmy(day), why))
    if getattr(S, "reexport_due", False):
        _item(items, "reexport", "Purchase reports %s to %s to export again — a bill was entered after the export" % (dmy(first), dmy(day)),
              _since(getattr(S, "reexport_since", None), day))
    for a in getattr(S, "s864", None) or []:
        for k, label in a.get("kinds") or []:
            if ((a.get("got") or {}).get(k) or {}).get("state") == "ok":
                continue
            _item(items, "month:%s:%s" % (a.get("month"), k), "%s, %s to %s (last month's, still not in)" % (label, dmy(a.get("first")), dmy(a.get("last"))))
    bs = getattr(S, "batchstock", None) or {}
    if bs.get("state") in ("none", "bad", "wait"):
        try:
            import amir_day as AD                                 # noqa: PLC0415
            shown = bool(AD._s690_batchstock_card(S))
        except Exception:                                         # noqa: BLE001
            shown = False
        if shown:
            _item(items, "batchstock", "Batch Stock, whole store, as on today (%s)" % {"none": "not taken", "bad": "not the whole store — to save again",
                                                                                     "wait": "still being read"}[bs["state"]])
    for g in getattr(S, "gate_open", None) or []:
        if g[0] == 2:
            _item(items, "gate2", "Tap 'all purchase bills entered' on step 2")
        elif g[0] == 5:
            _item(items, "gate5", "Purchase bills still to tap on step 5: %s" % re.sub(r"\D.*", "", g[2]) if re.match(r"^\d", g[2]) else g[2])
        elif g[0] == 6:
            _item(items, "gate6", "Tap 'today's item corrections done' on step 6")
    for r in getattr(S, "card", None) or []:
        kind, html, en, his = r[0], r[1], r[2], r[3]
        if kind == "stage":
            if his:
                sw = getattr(S, "sw", None) or {}
                _item(items, "stage", "Stock-count correction vouchers: %s" % (sw.get("owner_en") or strip_tags(html)))
        elif kind == "sunday":
            _item(items, "sunday", "Pick the Sunday for the full stock count (Stock check page)")
        elif kind == "fixes":
            n = int((getattr(S, "watch", None) or {}).get("fixes") or 0)
            _item(items, "fixes", "Stock correction%s on the Stock check page: %d" % ("" if n == 1 else "s", n), n=n)
        elif kind == "scans":
            sc = getattr(S, "scans", None) or []
            names = ", ".join("%s bill %s" % (x.get("supplier") or x.get("vendor") or "", x.get("bill_no") or "") for x in sc[:3] if isinstance(x, dict))
            _item(items, "scans", "Scanned purchase bills not yet in Marg: %d%s" % (len(sc), (" (%s%s)" % (names, ", …" if len(sc) > 3 else "")) if names else ""), n=len(sc))
        elif kind == "rates":
            rt = getattr(S, "rates", None) or []
            _item(items, "rates", "Selling rates to put in Marg: %d (%s)" % (len(rt), ", ".join(str(x.get("item") or "") for x in rt[:3]) + (", …" if len(rt) > 3 else "")), n=len(rt))
        elif kind == "expired":
            names = re.findall(r"<li>([^<&]+?)\s*&middot;", html)
            _item(items, "expired", "Expired batches to write off in Marg or return to the stockist: %d (%s)" % (len(names), ", ".join(names[:4])), n=len(names) or 1)
        elif kind == "batchfix":
            vs = re.findall(r"Voucher \d+ (?:&mdash;|—) (STOCK RECEIVE|STOCK ISSUE)", html)
            if vs:
                nr, ni = vs.count("STOCK RECEIVE"), vs.count("STOCK ISSUE")
                _item(items, "batchfix", "%d batch-fix voucher%s in Marg (%d stock receive, %d stock issue)" % (len(vs), "" if len(vs) == 1 else "s", nr, ni),
                      _since(_first_open_fix(con), day), len(vs))
            elif his or en:
                _item(items, "batchfix", "Batch-fix vouchers: %s" % en, _since(_first_open_fix(con), day))
        elif kind in ("jobs", "packs", "s738ok", "s740", "stage_done"):
            continue
        elif his and en and kind not in ("s855", "s864", "s1007", "s750", "s849"):
            _item(items, "card:%s" % kind, en[:1].upper() + en[1:])
    _job_items(S, day, items)
    for r in getattr(S, "s740", None) or []:
        sl = r.get("slip") or None
        if sl:
            lines = ", ".join("%s %s %s" % (l.get("item"), l.get("qty"), units(l.get("unit") or "")) for l in (sl.get("lines") or [])[:3])
            _item(items, "ret:%s" % r.get("key"), "Purchase return to %s, slip %s: %s (₹%s) — make the purchase return in Marg"
                  % (r.get("supplier"), sl.get("rno"), lines, rs(r.get("amount_p"))), _since(sl.get("picked") or r.get("opened"), day))
        elif str(r.get("stage") or "") != "waiting":
            _item(items, "ret:%s" % r.get("key"), "%s: %s" % (r.get("supplier") or r.get("sup") or "", r.get("en") or r.get("whose") or "return"),
                  _since(r.get("opened"), day))
    for x in getattr(S, "s1007", None) or []:
        if x.get("kind") == "export_ask" or (x.get("whose") and x.get("whose") != "amir"):
            continue                                              # the month's export ask rides on each bill's line; the owner's own answers are not Amir's
        k = x.get("kind")
        head = "%s bill %s of %s" % (x.get("supplier") or "", x.get("bill_no") or "", x.get("date") or "")
        m = str(x.get("month") or "")
        per = "%s to %s" % (dmy(m + "-01"), dmy(_last_day(m))) if re.match(r"^\d{4}-\d{2}$", m) else ""
        if k == "amount":
            what = "Marg has ₹%s, paper bill ₹%s" % (x.get("amount") or "?", x.get("paper") or "?")
        elif k == "date":
            what = "the paper bill's date is %s" % (x.get("paper") or "?")
        elif k == "bill_no":
            what = "the paper bill's number is %s" % (x.get("paper") or "?")
        elif k == "dealer":
            what = "the paper bill's dealer is %s" % (x.get("paper") or "?")
        elif k == "extra":
            what = "on paper, not in Marg"
        else:
            what = str(x.get("kind_en") or k or "differs")
        _item(items, "bws:%s:%s:%s" % (x.get("id"), k, x.get("bill_no")),
              "%s: %s — correct Marg, then export the Bill-wise purchase report %s" % (head, what, per), "")
    if getattr(S, "s750", None):
        _item(items, "s750", "Accepted bills to enter in Marg: %d" % len(S.s750), n=len(S.s750))
    if getattr(S, "s849", None):
        _item(items, "s849", "Questions from reception to answer: %d" % len(S.s849), n=len(S.s849))
    if (getattr(S, "salt", None) or {}).get("pending"):
        _item(items, "salt", "SALT WISE ITEM LIST not received")
    out, keys = [], set()
    for it in items:
        if it["key"] not in keys:
            keys.add(it["key"])
            out.append(it)
    return out


def _last_day(m):
    try:
        y, mo = int(m[:4]), int(m[5:7])
        return (dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
    except (ValueError, TypeError):
        return ""


# ------------------------------------------------------------------ what he did
REPORT_NAME = {"BILLWISE": "Bill-wise purchase report", "ITEMWISE": "Item-detail purchase report"}


def done_items(con, day, start, now_items, S=None):
    out = []
    tl = []
    if _table(con, "amir_step_log"):
        tl = [dict(r) for r in con.execute("SELECT step, done_at, note FROM amir_step_log WHERE day=? ORDER BY done_at, id", (day,))]
    s2 = [r for r in tl if int(r["step"]) == 2]
    if s2:
        out.append("Marked all purchase bills entered in Marg at %s" % hhmm(s2[-1]["done_at"]))
    try:
        import amir_day as AD                                     # noqa: PLC0415
        if S is None:
            S = AD.state(con, day, "amir", owner=True)
        v = AD._visit_summary(con, S)
        if (v.get("bills") or {}).get("tapped"):
            out.append("Purchase bills checked one by one on step 5: %d (%s)" % (v["bills"]["tapped"], v["bills"].get("line") or ""))
        for r in (v.get("reports") or {}).get("rows") or []:
            out.append("%s received at %s (%s%s)" % (REPORT_NAME.get(r.get("type"), r.get("type")), r.get("at"), r.get("period"),
                                                     (", %s bills" % r["rows"]) if r.get("rows") is not None and r.get("type") == "BILLWISE" else ""))
        if (v.get("salts") or {}).get("ticked"):
            out.append("Salt tasks ticked: %d" % v["salts"]["ticked"])
        if (v.get("claims") or {}).get("n"):
            out.append("Claims raised for Darpan: %d, worth ₹%s" % (v["claims"]["n"], v["claims"].get("amount") or ""))
    except Exception:                                             # noqa: BLE001 -- the rest of the report still stands
        pass
    s6 = [r for r in tl if int(r["step"]) == 6]
    if s6:
        out.append("Marked today's item corrections done at %s" % hhmm(s6[-1]["done_at"]))
    now = {i["key"]: i for i in now_items}
    for i in start or []:
        k = i.get("key", "")
        if k.startswith(("exp:", "gate", "month:", "batchstock", "reexport")):
            continue                                              # said above by the receipts and taps
        if k not in now:
            out.append("Cleared: " + i.get("text", ""))
        elif int(now[k].get("n") or 1) < int(i.get("n") or 1):
            out.append("Part done: %s — %d of %d left" % (i.get("text", ""), int(now[k]["n"]), int(i["n"])))
    return out


# ------------------------------------------------------------------ the report
def history(con, day, n=7):
    out = []
    if not _table(con, "amir_step_log"):
        return out
    days = [r[0] for r in con.execute("SELECT DISTINCT day FROM amir_step_log WHERE day<? ORDER BY day DESC LIMIT ?", (day, int(n)))]
    for d in days:
        t = visit_times(con, d)
        r = con.execute("SELECT left_n FROM amir_visit WHERE day=?", (d,)).fetchone() if _table(con, "amir_visit") else None
        left = ("all done" if int(r[0]) == 0 else "%d left" % int(r[0])) if r and r[0] is not None else ""
        if t["band"]:
            span = "%s–%s" % (hhmm(t["start"]), hhmm(t["band"]))
        else:
            span = "%s, Band not tapped (last tap %s)" % (hhmm(t["start"]), hhmm(t["last"])) if t["last"] and t["last"] != t["start"] else "%s, Band not tapped" % hhmm(t["start"])
        out.append("%s, %s%s" % (dowdd(d), span, (" — " + left) if left else ""))
    return out


def build(con, day, start=None, S=None):
    """-> report dict for the day, read now."""
    import amir_day as AD                                         # noqa: PLC0415
    if S is None:
        S = AD.state(con, day, "amir", owner=True)
    t = visit_times(con, day)
    left = open_items(con, day, S)
    done = done_items(con, day, start, left, S)
    return dict(day=day, start=t["start"], band=t["band"], last=t["last"], punch=t["punch"], done=done, left=left,
                history=history(con, day), made_at=stamp(now_ist()))


def left_line(i):
    return i["text"] + ((" (since %s)" % ddmon(i["since"])) if i.get("since") else "")


def wa_text(rep):
    head = "Amir — %s, %s to %s" % (dowdd(rep["day"]), hhmm(rep["start"]) or "?",
                                   ("%s (Band tapped)" % hhmm(rep["band"])) if rep["band"] else ("%s (Band not tapped)" % (hhmm(rep["last"]) or "?")))
    parts = [head, "", "Done"]
    parts += (["· " + x for x in rep["done"]] or ["· nothing recorded"])
    parts += ["", ("Left (%d)" % len(rep["left"])) if rep["left"] else "Left: nothing — all done"]
    parts += ["%d. %s" % (n + 1, left_line(i)) for n, i in enumerate(rep["left"])]
    if rep["history"]:
        parts += ["", "Last %d visits" % len(rep["history"])] + ["· " + h for h in rep["history"]]
    parts += ["", "%s%s?d=%s" % (SITE, PAGE, rep["day"])]
    return "\n".join(parts)


def push_title(rep):
    return "Amir's visit %s: %s" % (ddmon(rep["day"]), ("%d left" % len(rep["left"])) if rep["left"] else "all done") + ("" if rep["band"] else " · Band not tapped")


def push_body(rep):
    lines = ["Came %s · %s" % (hhmm(rep["start"]) or "?", ("Band %s" % hhmm(rep["band"])) if rep["band"] else "Band not tapped")]
    lines += ["%d. %s" % (n + 1, i["text"]) for n, i in enumerate(rep["left"][:4])]
    if len(rep["left"]) > 4:
        lines.append("… and %d more" % (len(rep["left"]) - 4))
    lines.append("Tap for the full report")
    return "\n".join(lines)


def _wa_to(con):
    v = re.sub(r"\D", "", setting(con, "amir_visit.wa_to"))
    if not v:
        try:
            r = con.execute("SELECT value FROM setting WHERE key='supplier_msg.test_to'").fetchone()
            v = re.sub(r"\D", "", str(r[0] or "")) if r else ""
        except sqlite3.Error:
            v = ""
    return v


def _queue_wa(con, day, body):
    """One supplier_msg row (kind 'amir_visit', UNIQUE per day).  -> its id, or None (no number)."""
    to = _wa_to(con)
    con.execute("INSERT OR IGNORE INTO supplier_msg (month, vendor_norm, vendor, kind, ref, to_number, body, status, queued_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)", (day, "AMIRVISIT", "Amir visit report", "amir_visit", 0, to or None, body,
                                                 "queued" if to else "skipped", now_ist().isoformat()))
    r = con.execute("SELECT id FROM supplier_msg WHERE month=? AND vendor_norm='AMIRVISIT' AND kind='amir_visit' AND ref=0", (day,)).fetchone()
    return int(r[0]) if r else None


def _msg(day, title, body):
    return dict(key="amir_visit:%s" % day, kind="amir_visit", title=title, body=body)


def tick(con, now=None):
    """owner_notice's five-minute pass calls this.  Snapshots the list at a visit's start; sends once when due.  -> [owner_notice message]."""
    now = now or now_ist()
    ensure(con)
    con.commit()
    if setting(con, "amir_visit.on").strip().lower() != "on":
        return []
    out = []
    today = now.date().isoformat()
    for day in ((now.date() - dt.timedelta(days=1)).isoformat(), today):
        row = con.execute("SELECT * FROM amir_visit WHERE day=?", (day,)).fetchone()
        row = dict(zip([c[0] for c in con.execute("SELECT * FROM amir_visit LIMIT 0").description], tuple(row))) if row is not None else None
        if row and row.get("sent_at"):
            out.append(_msg(day, row["title"], row["body"]))      # owner_notice keeps one row per key: said once, retried until delivered
            continue
        t = visit_times(con, day)
        if not t["start"]:
            continue
        S = None
        if row is None:
            if day != today:
                continue                                          # a day that passed unseen (the tick was off): never a late snapshot
            import amir_day as AD                                 # noqa: PLC0415
            S = AD.state(con, day, "amir", owner=True)
            items = open_items(con, day, S)
            con.execute("INSERT OR IGNORE INTO amir_visit (day, start_at, snap_at, start_json) VALUES (?,?,?,?)",
                        (day, t["start"], stamp(now), json.dumps(items, ensure_ascii=False)))
            con.commit()
            row = dict(start_json=json.dumps(items, ensure_ascii=False))
        if t["band"]:
            due = dt.datetime.strptime(t["band"], "%Y-%m-%d %H:%M:%S") + dt.timedelta(minutes=_int(con, "amir_visit.after_band_min", 15))
        else:
            due = dt.datetime.strptime(t["start"], "%Y-%m-%d %H:%M:%S") + dt.timedelta(minutes=_int(con, "amir_visit.no_band_min", 180))
        con.execute("UPDATE amir_visit SET due_at=? WHERE day=?", (stamp(due), day))
        con.commit()
        if now.replace(tzinfo=None) < due:
            continue
        try:
            start = json.loads(row.get("start_json") or "[]")
        except ValueError:
            start = []
        rep = build(con, day, start, S)
        body = wa_text(rep)
        title, pbody = push_title(rep), push_body(rep)
        mid = _queue_wa(con, day, body)
        con.execute("UPDATE amir_visit SET sent_at=?, band=?, left_n=?, report_json=?, wa_msg_id=?, title=?, body=? WHERE day=?",
                    (stamp(now), rep["band"] or "", len(rep["left"]), json.dumps(rep, ensure_ascii=False), mid, title, pbody, day))
        con.commit()
        out.append(_msg(day, title, pbody))
    return out


# ------------------------------------------------------------------ the owner's page
def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def page_html(con, day):
    """The full report: the stored one when sent, else read now (a preview, said so)."""
    ensure(con)
    con.commit()
    r = con.execute("SELECT report_json, sent_at FROM amir_visit WHERE day=?", (day,)).fetchone()
    if r and r[0]:
        rep, note = json.loads(r[0]), "Sent %s" % hhmm(r[1])
    else:
        t = visit_times(con, day)
        if not t["start"]:
            return "<div class=card><p class=big>No visit by Amir on %s.</p></div>" % _esc(dmy(day))
        r2 = con.execute("SELECT start_json FROM amir_visit WHERE day=?", (day,)).fetchone()
        rep = build(con, day, json.loads(r2[0]) if r2 and r2[0] else [])
        note = "Not sent yet — as it stands now"
    head = "Amir — %s, %s to %s" % (dowdd(rep["day"]), hhmm(rep["start"]) or "?",
                                   ("%s (Band tapped)" % hhmm(rep["band"])) if rep["band"] else ("%s (Band not tapped)" % (hhmm(rep["last"]) or "?")))
    done = "".join("<li>%s</li>" % _esc(x) for x in rep["done"]) or "<li>nothing recorded</li>"
    left = "".join("<li>%s</li>" % _esc(left_line(i)) for i in rep["left"])
    hist = "".join("<li>%s</li>" % _esc(h) for h in rep["history"])
    return ("<div class=card><h2>%s</h2><p class=sub>%s</p>"
            "<h3>Done</h3><ul>%s</ul>"
            "<h3>%s</h3>%s"
            "%s</div>"
            % (_esc(head), _esc(note), done,
               ("Left (%d)" % len(rep["left"])) if rep["left"] else "Left: nothing — all done", ("<ol>%s</ol>" % left) if left else "",
               ("<h3>Last %d visits</h3><ul>%s</ul>" % (len(rep["history"]), hist)) if hist else ""))
