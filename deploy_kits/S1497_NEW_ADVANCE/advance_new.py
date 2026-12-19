#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""advance_new.py -- kit S1497_NEW_ADVANCE (the parent, session 741, 19-Dec-2026): THE NEW ADVANCE PAGE, AND STAFF ASKING FOR ONE.

The owner's drawing, FINAL 19-Dec-2026 20:24 (claude.ai artifact SDmhNsALoB5cUoPhjLsF6K, boards 7 to 11).
  * /register/salary/advances (owner only), one screen: every staff with what is left to give; the month to yesterday (earned, late minutes,
    leave and absence, running advances, each with its rupees, the total); the amount, and from which salary it is cut -- this month, next
    month, or instalments he can change. A warning only when it is more than what is left; he can save it all the same (no 50 % limit here,
    his word of 29-Nov-2026: the ledger's own ceiling is met by writing the reason itself).
  * 'Advance maangein' on Meri attendance: one request at a time, straight to the owner (his Command console, Needs you, Open); he gives the
    amount asked, another amount, or refuses, on the same page. The staff member sees the answer in the same place.

WHERE THE FIGURES COME FROM. advance_view.build() (S996) over the salary sheets' own engine and the ledger's own close dry run; nothing is worked
out twice. While last month's ledger close has not run, this month's cuts are told apart from last month's by months_due().
WHAT IT WRITES. The advance: staff_ledger.make_entry()/decide(), an ordinary ledger row. The requests: table advance_request in staff_register.db.
The S996 page stays underneath: every other month, and this month with ?view=old or when this file is at fault.
Hooked in by install(app, staff_register).
"""
import csv
import datetime
import functools
import html
import json
import os
import sys
import threading
import urllib.parse

from flask import make_response, request

VERSION = "S1497 1"
PORTAL = "https://followup.dr-manoj.in/portal"
MONTHS = ("", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
MAX_RS, MAX_ASK = 1000000, 100000
SHOW_DAYS = 30                                        # the staff member's last answer stays on the card this long
SR = None
ORIG = {}
_QUIET = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS advance_request (     -- S1497: a staff member asks for an advance; the owner gives, changes or refuses
    id INTEGER PRIMARY KEY, staff_id INTEGER NOT NULL, staff TEXT NOT NULL, ask_user TEXT NOT NULL, ask_ts TEXT NOT NULL, amount INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',         -- open | saving | given | no
    given INTEGER, ledger_id TEXT, decide_user TEXT, decide_ts TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS advance_request_one ON advance_request(staff_id) WHERE status IN ('open','saving');
"""


class Say(Exception):
    """A refusal, in the words the screen shows."""


def mon(ym):
    return MONTHS[int(ym[5:7])]


def rs(x):
    return AV().inr(x)


def AV():
    import advance_view
    return advance_view


def day_mon(iso, year=""):
    s = "%d %s" % (int(iso[8:10]), MONTHS[int(iso[5:7])][:3])
    return s if not year or iso[:4] == year else s + " " + iso[:4]


def _db():
    con = SR.get_db()
    con.executescript(SCHEMA)
    return con


def _modules():
    P, err = SR._policy_module()
    if P is None:
        raise Say("The salary engine could not be loaded (%s)." % err)
    os.environ.setdefault("ATT_REGISTER_DB", SR.DB_PATH)
    L, err = P._ledger()
    if L is None:
        raise Say("The staff ledger could not be loaded (%s)." % err)
    return P, L


def ledger_names(L):
    """{staff_id: the name the salary sheets and the ledger use}"""
    out = {}
    try:
        with open(L.STAFF_CSV, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if (r.get("active") or "Y").strip().upper() == "Y":
                    out[str(r.get("user_id") or r.get("staff_id") or "").strip()] = (r.get("name") or "").strip()
    except OSError:
        pass
    return out


# ------------------------------------------------------------------------------------------------------- the figures ---
def months_due(L, rows, tranches, first, n):
    """{month: {advance id: rupees}} for n months from `first` (the next month to close). The first month is the close's own dry run (the
    tranches come from loans_view(first)); the later ones follow each advance's own repayment."""
    by = {r["id"]: r for r in rows}
    out = {L._month_plus(first, k): {} for k in range(n)}
    for t in tranches:
        if not t.get("open"):
            continue
        due, left = int(t.get("due_this_month") or 0), int(t["balance"])
        if due:
            out[first][t["id"]] = due
            left -= due - (L.INTEREST_RS if t["interest"] else 0)
        if t["lane"] == "schedule":
            row = by.get(t["id"]) or {}
            sched = L.advance_schedule(row)
            shift = len(L.advance_defers(t["id"], rows))
            for i, x in enumerate(sched):
                m = L._month_plus(sched[0]["month"], i + shift)
                if m > first and m in out and left > 0:
                    out[m][t["id"]] = out[m].get(t["id"], 0) + min(left, int(x["amount"]))
                    left -= int(x["amount"])
        elif t["lane"] == "quota":
            m = t.get("against_month") or first
            if left > 0:
                m = m if m > first else L._month_plus(first, 1)
                if m in out:
                    out[m][t["id"]] = left
        elif "waits until" not in (t.get("how") or ""):
            for k in range(1, n):
                if left <= 0:
                    break
                cut = min(int(t["instalment"]), left + (L.INTEREST_RS if t["interest"] else 0))
                out[L._month_plus(first, k)][t["id"]] = cut
                left -= cut - (L.INTEREST_RS if t["interest"] else 0)
    return out


class _Seen:
    """salary_policy, remembering the month it worked out (the view keeps only the rupees; the days are needed too)."""
    def __init__(self, P):
        self._P, self.res = P, None

    def __getattr__(self, k):
        return getattr(self._P, k)

    def compute(self, ym, *a, **k):
        self.res = self._P.compute(ym, *a, **k)
        return self.res


def tranche_words(t, due, month, year, later=""):
    left = int(t["balance"]) - due + (1000 if (t["interest"] and due) else 0)
    s = "%s: %s" % (day_mon(t["date"], year), rs(t["amount"]))
    if t["interest"]:
        s += " with interest"
    if not due:
        s += "" if int(t["balance"]) == int(t["amount"]) else ", %s left" % rs(t["balance"])
        return s + (", from %s" % later if later else ", nothing in %s" % month)
    if left <= 0:
        return s + (", all in %s" % month if due >= int(t["amount"]) else ", last %s in %s" % (rs(due), month))
    return s + ", %s in %s, %s left" % (rs(due), month, rs(left))


def figures():
    """{"ym", "next", "say", "notes", "staff": [...]}: the running month, to yesterday."""
    P, L = _modules()
    V = AV()
    today = SR._today()
    ym, mw = today[:7], mon(today[:7])
    seen = _Seen(P)
    out = V.build(ym, seen, L)
    st_by = {s["name"]: s for s in (seen.res or {}).get("staff") or []}
    rows = L.load_ledger()
    first = L.next_close_month(rows)
    late_close = first < ym                                              # last month's ledger close has not run yet
    n = L._month_diff(min(first, ym), ym) + 7
    view = {x["staff"]: x for x in L.loans_view(rows, first if late_close else ym)["staff"]}
    prev = L._month_plus(ym, -1)
    owed = {}
    con = SR.get_db()
    try:
        r = con.execute("SELECT status FROM locked_run WHERE ym=?", (prev,)).fetchone()
        if not (r and r["status"] == "locked"):
            owed = {p["name"]: p["left"] for p in V.build(prev, P, L)["staff"]}
    except Exception as ex:                                              # noqa: BLE001 -- a side line only
        print("advance_new: last month's pay: %s: %s" % (type(ex).__name__, ex), file=sys.stderr)
    finally:
        con.close()
    res = {"ym": ym, "next": [{"ym": L._month_plus(ym, k), "name": mon(L._month_plus(ym, k))} for k in range(7)], "staff": [],
           "say": ("1 to %d %s" % (out["d"], mw) if out["d"] > 1 else "1 %s" % mw) if out["d"] else "%s has just begun" % mw, "days": out["d"],
           "notes": [x for x in out["notes"] if x.startswith("The staff ledger")]}
    for p in out["staff"]:
        st = st_by.get(p["name"]) or {}
        v = view.get(p["name"]) or {}
        tr = [t for t in v.get("tranches") or [] if t.get("open")]
        due = months_due(L, rows, tr, first if late_close else ym, n)
        manual = float(st.get("manual_adv") or 0)
        cut = float(sum(due[ym].values())) + manual if late_close else float(p["cut"])
        left = int(V.floor10(p["earned"] - cut)) if not p["no_base"] else 0
        plus = [(lab, x) for lab, x, k in p["lines"] if x > 0]
        minus = [(lab, -x) for lab, x, k in p["lines"] if x < 0]
        base = sum(x for lab, x in plus if lab.startswith("Base"))
        more = [(lab.split(":")[0].split(" (")[0], x) for lab, x in plus if not lab.startswith("Base")]
        lv, ab = set(st.get("leave_dates") or ()), set(st.get("absent_dates") or ())
        a_rs = sum(x for lab, x in minus if lab.startswith("Absent"))
        l_rs = sum(x for lab, x in minus if lab.startswith("Late "))
        cuts = [["Late %d minute%s" % (int(st.get("late_min") or 0), "" if int(st.get("late_min") or 0) == 1 else "s"), l_rs],
                ["Leave %d, absent %d" % (len(lv), len(ab - lv)), a_rs]]
        cuts += [[lab.replace(" · ", ", "), x] for lab, x in minus if not lab.startswith(("Absent", "Late "))]
        seen_ids = due[ym]
        subs = []
        for t in tr:
            was = due[first].get(t["id"], 0) if late_close else 0         # goes with last month's pay
            if was and was - (1000 if t["interest"] else 0) >= t["balance"]:
                continue
            subs.append(tranche_words(dict(t, balance=t["balance"] - was + (1000 if (t["interest"] and was) else 0)), seen_ids.get(t["id"], 0), mw, ym[:4],
                                      next((mon(m) for m in sorted(due) if m > ym and due[m].get(t["id"])), "")))
        if manual:
            subs.append("On this month's salary list: %s" % rs(manual))
        rest = cut - manual - sum(seen_ids.values())
        if abs(rest) >= 1:
            subs.append("Other cuts of the %s close: %s" % (mw, rs(rest)))
        subs += ["%s: %s" % (w[0].upper() + w[1:], rs(x)) for w, x in (p["held"] if not late_close else [])]
        res["staff"].append({
            "name": p["name"], "nobase": bool(p["no_base"]), "left": left, "earn": rs(base + sum(x for _l, x in more)),
            "more": ", ".join("%s: %s" % (lab[0].lower() + lab[1:], rs(x)) for lab, x in more), "cuts": [[a, rs(x)] for a, x in cuts],
            "held": "%s more for late is held, cancelled if it improves" % rs(st["held"]) if float(st.get("held") or 0) >= 1 else "",
            "adv": rs(cut), "subs": subs, "total": rs(cut + sum(x for _l, x in minus)), "est": int(V.floor10(p["month_est"] - cut)),
            "room": [int(p["base"]) - sum(due.get(m["ym"], {}).values()) for m in res["next"]],
            "wait": int(v.get("pending") or 0), "owed": rs(owed[p["name"]]) if owed.get(p["name"], 0) > 0 else "", "ask": None})
    res["prev"] = mon(prev)
    return res


# ------------------------------------------------------------------------------------------------------ the requests ---
def _settle_saving(con):
    """A request whose save was cut off half-way (a restart): given if the ledger has its row, else open again."""
    rows = con.execute("SELECT * FROM advance_request WHERE status='saving'").fetchall()
    if not rows:
        return
    P, L = _modules()
    led = L.load_ledger()
    for r in rows:
        if (r["decide_ts"] or "") > (datetime.datetime.fromisoformat(SR._now()) - datetime.timedelta(minutes=2)).strftime("%Y-%m-%d %H:%M:%S"):
            continue
        hit = next((x for x in led if x.get("category") == "ADVANCE_ISSUE" and x.get("ts_entry", "") >= (r["decide_ts"] or "")
                    and ask_mark(r["id"]) in (x.get("narration") or "")), None)
        if hit:
            con.execute("UPDATE advance_request SET status='given', given=?, ledger_id=? WHERE id=?", (hit["amount"], hit["id"], r["id"]))
        else:
            con.execute("UPDATE advance_request SET status='open', decide_user=NULL, decide_ts=NULL WHERE id=?", (r["id"],))
    con.commit()


def ask_mark(rid):
    return "[request %d]" % rid


def open_asks(con):
    _settle_saving(con)
    return [dict(r) for r in con.execute("SELECT * FROM advance_request WHERE status IN ('open','saving') ORDER BY ask_ts, id")]


def whole(v, top):
    s = str(v if v is not None else "").replace(",", "").strip()
    if not s.isdigit() or not 0 < int(s) <= top:
        return 0
    return int(s)


def mine(con, sid):
    """What the staff member's card shows: {"open": the waiting one or None, "last": the newest answer of the last 30 days or None}."""
    _settle_saving(con)
    since = (datetime.date.fromisoformat(SR._today()) - datetime.timedelta(days=SHOW_DAYS)).isoformat()
    o = con.execute("SELECT * FROM advance_request WHERE staff_id=? AND status IN ('open','saving')", (sid,)).fetchone()
    d = con.execute("SELECT * FROM advance_request WHERE staff_id=? AND status IN ('given','no') AND decide_ts>=? ORDER BY decide_ts DESC, id DESC LIMIT 1",
                    (sid, since)).fetchone()
    say = lambda r: {"asked": r["amount"], "on": day_mon(r["ask_ts"]), "s": r["status"], "given": r["given"] or 0} if r else None
    return {"open": say(o), "last": None if o else say(d)}


def ask(user, amount):
    n = whole(amount, MAX_ASK)
    if not n:
        raise Say("Kitna chahiye, rupaye mein likhiye")
    con = _db()
    try:
        sid = SR.staff_for_user(con, user)
        if not sid:
            raise Say("Yeh login kisi staff se juda nahi hai")
        _P, L = _modules()
        name = ledger_names(L).get(str(sid)) or con.execute("SELECT name FROM staff WHERE staff_id=?", (sid,)).fetchone()["name"]
        if con.execute("SELECT 1 FROM advance_request WHERE staff_id=? AND status IN ('open','saving')", (sid,)).fetchone():
            raise Say("Aapki request Sir ke paas hai")
        cur = con.execute("INSERT INTO advance_request(staff_id, staff, ask_user, ask_ts, amount) VALUES(?,?,?,?,?)", (sid, name, user, SR._now(), n))
        SR._audit(con, "advance_request", cur.lastrowid, "ask", "", str(n), user)
        con.commit()
        return mine(con, sid)
    except SR.sqlite3.IntegrityError:
        raise Say("Aapki request Sir ke paas hai")
    finally:
        con.close()


# ------------------------------------------------------------------------------------------------------ giving one ------
def write_advance(user, staff, amount, how, steps, again, note=""):
    """The ledger row. how: 'this' | 'next' | 'inst' (steps = [{"month","amount"}]). Returns the row."""
    P, L = _modules()
    today = SR._today()
    ym = today[:7]
    nx = L._month_plus(ym, 1)
    users = L.load_users()
    if (users.get(user) or {}).get("role") != "checker":
        raise Say("Only the doctor's login gives an advance.")
    if staff not in L.staff_names():
        raise Say("%s is not on the staff list." % staff)
    against, sched = ym, []
    if how == "next":
        against = nx
    elif how == "inst":
        sched = [{"month": str(x.get("month") or ""), "amount": whole(x.get("amount"), MAX_RS)} for x in steps or []]
        if not 2 <= len(sched) <= 6 or any(x["month"] != L._month_plus(nx, i) for i, x in enumerate(sched)):
            raise Say("Choose the months again.")
        if any(not x["amount"] for x in sched):
            raise Say("Every month needs an amount.")
        if sum(x["amount"] for x in sched) != amount:
            raise Say("The months add up to %s, the advance is %s." % (rs(sum(x["amount"] for x in sched)), rs(amount)))
    elif how != "this":
        raise Say("Choose from which salary it is cut.")
    if against <= max([m for m in L.closed_months()] or [""]):
        raise Say("%s is closed in the ledger. Choose the next month." % mon(against))
    ceil = L.advance_ceiling(staff)
    over = ceil > 0 and L.advance_month_taken(staff, against) + amount > ceil
    words = [x for x in (note, "Above half of the base salary, given by the doctor." if over else "") if x]
    with _QUIET:                                                          # his own save is not news to his own phone
        tell, L.ntfy = L.ntfy, (lambda m: None)
        try:
            row = L.make_entry(users, user, staff, "ADVANCE_ISSUE", today, today, 0, str(amount), " ".join(words), against_month=against,
                               special=over, schedule=sched, dup_check=not again)
            if row["status"] == "PENDING":
                L.decide(users, user, row["id"], True)
        finally:
            L.ntfy = tell
    return row


def cut_words(how, steps):
    ym = SR._today()[:7]
    if how == "inst":
        return "cut in %d months from %s" % (len(steps), mon(steps[0]["month"]))
    if how == "next":
        return "cut from the %s salary" % MONTHS[int(ym[5:7]) % 12 + 1]
    return "cut from the %s salary" % mon(ym)


def give(user, b):
    amount, how, rid = whole(b.get("amount"), MAX_RS), str(b.get("how") or ""), int(b.get("ask") or 0)
    if not amount:
        raise Say("Write the amount in whole rupees.")
    steps, again = b.get("steps") or [], bool(b.get("again"))
    con = _db()
    try:
        staff, note = str(b.get("staff") or ""), ""
        if rid:
            r = con.execute("SELECT * FROM advance_request WHERE id=?", (rid,)).fetchone()
            if not r or r["status"] != "open":
                raise Say("This request is already answered.")
            staff = r["staff"]
            note = "Asked Rs %s on %s %s" % (rs(r["amount"]), day_mon(r["ask_ts"]), ask_mark(rid))
            if con.execute("UPDATE advance_request SET status='saving', decide_user=?, decide_ts=? WHERE id=? AND status='open'",
                           (user, SR._now(), rid)).rowcount != 1:
                raise Say("This request is already answered.")
            con.commit()
        try:
            row = write_advance(user, staff, amount, how, steps, again, note)
        except BaseException:
            if rid:
                con.execute("UPDATE advance_request SET status='open', decide_user=NULL, decide_ts=NULL WHERE id=? AND status='saving'", (rid,))
                con.commit()
            raise
        if rid:
            con.execute("UPDATE advance_request SET status='given', given=?, ledger_id=? WHERE id=?", (amount, row["id"], rid))
        SR._audit(con, "advance", row["id"], "give", "", "%s %d %s%s" % (staff, amount, how, " request %d" % rid if rid else ""), user)
        con.commit()
        return {"ok": True, "staff": staff, "id": row["id"], "note": "Saved. %s, Rs %s, %s." % (staff, rs(amount), cut_words(how, steps))}
    finally:
        con.close()


def undo(user, row_id):
    """Take back an advance just saved here: the ledger's own cancel (a reversing entry), and its request waits again."""
    P, L = _modules()
    rows = L.load_ledger()
    row = next((x for x in rows if x["id"] == row_id), None)
    ok, why = L.s995_can_change(row, rows)
    if not ok or row["ts_entry"][:10] != SR._today() or row["maker"] != user:
        raise Say("It cannot be undone here any more. Use Running advances.")
    L.make_contra(L.load_users(), user, row_id, "wrong entry (undone on the New advance page)")
    con = _db()
    try:
        r = con.execute("SELECT id, staff_id FROM advance_request WHERE ledger_id=? AND status='given'", (row_id,)).fetchone()
        if r and not con.execute("SELECT 1 FROM advance_request WHERE staff_id=? AND status IN ('open','saving')", (r["staff_id"],)).fetchone():
            con.execute("UPDATE advance_request SET status='open', given=NULL, ledger_id=NULL, decide_user=NULL, decide_ts=NULL WHERE id=?", (r["id"],))
        SR._audit(con, "advance", row_id, "undo", "", row["staff"], user)
        con.commit()
    finally:
        con.close()
    return {"ok": True, "staff": row["staff"], "id": "", "note": "Undone. %s, Rs %s is not given." % (row["staff"], rs(row["amount"]))}


def refuse(user, rid):
    con = _db()
    try:
        r = con.execute("SELECT * FROM advance_request WHERE id=?", (rid,)).fetchone()
        if not r or con.execute("UPDATE advance_request SET status='no', decide_user=?, decide_ts=? WHERE id=? AND status='open'",
                                (user, SR._now(), rid)).rowcount != 1:
            raise Say("This request is already answered.")
        SR._audit(con, "advance_request", rid, "refuse", "open", "no", user)
        con.commit()
        return {"ok": True, "staff": r["staff"], "id": "", "note": "Refused. %s sees it on Meri attendance." % r["staff"]}
    finally:
        con.close()


# ------------------------------------------------------------------------------------------------------------ the page ---
CSS = """
*{box-sizing:border-box} body{margin:0;background:#0f2233;color:#eaf2fa;font-family:'Segoe UI',Roboto,Arial,sans-serif;font-size:15px;line-height:1.4}
a{color:#8fc3ff;font-weight:700;text-decoration:none} button,input,select{font-family:inherit}
.w{max-width:1280px;margin:0 auto;padding:18px 22px;display:flex;flex-direction:column;gap:14px}
.hd{display:flex;align-items:center;gap:22px;flex-wrap:wrap} h1{margin:0;font-size:22px;flex:1} .three{display:flex;gap:18px;align-items:flex-start}
#list{width:250px;flex:none;display:flex;flex-direction:column;gap:6px} .lh{display:flex;justify-content:space-between;font-size:13px;color:#b7c9d9;padding:0 12px}
#list button{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:44px;padding:0 12px;border:1px solid #274b66;border-radius:9px;background:transparent;color:#fff;font-size:15px;font-weight:700;cursor:pointer;text-align:left}
#list button.on{background:#2563eb;border-color:#2563eb} #list .z{color:#ffb4a8} #list .on .z{color:#fff}
.bad{background:#c9382d;color:#fff;border-radius:999px;padding:2px 8px;font-size:12px;margin-left:8px}
#pick{display:none} .col{flex:1;min-width:0;display:flex;flex-direction:column;gap:12px} .col>b{font-size:17px;min-height:23px}
.card{background:#16324a;border:1px solid #274b66;border-radius:12px;padding:12px;display:flex;flex-direction:column;gap:8px}
.ln{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-weight:600} .ln span:last-child{white-space:nowrap}
.ln.m{color:#b7c9d9} .ln.c{color:#ffb4a8} .ln.t{font-weight:800;color:#ffb4a8;border-top:1px solid #2f5573;padding-top:8px} .sub{font-size:13px;color:#b7c9d9;margin-top:-4px}
.left{display:flex;justify-content:space-between;align-items:baseline} .left b{font-size:16px} .left b+b{font-size:26px;color:#6ee7a0} .left b.z{color:#ffb4a8}
label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#b7c9d9}
input,select{min-height:46px;border:1px solid #4a6a85;border-radius:9px;background:#0b1b29;color:#fff;padding:0 12px;width:100%;font-weight:700;font-size:16px} #amt{font-size:22px}
.r{display:flex;gap:8px;flex-wrap:wrap} .pill{min-height:44px;padding:0 12px;border:1px solid #4a6a85;border-radius:10px;background:transparent;color:#fff;font-size:14px;font-weight:700;cursor:pointer}
.pill.on{background:#2563eb;border-color:#2563eb} #mon{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.go{flex:1;min-height:46px;padding:8px 16px;border:0;border-radius:10px;background:#1f7a4d;color:#fff;font-size:15px;font-weight:800;cursor:pointer} .go.o{background:#b45309} .go:disabled{background:#22384b;color:#a9bccd;cursor:default}
.no{min-height:46px;padding:8px 16px;border:1px solid #4a6a85;border-radius:10px;background:transparent;color:#eaf2fa;font-size:15px;font-weight:800;cursor:pointer}
.warn{background:#3b2410;border:1px solid #e0913a;border-radius:10px;padding:10px 12px;color:#ffd9b0} .msg{border-radius:10px;padding:10px 14px;background:#174a33;border:1px solid #2f9c68} .err{background:#4a1d1d;border-color:#c25b5b}
.mu{font-size:13px;color:#b7c9d9} .ft{display:flex;gap:18px;flex-wrap:wrap;font-size:14px} [hidden]{display:none!important}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #ffd868;outline-offset:1px}
@media(max-width:860px){.w{padding:14px 12px;gap:10px} h1{font-size:19px} .three{flex-direction:column;gap:10px} .col{width:100%;gap:10px} #list{display:none} #pick{display:flex} #pick{width:100%} #pick select{font-size:17px} .col>b.nm{display:none}}
"""
JS = r"""(function(){
var D=JSON.parse(document.getElementById('d').textContent),cur=null,how='this',n=3,steps=[],again=false,busy=false;
function $(i){return document.getElementById(i);}
function f(x){x=Math.round(x);return (x<0?'-':'')+Math.abs(x).toLocaleString('en-IN');}
function num(v){v=String(v).replace(/[,\s]/g,'');return /^\d+$/.test(v)?parseInt(v,10):0;}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function ln(c,a,b){var d=el('div','ln '+c);d.appendChild(el('span','',a));d.appendChild(el('span','',b));return d;}
function low(s){return s.left<=0;}
function list(){var L=$('rows'),S=$('who');L.textContent='';S.textContent='';D.staff.forEach(function(s,i){
 var b=el('button',s===cur?'on':'');b.type='button';var a=el('span','',s.name);if(s.ask)a.appendChild(el('span','bad','asks'));b.appendChild(a);b.appendChild(el('span',low(s)?'z':'',s.nobase?'–':f(Math.max(0,s.left))));
 if(s===cur)b.setAttribute('aria-current','true');b.onclick=function(){pick(s);};L.appendChild(b);
 var o=el('option','',s.name+' · '+(s.nobase?'–':f(Math.max(0,s.left)))+(s.ask?' · asks':''));o.value=i;o.selected=s===cur;S.appendChild(o);});}
function facts(){var c=$('facts'),s=cur;c.textContent='';$('name').textContent=s.name;
 if(s.nobase){c.appendChild(el('div','mu','No base salary on file, so nothing is worked out.'));}
 else{c.appendChild(ln('m',D.say,'Rs'));c.appendChild(ln('','Earned for '+D.days+' day'+(D.days===1?'':'s'),s.earn));if(s.more)c.appendChild(el('div','sub','With '+s.more));
 s.cuts.forEach(function(x,i){c.appendChild(ln(x[1]==='0'?'':'c',x[0],x[1]==='0'?'0':'− '+x[1]));if(!i&&s.held)c.appendChild(el('div','sub',s.held));});
 c.appendChild(ln(s.adv==='0'?'':'c',s.subs.length?'Running advances, cut in '+D.next[0].name:'No running advance',s.adv==='0'?'0':'− '+s.adv));}
 s.subs.forEach(function(x){c.appendChild(el('div','sub',x));});
 if(!s.nobase){c.appendChild(ln('t','Total to cut',s.total));var l=el('div','left');l.appendChild(el('b','','Left to give'));l.appendChild(el('b',low(s)?'z':'','Rs '+f(Math.max(0,s.left))));c.appendChild(l);
  if(s.left<0)c.appendChild(el('div','sub','The cuts are '+f(-s.left)+' more than earned so far.'));
  if(s.owed)c.appendChild(el('div','sub',D.prev+' pay, not handed over yet: '+s.owed));}
 if(s.wait){var w=el('div','sub','');w.appendChild(document.createTextNode(s.wait+' more waiting for approval in the '));var a=el('a','','ledger');a.href='/ledger/pending';w.appendChild(a);c.appendChild(w);}
 $('stm').href='/ledger/statement?staff='+encodeURIComponent(s.name);}
function split(){var a=num($('amt').value),b=Math.floor(a/n),i;steps=[];for(i=0;i<n;i++)steps.push(b);if(n)steps[0]+=a-b*n;
 if(a>=n*200){var r=Math.floor(a/n/100)*100;for(i=0;i<n;i++)steps[i]=r;steps[0]=a-r*(n-1);}}
function boxes(){var m=$('mon');m.textContent='';steps.forEach(function(v,i){var l=el('label','',D.next[i+1].name),x=el('input');x.inputMode='numeric';x.value=v?f(v):'';x.setAttribute('data-i',i);
 x.oninput=function(){steps[i]=num(x.value);var rest=num($('amt').value),k,left;for(k=0;k<=i;k++)rest-=steps[k];left=steps.length-1-i;
  if(left>0&&rest>=left){var q=Math.floor(rest/left);for(k=i+1;k<steps.length;k++)steps[k]=q;steps[i+1]+=rest-q*left;m.querySelectorAll('input').forEach(function(y,j){if(j>i)y.value=f(steps[j]);});}
  again=false;draw();};l.appendChild(x);m.appendChild(l);});}
function warning(a){var s=cur,i,w;if(!a||s.nobase)return '';
 if(how==='this'&&a>s.left){w=Math.max(0,s.left);return [f(a-w)+' more than is left today.',a>s.est?D.next[0].name+' would go below zero.':'The full '+D.next[0].name+' pay would still cover it.'];}
 if(how==='next'&&a>s.room[1])return [f(a-Math.max(0,s.room[1]))+' more than the '+D.next[1].name+' salary.',D.next[1].name+' would go below zero.'];
 if(how==='inst')for(i=0;i<steps.length;i++)if(steps[i]>s.room[i+1])return [f(steps[i]-Math.max(0,s.room[i+1]))+' more than the '+D.next[i+1].name+' salary.',D.next[i+1].name+' would go below zero.'];
 return '';}
function draw(){var a=num($('amt').value),w=warning(a),g=$('go'),sum=0,ask=cur.ask,bad='';
 $('give').textContent=ask?'Asks for Rs '+f(ask.amount):'Give';$('al').firstChild.textContent=ask?'Give (Rs), change it if you like':'Amount (Rs)';
 document.querySelectorAll('[data-how]').forEach(function(b){var on=b.dataset.how===how;b.className='pill'+(on?' on':'');b.setAttribute('aria-pressed',on);});
 document.querySelectorAll('[data-n]').forEach(function(b){var on=+b.dataset.n===n;b.className='pill'+(on?' on':'');b.setAttribute('aria-pressed',on);});
 $('inst').hidden=how!=='inst';
 if(how==='inst'&&a){steps.forEach(function(x){sum+=x;});if(sum!==a)bad='The months add up to '+f(sum)+', not '+f(a)+'.';else if(steps.some(function(x){return !x;}))bad='Every month needs an amount.';}
 $('bad').hidden=!bad;$('bad').textContent=bad;
 $('warn').hidden=!w||!!bad;if(w){$('warn').textContent='';$('warn').appendChild(el('b','',w[0]+' '));$('warn').appendChild(document.createTextNode(w[1]));}
 g.textContent=busy?'Saving…':again?'Save it as a second one':ask?'Approve Rs '+f(a)+(w?' anyway':''):w?'Save anyway':'Save';
 g.className='go'+((w||again)?' o':'');g.disabled=busy||!a||!!bad;$('no').hidden=!ask;$('no').disabled=busy;}
function pick(s,keep){cur=s;how='this';n=3;again=false;if(!keep)say('');$('amt').value=s.ask?f(s.ask.amount):'';split();boxes();list();facts();draw();
 try{history.replaceState(null,'',location.pathname+'?staff='+encodeURIComponent(s.name));}catch(x){}}
function say(t,bad){var m=$('msg');m.hidden=!t;m.className='msg'+(bad?' err':'');m.textContent=t||'';}
function send(b){busy=true;say('');draw();fetch(D.api,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)})
 .then(function(r){return r.json();}).catch(function(){return {error:'No answer from the server. Open the page again before you save once more.'};})
 .then(function(r){if(r&&r.ok){location.replace(location.pathname+'?staff='+encodeURIComponent(r.staff)+'&did='+encodeURIComponent(r.id||'-')+'&note='+encodeURIComponent(r.note));return;}
  busy=false;again=!!(r&&r.dup);say((r&&r.error)||'Not saved.',true);draw();});}
$('who').onchange=function(){pick(D.staff[+this.value]);};
$('amt').oninput=function(){again=false;split();boxes();draw();};
document.querySelectorAll('[data-how]').forEach(function(b){b.onclick=function(){how=b.dataset.how;again=false;if(how==='inst'){split();boxes();}draw();};});
document.querySelectorAll('[data-n]').forEach(function(b){b.onclick=function(){n=+b.dataset.n;again=false;split();boxes();draw();};});
$('go').onclick=function(){if(busy)return;send({staff:cur.name,ask:cur.ask?cur.ask.id:0,amount:num($('amt').value),how:how,again:again,
 steps:how==='inst'?steps.map(function(x,i){return {month:D.next[i+1].ym,amount:x};}):[]});};
if($('undo'))$('undo').onclick=function(){if(busy)return;this.disabled=true;send({undo:this.getAttribute('data-id')});};
$('no').onclick=function(){if(!busy&&cur.ask)send({refuse:cur.ask.id});};
var first=D.staff.filter(function(s){return s.name===D.pick;})[0]||D.staff.filter(function(s){return s.ask;})[0]||D.staff[0];
if(first)pick(first,true);else{$('main').hidden=true;say('No staff on the salary list.',true);}
})();"""


def page(d, note="", did=""):
    esc = html.escape
    data = json.dumps(d, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", " ").replace("\u2029", " ")
    P_ = SR.APP_PREFIX
    msg = ""
    if note:
        msg = esc(note) + (' &nbsp;<button type="button" id="undo" class="pill" data-id="%s">Undo</button>' % esc(did) if did.isalnum() else "")
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>New advance</title><style>%s</style></head><body><div class='w'>"
            "<div class='hd'><h1>New advance</h1><a href='%s'>&larr; Portal</a><a href='/ledger/'>Other entry</a></div>"
            "<div id='done' class='msg' role='status'%s>%s</div><div id='msg' class='msg' role='alert' hidden></div>%s"
            "<div class='three' id='main'><div id='list'><div class='lh'><span>Staff</span><span>Left to give</span></div><div id='rows' style='display:contents'></div></div>"
            "<label id='pick'>Staff<select id='who'></select></label>"
            "<div class='col'><b id='name' class='nm'></b><div class='card' id='facts'></div></div>"
            "<div class='col'><b id='give'></b><div class='card' style='gap:10px'><label id='al'>Amount (Rs)<input id='amt' inputmode='numeric' autocomplete='off'></label>"
            "<div class='mu'>Cut from salary of</div><div class='r'><button type='button' class='pill' data-how='this'>%s</button>"
            "<button type='button' class='pill' data-how='next'>%s</button><button type='button' class='pill' data-how='inst'>Instalments</button></div>"
            "<div id='inst' style='display:flex;flex-direction:column;gap:10px'><div class='mu'>How many months</div><div class='r'>%s</div><div id='mon'></div></div>"
            "<div id='bad' class='warn' hidden></div><div id='warn' class='warn' hidden></div>"
            "<div class='r'><button type='button' id='go' class='go'>Save</button><button type='button' id='no' class='no' hidden>Reject</button></div></div></div></div>"
            "<div class='ft'><a id='stm' href='/ledger/statement'>Statement</a><a href='/ledger/advances'>Running advances</a>"
            "<a href='%s/salary/advances?ym=%s'>%s in detail</a></div></div>"
            "<script type='application/json' id='d'>%s</script><script>%s</script></body></html>"
            % (CSS, PORTAL, "" if msg else " hidden", msg, "".join("<div class='msg err'>%s</div>" % esc(x) for x in d["notes"]),
               d["next"][0]["name"], d["next"][1]["name"], "".join("<button type='button' class='pill' data-n='%d'>%d</button>" % (k, k) for k in (2, 3, 4, 6)),
               P_, d["prev_ym"], d["prev"], data, JS))


# ------------------------------------------------------------------------------------------------------------ the doors ---
def _json(d, code=200):
    r = make_response(json.dumps(d, ensure_ascii=False), code)
    r.headers["Content-Type"] = "application/json; charset=utf-8"
    r.headers["Cache-Control"] = "no-store"
    return r


def _user():
    u = SR.current_user(request)
    return u if u and u.get("role") is not None and (u.get("caps") or {}).get("active") else None


def view(*a, **k):
    """This month: the new page. Another month, ?view=old, another login or a fault: the page underneath."""
    u = SR.current_user(request)
    ym, now_ym = (request.args.get("ym") or "").strip(), SR._today()[:7]
    if not u or not (u.get("caps") or {}).get("salary") or (ym and ym != now_ym) or request.args.get("view") == "old":
        return ORIG["view"](*a, **k)
    try:
        d = figures()
        con = _db()
        try:
            for r in open_asks(con):
                s = next((x for x in d["staff"] if x["name"] == r["staff"]), None)
                if s is None:
                    s = {"name": r["staff"], "nobase": True, "left": 0, "subs": [], "est": 0, "room": [0] * 7, "wait": 0}
                    d["staff"].append(s)
                s["ask"] = {"id": r["id"], "amount": r["amount"]}
        finally:
            con.close()
        y, m = int(now_ym[:4]), int(now_ym[5:7])
        d["prev_ym"] = "%04d-12" % (y - 1) if m == 1 else "%04d-%02d" % (y, m - 1)
        d["pick"], d["api"] = (request.args.get("staff") or "").strip(), SR.APP_PREFIX + "/advance/api/give"
        doc = page(d, (request.args.get("note") or "")[:200], (request.args.get("did") or "")[:40])
        return doc, 200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}
    except Exception as ex:                                              # noqa: BLE001
        print("advance_new: %s: %s" % (type(ex).__name__, ex), file=sys.stderr)
        return ORIG["view"](*a, **k)


def _door(fn):
    @functools.wraps(fn)
    def wrapped():
        u = _user()
        if not u:
            return _json({"ok": False, "error": "login"}, 403)
        try:
            return _json(fn(u, request.get_json(silent=True) or {}))
        except Say as ex:
            return _json({"ok": False, "error": str(ex)})
        except Exception as ex:                                          # noqa: BLE001
            if type(ex).__name__ == "DuplicateEntry":
                return _json({"ok": False, "dup": True, "error": "Not saved: the same advance is already in the ledger for today. Save it again only if it is a second one."})
            print("advance_new %s: %s: %s" % (fn.__name__, type(ex).__name__, ex), file=sys.stderr)
            return _json({"ok": False, "error": "Not saved. %s" % ex})
    return wrapped


@_door
def api_give(u, b):
    if not (u.get("caps") or {}).get("salary"):
        raise Say("Only the doctor's login gives an advance.")
    if b.get("undo"):
        return undo(u["user"], str(b["undo"]))
    return refuse(u["user"], int(b["refuse"])) if b.get("refuse") else give(u["user"], b)


@_door
def api_mine(u, b):
    con = _db()
    try:
        sid = SR.staff_for_user(con, u["user"])
        return dict(mine(con, sid), ok=True) if sid else {"ok": False}
    finally:
        con.close()


@_door
def api_ask(u, b):
    return dict(ask(u["user"], b.get("amount")), ok=True)


def api_console():
    """The owner's console reads this door by itself (its SCAN_DOORS list)."""
    u = _user()
    if not u or not (u.get("caps") or {}).get("salary"):
        return _json({"ok": False}, 403)
    con = _db()
    try:
        rows = open_asks(con)
    finally:
        con.close()
    return _json({"ok": True, "lines": [{"level": "flag", "b": r["staff"].split(" ")[0], "text": "asks Rs %s advance" % rs(r["amount"]), "link": "open",
                                         "url": "%s/salary/advances?staff=%s" % (SR.APP_PREFIX, urllib.parse.quote(r["staff"]))} for r in rows]})


# 'Meri attendance': the Advance card, above the Logout line
ME_ANCHOR = '  <div class="foot"><a href="{{ prefix }}/logout">Logout</a></div>'
ME_CARD = '  <div class="card" id="advme" hidden></div>\n  <script src="/register/advance.js" defer></script>\n'
ME_JS = r"""/* S1497 Advance maangein */(function(){
var B=document.getElementById('advme');if(!B||/[?&]as=/.test(location.search))return;
var D=null,err='',busy=false;
function el(t,s,x){var e=document.createElement(t);if(s)e.style.cssText=s;if(x!=null)e.textContent=x;return e;}
function f(n){return Number(n).toLocaleString('en-IN');}
function go(u,b){return fetch(u,b?{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).catch(function(){return null;});}
var ST={open:['Sir ke paas','#2563eb'],saving:['Sir ke paas','#2563eb'],given:['Manzoor','#1f7a4d'],no:['Manzoor nahi','#b3372d']};
function row(r){var d=el('div','display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:40px;font-size:16px;font-weight:700;margin-top:8px'),t=el('span');
 t.appendChild(document.createTextNode('Rs '+f(r.asked)+' maanga'));if(r.s==='given'){t.appendChild(document.createTextNode(', '));t.appendChild(el('b','',f(r.given)));t.appendChild(document.createTextNode(' mila'));}
 t.appendChild(el('div','font-size:13px;font-weight:400;opacity:.8',r.on));
 d.appendChild(t);d.appendChild(el('span','background:'+ST[r.s][1]+';color:#fff;border-radius:999px;padding:5px 12px;font-size:13px;font-weight:800;white-space:nowrap',ST[r.s][0]));return d;}
function draw(){B.hidden=false;B.textContent='';B.appendChild(el('b','font-size:16px','Advance'));
 if(D.open){B.appendChild(row(D.open));return;}
 var l=el('label','display:block;font-size:13px;margin-top:10px','Kitna chahiye (Rs)'),i=el('input','display:block;width:100%;box-sizing:border-box;min-height:46px;margin-top:4px;border:1px solid #4a6a85;border-radius:9px;background:#0b1b29;color:#fff;font-family:inherit;font-size:22px;font-weight:700;padding:0 12px');
 i.inputMode='numeric';i.autocomplete='off';i.id='advamt';l.appendChild(i);B.appendChild(l);
 var b=el('button','display:block;width:100%;min-height:46px;margin-top:10px;border:0;border-radius:10px;background:#2563eb;color:#fff;font-family:inherit;font-size:16px;font-weight:800;cursor:pointer','Advance maangein');b.type='button';B.appendChild(b);
 var m=el('div','font-size:14px;font-weight:700;color:#ffb4a8;margin-top:8px',err);m.setAttribute('role','alert');B.appendChild(m);
 b.onclick=function(){if(busy)return;var v=i.value.replace(/[,\s]/g,'');if(!/^\d+$/.test(v)||!+v){m.textContent='Kitna chahiye, rupaye mein likhiye';i.focus();return;}
  busy=true;b.disabled=true;b.textContent='Bhej rahe hain…';go('/register/advance/api/ask',{amount:+v}).then(function(r){busy=false;if(r&&r.ok){D=r;err='';draw();return;}
   err=(r&&r.error)||'Nahi gaya. Dobara dabaiye.';load();});};
 if(D.last)B.appendChild(row(D.last));}
function load(){go('/register/advance/api/mine').then(function(r){if(!r||!r.ok||busy)return;var i=document.getElementById('advamt');if(i&&(i.value||document.activeElement===i)&&!err&&!r.open)return;
 var keep=i?i.value:'';D=r;draw();i=document.getElementById('advamt');if(i&&keep)i.value=keep;err='';});}
load();document.addEventListener('visibilitychange',function(){if(!document.hidden)load();});
})();
"""


def script():
    r = make_response(ME_JS)
    r.headers["Content-Type"] = "application/javascript; charset=utf-8"
    r.headers["Cache-Control"] = "no-cache"
    return r


def install(app, sr):
    global SR
    SR = sr
    P = sr.APP_PREFIX
    con = _db()
    con.close()
    ORIG["view"] = app.view_functions["salary_advances_view"]
    app.view_functions["salary_advances_view"] = view
    for path, ep, fn, m in (("/advance.js", "advance_js", script, "GET"), ("/advance/api/mine", "advance_mine", api_mine, "GET"), ("/advance/api/ask", "advance_ask", api_ask, "POST"),
                            ("/advance/api/give", "advance_give", api_give, "POST"), ("/advance/api/console", "advance_console", api_console, "GET")):
        app.add_url_rule(P + path, ep, fn, methods=[m])
    if sr.ME_HTML.count(ME_ANCHOR) == 1:
        sr.ME_HTML = sr.ME_HTML.replace(ME_ANCHOR, ME_CARD + ME_ANCHOR)
    return True
