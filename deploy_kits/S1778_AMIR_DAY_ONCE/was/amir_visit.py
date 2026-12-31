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
import sys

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
    try:                                                          # S1758: his page is one job at a time -- the report names the same jobs
        import amir_day as AD1758                                 # noqa: PLC0415
        P = AD1758._s1758()
        if P is not None:
            P.ensure(con)
            for key, text in P.visit_items(con, day, S):
                _item(items, key, text)
            return items
    except Exception as e:                                        # noqa: BLE001 -- the older list below still stands
        print("amir_visit S1758: %s" % str(e)[:200], file=sys.stderr)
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


# ---- S1234 (12-Dec-2026, Sanjeevni session 670, kit S1234_AMIR_MESSAGES) ----------------------------------------------------------------
#  THE OWNER, 11-Dec 10:25 (board item 'amir work message ... format better, send me whatsapp also from reception mobile, also need to send
#  him a similar message; amir and i -- whatsapp messages when 5 or more purchase bills get accumulated for marg entry') and his OK 17:33
#  12-Dec on mock-up v4 (https://claude.ai/artifact/TKAJ215oH4TyL4qEQWETTK). Rebinds, each keeping its predecessor:
#   * open_items  -- the Batch Stock export is no longer an open item (largely not required, his word 17:19); every item carries a section
#                    (sec) and Amir's Hinglish words (hi); a one-time job says WHAT and WHERE (the order's bill not in Marg, the bill's
#                    difference the doctor found) instead of its bare subject.
#   * build       -- + rep['done_hi'] (Amir's words for what was done) and rep['trend'] (the last visits in one line).
#   * wa_text     -- his report: Done in short lines; Left oldest first with its age; the trend line; the link.
#   * tick        -- after his report goes: the same day's copy to Amir (Hinglish, the shop's name on top, every pending work by section),
#                    and, from 10:00, once a day while 5 or more scanned purchase bills wait for Marg entry, one alert to him and to Amir.
#  Amir's number: setting amir_visit.amir_to (set once through the owner's door below; never printed). His own number: as S1048 (amir_visit.wa_to,
#  else supplier_msg.test_to). The messages ride the reception phone's road as kind 'amir_visit' (never on the staff's stuck list, S1048).
#  Switches: amir_visit.amir_copy ('on'), amir_visit.bills_alert ('on'), amir_visit.bills_min (5), amir_visit.bills_from ('10:00').
KIT_S1234 = "S1234_AMIR_MESSAGES"
SHOP = "Sanjeevni Medicos, Rampur Garden, Bareilly"
SETTINGS = SETTINGS + (
    ("amir_visit.amir_to", "", "S1234: Amir's WhatsApp number for his own copy and the bills alert (set through the owner's door; never printed)"),
    ("amir_visit.amir_copy", "on", "S1234: Amir's own copy of the visit report ('on' / 'off')"),
    ("amir_visit.bills_alert", "on", "S1234: the alert when scanned purchase bills wait for Marg entry ('on' / 'off')"),
    ("amir_visit.bills_min", "5", "S1234: how many scanned purchase bills waiting for Marg entry raise the alert"),
    ("amir_visit.bills_from", "10:00", "S1234: the alert is looked for from this time each day (once a day)"),
)
SEC_EN = (("bill", "Purchase bills — Marg entry"), ("ret", "Purchase returns — make in Marg"), ("stock", "Stock vouchers — Marg"),
          ("rep", "Reports to export"), ("card", "On his card"))
SEC_HI = (("bill", "📥 Purchase bill — Marg entry"), ("ret", "↩️ Purchase return — Marg mein banaiye"), ("stock", "📦 Stock voucher — Marg mein"),
          ("rep", "📤 Report export kijiye"), ("card", "📝 Card par"))


def _s1234_hi_qty(s):
    return str(s or "").replace("strips", "patte").replace("strip", "patta").replace("tabs", "goli").replace("pcs", "nag")


