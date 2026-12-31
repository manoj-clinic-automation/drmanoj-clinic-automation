#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""amir_vouchers.py -- S1758_AMIR_ONE_JOB (Sanjeevni session 830, 31-Dec-2026; D1776): THE ONE PLACE THAT DECIDES EVERY STOCK VOUCHER LINE
AMIR IS ASKED TO KEY.  Nothing is frozen: every line is worked out when it is asked for.

  BATCHES   stock_batch_now (Marg's newest whole-store Batch Stock, bills added, sales taken off -- expiry_watch, F-2553 mended there), then
            the sales the spine has read since.  An item's batches must add up to Marg's own newest closing, or no line is drawn for it.
            A Batch Stock printed today is Marg's own figure as it stands: nothing to add, nothing to prove.
  A PAIR    a batch below nothing beside one with stock: RECEIVE into the first, ISSUE from the other.  The ISSUE is asked only after the
            RECEIVE is tapped.
  WRITE-OFF the owner's tap on Stock check (stock_desk_action / amir_job S969:wo:...).  Asked only while his count still holds: counted in the
            last `amir.count_days` days, or nothing has moved since; no later sale disproves it; no bill of the item waits for Marg; the gap
            today is not more than he approved.  Otherwise it is HELD, with the reason, on the owner's page only -- never on Amir's.
  AFTER A TAP (amir_voucher_tap) a line is not asked again until Marg can answer: a pair by a Batch Stock printed after the tap; a total by a
            closing of the tap's day or later.  Marg's closing says which voucher went in (explain); what is missing is asked again, alone.
Reads; writes its own table, and -- in sync(), run by expiry_watch after each run -- closes a write-off Marg shows, and asks Darpan's count.
Off: /root/finance/_off/ALL_OFF or AMIR_ONE_OFF.  No patient data.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = "S1758_AMIR_ONE_JOB"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
WO = "S969:wo:"
LINES = 6                                                       # the owner's rule: at most six lines on one voucher
COUNT_DAYS = 7
DDL = ("CREATE TABLE IF NOT EXISTS amir_voucher_tap (id INTEGER PRIMARY KEY, at TEXT NOT NULL, day TEXT NOT NULL, by_user TEXT, kind TEXT NOT NULL, "
       "k20 TEXT NOT NULL, item TEXT, batch TEXT, units INTEGER NOT NULL, why TEXT NOT NULL, ref TEXT, basis TEXT)")


def now():
    return dt.datetime.now(IST).replace(tzinfo=None, microsecond=0)


def is_off():
    return any(os.path.exists(os.path.join(HERE, "_off", f)) for f in ("ALL_OFF", "AMIR_ONE_OFF"))


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def _q(con, s, a=()):
    cur = con.execute(s, a)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, tuple(r))) for r in cur.fetchall()]


def ensure(con):
    con.execute(DDL)


def qty(units, pack):
    units, pack = int(units), int(pack or 1) or 1
    return str(units) if pack <= 1 else "%d:%d" % divmod(units, pack)


def _setting(con, key, default):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return int(float(r[0])) if r and str(r[0]).strip() else default
    except (sqlite3.Error, ValueError, TypeError):
        return default


