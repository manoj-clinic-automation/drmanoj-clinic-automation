#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""salary_month.py -- kit S1495_SALARY_MONTH_FLOW (the parent, session 741, 19-Dec-2026): THE SALARY MONTH-END, SIX STEPS ON ONE PAGE.

The owner's drawing, FINAL 19-Dec-2026 20:24 (claude.ai artifact SDmhNsALoB5cUoPhjLsF6K, page "Laptop"):
  1 Attendance (his Sheet 1, inside the page) . 2 Did they inform? (optional) . 3 Close advances . 4 Money sheet (his Sheet 2) .
  5 Settle and lock . 6 Final sheets (Sheet 3, Sheet 4, the slips).

WHAT IS NOT TOUCHED. Every rupee is salary_policy.compute()'s; Sheets 1-3 and the slips are salary_policy's own html, printed as before;
the ledger close is staff_ledger.close_month(); the lock is staff_register.salary_lock() with every one of its refusals (and the attendance
correction sheet's wait in front of it). This file draws the page round them and adds four things:
  * an approval of Sheet 1 is tied to the ATTENDANCE figures only ("a1:" fingerprint), so the informed flags and the ledger close that
    come after it do not undo it. Sheet 2's approval stays tied to every figure (S724).
  * "did they inform" writes review_<ym>.csv, the file compute() already reads; listed from the sheet's own absent days.
  * a salary BELOW ZERO is settled before the lock: moved to next month, or forgiven as a PERK, or part of each (from SETTLE_FROM).
    At the lock the moved part becomes an ordinary advance against next month and the forgiven part a PERK record, in the staff ledger.
  * Sheet 4 prints 0 with a note for such a person, so its total is the cash handed over.
From a month whose lock came before this kit nothing changes: its frozen sheets are shown as they were frozen.

Hooked in by install(app, staff_register) -- view functions are wrapped, staff_register's own pages stay underneath; a fault here shows them.
"""
import csv
import datetime
import functools
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse

from flask import redirect, request

VERSION = "S1495 1"
SETTLE_FROM = "2026-12"                       # the first month whose below-zero salaries are settled here
STEPS = ("Attendance", "Did they inform?", "Close advances", "Money sheet", "Settle and lock", "Final sheets")
MONTHS = ("", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
MON3 = ("", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SR = None
ORIG = {}

SCHEMA = """
CREATE TABLE IF NOT EXISTS salary_settle (        -- S1495: what becomes of a salary below zero; counts for nothing until the lock
    ym TEXT NOT NULL, staff TEXT NOT NULL, shortfall INTEGER NOT NULL,
    perk INTEGER NOT NULL DEFAULT 0, carry INTEGER NOT NULL DEFAULT 0,
    by_user TEXT, ts TEXT,
    net INTEGER, cover INTEGER NOT NULL DEFAULT 0, -- frozen by the lock: the salary as locked, and what his untaken instalment met
    PRIMARY KEY (ym, staff)
);
CREATE TABLE IF NOT EXISTS salary_settle_row (    -- the staff-ledger rows the lock wrote from it
    id INTEGER PRIMARY KEY AUTOINCREMENT, ym TEXT NOT NULL, staff TEXT NOT NULL, kind TEXT NOT NULL,
    amount INTEGER NOT NULL, to_ym TEXT, ledger_id TEXT NOT NULL, by_user TEXT, ts TEXT, reversed_ts TEXT
);
CREATE TABLE IF NOT EXISTS salary_month_step (    -- the optional step: saved or skipped
    ym TEXT NOT NULL, step TEXT NOT NULL, how TEXT, by_user TEXT, ts TEXT, PRIMARY KEY (ym, step)
);
"""


# ------------------------------------------------------------------------------------------------- small helpers ---
def e(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def mon(ym):
    return MONTHS[int(ym[5:7])]


def mon_year(ym):
    return "%s %s" % (mon(ym), ym[:4])


def next_ym(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return "%04d-01" % (y + 1) if m == 12 else "%04d-%02d" % (y, m + 1)


def day_mon(iso):
    return "%d %s" % (int(iso[8:10]), MON3[int(iso[5:7])])


def _db():
    con = SR.get_db()
    con.executescript(SCHEMA)
    return con


def _engine():
    P, err = SR._policy_module()
    if P is None:
        raise RuntimeError("the salary engine could not be loaded (%s)" % err)
    os.environ.setdefault("ATT_REGISTER_DB", SR.DB_PATH)
    return P


def _ledger(P):
    L, err = P._ledger()
    if L is None:
        raise RuntimeError("the staff ledger could not be loaded (%s)" % err)
    return L


def flow_url(ym, step=None, **kw):
    q = [("ym", ym)] + ([("step", step)] if step else []) + [(k, v) for k, v in kw.items() if v]
    return "%s/salary/flow?%s" % (SR.APP_PREFIX, urllib.parse.urlencode(q))


# ------------------------------------------------------------------------------- the approval's fingerprint (Sheet 1) ---
_ATT_KEYS = ("uid", "name", "present", "absent", "absent_dates", "leave_dates", "leaves_total", "disc", "fest", "outst_days",
             "extra_days", "late_min", "ot_min", "dress_days", "icard_days", "grid")


def att_hash(staff):
    """Sheet 1's own figures only: the days and the minutes, never a rupee, a mark, a flag or a ledger line."""
    part = [{k: st.get(k) for k in _ATT_KEYS} for st in staff]
    return "a1:" + hashlib.sha256(json.dumps(part, sort_keys=True, default=SR._fig_default,
                                             separators=(",", ":")).encode("utf-8")).hexdigest()


def pack_status(ym, staff=None):
    """staff_register.pack_status, with a Sheet 1 approval given here checked against the attendance alone."""
    rows = ORIG["pack_status"](ym)
    if staff is None:
        return rows
    full, att, stale = SR._fig_hash(staff), att_hash(staff), {}
    for k in list(rows):
        h = rows[k].get("fig_hash") or ""
        if h != (att if (k == "sheet1" and h.startswith("a1:")) else full):
            stale[k] = rows.pop(k)
    rows["_stale"] = stale
    return rows


# --------------------------------------------------------------------------------------------- a salary below zero ---
def shortfalls(res):
    """[{name, net, short, cover, paid}] for every salary below zero.
    cover: a private loan's instalment that was NOT taken this month is his own money (salary_policy D682: 'paid to him'); it meets the
    shortfall first, and paid is what is left of it to hand him on his private page."""
    out = []
    for st in res["staff"]:
        net = float(st.get("net") or 0)
        if net > -0.5:
            continue
        priv = st.get("priv") or {}
        own = float(priv.get("paid") or 0) if priv.get("paid") is not None else 0.0
        need = int(round(-net))
        cover = int(min(need, round(own)))
        out.append({"name": st["name"], "net": int(round(net)), "need": need, "cover": cover, "short": need - cover,
                    "paid": int(round(own)) - cover, "st": st})
    return out


def settle_rows(con, ym):
    return {r["staff"]: dict(r) for r in con.execute("SELECT * FROM salary_settle WHERE ym=?", (ym,))}


def settled(short, rows):
    """The saved decision for one shortfall, or None when there is none or the salary has moved since."""
    r = rows.get(short["name"])
    if not r or r["shortfall"] != short["short"] or r["perk"] + r["carry"] != short["short"]:
        return None
    return r


def unsettled(ym, res, con):
    if ym < SETTLE_FROM:
        return []
    rows = settle_rows(con, ym)
    return [s for s in shortfalls(res) if s["short"] > 0 and not settled(s, rows)]


def cash_total(res):
    return int(sum(max(0, int(round(float(st.get("net") or 0)))) for st in res["staff"]))


def items(ym, res, con, locked=False):
    """[{name, net, cover, short, r}] of the month's below-zero salaries. Before the lock: the live salaries with the decision saved for each
    (r None = still to settle). A LOCKED month: what the lock froze -- the engine's own figures can move afterwards (S303, F-519)."""
    if ym < SETTLE_FROM:
        return []
    rows = settle_rows(con, ym)
    if locked:
        return [{"name": r["staff"], "net": int(r["net"] if r["net"] is not None else -r["shortfall"]), "cover": int(r["cover"] or 0), "short": r["shortfall"], "r": r}
                for r in rows.values()]
    return [{"name": s["name"], "net": s["net"], "cover": s["cover"], "short": s["short"],
             "r": settled(s, rows) if s["short"] > 0 else {"perk": 0, "carry": 0}} for s in shortfalls(res)]


def freeze_items(ym, its, actor):
    """At the lock: the settlement table holds exactly the salaries that were locked below zero, and nothing else."""
    con = _db()
    try:
        was = settle_rows(con, ym)
        con.execute("DELETE FROM salary_settle WHERE ym=?", (ym,))
        for it in its:
            o = was.get(it["name"]) or {}
            con.execute("INSERT INTO salary_settle(ym, staff, shortfall, perk, carry, by_user, ts, net, cover) VALUES(?,?,?,?,?,?,?,?,?)",
                        (ym, it["name"], it["short"], it["r"]["perk"], it["r"]["carry"], o.get("by_user") or actor, o.get("ts") or SR._now(),
                         it["net"], it["cover"]))
        con.commit()
    finally:
        con.close()


def _wants(its):
    """{(staff, kind): amount} the ledger must hold for this month's settlement."""
    return {(it["name"], k): int(it["r"][k]) for it in its if it["r"] for k in ("perk", "carry") if it["r"][k] > 0}


def _have(con, ym):
    return [dict(r) for r in con.execute("SELECT * FROM salary_settle_row WHERE ym=? AND reversed_ts IS NULL", (ym,))]


def cannot_rewrite(ym, its, con, L):
    """A re-lock whose moved amount changed, when next month has already cut the old one: the sentence, or ''."""
    want = _wants(its)
    for h in _have(con, ym):
        if want.get((h["staff"], h["kind"])) != h["amount"] and h["kind"] == "carry" and L.advance_children(h["ledger_id"]):
            return ("%s's Rs %s moved to %s has already been cut there, so it cannot be changed now. Correct the difference in the "
                    "staff ledger instead." % (h["staff"], "{:,}".format(h["amount"]), mon(h["to_ym"] or next_ym(ym))))
    return ""


def write_ledger(ym, actor, L):
    """After the lock (freeze_items has run): make the staff ledger hold exactly this month's settlement. Safe to run again. Returns what it did."""
    con = _db()
    did = []
    try:
        want = _wants(items(ym, None, con, True))
        users = L.load_users()
        for h in _have(con, ym):
            key = (h["staff"], h["kind"])
            if want.get(key) == h["amount"]:
                want.pop(key)                                            # already there
                continue
            L.make_contra(users, actor, h["ledger_id"], "salary of %s settled again" % mon_year(ym))
            con.execute("UPDATE salary_settle_row SET reversed_ts=? WHERE id=?", (SR._now(), h["id"]))
            con.commit()
            did.append("reversed %s %s %d" % (h["staff"], h["kind"], h["amount"]))
        for (staff, kind), amount in sorted(want.items()):
            if kind == "carry":
                to = max(next_ym(ym), L.next_close_month())
                # dated the 1st of the month it is cut in: it is that month's advance, and no cash was handed over
                row = L.make_entry(users, actor, staff, "ADVANCE_ISSUE", to + "-01", to + "-01", 0, str(amount),
                                   "Salary of %s was below zero: moved to %s (no cash given)" % (mon_year(ym), mon_year(to)),
                                   against_month=to, special=True)
                if row["status"] == "PENDING":                           # above the month's ceiling: the owner's own lock is the approval
                    L.decide(users, actor, row["id"], True)
            else:
                to = ""
                last = SR._salary_month_dates(ym)[-1]
                row = L.make_entry(users, actor, staff, "PERK", last, last, 0, str(amount),
                                   "Salary of %s was below zero: forgiven" % mon_year(ym))
            con.execute("INSERT INTO salary_settle_row(ym, staff, kind, amount, to_ym, ledger_id, by_user, ts) VALUES(?,?,?,?,?,?,?,?)",
                        (ym, staff, kind, amount, to, row["id"], actor, SR._now()))
            SR._audit(con, "salary", ym, "settle_written", "", "%s %s %d %s" % (staff, kind, amount, row["id"]), actor)
            con.commit()
            did.append("%s %s %d" % (staff, kind, amount))
        return did
    finally:
        con.close()


def ledger_owed(ym, con):
    """Settled amounts of a LOCKED month the ledger does not hold yet (the write after the lock failed)."""
    want = _wants(items(ym, None, con, True))
    for h in _have(con, ym):
        if want.get((h["staff"], h["kind"])) == h["amount"]:
            want.pop((h["staff"], h["kind"]))
    return want


def settle_words(r, ym, hindi=False):
    to = mon(next_ym(ym))
    if hindi:
        bits = (["Rs. %s maaf kiye gaye" % "{:,}".format(r["perk"])] if r["perk"] else []) + \
               (["Rs. %s %s ki salary se katega" % ("{:,}".format(r["carry"]), to)] if r["carry"] else [])
        return ". ".join(bits)
    bits = (["%s perk" % "{:,}".format(r["perk"])] if r["perk"] else []) + \
           (["%s moved to %s" % ("{:,}".format(r["carry"]), to)] if r["carry"] else [])
    return ", ".join(bits)


def final_sheets(doc, its, ym, P):
    """Sheet 4 and the slips of a month settled here: 0 and a note where the salary is below zero. Sheet 3 is not touched.
    Running it on sheets it has already been through changes nothing."""
    if not its:
        return doc
    for it in its:
        r = it["r"]
        if r is None:
            continue
        note = settle_words(r, ym)
        if it["cover"]:
            note = (note + ", " if note else "") + "%s met by the instalment not taken" % money(it["cover"])
        a = "<td><b>%s</b></td><td class='n'>%s</td><td></td><td></td></tr>" % (html.escape(str(it["name"])), P.inr(it["net"]))
        b = "<td><b>%s</b></td><td class='n'>0</td><td><small>%s</small></td><td></td></tr>" % (html.escape(str(it["name"])), e(note))
        doc = doc.replace(a, b, 1)
        old = ("Matlab is mahine kuch nahi milega. Yeh Rs. %s aapke naam baaki hai — agle mahine ki salary se yeh apne-aap nahi "
               "katega; iska hisaab alag se hoga." % P.inr(abs(it["net"])))
        mark = "SALARY SLIP — %s — " % html.escape(str(it["name"]).upper())      # this person's own slip only
        i = doc.find(mark)
        j = doc.find(old, i) if i >= 0 else -1
        nxt = doc.find("SALARY SLIP — ", i + len(mark)) if i >= 0 else -1
        if j >= 0 and (nxt < 0 or j < nxt):
            doc = doc[:j] + "Matlab is mahine kuch nahi milega. " + e(settle_words(r, ym, True) or "Baaki kuch nahi") + "." + doc[j + len(old):]
    if all(it["r"] for it in its):                                        # Sheet 4's total, read from its own rows
        i = doc.find("SHEET 4 ·")
        j = doc.find("<tr class='tot'><td></td><td>TOTAL</td><td class='n'>", i) if i >= 0 else -1
        if j >= 0:
            cells = re.findall(r"<tr style='height:40px'><td>\d+</td><td><b>.*?</b></td><td class='n'>(.*?)</td>", doc[i:j], re.S)
            k = j + len("<tr class='tot'><td></td><td>TOTAL</td><td class='n'>")
            doc = doc[:k] + P.inr(sum(float(x.replace(",", "")) for x in cells)) + doc[doc.index("</td>", k):]
    return doc


# -------------------------------------------------------------------------------------------------- did they inform ---
def inform_rows(ym, res, P):
    """[{uid, name, items: [(date, type, informed)]}]: the absent days on Sheet 1 with no leave, and arrivals an hour late or more."""
    flags = read_flags(ym, P)
    skip = P.dates_only_names(res.get("settings") or {})
    out = []
    for st in res["staff"]:
        if st.get("exempt") or str(st["name"]).strip().lower() in skip:
            continue
        items = [(d, "ABSENT") for d in sorted(set(st.get("absent_dates") or []) - set(st.get("leave_dates") or []))]
        for d, c in (st.get("grid") or {}).items():
            if isinstance(c, dict) and int(c.get("late") or 0) >= 60:
                items.append(("%s-%02d" % (ym, int(d)), "LATE60"))
        if items:
            out.append({"uid": int(st["uid"]), "name": st["name"],
                        "items": [(d, t, flags.get((int(st["uid"]), d, t), True)) for d, t in sorted(items)]})
    return out


def _flag_file(ym, P):
    return os.path.join(P.ATT_DIR, "review_%s.csv" % ym)


def _flag_rows(ym, P):
    try:
        with open(_flag_file(ym, P), newline="", encoding="utf-8-sig") as f:
            return [r for r in csv.DictReader(f) if (r.get("user_id") or "").strip().isdigit()]
    except FileNotFoundError:
        return []


def read_flags(ym, P):
    return {(int(r["user_id"]), (r.get("date") or "").strip(), (r.get("type") or "").strip().upper()):
            (r.get("informed") or "Y").strip().upper() != "N" for r in _flag_rows(ym, P)}


def save_flags(ym, res, P, not_informed):
    """Writes review_<ym>.csv (att_month_report's own shape). Lines of the file that are not on the list are kept as they are."""
    rows = {(int(r["user_id"]), (r.get("date") or "").strip(), (r.get("type") or "").strip().upper()):
            [r["user_id"], r.get("name") or "", (r.get("date") or "").strip(), (r.get("type") or "").strip().upper(),
             "N" if (r.get("informed") or "Y").strip().upper() == "N" else "Y"] for r in _flag_rows(ym, P)}
    n = 0
    for b in inform_rows(ym, res, P):
        for d, t, _i in b["items"]:
            no = "%d|%s|%s" % (b["uid"], d, t) in not_informed
            n += no
            rows[(b["uid"], d, t)] = [b["uid"], b["name"], d, t, "N" if no else "Y"]
    p = _flag_file(ym, P)
    tmp = p + ".s1495"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "name", "date", "type", "informed"])
        for k in sorted(rows, key=lambda k: (rows[k][1].lower(), k[1], k[2])):
            w.writerow(rows[k])
    if os.path.exists(p):
        st = os.stat(p)
        os.chmod(tmp, st.st_mode & 0o777)
    os.replace(tmp, p)
    return n