def _s1234_job_words(con, S, it):
    """(sec, en, hi) for a one-time job item, from the job row itself (amir_job: text_hi, sub_hi; S781's own English words)."""
    key = it["key"][4:] if it["key"].startswith("job:") else it["key"]
    if re.match(r"^S\d+:wo:", key):
        hi = it["text"].replace("Stock issue voucher of", "Stock issue voucher").replace("Stock receive voucher of", "Stock receive voucher")
        m = re.match(r"^(Stock \w+) voucher of (\S+): (\d+) medicines? \((.*)\)$", it["text"])
        if m:
            hi = "%s ka %s voucher Marg mein banaiye — %s dawa (%s)" % (m.group(2), m.group(1).lower(), m.group(3), m.group(4))
        return "stock", it["text"].replace(": ", " to make in Marg: ", 1), hi
    j = None
    try:
        r = con.execute("SELECT key, kind, subject, text_hi, sub_hi FROM amir_job WHERE key=?", (key,)).fetchone()
        j = dict(zip(("key", "kind", "subject", "text_hi", "sub_hi"), tuple(r))) if r else None
    except sqlite3.Error:
        j = None
    if not j:
        return "bill", it["text"], it["text"]
    th, sh, subj = str(j.get("text_hi") or ""), str(j.get("sub_hi") or ""), str(j.get("subject") or "")
    m = re.match(r"^(.*?) — (.*?) ka bill \((\d\d-\d\d)\) Marg mein daaliye", th)
    if key.startswith("S927:arr:") and m:
        sc = re.search(r"\(scan ([^)]+)\)", sh)
        scan = sc.group(1) if sc and sc.group(1) != "—" else ""
        en = "%s bill of %s (%s): goods came%s, but the bill is not in Marg — enter it" % (m.group(2).title(), m.group(3), m.group(1),
                                                                                         (", scan " + scan) if scan else "")
        hi = "%s bill %s (%s) Marg mein daaliye%s" % (m.group(2).title(), m.group(3), m.group(1), (" — scan " + scan) if scan else "")
        return "bill", en, hi
    if key.startswith("S927:voucher:"):
        return "stock", "%s: the count voucher to enter in Marg (the move is not in Marg yet)" % subj, th or subj
    if key.startswith("S781:"):
        what = ""
        try:
            r = con.execute("SELECT what FROM purchase_s781_mark WHERE job_key=?", (key,)).fetchone()
            what = str(r[0] or "") if r else ""
        except sqlite3.Error:
            what = ""
        mb = re.match(r"^(.*?) bill (\S+) — ", th)
        head = ("%s bill %s" % (mb.group(1), mb.group(2))) if mb else subj
        if key.startswith("S781:return:"):
            return "ret", "%s: make a purchase return for this bill (the doctor's word)" % head, th
        return "bill", "%s: %s — correct the Marg entry" % (head, what or "differs from its paper"), re.sub(r"\.?\s*Marg ki entry theek kijiye\.$", " — theek kijiye", th)
    if str(j.get("kind")) == "vendor_bill":
        return "bill", "Bill of %s to enter in Marg" % subj, "%s ka bill Marg mein daaliye" % subj
    return "card", ("%s — %s" % (subj, th)) if th else it["text"], th or subj