# ------------------------------------------------------------------------------------------------ the batches, proven against Marg's closing
def batches(con, sp):
    """({k20: dict(item, pack, b={batch: units}, exp={batch: 'yyyy-mm'}, ok, total, marg)}, printed 'yyyy-mm-dd hh:mm:ss')."""
    import expiry_watch as E                                    # noqa: PLC0415 -- beside this file: the batch spellings and ties
    if not _has(con, "stock_batch_now"):
        return {}, ""
    rows = _q(con, "SELECT * FROM stock_batch_now")
    if not rows:
        return {}, ""
    r = con.execute("SELECT export_name FROM stock_expiry_run WHERE id=?", (rows[0]["run_id"],)).fetchone()
    m = re.search(r"__(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)__", str(r[0] if r else ""))
    printed = "%s-%s-%s %s:%s:%s" % m.groups() if m else str(rows[0]["at"] or "")[:19].replace("T", " ")
    after, sales_to = str(rows[0]["sales_after"] or ""), str(rows[0]["sales_to"] or "")
    raw = sales_to < after                                       # the report's own day is not closed in Marg's sales yet: the print is the figure
    out = {}
    for x in rows:
        d = out.setdefault(x["k20"], dict(item=x["item"], pack=int(x["pack"] or 1), b={}, exp={}))
        d["b"][x["batch"] or ""] = d["b"].get(x["batch"] or "", 0) + int(x["units"] or 0)
        d["exp"][x["batch"] or ""] = x["expiry"] or ""
    alias = {a["alias"]: a["k20"] for a in _q(sp, "SELECT alias, k20 FROM sp_alias")}
    if not raw:                                                 # the sales read since that run
        for l in _q(sp, "SELECT l.k20, l.batch, l.units, COALESCE(b.credit_note,0) AS cn FROM sp_sale_line l LEFT JOIN sp_sale_bill b "
                        "ON b.date=l.date AND b.bill=l.bill WHERE l.date > ?", (max(after, sales_to),)):
            d = out.get(alias.get(l["k20"], l["k20"]))
            if d is None:
                continue
            k = alias.get(l["k20"], l["k20"])
            nb = E.nbatch(l["batch"])
            if nb not in d["b"]:
                t = E._s693_sale_tie({(k, x): 1 for x in d["b"]}, {k: [(k, x) for x in d["b"]]}, k, nb)
                nb = t[1] if t else nb
            d["b"][nb] = d["b"].get(nb, 0) - int(round(l["units"] or 0)) * (-1 if l["cn"] else 1)
    for k, d in out.items():
        c = sp.execute("SELECT units FROM sp_close WHERE k20=? AND as_on=(SELECT MAX(as_on) FROM sp_close)", (k,)).fetchone()
        d["total"], d["marg"] = sum(d["b"].values()), (c[0] if c else None)
        d["ok"] = raw or (c is not None and abs(d["total"] - (c[0] or 0)) < 0.5)
    return out, printed


def _from(d, need, first_like=None):
    """[(batch, units)] to issue `need` from: the same batch typed differently first, then the earliest expiry; [] when the stock is short."""
    import expiry_watch as E                                    # noqa: PLC0415
    has = [(b, "", d["exp"].get(b) or "9999-99", u) for b, u in d["b"].items() if u > 0]
    has = E._fix_issue_order(first_like, has) if first_like else sorted(has, key=lambda h: (h[2], -h[3]))
    if not first_like:
        whole = [h for h in has if h[3] >= need]
        has = whole[:1] or has
    out = []
    for h in has:
        if need <= 0:
            break
        t = min(need, h[3])
        out.append((h[0], t))
        need -= t
    return out if need <= 0 else []


# ------------------------------------------------------------------------------------------------ what Marg's closing says went in
def unexplained(sp, k, day):
    """(units, closing day): how far Marg's newest closing stands from the last closing before `day` plus every bill since; None when no
    closing of that day or later is in."""
    a = sp.execute("SELECT as_on, units FROM sp_close WHERE k20=? AND as_on<? ORDER BY as_on DESC LIMIT 1", (k, day)).fetchone()
    z = sp.execute("SELECT as_on, units FROM sp_close WHERE k20=? ORDER BY as_on DESC LIMIT 1", (k,)).fetchone()
    if not a or not z or z[0] < day:
        return None
    mv = sp.execute("SELECT COALESCE(SUM(units),0) FROM sp_move WHERE k20=? AND date>? AND date<=? AND kind NOT IN ('RECONCILIATION','OPENING','RENAME_SPLIT')",
                    (k, a[0], z[0])).fetchone()[0] or 0
    return (z[1] or 0) - (a[1] or 0) - mv, z[0]


def explain(left, wo, n):
    """(write-off in, receive in, issue in) for an unexplained change `left` after a write-off of `wo` and a pair of `n`; None = no fit."""
    for r, v in ((-wo, (True, True, True)), (0, (False, True, True)), (n - wo, (True, True, False)), (-n - wo, (True, False, True)),
                 (n, (False, True, False)), (-n, (False, False, True))):
        if abs(left - r) < 0.5:
            return v
    return None


# ------------------------------------------------------------------------------------------------ the model
def writeoffs(con):
    return [w for w in _q(con, "SELECT d.id, d.item, d.item_norm, d.pack, d.units, d.point_id, d.job_key, a.id AS job, a.done_at FROM stock_desk_action d "
                               "JOIN amir_job a ON a.key=d.job_key WHERE d.kind='writeoff' ORDER BY d.id") if w["done_at"] is None] \
        if _has(con, "stock_desk_action") and _has(con, "amir_job") else []