# --------------------------------------------------------------------------------------------------- where the month is ---
def gather(ym):
    P = _engine()
    res = P.compute(ym)
    con = _db()
    try:
        lr = con.execute("SELECT * FROM locked_run WHERE ym=?", (ym,)).fetchone()
        lr = dict(lr) if lr else {}
        locked = lr.get("status") == "locked"
        st = pack_status(ym, None if locked else res["staff"])
        steps = {r["step"]: dict(r) for r in con.execute("SELECT * FROM salary_month_step WHERE ym=?", (ym,))}
        c = {"ym": ym, "P": P, "res": res, "lr": lr, "locked": locked, "ended": SR.month_has_ended(ym),
             "s1": st.get("sheet1"), "s2": st.get("sheet2"), "stale": st.get("_stale") or {},
             "informed": steps.get("inform"), "closed": bool(res.get("ledger_closed")), "enforced": bool(res.get("enforced")),
             "open": unsettled(ym, res, con), "short": shortfalls(res), "settle": settle_rows(con, ym),
             "owed": ledger_owed(ym, con) if locked else {}, "items": items(ym, res, con, locked)}
    finally:
        con.close()
    c["now"] = (6 if locked else 1 if not c["s1"] else (3 if (c["informed"] or c["closed"]) else 2) if not c["closed"]
                else 4 if not c["s2"] else 5)
    c["done"] = {1: bool(c["s1"]) or locked, 2: bool(c["informed"]) or c["closed"] or locked, 3: c["closed"],
                 4: bool(c["s2"]) or locked, 5: locked, 6: False}
    return c