def _s1234_words(con, S, it):
    """(sec, en, hi) for one open item."""
    k, t = it["key"], it["text"]
    if k.startswith("job:"):
        return _s1234_job_words(con, S, it)
    if k.startswith("ret:"):
        m = re.match(r"^Purchase return to (.*?), slip (\S+): (.*?) \(₹([\d,.]+)\) — make the purchase return in Marg$", t)
        if m:
            amt = "{:,.0f}".format(float(m.group(4).replace(",", "")))
            return "ret", t, "%s — %s (₹%s) · slip %s" % (m.group(1), _s1234_hi_qty(m.group(3)), amt, m.group(2))
        return "ret", t, t
    if k.startswith("bws:"):
        return "bill", t, t.replace(" — correct Marg, then export the Bill-wise purchase report", " — Marg theek kijiye, phir Bill-wise purchase report")
    if k.startswith(("exp:", "month:", "reexport", "salt")):
        return "rep", t, t
    if k == "scans":
        n = int(it.get("n") or 0)
        return "bill", "Scanned purchase bills to enter in Marg: %d" % n + t[t.find(" ("):] if " (" in t else "Scanned purchase bills to enter in Marg: %d" % n, \
            "%d scan kiye purchase bill Marg mein daaliye" % n
    if k == "s750":
        return "bill", t, "%d accepted bill Marg mein daaliye" % int(it.get("n") or 0)
    if k == "batchfix":
        m = re.match(r"^(\d+) batch-fix vouchers? in Marg \((\d+) stock receive, (\d+) stock issue\)$", t)
        if m:
            return "stock", "%s batch-fix voucher%s to make in Marg (%s stock receive, %s stock issue) to set batch numbers right" % (
                m.group(1), "" if m.group(1) == "1" else "s", m.group(2), m.group(3)), \
                "%s batch-fix voucher (%s receive, %s issue)" % (m.group(1), m.group(2), m.group(3))
        return "stock", t, t
    if k == "fixes":
        n = int(it.get("n") or 0)
        return "stock", "%d stock correction%s from the Stock check page to make in Marg" % (n, "" if n == 1 else "s"), \
            "Stock check page ka %d stock correction" % n
    if k == "rates":
        return "stock", t, t.replace("Selling rates to put in Marg:", "Marg mein selling rate daaliye:")
    if k == "expired":
        return "stock", t, t.replace("Expired batches to write off in Marg or return to the stockist:", "Expired batch Marg mein write-off ya stockist ko wapas:")
    if k == "stage":
        return "stock", t, t
    if k == "sunday":
        return "card", "Choose a Sunday for the full stock count", "Full stock count ke liye Sunday chuniye"
    if k == "gate6":
        return "card", "Not confirmed on his card: today's item corrections done", "Step 6: \"aaj ke item correction ho gaye\" dabaiye"
    if k == "gate2":
        return "card", "Not confirmed on his card: all purchase bills entered", "Step 2: \"sab purchase bill Marg mein\" dabaiye"
    if k == "gate5":
        return "card", "Purchase bills still to tap on step 5: " + t.split(": ", 1)[-1], "Step 5 par purchase bill tap kijiye: " + t.split(": ", 1)[-1]
    if k == "s849":
        n = int(it.get("n") or 0)
        return "card", "%d question%s from reception to answer" % (n, "" if n == 1 else "s"), "Reception ke %d sawaal" % n
    return "card", t, t


_open_items_before_s1234 = open_items


def open_items(con, day, S=None):                                  # noqa: F811 -- S1234
    if S is None:
        import amir_day as AD                                     # noqa: PLC0415
        S = AD.state(con, day, "amir", owner=True)
    items = _open_items_before_s1234(con, day, S)
    out = []
    for it in items:
        if it["key"] == "batchstock":
            continue                                              # S1234: his word 17:19 -- the Batch Stock export is largely not required
        try:
            sec, en, hi = _s1234_words(con, S, it)
        except Exception:                                         # noqa: BLE001 -- the item as before
            sec, en, hi = "card", it["text"], it["text"]
        it = dict(it, text=en, sec=sec, hi=hi)
        out.append(it)
    return out


def _s1234_age(since, day):
    if not since:
        return ""
    try:
        n = (dt.date.fromisoformat(str(day)[:10]) - dt.date.fromisoformat(str(since)[:10])).days
    except ValueError:
        return ""
    return ("%d days" % n) if n > 7 else ("from %s" % ddmon(since))


def _s1234_age_hi(since, day):
    if not since:
        return ""
    try:
        n = (dt.date.fromisoformat(str(day)[:10]) - dt.date.fromisoformat(str(since)[:10])).days
    except ValueError:
        return ""
    return ("%d din" % n) if n > 7 else ("%s se" % ddmon(since))


def _s1234_done_short(done):
    """His Done, short: the receipts of the purchase reports in one line; the rest as they are."""
    reps, rest = [], []
    for x in done or []:
        m = re.match(r"^(Bill-wise|Item-detail) purchase report received at \S+ \((\d\d-\d\d-\d{4}) to (\d\d-\d\d-\d{4})", x)
        if m:
            per = "%s to %s" % (m.group(2), m.group(3))
            if per not in reps:
                reps.append(per)
            continue
        m = re.match(r"^Cleared: Scanned purchase bills not yet in Marg: (\d+)", x)
        if m:
            rest.append("Scanned purchase bills entered in Marg: %s" % m.group(1))
            continue
        m = re.match(r"^Part done: Scanned purchase bills not yet in Marg: (\d+).* — (\d+) of (\d+) left$", x)
        if m:
            rest.append("Scanned purchase bills entered in Marg: %d of %s" % (int(m.group(3)) - int(m.group(2)), m.group(3)))
            continue
        m = re.match(r"^(Cleared|Part done): Questions from reception to answer: (\d+)(?: — (\d+) of (\d+) left)?$", x)
        if m:
            rest.append("Reception's questions answered: %s" % ((int(m.group(4)) - int(m.group(3))) if m.group(3) else m.group(2)))
            continue
        if x.startswith("Cleared: ") and ";" in x:
            x = x.split(";", 1)[0]
        rest.append(x)
    if reps:
        rest.insert(0, "Purchase reports received: " + "; ".join(reps))
    return rest