def model(con, sp, today=None):
    """dict(receive=[line], issue=[line], held=[dict(item, code, en, units, pack)], printed).  line = dict(k20, item, batch, units, pack, why, ref)."""
    today = (today or now().date()).isoformat() if not isinstance(today, str) else today
    out = dict(receive=[], issue=[], held=[], printed="")
    B, printed = batches(con, sp)
    out["printed"] = printed
    taps = _q(con, "SELECT * FROM amir_voucher_tap ORDER BY id") if _has(con, "amir_voucher_tap") else []
    T = {}
    for t in taps:
        T.setdefault(t["k20"], []).append(t)
    # ---- the pairs
    for k, d in sorted(B.items(), key=lambda x: x[1]["item"]):
        mine = [t for t in T.get(k, []) if t["why"] == "pair"]
        fresh = [t for t in mine if t["at"] > printed]           # keyed after the newest Batch Stock: Marg cannot answer yet
        minus = [(b, -u) for b, u in d["b"].items() if u < 0]
        got = {t["batch"] for t in fresh if t["kind"] == "RECEIVE"}
        gone = {t["batch"] for t in fresh if t["kind"] == "ISSUE"}
        if fresh:                                               # this visit: the ISSUE follows the RECEIVE he has just tapped, by the same figures
            for t in fresh:
                if t["kind"] == "RECEIVE":
                    for b, u in json.loads(t["ref"] or "[]"):
                        if b not in gone:
                            out["issue"].append(dict(k20=k, item=d["item"], batch=b, units=int(u), pack=d["pack"], why="pair", ref=""))
        left = None
        if mine and not fresh:                                  # keyed before it: did both go in?
            n = sum(t["units"] for t in mine if t["kind"] == "RECEIVE" and t["day"] == mine[-1]["day"])
            u = unexplained(sp, k, mine[-1]["day"])
            wo = sum(t["units"] for t in T.get(k, []) if t["why"] == "writeoff" and t["day"] == mine[-1]["day"])
            v = explain(u[0], wo, n) if u and n else None
            left = v and (v[1], v[2])
            if left == (True, False) and not minus and not [t for t in mine if t["kind"] == "ISSUE" and t["day"] > mine[-1]["day"]]:
                same = [(t["batch"], t["units"]) for t in mine if t["kind"] == "ISSUE" and t["day"] == mine[-1]["day"]]
                for b, x in (same if sum(u_ for _b, u_ in same) == n and all(d["b"].get(b_, 0) >= u_ for b_, u_ in same) else _from(d, n)):
                    out["issue"].append(dict(k20=k, item=d["item"], batch=b, units=x, pack=d["pack"], why="pair", ref=""))
        if not minus or not (today >= printed[:10]):
            continue
        if not d["ok"]:
            out["held"].append(dict(item=d["item"], pack=d["pack"], units=sum(u for _b, u in minus), code="marg",
                                    en="a batch is below nothing, but its batches do not add up to Marg's stock yet"))
            continue
        for b, u in sorted(minus):
            if b in got:
                continue
            src = _from(dict(d, b=dict(d["b"])), u, first_like=b)
            if not src:
                out["held"].append(dict(item=d["item"], pack=d["pack"], units=u, code="nostock",
                                        en="batch %s is below nothing and no other batch has stock; its next bill settles it" % (b or "(blank)")))
                continue
            for sb, x in src:
                d["b"][sb] -= x
            only = left == (False, True)                        # the ISSUE is in Marg, the RECEIVE is not
            out["receive"].append(dict(k20=k, item=d["item"], batch=b, units=u, pack=d["pack"], why="pair", ref=json.dumps([] if only else src)))
    # ---- the owner's write-offs
    try:
        import voucher_judge as VJ                              # noqa: PLC0415
        RR = VJ.record_rows(con)
    except Exception:                                           # noqa: BLE001
        RR, VJ = {}, None
    days = _setting(con, "amir.count_days", COUNT_DAYS)
    for w in writeoffs(con):
        pack, want = int(w["pack"] or 1), int(w["units"] or 0)
        R = VJ.record_for(RR, {w["item_norm"]}) if RR else None
        k = (R or {}).get("k20") or ""
        d = B.get(k)

        def hold(code, en, u=want):
            out["held"].append(dict(item=w["item"], pack=pack, units=u, code=code, en=en, job=w["job"]))
        mine = [t for t in T.get(k, []) if t["why"] == "writeoff" and t["ref"] == w["job_key"]]
        if mine:
            u = unexplained(sp, k, mine[-1]["day"])
            if u is None:
                continue                                        # tapped; Marg's closing of that day is not in yet
            n = sum(t["units"] for t in T.get(k, []) if t["why"] == "pair" and t["kind"] == "RECEIVE" and t["day"] == mine[-1]["day"])
            v = explain(u[0], mine[-1]["units"], n)
            if v and v[0]:
                continue                                        # in Marg: sync() closes it
        if R is None or d is None or R.get("shelf_units") is None or R.get("marg_units") is None:
            hold("marg", "Marg's stock of it cannot be read today")
            continue
        gap = float(R["marg_units"]) - float(R["shelf_units"])
        p = con.execute("SELECT at FROM stock_point WHERE upper(item_norm)=? AND status='settled' ORDER BY at DESC LIMIT 1", (w["item_norm"],)).fetchone()
        day0 = str(p[0])[:10] if p else ""
        moved = (sp.execute("SELECT COUNT(*) FROM sp_move WHERE k20=? AND date>=? AND kind NOT IN ('RECONCILIATION','OPENING','RENAME_SPLIT')", (k, day0)).fetchone()[0]
                 if day0 else 1)
        age = (dt.date.fromisoformat(today) - dt.date.fromisoformat(day0)).days if day0 else 999
        if float(R.get("waiting_units") or 0) > 0 and float(R["shelf_units"]) - float(R["waiting_units"]) < 0 or not float(R["shelf_units"]) >= 0:
            hold("count", "more has been sold than the count held: count it again")
        elif (age > days and moved):
            hold("count", "counted %d days ago and much has moved since: count it again" % age)
        elif float(R.get("waiting_units") or 0) > 0 or gap < -0.5:
            hold("bill", "its purchase bill is not in Marg yet")
        elif gap < 0.5:
            hold("settled", "no longer short: Marg and the shelf agree")
        elif gap > want + 0.5:
            hold("owner", "now short by %s; you wrote off %s" % (qty(gap, pack), qty(want, pack)), int(gap))
        elif not d["ok"]:
            hold("marg", "its batches do not add up to Marg's stock yet")
        else:
            src = _from(d, int(round(gap)))
            if not src:
                hold("marg", "no batch in Marg holds that much")
            for b, x in src:
                out["issue"].append(dict(k20=k, item=w["item"], batch=b, units=x, pack=pack, why="writeoff", ref=w["job_key"]))
    return out