def waiting(c):
    """What still stands in the way of approving the attendance: [(text, href, link)]. These are the lock's own refusals, said early."""
    ym, P_ = c["ym"], SR.APP_PREFIX
    out = []
    if not c["ended"]:
        return [("%s is still running. It can be approved from 1 %s." % (mon(ym), mon(next_ym(ym))), "", "")]
    con = SR.get_db()
    try:
        blk = SR.approval_blockers(con, ym)
        n = con.execute("SELECT COUNT(*) FROM present_request WHERE reg_date LIKE ? AND status IN ('pending','verified')",
                        (ym + "-%",)).fetchone()[0]
    except Exception:                                                    # noqa: BLE001 -- a young database
        n = 0
    finally:
        con.close()
    if n:
        out.append(("%d attendance request%s waiting." % (n, "" if n == 1 else "s"), "%s/review?ym=%s" % (P_, ym), "Open"))
    days = blk["missing"] + blk["draft"]
    if days:
        out.append(("%d day%s of the register not approved: %s" % (
            len(days), "" if len(days) == 1 else "s", ", ".join(day_mon(d) for d in sorted(days)[:6]) + (" …" if len(days) > 6 else "")),
            "%s/?d=%s" % (P_, sorted(days)[0]), "Open the first"))
    ac = sys.modules.get("att_correction")
    if ac is not None and getattr(ac, "SR", None) is not None:
        try:
            m = ac.lock_blocker(ym)
        except Exception as ex:                                          # noqa: BLE001
            m = "could not be read (%s)" % type(ex).__name__
        if m:
            out.append(("%s's attendance correction sheet is not approved yet." % mon(ym), "%s/attcorr?ym=%s" % (P_, ym), "Open the sheet"))
    if not c["enforced"]:
        out.append(("%s is a preview month in Settings, so it cannot be locked." % mon(ym), P_ + "/salary/policy-settings", "Settings"))
    return out