def _s1234_done_hi(done):
    out = []
    for x in _s1234_done_short(done):
        m = re.match(r"^Purchase bills checked one by one on step 5: (\d+) \((.*)\)$", x)
        if m:
            out.append("%s purchase bill check — %s" % (m.group(1), m.group(2)))
            continue
        m = re.match(r"^Marked all purchase bills entered in Marg at (\S+)$", x)
        if m:
            out.append("Sab purchase bill Marg mein — %s" % m.group(1))
            continue
        m = re.match(r"^Marked today's item corrections done at (\S+)$", x)
        if m:
            out.append("Aaj ke item correction ho gaye — %s" % m.group(1))
            continue
        if x.startswith("Purchase reports received: "):
            out.append("Purchase report: " + x.split(": ", 1)[1])
            continue
        m = re.match(r"^Scanned purchase bills entered in Marg: (.*)$", x)
        if m:
            out.append("Scan kiye bill Marg mein daale: " + m.group(1))
            continue
        m = re.match(r"^Reception's questions answered: (\d+)$", x)
        if m:
            out.append("Reception ke %s sawaal ka jawab" % m.group(1))
            continue
        out.append(x.replace("Cleared: ", "Ho gaya: ").replace("Part done: ", "Kuch hua: "))
    return out


def _s1234_trend(con, day):
    try:
        days = [r[0] for r in con.execute("SELECT day FROM amir_visit WHERE day<? AND sent_at IS NOT NULL ORDER BY day DESC LIMIT 4", (day,))]
    except sqlite3.Error:
        return ""
    if not days:
        return ""
    days = list(reversed(days))
    lefts, nob = [], 0
    for d in days:
        r = con.execute("SELECT left_n, band FROM amir_visit WHERE day=?", (d,)).fetchone()
        lefts.append(str(r[0]) if r and r[0] is not None else "?")
        nob += 0 if (r and r[1]) else 1
    band = "Band not tapped every time" if nob == len(days) else ("Band not tapped %d of %d" % (nob, len(days)) if nob else "Band tapped every time")
    return "Last %d visits: %s · left %s" % (len(days), band, " → ".join(lefts))


_build_before_s1234 = build


def build(con, day, start=None, S=None):                           # noqa: F811 -- S1234
    rep = _build_before_s1234(con, day, start, S)
    rep["done_hi"] = _s1234_done_hi(rep.get("done"))
    rep["done"] = _s1234_done_short(rep.get("done"))
    rep["trend"] = _s1234_trend(con, day)
    return rep


def _s1234_sorted(left):
    return sorted(left, key=lambda i: (0 if i.get("since") else 1, str(i.get("since") or "")))


_S1234_TRADE = {"AGENCIES", "AGENCY", "DRUG", "FORMULATIONS", "PHARMA", "PHARMACEUTICAL", "PHARMACEUTICALS", "DISTRIBUTORS", "SURGICALS",
                "SURGICAL", "MEDICOS", "MEDICAL", "MEDICALS", "HOUSE", "PVT", "LTD", "ENTERPRISES", "TRADERS", "EXTN", "AND", "CO"}


def _s1234_short(name):
    out = []
    for w in str(name or "").split():
        if w.upper().strip(".") in _S1234_TRADE:
            break
        out.append(w if "." in w else w.title())
    return " ".join(out) or str(name or "").title()


def _s1234_group_returns(left):
    """His list: the purchase returns to make in Marg as ONE line, at the oldest one's place."""
    rets = [i for i in left if i["key"].startswith("ret:") and re.match(r"^Purchase return to .*, slip \S+: .* \(₹[\d,.]+\)", i["text"])]
    if len(rets) < 2:
        return left
    bits = []
    for i in rets:
        m = re.match(r"^Purchase return to (.*?), slip \S+: .* \(₹([\d,.]+)\)", i["text"])
        bits.append("%s ₹%s" % (_s1234_short(m.group(1)), "{:,.0f}".format(float(m.group(2).replace(",", "")))))
    one = dict(rets[0], key="ret:all", text="Purchase returns to make in Marg: %d — %s" % (len(rets), " · ".join(bits)), n=len(rets))
    out, put = [], False
    for i in left:
        if i in rets:
            if not put:
                out.append(one)
                put = True
            continue
        out.append(i)
    return out