def next_voucher(M):
    """('RECEIVE' | 'ISSUE', at most six lines) -- the one voucher to key now, or None."""
    for kind, key in (("RECEIVE", "receive"), ("ISSUE", "issue")):
        if M[key]:
            return kind, M[key][:LINES]
    return None


def tap(con, who, kind, lines, printed=""):
    """He has keyed this voucher: one row per line."""
    ensure(con)
    t = now()
    for l in lines:
        con.execute("INSERT INTO amir_voucher_tap (at, day, by_user, kind, k20, item, batch, units, why, ref, basis) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (t.isoformat(sep=" "), t.date().isoformat(), who, kind, l["k20"], l["item"], l["batch"], int(l["units"]), l["why"], l["ref"], printed))
    return len(lines)


def tapped_today(con, day):
    """The newest voucher tap of the day ('' when none): the day's Batch Stock is asked after it."""
    if not _has(con, "amir_voucher_tap"):
        return ""
    r = con.execute("SELECT MAX(at) FROM amir_voucher_tap WHERE day=? AND why='pair'", (day,)).fetchone()
    return str(r[0] or "")


def sync(con, sp, log=print, ask=True):
    """After a run of the Expiry watch: a write-off Marg shows is closed; one that needs a fresh count goes on Darpan's next list."""
    ensure(con)
    M = model(con, sp)
    ts = now().isoformat(sep=" ")
    asked, shut = [], []
    held = {h.get("job"): h for h in M["held"] if h.get("job")}
    on_card = {l["ref"] for l in M["issue"]}
    for w in writeoffs(con):
        h = held.get(w["job"])
        in_marg = h is None and w["job_key"] not in on_card and con.execute("SELECT 1 FROM amir_voucher_tap WHERE ref=?", (w["job_key"],)).fetchone()
        if in_marg:
            last = con.execute("SELECT k20, day FROM amir_voucher_tap WHERE ref=? ORDER BY id DESC LIMIT 1", (w["job_key"],)).fetchone()
            in_marg = unexplained(sp, last[0], last[1]) is not None
        if in_marg or (h and h["code"] == "settled"):
            con.execute("UPDATE amir_job SET done_at=?, done_how=?, said_at=COALESCE(said_at,?) WHERE id=? AND done_at IS NULL",
                        (ts, "marg" if in_marg else "settled", ts, w["job"]))
            shut.append(w["item"])
    con.commit()
    if ask:
        try:
            import stock_watch as SW                            # noqa: PLC0415
            for h in M["held"]:
                if h["code"] == "count" and not (_has(con, "stock_watch_ask") and con.execute(
                        "SELECT 1 FROM stock_watch_ask WHERE item_norm=? AND done_at IS NULL", (SW.norm_name(h["item"]),)).fetchone()):
                    ok, _m, _c = SW.ask(con, h["item"], "system", sp=SW.Spine(), mode=None)
                    asked += [h["item"]] if ok else []
            con.commit()
        except Exception as e:                                  # noqa: BLE001 -- the page stands without it
            print("amir_vouchers sync: the counts could not be asked: %s" % str(e)[:160], file=sys.stderr)
    log("amir_vouchers: receive %d · issue %d · held %d · closed %s · counts asked %s" % (len(M["receive"]), len(M["issue"]), len(M["held"]),
                                                                                        ", ".join(shut) or "none", ", ".join(asked) or "none"))
    return M


def spine():
    p = os.environ.get("SPINE_DB") or os.path.join(HERE, "spine", "spine.db")
    return sqlite3.connect("file:%s?mode=ro" % p, uri=True)


def install_step(con, sp):
    """Once, by the installer: the old wrong-batch vouchers (stock_batch_fix, S690 .. S969) stop waiting -- every line is worked out here now -- and a
    write-off closed on his tap alone, which Marg's own closings do not show, waits again (DFO MR, tapped 1-Dec)."""
    ensure(con)
    ts = now().isoformat(sep=" ")
    n = con.execute("UPDATE stock_batch_fix SET status='superseded', note='S1758: worked out by amir_vouchers' WHERE status IN "
                    "('open','receive_only','issue_only')").rowcount if _has(con, "stock_batch_fix") else 0
    back = []
    if _has(con, "stock_desk_action") and _has(con, "amir_job"):
        for w in _q(con, "SELECT a.id, d.item, d.units, d.item_norm, substr(a.done_at,1,10) AS day FROM stock_desk_action d JOIN amir_job a ON a.key=d.job_key "
                         "WHERE d.kind='writeoff' AND a.done_at IS NOT NULL AND COALESCE(a.done_how,'') NOT IN ('marg','settled') AND a.key LIKE ?", (WO + "%",)):
            k = con.execute("SELECT k20 FROM stock_of_record WHERE upper(item)=?", (w["item_norm"],)).fetchone()
            u = unexplained(sp, k[0], w["day"]) if k else None
            if u is not None and abs(u[0]) < 0.5:               # every movement since is a bill: the voucher never went in
                con.execute("UPDATE amir_job SET done_at=NULL, done_how=NULL, said_at=NULL, said_by=NULL, said_what=NULL, reopened_at=? WHERE id=?", (ts, w["id"]))
                back.append(w["item"])
    con.commit()
    return n, back


if __name__ == "__main__" and sys.argv[1:] == ["install-step"]:
    c = sqlite3.connect(os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db"), timeout=60)
    n_, back_ = install_step(c, spine())
    print("install-step: %d old batch lines closed . write-offs waiting again: %s" % (n_, ", ".join(back_) or "none"))
elif __name__ == "__main__":                                    # read only: what would be asked now
    c = sqlite3.connect("file:%s?mode=ro" % (os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")), uri=True)
    s_ = spine()
    m_ = model(c, s_)
    for k_ in ("receive", "issue"):
        for l_ in m_[k_]:
            print(k_.upper(), l_["item"], l_["batch"], qty(l_["units"], l_["pack"]), l_["why"])
    for h_ in m_["held"]:
        print("HELD", h_["code"], h_["item"], qty(h_["units"], h_["pack"]), "--", h_["en"])