# ------------------------------------------------------------------------------------------------------------ the page ---
CSS = """
.sm,.sm *{box-sizing:border-box} .sm{font-family:'Segoe UI',Roboto,Arial,sans-serif;font-size:15px;line-height:1.4;color:#eef3f7;
 padding:18px 22px 14px;display:flex;flex-direction:column;gap:14px}
.sm a{color:#8fc3ff;font-weight:700;text-decoration:none}
.sm .hd{display:flex;align-items:center;gap:22px;flex-wrap:wrap} .sm .hd b{font-size:22px;flex:1;min-width:90px}
.sm .hd input{min-height:40px;border:1px solid #4a6a85;border-radius:9px;background:#0b1b29;color:#fff;font-size:15px;font-weight:700;font-family:inherit;padding:0 10px;color-scheme:dark}
.sm .st{display:flex;gap:8px} .sm .st a{flex:1;display:flex;align-items:center;gap:8px;min-height:46px;padding:4px 10px;border-radius:10px;
 border:1px solid #24405a;color:#a9bccd;font-weight:600;line-height:1.2}
.sm .st a.d{color:#eef3f7;font-weight:800} .sm .st a.n{color:#eef3f7;font-weight:800;border-color:#d9a441;background:#12293d}
.sm .st i{font-style:normal;width:24px;height:24px;border-radius:12px;background:#22384b;font-size:13px;font-weight:800;display:flex;align-items:center;
 justify-content:center;flex:none} .sm .st a.d i{background:#1f7a4d;color:#fff} .sm .st a.n i{background:#d9a441;color:#1b1200}
.sm .bar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;min-height:46px} .sm .bar .say{flex:1;min-width:240px;font-size:16px}
.sm .bar form{margin:0;display:flex;gap:10px;flex-wrap:wrap}
.sm button,.sm a.b{min-height:46px;padding:8px 16px;border:0;border-radius:10px;background:#1f7a4d;color:#fff;font-size:15px;font-weight:800;font-family:inherit;
 cursor:pointer;display:inline-flex;align-items:center;justify-content:center}
.sm button.g,.sm a.g{background:transparent;border:1px solid #4a6a85;color:#eef3f7} .sm button.o{background:#c2410c;border:1px solid #fff}
.sm button:disabled{background:#22384b;color:#a9bccd;cursor:default} .sm button.t{background:transparent;color:#8fc3ff;min-height:40px;padding:0 8px}
.sm .box{border:1px solid #d9a441;border-radius:12px;background:#12293d;padding:14px 16px;display:flex;flex-direction:column;gap:12px}
.sm .msg{border-radius:10px;padding:10px 14px;background:#174a33;border:1px solid #2f9c68} .sm .err{background:#4a1d1d;border-color:#c25b5b}
.sm .wait{display:flex;align-items:center;gap:10px;flex-wrap:wrap;border-top:1px solid #24405a;padding-top:8px} .sm .wait span{flex:1;min-width:220px}
.sm .two{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));column-gap:40px}
.sm .who{display:flex;align-items:center;gap:8px;flex-wrap:wrap;min-height:54px;border-top:1px solid #24405a;padding:4px 0} .sm .who b{width:86px}
.sm .who label{position:relative;cursor:pointer} .sm .who input{position:absolute;opacity:0;width:1px;height:1px}
.sm .who span{display:inline-flex;align-items:center;min-height:44px;padding:0 10px;border-radius:9px;background:#2b465e;color:#fff;font-weight:800}
.sm .who input:checked+span{background:#c9382d} .sm .who input:focus-visible+span{outline:3px solid #ffd868}
.sm table{border-collapse:collapse;width:100%} .sm th{color:#a9bccd;font-size:13px;font-weight:600;text-align:right;padding:4px 10px}
.sm td{height:38px;border-top:1px solid #24405a;padding:4px 10px;text-align:right} .sm th:first-child,.sm td:first-child{text-align:left;font-weight:800}
.sm tr.tot td{border-top:2px solid #4a6a85;font-weight:800;font-size:16px} .sm td small{color:#a9bccd}
.sm table.sw{color:#eef3f7;background:none} .sm table.sw th,.sm table.sw td{background:none;border:0;text-align:left;font-size:15px;color:#eef3f7;white-space:normal}
.sm table.sw th{font-size:13px;color:#a9bccd;padding-left:10px} .sm table.sw td{border-top:1px solid #31506b} .sm table.sw .y{color:#7fe0ae;font-weight:800} .sm table.sw .nt{color:#ffd27a;font-weight:800}
.sm .set{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;align-items:start}
.sm .one{border:1px solid #31506b;border-radius:10px;background:#0b1b29;padding:12px;display:flex;flex-direction:column;gap:10px;margin:0}
.sm .one .h{display:flex;justify-content:space-between;font-size:16px;font-weight:800} .sm .one .h span{color:#ffa99e}
.sm .ch{display:flex;gap:8px;flex-wrap:wrap} .sm .ch button{background:transparent;border:1px solid #4a6a85;min-height:44px;padding:0 12px;font-size:14px}
.sm .ch button.on{background:#2563eb;border-color:#2563eb}
.sm .one label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#a9bccd}
.sm .one input{min-height:46px;border:1px solid #4a6a85;border-radius:9px;background:#0b1b29;color:#fff;font-size:22px;font-weight:700;font-family:inherit;padding:0 12px;width:100%}
.sm .tt{display:flex;gap:40px;flex-wrap:wrap;border-top:1px solid #31506b;padding-top:12px} .sm .tt div{font-size:14px;color:#a9bccd}
.sm .tt b{display:block;font-size:20px;color:#eef3f7} .sm .tt div:first-child b{font-size:28px}
.sm .ft{display:flex;gap:18px;flex-wrap:wrap;font-size:14px} .sm .mu{color:#a9bccd;font-size:14px} .sm .red{color:#ffc2ba}
.sm input.why{min-height:46px;border:1px solid #4a6a85;border-radius:9px;background:#0b1b29;color:#fff;font:inherit;padding:0 12px}
@media(max-width:760px){.sm{padding:12px} .sm .st{flex-direction:column} .sm .st a{flex:none;width:100%} .sm .bar form,.sm .bar button,.sm .bar a.b{flex:1}
 .sm .bar .say{flex-basis:100%} .sm .tt{gap:20px} .sm td,.sm th{padding:4px 5px}}
"""
# the sheet inside the page: on screen only. In print the page is the sheet's own, exactly as before.
SHEET_CSS = """
@media screen{ body{margin:0;background:#0b1b29} .nav,.doorbtn.back,.doorbtn.warn,.banner.enf{display:none}
 .smsheet{margin:0 22px 22px;padding:16px;border-radius:10px;background:#faf8f4;color:#222} }
@media screen and (min-width:1000px){ .smsheet th,.smsheet td,.smsheet .gcell{font-size:13px;padding:5px 6px} .smsheet th{white-space:normal;line-height:1.25}
 .smsheet table.wide th,.smsheet table.wide td,.smsheet table.s3t th,.smsheet table.s3t td{font-size:12px;padding:5px 4px} }
@media screen and (max-width:760px){ .smsheet{margin:0 8px 14px;padding:8px} }
@media print{ .sm{display:none} .smsheet{margin:0;padding:0} }
"""
JS = """<script>
document.querySelectorAll('.sm [data-two]').forEach(function(b){var first=b.textContent;b.addEventListener('click',function(ev){
 if(b.dataset.ready){return} ev.preventDefault();b.dataset.ready='1';b.textContent=b.dataset.two;b.classList.add('o');
 var s=b.form.querySelector('[name=sure]');if(s)s.value='1';
 setTimeout(function(){delete b.dataset.ready;b.textContent=first;b.classList.remove('o');if(s)s.value=''},8000)})});
document.querySelectorAll('.sm form').forEach(function(f){f.addEventListener('submit',function(){setTimeout(function(){f.querySelectorAll('button').forEach(function(b){b.disabled=true})},0)})});
document.querySelectorAll('.sm form[data-short]').forEach(function(f){var s=+f.dataset.short,m=f.dataset.to,i=f.querySelector('[name=perk]'),g=f.querySelector('.go');
 function n(x){return x.toLocaleString('en-IN')}
 function draw(){var p=Math.max(0,Math.min(s,parseInt(String(i.value).replace(/[^0-9]/g,''),10)||0));
  g.textContent=!p?'Move '+n(s)+' to '+m:p>=s?'Forgive '+n(s)+' as a perk':'Perk '+n(p)+', move '+n(s-p)+' to '+m}
 f.querySelectorAll('.ch button').forEach(function(b){b.addEventListener('click',function(){
  if(b.dataset.all){i.value=s}else{b.classList.toggle('on');var t=0;f.querySelectorAll('.ch button.on').forEach(function(x){t+=+x.dataset.rs});i.value=t?Math.min(t,s):''}
  draw()})});i.addEventListener('input',draw);draw()});
</script>"""


def money(n):
    return "{:,}".format(int(n))


def head(c, step, say="", acts="", msg="", err="", extra=""):
    ym, P_ = c["ym"], SR.APP_PREFIX
    st = []
    for i, t in enumerate(STEPS, 1):
        cls = "n" if i == step else "d" if c["done"].get(i) else ""
        st.append('<a class="%s" href="%s"%s><i>%s</i>%s</a>' % (cls, e(flow_url(ym, i)), ' aria-current="step"' if i == step else "",
                                                               "&#10003;" if (c["done"].get(i) and i != step) else i, t))
    links = [('%s/' % P_, "Daily register"), ('%s/salary/advances' % P_, "Staff advances"), ('%s/salary/earlybig?ym=%s' % (P_, ym), "Early exits"),
             ('%s/salary/scenario?ym=%s' % (P_, ym), "What if"), ('%s/salary/flow/verify?ym=%s' % (P_, ym), "Absent days to check"), ("/ledger/", "Ledger")]
    return ('<div class="sm"><div class="hd"><b>Salary</b><a href="https://followup.dr-manoj.in/portal">&larr; Portal</a>'
            '<a href="%s/salary/policy-settings">Fines settings</a>'
            '<form method="get" action="%s/salary/flow" style="margin:0"><input type="month" name="ym" value="%s" aria-label="Month" '
            'onchange="if(this.value)this.form.submit()"></form></div><nav class="st" aria-label="Steps">%s</nav>%s%s'
            '<div class="bar"><div class="say">%s</div>%s</div>%s<div class="ft">%s</div></div>'
            % (P_, P_, e(ym), "".join(st), '<div class="msg" role="status">%s</div>' % e(msg) if msg else "",
               '<div class="msg err" role="alert">%s</div>' % e(err) if err else "", say, acts, extra,
               "".join('<a href="%s">%s</a>' % (e(h), t) for h, t in links)))


def page(c, step, **kw):
    """A step with no sheet under it."""
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>Salary %s</title><style>body{margin:0;background:#0b1b29}%s</style></head><body>%s%s</body></html>"
            % (e(c["ym"]), CSS, head(c, step, **kw), JS))


def over(doc, c, step, **kw):
    """The step drawn above one of the salary engine's own sheets."""
    i = doc.index("<body>") + 6
    j = doc.rindex("</body>")
    h = doc.index("</head>")
    return (doc[:h] + "<style>" + CSS + SHEET_CSS + "</style>" + doc[h:i] + head(c, step, **kw)
            + '<div class="smsheet">' + doc[i:j] + "</div>" + JS + doc[j:])