def wa_text(rep):                                                  # noqa: F811 -- S1234: his report, mock-up v4
    head = "*Amir · %s* · %s–%s" % (dowdd(rep["day"]), hhmm(rep["start"]) or "?", hhmm(rep["band"] or rep["last"]) or "?")
    parts = [head] + ([] if rep["band"] else ["⚠ Band not tapped"]) + ["", "✅ *Done*"]
    parts += (["• " + x for x in rep["done"]] or ["• nothing recorded"])
    left = _s1234_group_returns(_s1234_sorted(rep["left"]))
    parts += ["", ("⏳ *Left: %d* (oldest first)" % len(left)) if left else "⏳ *Left: nothing* — all done"]
    for n, i in enumerate(left):
        age = _s1234_age(i.get("since"), rep["day"])
        parts.append("%d. %s%s" % (n + 1, i["text"], (" · " + age) if age else ""))
    if rep.get("trend"):
        parts += ["", rep["trend"]]
    parts += ["", "%s%s?d=%s" % (SITE, PAGE, rep["day"])]
    return "\n".join(parts)


def amir_text(rep):
    """Amir's own copy (Hinglish): the shop's name, the day's work, every pending work by section."""
    parts = ["*%s*" % SHOP, "*%s ka kaam* · %s–%s" % (ddmon(rep["day"]), hhmm(rep["start"]) or "?", hhmm(rep["band"] or rep["last"]) or "?"),
             "", "✅ *Ho gaya*"]
    parts += (["• " + x for x in rep.get("done_hi") or []] or ["• kuch darj nahi"])
    left = _s1234_sorted(rep["left"])
    if not left:
        parts += ["", "⏳ *Baaki: kuch nahi* — sab ho gaya"]
    else:
        parts += ["", "⏳ *Baaki: %d kaam*" % len(left)]
        n = 0
        for sec, title in SEC_HI:
            its = [i for i in left if (i.get("sec") or "card") == sec]
            if not its:
                continue
            parts += ["", "*%s*" % title]
            for i in its:
                n += 1
                age = _s1234_age_hi(i.get("since"), rep["day"])
                parts.append("%d. %s%s" % (n, i.get("hi") or i["text"], (" · " + age) if age else ""))
    parts += ["", "Jaate samay *Band* dabaiye."]
    return "\n".join(parts)


def _s1234_to(con, key):
    return re.sub(r"\D", "", setting(con, key))


def _s1234_queue(con, month, vnorm, vendor, ref, to, body):
    con.execute("INSERT OR IGNORE INTO supplier_msg (month, vendor_norm, vendor, kind, ref, to_number, body, status, queued_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)", (month, vnorm, vendor, "amir_visit", int(ref), to or None, body,
                                                 "queued" if to else "skipped", now_ist().isoformat()))
    r = con.execute("SELECT id FROM supplier_msg WHERE month=? AND vendor_norm=? AND kind='amir_visit' AND ref=?", (month, vnorm, int(ref))).fetchone()
    return int(r[0]) if r else None


def _s1234_amir_copy(con, now):
    """For a report sent in the last 12 hours with no copy yet: Amir's copy, once."""
    if setting(con, "amir_visit.amir_copy").strip().lower() != "on":
        return
    for day in ((now.date() - dt.timedelta(days=1)).isoformat(), now.date().isoformat()):
        r = con.execute("SELECT report_json, sent_at FROM amir_visit WHERE day=? AND sent_at IS NOT NULL", (day,)).fetchone()
        if not r or not r[0]:
            continue
        try:
            if (now.replace(tzinfo=None) - dt.datetime.strptime(str(r[1])[:19], "%Y-%m-%d %H:%M:%S")).total_seconds() > 12 * 3600:
                continue                                          # a report older than 12 hours is not sent to him late
        except ValueError:
            continue
        if con.execute("SELECT 1 FROM supplier_msg WHERE month=? AND vendor_norm='AMIRSELF' AND kind='amir_visit'", (day,)).fetchone():
            continue
        rep = json.loads(r[0])
        rep.setdefault("done_hi", _s1234_done_hi(rep.get("done")))
        _s1234_queue(con, day, "AMIRSELF", "Amir's own copy", 1, _s1234_to(con, "amir_visit.amir_to"), amir_text(rep))
        con.commit()