def form(path, c, buttons, **hidden):
    return ('<form method="post" action="%s%s"><input type="hidden" name="ym" value="%s"><input type="hidden" name="sure" value="">%s%s</form>'
            % (SR.APP_PREFIX, path, e(c["ym"]), "".join('<input type="hidden" name="%s" value="%s">' % (e(k), e(v)) for k, v in hidden.items()), buttons))


def stale_words(c, sheet):
    o = c["stale"].get(sheet)
    return "" if not o else "The figures changed after you approved on %s. " % e(day_mon((o.get("approved_ts") or "2026-01-01")[:10]))


def staff_word(ym):
    """S1807 (D1797): what each staff member answered about his no-punch days. Shown only; it never holds the approval."""
    np = sys.modules.get("no_punch")
    if np is None or getattr(np, "SR", None) is None:
        return ""
    con = SR.get_db()
    try:
        rows = np.answers(con, ym)
    except Exception as ex:                                              # noqa: BLE001 -- the step stands without it
        print("salary_month: the staff's answers could not be read: %s" % type(ex).__name__, file=sys.stderr)
        return '<div class="wait"><span>The staff\'s answers about their no-punch days cannot be read just now.</span></div>'
    finally:
        con.close()
    if not rows:
        return ""
    dd = lambda ds: ", ".join(str(int(d[8:10])) for d in ds)             # noqa: E731
    todo = [r for r in rows if r["left"] and not r["at"]]
    tr = ""
    for r in rows:
        said = ("<small>all %d asked</small>" % len(r["asked"]) if not r["left"] and r["asked"] else "<small>nothing left to answer</small>" if not r["left"] else
                '<span class="y">Yes, %d absent</span> <small>%s, %s</small>' % (len(r["left"]), e(day_mon(r["at"][:10])), e(r["at"][11:16])) if r["at"] else '<span class="nt">Not yet</span>')
        tr += "<tr><td>%s</td><td>%d</td><td>%s%s</td><td>%s</td><td>%s</td></tr>" % (
            e(r["name"]), r["n"], e(dd(r["asked"])) or "&ndash;", " <small>refused: %s</small>" % e(dd(r["no"])) if r["no"] else "", e(dd(r["left"])) or "&ndash;", said)
    return ('<div class="box"><div><b>Staff\'s own answer about their no-punch days.</b> %s <span class="mu">Their word only: it changes no day and no pay.</span></div>'
            '<div style="overflow-x:auto"><table class="sw"><tr><th>Staff</th><th>No punch</th><th>Says worked</th><th>Other days</th><th>Confirmed absent</th></tr>%s</table></div></div>'
            % (e("Everyone has answered." if not todo else "%d of %d not yet: %s." % (len(todo), len(rows), ", ".join(r["name"] for r in todo))), tr))


# ------------------------------------------------------------------------------------------------------- the six steps ---
def step1(c, msg, err):
    ym, P, P_ = c["ym"], c["P"], SR.APP_PREFIX
    doc = P.sheet1_html(dict(c["res"], notes=[n for n in c["res"].get("notes") or [] if "has NOT been closed" not in n]), doors=True, prefix=P_)
    try:
        blocks, ok, _d = SR._verify_blocks(ym)
        n = sum(len(b["rows"]) for b in blocks)
    except Exception:                                                    # noqa: BLE001
        ok, n = False, 0
    say = "The punch machine's data cannot be read just now." if not ok else "<b>%d day%s still absent.</b>" % (n, "" if n == 1 else "s")
    acts = ('<a class="b g" href="%s/salary/flow/sheet1?ym=%s&amp;print=1" target="_blank" rel="noopener">Print</a>'
            '<a class="b g" href="%s/fixabsents?ym=%s">Fix absents</a>' % (P_, e(ym), P_, e(ym)))
    extra = ""
    if c["s1"]:
        say += " Approved by %s on %s." % (e(c["s1"]["approved_by"]), e(day_mon(c["s1"]["approved_ts"][:10])))
    elif not c["locked"]:
        w = waiting(c)
        say = stale_words(c, "sheet1") + ("No requests waiting. " if not w else "") + say
        extra = "".join('<div class="wait"><span>%s</span>%s</div>' % (e(t), '<a class="b g" href="%s">%s</a>' % (e(h), e(l)) if h else "")
                        for t, h, l in w)
        acts += form("/salary/flow/approve", c, '<button%s>Approve attendance</button>' % (" disabled" if w else ""), sheet="sheet1")
    con = SR.get_db()
    try:
        SR._remark_table(con)
        rem = [dict(r) for r in con.execute(
            "SELECT m.*, s.name AS name FROM month_remark m LEFT JOIN staff s ON s.staff_id=m.staff_id WHERE m.ym=? AND m.status='open' "
            "ORDER BY m.reg_date", (ym,))]
    except Exception:                                                    # noqa: BLE001
        rem = []
    finally:
        con.close()
    for r in rem:
        extra += ('<div class="wait"><span><b>%s</b>, %s: %s</span>%s</div>'
                  % (e(r["name"] or r["staff_id"]), e(day_mon(r["reg_date"])), e(r["remark"]),
                     form("/salary/flow/remark-done", c, '<button class="g">Seen</button>', sid=r["staff_id"], d=r["reg_date"])))
    if not c["locked"]:
        extra += staff_word(ym)
    return over(doc, c, 1, say=say, acts=acts, msg=msg, err=err, extra=extra)


def step2(c, msg, err):
    rows = inform_rows(c["ym"], c["res"], c["P"])
    ro = c["locked"]
    body = "".join('<div class="who"><b>%s</b>%s</div>' % (e(b["name"]), "".join(
        '<label><input type="checkbox" name="no" value="%d|%s|%s"%s%s><span>%s%s</span></label>'
        % (b["uid"], d, t, "" if i else " checked", " disabled" if ro else "", e(day_mon(d)), " late" if t == "LATE60" else "")
        for d, t, i in b["items"])) for b in rows)
    if not rows:
        return page(c, 2, say="Nobody was absent without leave in %s." % mon(c["ym"]), msg=msg, err=err,
                    acts="" if ro else form("/salary/month/inform", c, '<button name="do" value="skip">Next</button>'))
    s = c["informed"]
    say = "%sClick a date only if they did NOT inform. Red means they did not." % (
        "" if not s else "%s on %s. " % ("Saved" if s["how"] == "save" else "Skipped", e(day_mon(s["ts"][:10]))))
    if not ro and c["closed"] and c["s2"]:
        say += " Saving a change asks for the money sheet's approval again."
    inner = '<div class="two">%s</div>' % body
    if ro:
        return page(c, 2, say=say, msg=msg, err=err, extra='<div class="box">%s</div>' % inner)
    return page(c, 2, say=say, msg=msg, err=err, extra=form(
        "/salary/month/inform", c, '<div class="box">%s<div class="bar"><div class="say"></div><button class="g" name="do" value="skip">Skip</button>'
        '<button name="do" value="save">Save</button></div></div>' % inner))


def close_table(c, L):
    """What the close takes (or took), person by person: the ledger's own plan."""
    ym = c["ym"]
    rows = L.load_ledger()
    plan = L.month_plan(ym)
    if plan.get("error"):
        raise ValueError(plan["error"])
    bal = {}
    for a in L.open_advances():
        if L.advance_against_month(a["issue"]) <= ym:
            b = bal.setdefault(a["issue"]["staff"], [0, 0])
            b[0] += 1
            b[1] += a["balance"]
    if not plan["closed"]:
        for r in plan["rows"]:
            if r["category"] == "ADVANCE_INSTALMENT" and r["staff"] in bal:
                bal[r["staff"]][1] += int(r["amount"])
    names = sorted(set(bal) | {r["staff"] for r in plan["rows"]}, key=str.lower)
    out, t1, t2 = [], 0, 0
    for nm in names:
        pf = L.plan_for_staff(nm, plan, rows)
        left = bal.get(nm, [0, 0])[1]
        held = "".join("<br><small>Rs %s not taken this month: the salary cannot carry it</small>" % money(x["rs"])
                       for x in pf["lines"] if x.get("held") and not x["what"].startswith("added"))
        n = len([x for x in pf["lines"] if not x.get("held") and not x["what"].startswith("interest")])
        out.append("<tr><td>%s</td><td>%s%s</td><td>%s</td><td>%s</td></tr>"
                   % (e(nm), "%d advance%s" % (n, "" if n == 1 else "s") if n else "", held, money(pf["take"]), money(left)))
        t1 += int(pf["take"])
        t2 += left
    head_ = "<tr><th>Staff</th><th>Advance or loan</th><th>Cut in %s</th><th>Left after</th></tr>" % mon(ym)
    if not out:
        return '<div class="mu">Nobody has an advance or a loan to cut in %s.</div>' % mon(ym)
    return "<table>%s%s<tr class='tot'><td>Total</td><td></td><td>%s</td><td>%s</td></tr></table>" % (head_, "".join(out), money(t1), money(t2))


def step3(c, msg, err):
    ym = c["ym"]
    L = _ledger(c["P"])
    try:
        tab = close_table(c, L)
    except ValueError:
        newest = L.next_close_month()
        return page(c, 3, say="%s is the next month to close. %s can be closed after it." % (mon_year(newest), mon_year(ym)) if newest < ym
                    else "The ledger has no plan for %s." % mon_year(ym), msg=msg, err=err)
    if c["closed"]:
        return page(c, 3, say="<b>%s is closed.</b> These cuts are on the money sheet." % mon(ym), msg=msg, err=err, extra='<div class="box">%s</div>' % tab)
    extra, btn, allow = "", "Close %s" % mon(ym), ""
    pend = L.pending_for_month(ym)
    if pend:
        extra = "".join('<div class="wait"><span>%s: %s, Rs %s, %s. Not approved yet.</span></div>'
                        % (e(r["staff"]), e(L.CATEGORIES[r["category"]][0]), money(abs(r["amount"])), e(day_mon(r["date_from"]))) for r in pend)
        extra += '<div class="wait"><span>Closed now, %s left out of %s.</span><a class="b g" href="/ledger/pending">Approve or reject</a></div>' % (
            "this entry is" if len(pend) == 1 else "these entries are", mon(ym))
        btn, allow = "Close without %s" % ("it" if len(pend) == 1 else "them"), "1"
    if not c["ended"]:
        say, acts = "%s is still running. It can be closed from 1 %s." % (mon(ym), mon(next_ym(ym))), ""
    else:
        say = "These cuts go on the money sheet. Runs once."
        acts = form("/salary/month/close", c, '<button data-two="Click again to close %s">%s</button>' % (mon(ym), btn), allow_pending=allow)
    return page(c, 3, say=say, acts=acts, msg=msg, err=err, extra='%s<div class="box">%s</div>' % (extra, tab))


def private_names(c):
    want = c["P"].private_loan_names(c["res"].get("settings") or {})
    return [st["name"] for st in c["res"]["staff"] if str(st["name"]).strip().lower() in want and st.get("priv")]


def step4(c, msg, err, staff=None):
    ym, P, P_ = c["ym"], c["P"], SR.APP_PREFIX
    doc = P.sheet2_html(c["res"], doors=True, prefix=P_, staff=staff)
    pr = '<button type="button" class="g" onclick="window.print()">Print</button>'
    if staff:
        for s in c["short"]:
            if s["name"].strip().lower() == staff.strip().lower() and s["cover"] and ym >= SETTLE_FROM:
                was = P.inr((s["st"].get("priv") or {}).get("paid") or 0)
                doc = doc.replace("Rs %s paid to him" % was, "Rs %s set against this month&#39;s shortfall, Rs %s paid to him" % (money(s["cover"]), money(s["paid"])))
        return over(doc, c, 4, say="%s&#39;s private page" % e(staff), acts='<a class="b g" href="%s">Back to the money sheet</a>%s' % (e(flow_url(ym, 4)), pr),
                    msg=msg, err=err)
    acts = "".join('<a class="b g" href="%s/salary/flow/sheet2?ym=%s&amp;staff=%s">%s&#39;s page</a>' % (P_, e(ym), e(urllib.parse.quote(n)), e(n))
                   for n in private_names(c)) + pr
    neg = [s["name"] for s in c["short"]]
    say = ""
    if neg:
        say = '<b class="red">%d salar%s below zero:</b> %s.%s' % (len(neg), "y is" if len(neg) == 1 else "ies are", e(" and ".join(neg) if len(neg) < 3 else ", ".join(neg)),
                                                                  " Settle them in the next step." if ym >= SETTLE_FROM and not c["locked"] else "")
    if c["locked"]:
        say = "%s is locked. %s" % (mon(ym), say)
    elif not c["closed"]:
        say = "The advances are not closed yet, so nothing is cut here. Do step 3 first."
        acts += "<button disabled>Approve money sheet</button>"
    elif c["s2"]:
        say = "Approved by %s on %s. %s" % (e(c["s2"]["approved_by"]), e(day_mon(c["s2"]["approved_ts"][:10])), say)
    else:
        say = stale_words(c, "sheet2") + say
        acts += form("/salary/flow/approve", c, "<button>Approve money sheet</button>", sheet="sheet2")
    return over(doc, c, 4, say=say, acts=acts, msg=msg, err=err)


def settle_card(c, s):
    ym, st = c["ym"], s["st"]
    to = mon(next_ym(ym))
    r = settled(s, c["settle"])
    if r:
        return ('<div class="one"><div class="h" style="align-items:center"><div>&#10003; %s <span style="color:#eef3f7;font-weight:400">%s</span></div>%s</div></div>'
                % (e(s["name"]), e(settle_words(r, ym)), form("/salary/month/settle", c, '<button class="t" name="do" value="undo">Undo</button>', staff=s["name"])))
    chips = []
    for lab, v in (("Late", float(st.get("collect") or 0) + float(st.get("prior_collect") or 0)), ("Uniform", st.get("dress_rs")), ("I-card", st.get("icard_rs")),
                   ("Absence fine", float(st.get("fine_uninf") or 0) + float(st.get("fine_exc") or 0)), ("Leave", st.get("leave_amt"))):
        v = int(round(float(v or 0)))
        if v > 0:
            chips.append('<button type="button" data-rs="%d">%s %s</button>' % (v, lab, money(v)))
    chips.append('<button type="button" data-all="1">All %s</button>' % money(s["short"]))
    note = ('<div class="mu">Rs %s of it is met by his loan instalment, which was not taken this month. Rs %s is left to settle.</div>'
            % (money(s["cover"]), money(s["short"]))) if s["cover"] else ""
    return ('<form class="one" method="post" action="%s/salary/month/settle" data-short="%d" data-to="%s"><input type="hidden" name="ym" value="%s">'
            '<input type="hidden" name="staff" value="%s"><input type="hidden" name="short" value="%d"><div class="h"><b>%s</b><span>&minus;Rs %s</span></div>%s'
            '<div class="mu">Forgive as a perk, if you want</div><div class="ch">%s</div><label>Perk amount (Rs)<input name="perk" inputmode="numeric" autocomplete="off" value=""></label>'
            '<button class="go" name="do" value="settle">Move %s to %s</button></form>'
            % (SR.APP_PREFIX, s["short"], to, e(ym), e(s["name"]), s["short"], e(s["name"]), money(s["need"]), note, "".join(chips), money(s["short"]), to))


def totals(c, cash=None):
    rows = [it["r"] for it in c["items"] if it["r"]]
    paid = 0
    if cash is None:
        cash = cash_total(c["res"])
        own = {id(s["st"]): s["paid"] for s in c["short"]}
        paid = sum(own.get(id(st), float((st.get("priv") or {}).get("paid") or 0)) for st in c["res"]["staff"])
    return ('<div class="tt"><div>Cash to hand over<b>Rs %s</b></div><div>Moved to %s<b>Rs %s</b></div><div>Given as perks<b>Rs %s</b></div>%s</div>'
            % (money(cash), mon(next_ym(c["ym"])), money(sum(r["carry"] for r in rows)), money(sum(r["perk"] for r in rows)),
               '<div>On the private page, besides<b>Rs %s</b></div>' % money(paid) if paid >= 1 else ""))