def _s1234_waiting_bills(con, S):
    sc = [x for x in (getattr(S, "scans", None) or []) if isinstance(x, dict)]
    out = []
    for x in sc:
        out.append(dict(dealer=_s1234_short(x.get("supplier") or x.get("read_vendor") or x.get("vendor") or ""), bill=str(x.get("bill_no") or ""),
                        date=str(x.get("scan_day") or x.get("bill_date") or "")[:10]))
    return out


def bills_text(bills, hi=False):
    bills = sorted(bills, key=lambda b: b["date"] or "9999")
    oldest = ddmon(bills[0]["date"]) if bills and bills[0]["date"] else ""
    lines = ["• %s %s%s" % (b["dealer"], b["bill"], (" · " + ddmon(b["date"])) if b["date"] else "") for b in bills[:3]]
    if len(bills) > 3:
        lines.append(("• … aur %d" if hi else "• … and %d more") % (len(bills) - 3))
    if hi:
        return "\n".join(["*%s*" % SHOP, "*Marg entry baaki: %d purchase bill*" % len(bills)] + (["Sabse purana scan %s ka" % oldest] if oldest else [])
                         + lines + ["Jaldi aakar entry kar dijiye."])
    return "\n".join(["*Marg entry pending: %d purchase bills*" % len(bills)] + (["Oldest scanned %s" % oldest] if oldest else [])
                     + lines + ["Amir's next visit is needed."])


def _s1234_bills_alert(con, now):
    if setting(con, "amir_visit.bills_alert").strip().lower() != "on":
        return
    day = now.date().isoformat()
    if now.strftime("%H:%M") < (setting(con, "amir_visit.bills_from") or "10:00"):
        return
    if con.execute("SELECT 1 FROM supplier_msg WHERE month=? AND vendor_norm='AMIRBILLS' AND kind='amir_visit'", (day,)).fetchone():
        return                                                    # once a day
    last = setting(con, "amir_visit.bills_checked_at")
    if last and last[:10] == day and (now.replace(tzinfo=None) - dt.datetime.strptime(last[:19], "%Y-%m-%d %H:%M:%S")).total_seconds() < 1800:
        return                                                    # looked at most every 30 minutes
    con.execute("INSERT INTO setting (key, value, note) VALUES ('amir_visit.bills_checked_at', ?, 'S1234: when the bills alert last looked') "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (stamp(now),))
    con.commit()
    import amir_day as AD                                         # noqa: PLC0415
    S = AD.state(con, day, "amir", owner=True)
    bills = _s1234_waiting_bills(con, S)
    if len(bills) < _int(con, "amir_visit.bills_min", 5):
        return
    _s1234_queue(con, day, "AMIRBILLS", "Bills awaiting Marg entry", 0, _wa_to(con), bills_text(bills))
    _s1234_queue(con, day, "AMIRBILLS", "Bills awaiting Marg entry (Amir)", 1, _s1234_to(con, "amir_visit.amir_to"), bills_text(bills, hi=True))
    con.commit()


_tick_before_s1234 = tick


def tick(con, now=None):                                           # noqa: F811 -- S1234
    now = now or now_ist()
    out = _tick_before_s1234(con, now)
    for f in (_s1234_amir_copy, _s1234_bills_alert):
        try:
            f(con, now)
        except Exception:                                         # noqa: BLE001 -- his report never waits on these
            try:
                con.rollback()
            except sqlite3.Error:
                pass
    return out