def step5(c, msg, err):
    ym, u = c["ym"], c["u"]
    if c["locked"]:
        return step6(c, msg, err)
    miss = []
    if not c["ended"]:
        miss.append("%s is still running" % mon(ym))
    for ok, t in ((c["s1"], "the attendance is not approved"), (c["closed"], "the advances are not closed"), (c["s2"], "the money sheet is not approved")):
        if not ok:
            miss.append(t)
    live = ym >= SETTLE_FROM and c["closed"]
    cards = "".join(settle_card(c, s) for s in c["short"] if s["short"] > 0) if live else ""
    for s in c["short"]:
        if live and not s["short"]:
            cards += '<div class="one"><div class="h"><b>%s</b></div><div class="mu">Rs %s below zero, met by his loan instalment, which was not taken. Hand him Rs %s.</div></div>' % (
                e(s["name"]), money(s["need"]), money(s["paid"]))
    n = len(c["open"])
    if miss:
        say = "Not ready to lock: %s." % ", ".join(miss)
    elif n:
        say = "<b>%d salar%s below zero.</b> Settle %s." % (n, "y is" if n == 1 else "ies are", "it" if n == 1 else "each one")
    else:
        say = "Ready to lock."
    if not u["caps"].get("lock"):
        acts = ""
    elif miss or n:
        acts = "<button disabled>Lock %s</button>" % mon(ym)
    else:
        acts = form("/salary/lock", c, '<button data-two="Click again to lock %s">Lock %s</button>' % (mon(ym), mon(ym)))
    return page(c, 5, say=say, acts=acts, msg=msg, err=err,
                extra='<div class="box">%s%s</div>' % ('<div class="set">%s</div>' % cards if cards else "", totals(c)))


def step6(c, msg, err):
    ym, P, u = c["ym"], c["P"], c["u"]
    extra = ""
    if c["locked"]:
        lr = c["lr"]
        doc = lr.get("report_html") or ""
        if "<body>" not in doc or "</body>" not in doc or "</head>" not in doc:
            doc = P.sheets34_html(c["res"], approved=True, prefix=SR.APP_PREFIX)
        say = "<b>%s is locked</b> by %s on %s, %s." % (mon(ym), e(lr.get("locked_by")), e(day_mon(lr["locked_ts"][:10])), e(lr["locked_ts"][11:16]))
        if c["owed"]:
            extra += ('<div class="wait"><span class="red"><b>Not in the staff ledger yet:</b> %s.</span>%s</div>'
                      % (e("; ".join("%s %s %s" % (s, "perk" if k == "perk" else "moved to " + mon(next_ym(ym)), money(a)) for (s, k), a in sorted(c["owed"].items()))),
                         form("/salary/month/write", c, "<button>Write it now</button>") if u["caps"].get("lock") else ""))
        try:
            snap, _why = SR.locked_snapshot(lr.get("report_html"), lr["total_payout"])
            diffs = SR.locked_differences(snap, c["res"]["staff"], P.money) if snap else []
        except Exception:                                                # noqa: BLE001
            snap, diffs = None, []
        if diffs:
            extra += ('<details class="mu"><summary>The figures behind %d salar%s have moved since the lock. Nothing here is paid or changed.</summary>%s</details>'
                      % (len(diffs), "y" if len(diffs) == 1 else "ies",
                         "".join("<div>%s: locked %s, today %s. %s</div>" % (e(d["name"]), e(d["locked"]), e(d["today"]), e(d["moved"])) for d in diffs)))
        if ym >= SETTLE_FROM:
            extra += totals(c, sum(max(0, int(round(r["vals"]["net"]))) for r in snap)) if snap else ""
        if u["caps"].get("lock"):
            extra += ('<details class="mu"><summary>Unlock %s</summary>%s</details>'
                      % (mon(ym), form("/salary/unlock", c, '<input class="why" name="reason" required placeholder="Why" aria-label="Why"><button class="g" data-two="Click again to unlock">Unlock</button>')))
    else:
        final = bool(c["s1"] and c["s2"])
        doc = final_sheets(P.sheets34_html(c["res"], approved=final, prefix=SR.APP_PREFIX), c["items"], ym, P)
        doc = doc.replace("FINAL — computed on the approved pack", "NOT FINAL — %s is not locked yet" % mon(ym))
        say = "<b>Not final.</b> %s is not locked yet." % mon(ym)
    doc = doc.replace('<a class="doorbtn" href="javascript:window.print()">&#128424; Print / save as PDF</a>', "")
    return over(doc, c, 6, say=say, acts='<button type="button" onclick="window.print()">Print / save as PDF</button>', msg=msg, err=err, extra=extra)


DRAW = {1: step1, 2: step2, 3: step3, 4: step4, 5: step5, 6: step6}


# ------------------------------------------------------------------------------------------------------------ the doors ---
def _ym():
    ym = (request.values.get("ym") or SR._default_salary_ym()).strip()
    return ym if SR._valid_ym(ym) else SR._default_salary_ym()


def _send(doc):
    return doc, 200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}


def _guard(name):
    """Draw; on a fault, the register's own page of the same name (it is still underneath), and one line on stderr."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapped(*a, **k):
            u = SR.current_user(request)
            if not u or not (u.get("caps") or {}).get("salary"):
                return ORIG[name](*a, **k)                               # its own sign-in / refusal
            try:
                return fn(u)
            except Exception as ex:                                      # noqa: BLE001
                print("salary_month %s: %s: %s" % (name, type(ex).__name__, ex), file=sys.stderr)
                return ORIG[name](*a, **k)
        return wrapped
    return deco


def view_flow(u):
    ym = _ym()
    c = gather(ym)
    c["u"] = u
    try:
        step = int(request.args.get("step") or 0)
    except ValueError:
        step = 0
    return _send(DRAW[step if step in DRAW else c["now"]](c, (request.args.get("msg") or "")[:300], (request.args.get("err") or "")[:600]))


def _sheet(step):
    def view(u):
        if step == 1 and request.args.get("print"):
            return ORIG["salary_flow_sheet1"]()                          # the print copy, as it always was
        c = gather(_ym())
        c["u"] = u
        who = (request.args.get("staff") or "").strip() if step == 4 else ""
        return _send(step4(c, "", "", who) if who else DRAW[step](c, "", ""))
    return view


def view_desk(u):
    return redirect(flow_url(_ym(), err=(request.args.get("err") or "")[:600]))


def post_approve(u):
    ym = _ym()
    sheet = (request.form.get("sheet") or "").strip()
    if sheet not in ("sheet1", "sheet2"):
        return redirect(flow_url(ym))
    c = gather(ym)
    step = 1 if sheet == "sheet1" else 4
    if c["locked"]:
        return redirect(flow_url(ym, 6, err="%s is locked." % mon(ym)))
    if sheet == "sheet1":
        w = waiting(c)
        if w:
            return redirect(flow_url(ym, 1, err="Not approved. " + w[0][0]))
    elif not (c["s1"] and c["closed"]):
        return redirect(flow_url(ym, 4, err="Not approved. Do steps 1 and 3 first."))
    con = SR.get_db()
    SR._pack_table(con)
    con.execute("INSERT OR REPLACE INTO pack_approval (ym, sheet, approved_by, approved_ts, fig_hash) VALUES (?,?,?,?,?)",
                (ym, sheet, u["user"], SR._now(), att_hash(c["res"]["staff"]) if sheet == "sheet1" else SR._fig_hash(c["res"]["staff"])))
    SR._audit(con, "salary", ym, "pack_approve", "", sheet, u["user"])
    con.commit()
    con.close()
    return redirect(flow_url(ym, None, msg="%s approved." % ("Attendance" if step == 1 else "Money sheet")))


def _salary_post(fn):
    """A door that writes: signed in with the salary right, and never a bare error page."""
    @functools.wraps(fn)
    def wrapped(*a, **k):
        u = SR.current_user(request)
        ym = _ym()
        try:
            return fn(u, ym)
        except Exception as ex:                                          # noqa: BLE001
            print("salary_month %s: %s: %s" % (fn.__name__, type(ex).__name__, ex), file=sys.stderr)
            return redirect(flow_url(ym, err="Not done. %s" % ex))
    return wrapped


@_salary_post
def post_inform(u, ym):
    c = gather(ym)
    if c["locked"]:
        return redirect(flow_url(ym, 6, err="%s is locked." % mon(ym)))
    how = "save" if request.form.get("do") == "save" else "skip"
    n = save_flags(ym, c["res"], c["P"], set(request.form.getlist("no"))) if how == "save" else 0
    con = _db()
    con.execute("INSERT OR REPLACE INTO salary_month_step(ym, step, how, by_user, ts) VALUES(?,'inform',?,?,?)", (ym, how, u["user"], SR._now()))
    SR._audit(con, "salary", ym, "inform_" + how, "", "%d not informed" % n if how == "save" else "", u["user"])
    con.commit()
    con.close()
    return redirect(flow_url(ym, None if not c["closed"] else 4, msg=("Saved. %d did not inform." % n) if how == "save" else ""))


@_salary_post
def post_close(u, ym):
    if request.form.get("sure") != "1":
        return redirect(flow_url(ym, 3, err="Click the button twice to close %s." % mon(ym)))
    P = _engine()
    L = _ledger(P)
    stop = L.close_blockers(ym, allow_pending=request.form.get("allow_pending") == "1")
    if stop:
        return redirect(flow_url(ym, 3, err="Not closed. %s" % "; ".join(stop)))
    if ym != L.next_close_month():
        return redirect(flow_url(ym, 3, err="Not closed. %s is the next month to close." % mon_year(L.next_close_month())))
    _out, n = L.close_month(L.load_users(), u["user"], ym)
    L.close_report(ym)
    con = _db()
    SR._audit(con, "salary", ym, "ledger_close", "", "%d rows" % n, u["user"])
    con.commit()
    con.close()
    return redirect(flow_url(ym, 4, msg="%s is closed." % mon(ym)))


@_salary_post
def post_settle(u, ym):
    c = gather(ym)
    if c["locked"]:
        return redirect(flow_url(ym, 6, err="%s is locked." % mon(ym)))
    name = (request.form.get("staff") or "").strip()
    s = next((x for x in c["short"] if x["name"] == name and x["short"] > 0), None)
    con = _db()
    try:
        if request.form.get("do") == "undo":
            con.execute("DELETE FROM salary_settle WHERE ym=? AND staff=?", (ym, name))
            SR._audit(con, "salary", ym, "settle_undo", name, "", u["user"])
        else:
            if ym < SETTLE_FROM or not c["closed"] or s is None:
                return redirect(flow_url(ym, 5, err="Nothing to settle for %s." % (name or "this person")))
            if (request.form.get("short") or "") != str(s["short"]):
                return redirect(flow_url(ym, 5, err="%s's salary changed while the page was open. Look again." % name))
            raw = "".join(ch for ch in (request.form.get("perk") or "") if ch not in ", ")
            if raw and not raw.isdigit():
                return redirect(flow_url(ym, 5, err="The perk must be a plain number."))
            perk = int(raw or 0)
            if perk > s["short"]:
                return redirect(flow_url(ym, 5, err="%s is only Rs %s below zero." % (name, money(s["short"]))))
            con.execute("INSERT OR REPLACE INTO salary_settle(ym, staff, shortfall, perk, carry, by_user, ts) VALUES(?,?,?,?,?,?,?)",
                        (ym, name, s["short"], perk, s["short"] - perk, u["user"], SR._now()))
            SR._audit(con, "salary", ym, "settle", name, "perk %d carry %d" % (perk, s["short"] - perk), u["user"])
        con.commit()
    finally:
        con.close()
    return redirect(flow_url(ym, 5))


def _freeze(ym, P):
    """The frozen sheets of a month settled here carry the settled Sheet 4."""
    con = _db()
    try:
        r = con.execute("SELECT report_html FROM locked_run WHERE ym=?", (ym,)).fetchone()
        new = final_sheets(r["report_html"], items(ym, None, con, True), ym, P)
        if new != r["report_html"]:
            con.execute("UPDATE locked_run SET report_html=? WHERE ym=?", (new, ym))
            con.commit()
    finally:
        con.close()


def wrap_lock(inner):
    @functools.wraps(inner)
    def wrapped(*a, **k):
        u = SR.current_user(request)
        if not u or not (u.get("caps") or {}).get("lock"):
            return inner(*a, **k)
        ym = (request.form.get("ym") or "").strip()
        if not SR._valid_ym(ym):
            return inner(*a, **k)
        if request.form.get("sure") != "1":
            return redirect(flow_url(ym, 5, err="Click the button twice to lock %s." % mon(ym)))
        try:
            P = _engine()
            L = _ledger(P)
            res = P.compute(ym)
            con = _db()
            try:
                was = con.execute("SELECT status FROM locked_run WHERE ym=?", (ym,)).fetchone()
                left = unsettled(ym, res, con) if res.get("ledger_closed") else []
                its = items(ym, res, con)
                stuck = cannot_rewrite(ym, its, con, L)
            finally:
                con.close()
        except Exception as ex:                                          # noqa: BLE001
            return redirect(flow_url(ym, 5, err="Not locked. The month could not be read (%s)." % type(ex).__name__))
        if was and was["status"] == "locked":
            return inner(*a, **k)
        if left:
            return redirect(flow_url(ym, 5, err="Not locked. %s still to settle." % ", ".join(s["name"] for s in left)))
        if stuck:
            return redirect(flow_url(ym, 5, err="Not locked. " + stuck))
        out = inner(*a, **k)
        if not SR._month_locked(ym):
            return out                                                   # the lock refused: its own sentence
        err = ""
        try:
            if ym >= SETTLE_FROM:
                freeze_items(ym, its, u["user"])
                _freeze(ym, P)
                write_ledger(ym, u["user"], L)
        except Exception as ex:                                          # noqa: BLE001
            print("salary_month after lock: %s: %s" % (type(ex).__name__, ex), file=sys.stderr)
            err = "%s is locked, but the settlement is not in the staff ledger yet (%s)." % (mon(ym), ex)
        return redirect(flow_url(ym, 6, msg="" if err else "%s is locked." % mon(ym), err=err))
    return wrapped


@_salary_post
def post_write(u, ym):
    if not SR._month_locked(ym):
        return redirect(flow_url(ym, err="%s is not locked." % mon(ym)))
    P = _engine()
    _freeze(ym, P)
    write_ledger(ym, u["user"], _ledger(P))
    return redirect(flow_url(ym, 6, msg="Written in the staff ledger."))


def wrap_unlock(inner):
    @functools.wraps(inner)
    def wrapped(*a, **k):
        u = SR.current_user(request)
        ym = (request.form.get("ym") or "").strip()
        if u and (u.get("caps") or {}).get("lock") and SR._valid_ym(ym) and request.form.get("sure") != "1":
            return redirect(flow_url(ym, 6, err="Click the button twice to unlock %s." % mon(ym)))
        return inner(*a, **k)
    return wrapped


def render_salary(ym, u, msg="", msg_kind="block"):
    """Every refusal of the lock and the unlock comes back to the flow with its own sentence."""
    ym = ym if SR._valid_ym((ym or "").strip()) else SR._default_salary_ym()
    return redirect(flow_url(ym, 5 if msg else None, err=msg))


# ------------------------------------------------------------------------------------------------------------- install ---
def install(app, sr):
    global SR
    SR = sr
    V = app.view_functions
    for n in ("salary_view", "salary_flow", "salary_flow_sheet1", "salary_flow_sheet2", "salary_flow_preview", "salary_flow_approve",
              "salary_lock", "salary_unlock"):
        ORIG[n] = V[n]
    ORIG["pack_status"], ORIG["_render_salary"] = sr.pack_status, sr._render_salary
    V["salary_view"] = _guard("salary_view")(view_desk)
    V["salary_flow"] = _guard("salary_flow")(view_flow)
    V["salary_flow_sheet1"] = _guard("salary_flow_sheet1")(_sheet(1))
    V["salary_flow_sheet2"] = _guard("salary_flow_sheet2")(_sheet(4))
    V["salary_flow_preview"] = _guard("salary_flow_preview")(_sheet(6))
    V["salary_flow_approve"] = _guard("salary_flow_approve")(post_approve)
    V["salary_lock"] = wrap_lock(ORIG["salary_lock"])
    V["salary_unlock"] = wrap_unlock(ORIG["salary_unlock"])
    sr.pack_status, sr._render_salary = pack_status, render_salary
    P, req = sr.APP_PREFIX, sr.require
    for path, ep, fn, cap in (("/salary/month/inform", "salary_month_inform", post_inform, "salary"),
                              ("/salary/month/close", "salary_month_close", post_close, "salary"),
                              ("/salary/month/settle", "salary_month_settle", post_settle, "salary"),
                              ("/salary/month/write", "salary_month_write", post_write, "lock")):
        app.add_url_rule(P + path, ep, req(cap)(fn), methods=["POST"])
    return True