def save_amir_to(con, who, raw):
    """(ok, message) -- the owner's door: Amir's WhatsApp number, saved once; answered masked, never printed or audited."""
    d = re.sub(r"\D", "", str(raw or ""))
    if len(d) == 10:
        d = "91" + d
    elif len(d) == 11 and d.startswith("0"):
        d = "91" + d[1:]
    if not 12 <= len(d) <= 15:
        return False, "Not a phone number."
    ensure(con)
    con.execute("INSERT INTO setting (key, value, note) VALUES ('amir_visit.amir_to', ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (d, "S1234: Amir's WhatsApp number (set by %s)" % who))
    con.commit()
    return True, "Saved: ending %s" % d[-4:]
# ---- S1234 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S1256_AMIR_ANYDESK (13-Dec-2026, Sanjeevni session 681; his word 10:41 IST) -- the visit report says when Amir worked by AnyDesk ------
#  Step 1's answer 'remote' (amir_day S1256): the WhatsApp text, the push title and the owner's page head read "Amir (AnyDesk) -- ...".
KIT_S1256 = "S1256_AMIR_ANYDESK"
_wa_text_before_s1256 = wa_text
_push_title_before_s1256 = push_title
_page_html_before_s1256 = page_html


def _s1256_head(t):
    for a, b in (("*Amir \u00b7 ", "*Amir (AnyDesk) \u00b7 "), ("Amir \u2014 ", "Amir (AnyDesk) \u2014 ")):
        if a in t:
            return t.replace(a, b, 1)
    return t


def wa_text(rep):                                                       # noqa: F811 -- S1256
    t = _wa_text_before_s1256(rep)
    return _s1256_head(t) if rep.get("punch") == "remote" else t


def push_title(rep):                                                    # noqa: F811 -- S1256
    t = _push_title_before_s1256(rep)
    return (t + " \u00b7 AnyDesk") if rep.get("punch") == "remote" else t


def page_html(con, day):                                                # noqa: F811 -- S1256
    h = _page_html_before_s1256(con, day)
    try:
        if visit_times(con, day).get("punch") == "remote":
            h = _s1256_head(h)
    except Exception:                                                   # noqa: BLE001
        pass
    return h
# ---- S1256 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1257_AMIR_EACH_BILL (13-Dec-2026, Sanjeevni session 681; his words 10:52 and 10:55 IST) --------------------------------------------
#  "Amir needs to be notified on each new purchase and not after the 5 purchases" ... "through WhatsApp, a system notification, and a
#  notification in his app at all the places, so that he ... does a remote purchase entry" (he now also works by AnyDesk, S1256).
#  NOW, for EACH newly scanned purchase bill that waits for Marg entry (the list of his Bill entry step, purchase_app.scans_for_amir; a scan
#  he said is already in Marg left out), once, between 08:00 and 21:00 IST (a later scan goes next morning), never a scan from before the
#  install (amir_visit.bill_each_from):
#   * one WhatsApp to Amir (the reception-phone queue, as his other messages);
#   * one phone notification (Web Push) to his login, opening his Bill entry step;
#   * (amir_day S1257) a line at the top of every step of his app while bills wait: "Naya purchase bill: N — Marg entry kijiye".
#  His once-a-day "5 bills" WhatsApp stops; the owner's daily summary to himself is unchanged. Told once per scan: s1257_told.
#  Settings: amir_visit.bill_each ('on'/'off'), amir_visit.bill_each_window ('08:00-21:00'), amir_visit.bill_each_login ('amir').
#  Off: S1257_OFF / ALL_OFF -- as before.
KIT_S1257 = "S1257_AMIR_EACH_BILL"
SETTINGS = SETTINGS + (
    ("amir_visit.bill_each", "on", "S1257: Amir told of each newly scanned purchase bill waiting for Marg entry ('on' / 'off')"),
    ("amir_visit.bill_each_window", "08:00-21:00", "S1257: the hours (IST) he may be told; later scans go next morning"),
    ("amir_visit.bill_each_from", "", "S1257: scans made before this time are never told (set at install)"),
    ("amir_visit.bill_each_login", "amir", "S1257: the login whose phones get the notification"),
)
S1257_DDL = ("CREATE TABLE IF NOT EXISTS s1257_told (scan INTEGER PRIMARY KEY, at TEXT NOT NULL, wa_id INTEGER, push_sent INTEGER, "
             "push_failed INTEGER)")


def _s1257_off():
    import os                                                         # noqa: PLC0415
    here = os.path.dirname(os.path.abspath(__file__))
    return any(os.path.exists(os.path.join(here, "_off", f)) for f in ("ALL_OFF", "S1257_OFF"))


def _s1257_on(con):
    return (not _s1257_off()) and setting(con, "amir_visit.bill_each").strip().lower() == "on"


_s1234_queue_before_s1257 = _s1234_queue


def _s1234_queue(con, month, vnorm, vendor, ref, to, body):           # noqa: F811 -- S1257: Amir's daily '5 bills' copy stops
    if vnorm == "AMIRBILLS" and int(ref) == 1 and _s1257_on(con):
        return None
    return _s1234_queue_before_s1257(con, month, vnorm, vendor, ref, to, body)


def _s1257_words(x):
    dealer = _s1234_short(x.get("supplier") or x.get("read_vendor") or x.get("vendor") or "")
    bill = str(x.get("bill_no") or "")
    when = ddmon(x.get("created_at") or x.get("scan_day") or "")
    return "%s%s%s" % (dealer, (" " + bill) if bill else "", (" · scan " + when) if when else "")


def s1257_body(x):
    return "\n".join(["*%s*" % SHOP, "*Naya purchase bill — Marg entry kijiye*", "• " + _s1257_words(x)] +
                     ["⚠ %s — %s" % (f["item"], f["hi"]) for f in x.get("s1436") or []] + ["%s/finance/amir/step/2" % SITE])


def _s1257_push(con, x):
    """One Web Push to the login's phones: (sent, failed). The ordering team's sender (order_rules._push), so the walk's stub works."""
    try:
        import order_rules                                            # noqa: PLC0415
        payload = dict(kind="amir_bill", title="Naya purchase bill", body=_s1257_words(x) + " — Marg entry kijiye" +
                       "".join(". %s: %s" % (f["item"], f["hi"].split(".")[0]) for f in (x.get("s1436") or [])[:2]),
                       url="/finance/amir/step/2", tag="amir-bill-%d" % int(x["id"]), ttl=6 * 3600, renotify=True)
        a, b = order_rules._push(setting(con, "amir_visit.bill_each_login") or "amir", payload)
        return int(a or 0), int(b or 0)
    except Exception:                                                 # noqa: BLE001 -- the WhatsApp still goes
        return 0, 1


def s1257_each(con, now=None):
    """Tell Amir of each new waiting scan (WhatsApp + phone notification), once. Returns how many scans were told."""
    now = now or now_ist()
    if not _s1257_on(con):
        return 0
    win = (setting(con, "amir_visit.bill_each_window") or "08:00-21:00").split("-")
    hm = now.strftime("%H:%M")
    if len(win) == 2 and not (win[0].strip() <= hm <= win[1].strip()):
        return 0
    last = norm(setting(con, "amir_visit.bill_each_checked_at"))
    if last and last[:10] == stamp(now)[:10] and (now.replace(tzinfo=None) - dt.datetime.strptime(last, "%Y-%m-%d %H:%M:%S")).total_seconds() < 300:
        return 0                                                      # looked at most every 5 minutes
    con.execute("INSERT INTO setting (key, value, note) VALUES ('amir_visit.bill_each_checked_at', ?, 'S1257: when the per-bill check last looked') "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (stamp(now),))
    con.execute(S1257_DDL)
    to = _s1234_to(con, "amir_visit.amir_to")
    since = norm(setting(con, "amir_visit.bill_each_from"))
    import purchase_app                                               # noqa: PLC0415
    lst = list((purchase_app.scans_for_amir(con) or {}).get("list") or [])
    try:
        import scan_gayab                                             # noqa: PLC0415
        waiting = scan_gayab.said_state(con)[0]
    except Exception:                                                 # noqa: BLE001
        waiting = set()
    n = 0
    for x in lst:
        try:
            sid = int(x.get("id"))
        except (TypeError, ValueError):
            continue
        if sid in waiting:
            continue
        made = norm(x.get("created_at") or "")
        if since and (not made or made < since):
            continue
        if con.execute("SELECT 1 FROM s1257_told WHERE scan=?", (sid,)).fetchone():
            continue
        try:                                                          # S1436: a new pack or price on this bill goes with the message
            import provisional_s781                                   # noqa: PLC0415
            x = dict(x, s1436=provisional_s781.new_on_scans(con, [sid]).get(sid) or [])
        except Exception:                                             # noqa: BLE001 -- the bill is told without it
            pass
        wa = _s1234_queue_before_s1257(con, now.date().isoformat(), "AMIRBILL1", "New purchase bill (Amir)", sid, to, s1257_body(x)) if to else None
        ps, pf = _s1257_push(con, x)
        con.execute("INSERT OR IGNORE INTO s1257_told (scan, at, wa_id, push_sent, push_failed) VALUES (?,?,?,?,?)", (sid, stamp(now), wa, ps, pf))
        n += 1
    con.commit()
    return n


_tick_before_s1257 = tick


def tick(con, now=None):                                               # noqa: F811 -- S1257
    now = now or now_ist()
    out = _tick_before_s1257(con, now)
    try:
        s1257_each(con, now)
    except Exception:                                                  # noqa: BLE001 -- the report never waits on it
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    return out
# ---- S1257 end --------------------------------------------------------------------------------------------------------------------------
