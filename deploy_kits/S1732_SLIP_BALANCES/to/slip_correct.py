#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""slip_correct.py -- kit S1438_CORRECT_A_SLIP (the parent, session S727, 17-Dec-2026). NEW. Beside parchi_desk.py, mounted by its init.

THE OWNER, 17-Dec-2026 13:40: an X-ray slip had been written to the wrong patient, and "on the slip desk, the flow is very cumbersome for its
resolution and correction, even for me". His FINAL on the mock-up, 14:27: (1) the desk names the wrong slip and one tap puts it right;
(2) every saved slip has one "Correct" button -- the patient and the X-ray / procedure lines changed in place, the same number and day, no
reason to type, the old entry kept; (3) the same for the staff, in Hindi.

WHAT IT WRITES
  slip / slip_item   the correction itself, in one transaction, never past slip_log.LATE_DAYS days (slip_log._fixable).
  slip_correction    one row a correction: the slips whole BEFORE and AFTER (made on first use). "Undo" puts the before back, and only while
                     the slips still stand exactly as the correction left them. audit_log gets 'slip_correct' / 'slip_correct_undo' too.
  slip_correct_ok    "Both are right" on a named slip: not asked again.
A slip with a radd, or with money given back at the desk, or with an answer on "Slips not in Docterz", is not changed here: it says so.
A line with a chhoot Dr Manoj has approved is taken off by his login only; a chhoot still waiting goes with its line.

WHEN A SLIP IS NAMED (hints) -- only when the day's records leave one reading:
  exactly ONE patient whose X-ray/Proc slips are one too many for what Docterz billed him, and exactly ONE patient billed by Docterz with no
  slip line for it. Two slips: the one whose removal leaves him right (both are offered when either could be); one slip: only when Docterz
  billed him nothing and the slip's money is the other patient's. Anything less clear names nothing; the Correct button is there.
  The X-ray photos' times put the likelier of the two first ("X-ray taken first"); the person taps.
No patient name, number or secret in this file (F-185). Python 3.9, the standard library; Flask inside init only.
"""
import hashlib
import html as _h
import json
import re
import sqlite3
import sys

VERSION = "S1438 1a"
API = "/finance/slips/desk/api/correct"
_U = {"db": None, "gate": None, "eng": None, "state": None, "day": None}
SECS = ("xray", "proc")

DDL = """
CREATE TABLE IF NOT EXISTS slip_correction (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  at         TEXT NOT NULL,
  who        TEXT NOT NULL,
  how        TEXT NOT NULL DEFAULT '',
  day        TEXT NOT NULL DEFAULT '',
  before     TEXT NOT NULL,
  after      TEXT NOT NULL,
  undone_by  TEXT NOT NULL DEFAULT '',
  undone_at  TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS slip_correct_ok (
  key  TEXT PRIMARY KEY,
  who  TEXT NOT NULL,
  at   TEXT NOT NULL
);
"""


class CorrectError(Exception):
    """ask: a word the page sends back to go on ('dup_ok')."""
    def __init__(self, hi, en, ask=""):
        Exception.__init__(self, en)
        self.hi, self.en, self.ask = hi, en, ask


def _SL():
    import slip_log                                      # noqa: PLC0415
    return slip_log


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def ensure(con):
    con.executescript(DDL)
    con.commit()


# ---------------------------------------------------------------------------------------------------------------- one slip, whole
def _rows(con, sid):
    s = con.execute("SELECT * FROM slip WHERE id=?", (sid,)).fetchone()
    if s is None:
        return None
    its = [dict(r) for r in con.execute("SELECT * FROM slip_item WHERE slip_id=? ORDER BY sort, id", (sid,))]
    adj = []
    if _has(con, "slip_adjust"):
        adj = [dict(id=r["id"], state=r["state"], clinic_id=r["clinic_id"], item_id=r["item_id"])
               for r in con.execute("SELECT * FROM slip_adjust WHERE slip_id=? ORDER BY id", (sid,))]
    return dict(slip=dict(s), items=its, adj=adj)


def sig_of(slip, items):
    """What the page saw of a slip; a save or an undo goes through only while it still stands so."""
    k = [slip["id"], slip["state"], slip["slip_no"], slip["day"], slip["clinic_id"] or "", slip["no_id_name"] or "",
         [[i["id"], i["service_id"], i["name"], i["side"] or "", int(i["price_p"] or 0), int(i.get("discount_p") or 0)]
          for i in sorted(items, key=lambda x: x["id"])]]
    return hashlib.md5(json.dumps(k, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def _sig(con, sid):
    r = _rows(con, sid)
    return sig_of(r["slip"], r["items"]) if r else ""


def _live_adj(con, sid):
    if not _has(con, "slip_adjust"):
        return []
    return [dict(r) for r in con.execute("SELECT * FROM slip_adjust WHERE slip_id=? AND state IN ('pending','approved')", (sid,))]


def _nid(con, sid):
    return _has(con, "nid_mark") and con.execute("SELECT 1 FROM nid_mark WHERE slip_id=? AND state='live'", (sid,)).fetchone() is not None


def _stop_if_tied(con, s):
    adj = _live_adj(con, s["id"])
    if any(a["kind"] == "cancel" for a in adj):
        raise CorrectError("Parchi %d ka radd likha hai -- yahan nahi badal sakti." % s["slip_no"],
                           "Slip %d has a cancellation on it -- it cannot be changed here." % s["slip_no"])
    if any((a.get("refund_t") or "").strip() for a in adj):
        raise CorrectError("Parchi %d par paise wapas diye gaye hain -- yahan nahi badal sakti." % s["slip_no"],
                           "Money was given back on slip %d -- it cannot be changed here." % s["slip_no"])
    if _nid(con, s["id"]):
        raise CorrectError("Parchi %d par Dr sahab ka jawab hai ('Docterz mein nahi') -- unse kahein." % s["slip_no"],
                           "Slip %d has an answer on 'Slips not in Docterz' -- undo that answer first." % s["slip_no"])
    try:                                                 # S1732 (D1760): a line someone still owes, or has paid later, is not changed here
        import slip_balance                              # noqa: PLC0415
        held = bool(slip_balance.on_slip(con, s["id"]))
    except ImportError:
        held = False
    if held:
        raise CorrectError("Slip %d has a balance on it -- take the balance off first (Balances)." % s["slip_no"],
                           "Slip %d has a balance on it -- take the balance off first (Balances)." % s["slip_no"])
    return adj


# ---------------------------------------------------------------------------------------------------------------- the writing
def _patient_for(con, SL, cid, day):
    """(name, is_new) for an ID a slip may carry; the desk's own tests."""
    if not SL._s1025_id_ok(con, cid):
        raise CorrectError("Naam clinic ID nahi hai -- list se mareez chunein.", "A name is not a clinic ID -- pick the patient from the list.")
    p = SL.patient(con, cid)
    if not p:
        hi, n = SL.highest_id(con), SL._int(cid)
        if hi and n is not None and n > hi + SL.ID_JUMP:
            raise CorrectError("ID %s bahut aage hai -- dobara dekhein." % cid, "ID %s is far ahead of the last one -- check it." % cid)
    return ((p[0] if p else "") or "")[:80], 1 if SL.is_new_id(con, cid, day) else 0


def _set_patient(con, SL, s, cid, who, now):
    name, new = _patient_for(con, SL, cid, s["day"])
    con.execute("UPDATE slip SET clinic_id=?, no_id_name='', name_seen=?, is_new=?, updated_by=?, updated_at=? WHERE id=?",
                (cid, name, new, who, now, s["id"]))
    if _has(con, "slip_adjust"):                          # a chhoot on a line that stays names the same patient as its slip
        con.execute("UPDATE slip_adjust SET clinic_id=? WHERE slip_id=? AND state IN ('pending','approved')", (cid, s["id"]))


def _drop_items(con, s, its, adj, owner):
    for it in its:
        mine = [a for a in adj if a["item_id"] == it["id"]]
        if any(a["state"] == "approved" for a in mine) and not owner:
            raise CorrectError("%s ki chhoot Sir manzoor kar chuke hain -- yeh line Sir hi hata sakte hain." % it["name"],
                               "%s has an approved discount -- only Dr Manoj can take this line off." % it["name"])
        for a in mine:
            con.execute("UPDATE slip_adjust SET state='replaced' WHERE id=?", (a["id"],))
        con.execute("DELETE FROM slip_item WHERE id=? AND slip_id=?", (it["id"], s["id"]))


def _add_items(con, SL, s, add):
    """add: [{id, k, side}] from the rate page; returns the lines as written."""
    form, n = {}, {"xray": 0, "proc": 0}
    for a in add:
        k = "xray" if a.get("k") == "xray" else "proc"
        form["%s%d" % (k, n[k])] = str(a.get("id") or "")
        form["%s%d_side" % (k, n[k])] = str(a.get("side") or "")
        n[k] += 1
    if n["xray"] > SL.MAX_XRAY or n["proc"] > SL.MAX_PROC:
        raise CorrectError("Ek parchi par itni line nahi.", "Too many lines for one slip.")
    try:
        its = SL.items_from_form(con, form)
    except SL.SlipError as ex:
        raise CorrectError(str(ex), "Pick the X-ray or procedure from the list.")
    top = con.execute("SELECT COALESCE(MAX(sort),-1) FROM slip_item WHERE slip_id=?", (s["id"],)).fetchone()[0]
    for i, it in enumerate(its):
        con.execute("INSERT INTO slip_item(slip_id, kind, service_id, name, side, price_p, sort, discount_p) VALUES (?,?,?,?,?,?,?,0)",
                    (s["id"], it["kind"], it["service_id"], it["name"], it.get("side", ""), int(it["price_p"] or 0), top + 1 + i))
    have = {k: con.execute("SELECT COUNT(*) FROM slip_item WHERE slip_id=? AND kind=?", (s["id"], k)).fetchone()[0] for k in SECS}
    if have["xray"] > SL.MAX_XRAY or have["proc"] > SL.MAX_PROC:
        raise CorrectError("Ek parchi par itni line nahi.", "Too many lines for one slip.")
    return its


def _run(con, who, how, sids, work):
    """The whole correction in one transaction: before, the work, after, the row that Undo reads, the audit."""
    SL = _SL()
    ensure(con)
    con.execute("BEGIN IMMEDIATE")
    try:
        before = [_rows(con, i) for i in sids]
        now = SL._stamp()
        work(con, SL, now)
        for i in sids:
            con.execute("UPDATE slip SET updated_by=?, updated_at=? WHERE id=?", (who, now, i))
        after = [_rows(con, i) for i in sids]
        day = after[0]["slip"]["day"]
        b, a = json.dumps(before, ensure_ascii=False), json.dumps(after, ensure_ascii=False)
        cid = con.execute("INSERT INTO slip_correction(at, who, how, day, before, after) VALUES (?,?,?,?,?,?)", (now, who, how, day, b, a)).lastrowid
        for x, y in zip(before, after):
            SL._audit_safe(con, x["slip"]["id"], "slip_correct", json.dumps(x, ensure_ascii=False), json.dumps(y, ensure_ascii=False), who)
        con.commit()
        return cid
    except BaseException:
        con.rollback()
        raise


def correct(con, who, owner, sid, seen, cid, keep, add, dup_ok=False):
    """The Correct button on one saved slip: its patient, and (X-ray/Proc) its lines. Returns the correction's number."""
    SL = _SL()
    SL.ensure(con)

    def work(con, SL, now):
        try:
            s = dict(SL._fixable(con, who, sid))
        except SL.SlipError as ex:
            raise CorrectError(str(ex), "This slip can no longer be changed here (older than %d days, or taken off)." % SL.LATE_DAYS)
        cur = _rows(con, sid)
        if sig_of(cur["slip"], cur["items"]) != str(seen or ""):
            raise CorrectError("Yeh parchi beech mein badal gayi -- dobara dekhein.", "This slip was changed meanwhile -- look again.")
        adj = _stop_if_tied(con, s)
        newp = bool(cid) and cid != (s["clinic_id"] or "")
        if not cid and not s["no_id_name"]:
            raise CorrectError("Mareez chunein.", "Pick the patient.")
        gone = []
        if s["series"] == "xp":
            kept = {int(k) for k in keep}
            gone = [i for i in cur["items"] if i["id"] not in kept]
            if len(cur["items"]) - len(gone) + len(add) < 1:
                raise CorrectError("Kam se kam ek X-ray ya procedure chunein.", "Pick at least one X-ray or procedure.")
        if not newp and not gone and not (s["series"] == "xp" and add):
            raise CorrectError("Kuch badla nahi.", "Nothing was changed.")
        if newp and s["series"] == "opd":
            o = con.execute("SELECT slip_no FROM slip WHERE series='opd' AND state='ok' AND day=? AND clinic_id=? AND id<>?",
                            (s["day"], cid, sid)).fetchone()
            if o:
                raise CorrectError("ID %s ki OPD parchi us din pehle se hai (%d)." % (cid, o[0]), "ID %s already has an OPD slip that day (%d)." % (cid, o[0]))
        _drop_items(con, s, gone, adj, owner)
        if newp:
            _set_patient(con, SL, s, cid, who, now)
        if s["series"] == "xp" and add:
            _add_items(con, SL, s, add)
        if s["series"] == "xp" and not dup_ok:            # the very slip this kit was built for: the same line twice on one patient
            me = cid or s["clinic_id"]
            mine = {(r[0], r[1] or "") for r in con.execute("SELECT name, side FROM slip_item WHERE slip_id=?", (sid,))}
            for r in con.execute("SELECT s.slip_no, i.name, i.side FROM slip s JOIN slip_item i ON i.slip_id=s.id WHERE s.series='xp' AND "
                                 "s.state='ok' AND s.day=? AND s.clinic_id=? AND s.clinic_id<>'' AND s.id<>?", (s["day"], me, sid)).fetchall():
                if (r[1], r[2] or "") in mine:
                    raise CorrectError("%s is mareez ki parchi %d par bhi hai." % (r[1], r[0]),
                                       "%s is already on this patient's slip %d." % (r[1], r[0]), ask="dup_ok")

    return _run(con, who, "button", [int(sid)], work)


def undo(con, who, owner, corr):
    """The before put back, whole -- by the one who corrected, or Dr Manoj."""
    SL = _SL()
    ensure(con)
    con.execute("BEGIN IMMEDIATE")
    try:
        r = con.execute("SELECT * FROM slip_correction WHERE id=? AND undone_at=''", (corr,)).fetchone()
        if r is None or not (owner or r["who"] == who):
            raise CorrectError("Yeh wapas nahi ho sakta.", "This cannot be undone.")
        before, after = json.loads(r["before"]), json.loads(r["after"])
        now = SL._stamp()
        for x in after:
            if _sig(con, x["slip"]["id"]) != sig_of(x["slip"], x["items"]) or SL._late_day(x["slip"]["day"]) is None:
                raise CorrectError("Parchi uske baad badal gayi -- wapas nahi ho sakta.", "The slip was changed after that -- it cannot be undone.")
        for x in before:
            con.execute("DELETE FROM slip_item WHERE slip_id=?", (x["slip"]["id"],))
        for x in before:
            s = x["slip"]
            con.execute("UPDATE slip SET clinic_id=?, no_id_name=?, is_new=?, name_seen=?, updated_by=?, updated_at=? WHERE id=?",
                        (s["clinic_id"], s["no_id_name"], s["is_new"], s["name_seen"], who, now, s["id"]))
            for it in x["items"]:
                k = list(it)
                con.execute("INSERT INTO slip_item(%s) VALUES (%s)" % (",".join(k), ",".join("?" * len(k))), [it[c] for c in k])
            for a in x["adj"]:
                con.execute("UPDATE slip_adjust SET state=?, clinic_id=? WHERE id=?", (a["state"], a["clinic_id"], a["id"]))
            SL._audit_safe(con, s["id"], "slip_correct_undo", json.dumps({"correction": corr}), json.dumps(x, ensure_ascii=False), who)
        con.execute("UPDATE slip_correction SET undone_by=?, undone_at=? WHERE id=?", (who, now, corr))
        con.commit()
    except BaseException:
        con.rollback()
        raise


# ---------------------------------------------------------------------------------------------------------------- the wrong slip, named
def _photo_first(con, day, cid):
    try:
        r = con.execute("SELECT MIN(file_time) FROM xray_filing WHERE day=? AND clinic_id=? AND action<>'dup' AND file_time<>''", (day, cid)).fetchone()
        return (r[0] or "") if r else ""
    except sqlite3.Error:
        return ""


def _options(con, SL, sec, amount, written):
    """What the other patient may have had for this money: the slip's own lines when they come to it, a rate at this price, or one on both sides."""
    out = []
    if written:
        out.append(dict(id="w", n=written, p=amount))
    xr, pr = SL.services(con)
    use = SL.usage_counts(con, 365)
    rows = sorted(xr if sec == "xray" else pr, key=lambda r: (-int(use.get(r["id"], 0)), r["name"].lower()))
    out += [dict(id="s:%d" % r["id"], n=r["name"], p=amount) for r in rows if r["price_p"] == amount and r["name"] != written]
    out += [dict(id="d:%d" % r["id"], n=r["name"], both=1, p=amount) for r in rows if r["side"] and r["price_p"] * 2 == amount]
    return out[:5]


def hints(con, day):
    """[] or one named slip of this day. A pure read."""
    SL = _SL()
    arrived, lines = SL._docterz(con, day)
    if arrived is None:
        return []
    slips = [s for s in SL.day_slips(con, day, "xp") if s["state"] == "ok"]
    if any(s["no_id_name"] or not s["clinic_id"] for s in slips):      # a slip with no ID may be the missing one
        return []
    doc, names = {}, {}
    for ln in lines:
        c = str(ln["clinic_id"] or "")
        if c and ln["patient"]:
            names.setdefault(c, ln["patient"])
        if c and ln["section"] in SECS and int(ln["amount_p"] or 0) > 0:
            doc.setdefault(c, {"xray": 0, "proc": 0})[ln["section"]] += int(ln["amount_p"])
    pat = {}
    for s in slips:
        pat.setdefault(s["clinic_id"], []).append(s)

    def sums(ss):
        t = {"xray": 0, "proc": 0}
        for s in ss:
            for i in s["items"]:
                t[i["kind"]] += int(i["price_p"] or 0) - int(i.get("discount_p") or 0)
        return t
    zero = {"xray": 0, "proc": 0}
    miss = []                                             # billed, and no slip line of that kind
    radd = {str(s["clinic_id"] or "") for s in SL.day_slips(con, day, "xp") if s["state"] == "cancelled"}
    for c, d in doc.items():
        if c in radd:                                     # his slip was cancelled: that bill is the radd's
            continue
        have = {i["kind"] for s in pat.get(c, []) for i in s["items"]}
        miss += [(c, k, d[k]) for k in SECS if d[k] > 0 and k not in have]
    more = []
    for c, ss in pat.items():
        d = doc.get(c, zero)
        if any(_live_adj(con, s["id"]) or _nid(con, s["id"]) for s in ss):
            continue
        empty = [s for s in ss if not s["items"]]
        if len(ss) == 2 and len(empty) == 1 and sums(ss) == d:
            more.append((c, ss, ss))                      # one slip left empty: either may be the other patient's
        elif len(ss) == 2 and not empty:
            can = [t for t in ss if sums([s for s in ss if s is not t]) == d]
            if can and sums(ss) != d:
                more.append((c, ss, can))
        elif len(ss) == 1 and d == zero and ss[0]["items"]:
            more.append((c, ss, ss))
    if len(miss) != 1 or len(more) != 1 or miss[0][0] == more[0][0]:
        return []
    (b, sec, amt), (a, ss, can) = miss[0], more[0]
    can = [s for s in can if not s["items"] or any(i["kind"] == sec for i in s["items"])]
    if not can or len(ss) == 2 and not any(i["kind"] == sec for s in ss for i in s["items"]):
        return []                                         # injections written twice say nothing about a missing X-ray slip
    if len(ss) == 1:
        want = dict(zero)
        want[sec] = amt
        if sums(ss) != want:
            return []
    key = "hc:%s:%s:%s:%s" % (day, a, b, "-".join(str(s["id"]) for s in ss))
    if _has(con, "slip_correct_ok") and con.execute("SELECT 1 FROM slip_correct_ok WHERE key=?", (key,)).fetchone():
        return []
    can = sorted(can, key=lambda s: s["slip_no"])
    likely, word = (can[0]["id"], "") if len(can) == 1 else (None, "")
    if len(can) == 2 and sec == "xray":
        ta, tb = _photo_first(con, day, a), _photo_first(con, day, b)
        if ta and tb and ta != tb:
            likely, word = (can[0]["id"], "first") if tb < ta else (can[1]["id"], "later")
    w = ""
    if len(can) == 1 and can[0]["items"] and all(i["kind"] == sec for i in can[0]["items"]) and sums(can)[sec] == amt:
        w = SL._items_label(can[0]["items"])
    nm = lambda c, s=None: names.get(c) or (s or {}).get("name_seen") or (SL.patient(con, c) or ("",))[0] or c   # noqa: E731
    return [dict(key=key, day=day, a=a, an=nm(a, ss[0]), b=b, bn=nm(b), sec=sec, amt=amt, adoc=doc.get(a, zero), slips=[dict(
        id=s["id"], no=s["slip_no"], items=SL._items_label(s["items"]) if s["items"] else "") for s in can],
        n=len(ss), all=[s["id"] for s in ss], likely=likely, word=word, opts=_options(con, SL, sec, amt, w))]


def all_hints(con):
    import datetime as dt                                # noqa: PLC0415
    SL = _SL()
    out = []
    for i in range(SL.LATE_DAYS + 1):
        out += hints(con, (SL._now().date() - dt.timedelta(days=i)).isoformat())
    return out


def names_patient(con, day, cid):
    """The day check asks: is this patient's missing slip one the desk can name? (kit S1438's link)"""
    return any(h["b"] == str(cid or "") for h in hints(con, day))


def apply_hint(con, who, key, sid, opt):
    """One tap: the chosen slip becomes the other patient's with the line picked; the first patient's own line stays on his other slip."""
    SL = _SL()
    SL.ensure(con)
    m = re.match(r"hc:(\d{4}-\d\d-\d\d):", str(key or ""))
    h = next((x for x in (hints(con, m.group(1)) if m else []) if x["key"] == key), None)
    if h is None or sid not in [s["id"] for s in h["slips"]]:
        raise CorrectError("Yeh ab list mein nahi -- shayad theek ho chuka hai.", "This is no longer on the list -- it may already be right.")
    if opt not in [o["id"] for o in h["opts"]]:
        raise CorrectError("X-ray chunein.", "Pick what was done.")

    def work(con, SL, now):
        again = hints(con, h["day"])                      # read again inside the transaction
        if not again or again[0]["key"] != key or sid not in [s["id"] for s in again[0]["slips"]]:
            raise CorrectError("Yeh parchi beech mein badal gayi -- dobara dekhein.", "This slip was changed meanwhile -- look again.")
        try:
            s = dict(SL._fixable(con, who, sid))
        except SL.SlipError as ex:
            raise CorrectError(str(ex), "This slip can no longer be changed here.")
        other = [i for i in h["all"] if i != sid]
        its = _rows(con, sid)["items"]
        if opt != "w":
            if other and not _rows(con, other[0])["items"]:      # his own line sits on the slip that is leaving him
                con.execute("UPDATE slip_item SET slip_id=? WHERE slip_id=?", (other[0], sid))
            else:
                _drop_items(con, s, its, [], False)
        _set_patient(con, SL, s, h["b"], who, now)
        if opt != "w":
            n = int(opt[2:])
            _add_items(con, SL, s, [dict(id=n, k=h["sec"], side=x) for x in (("R", "L") if opt[0] == "d" else ("",))])

    c = _run(con, who, "named", list(h["all"]), work)
    s = con.execute("SELECT slip_no FROM slip WHERE id=?", (sid,)).fetchone()
    o = [r[0] for r in con.execute("SELECT slip_no FROM slip WHERE id IN (%s) AND id<>? ORDER BY slip_no" % ",".join("?" * len(h["all"])),
                                   list(h["all"]) + [sid])]
    return c, h, s[0], o


def both_right(con, who, key):
    SL = _SL()
    m = re.match(r"hc:(\d{4}-\d\d-\d\d):", str(key or ""))
    if not m or not any(x["key"] == key for x in hints(con, m.group(1))):
        return
    ensure(con)
    con.execute("INSERT OR IGNORE INTO slip_correct_ok(key, who, at) VALUES (?,?,?)", (key, who, SL._stamp()))
    SL._audit_safe(con, 0, "slip_correct_both_right", None, json.dumps({"key": key}), who)
    con.commit()


# ---------------------------------------------------------------------------------------------------------------- the box on the desk
def _rs(p):
    return _SL()._rs(p)


def box_inner(con, eng):
    E = _h.escape
    SL = _SL()
    out = []
    for h in all_hints(con):
        W = (lambda hi, en: en if eng else hi)
        what = W({"xray": "X-ray", "proc": "procedure"}[h["sec"]], {"xray": "X-ray", "proc": "procedure"}[h["sec"]])
        d = "" if h["day"] == SL._today() else SL._dmy(h["day"])[:6] + " · "
        if h["n"] == 2:
            kw = "X-ray" if h["sec"] == "xray" and not h["adoc"]["proc"] else "X-ray/Proc"
            ttl = W("%s ki do %s parchi hain. Ek %s ki hai" % (h["an"], kw, h["bn"]), "%s has two %s slips. One of them is %s’s" % (h["an"], kw, h["bn"]))
        else:
            ttl = W("Parchi %d %s ki lagti hai, %s ki nahi" % (h["slips"][0]["no"], h["bn"], h["an"]),
                    "Slip %d looks like %s’s, not %s’s" % (h["slips"][0]["no"], h["bn"], h["an"]))
        ad = " + ".join("%s %s" % ({"xray": "X-ray", "proc": "procedure"}[k], _rs(v)) for k, v in h["adoc"].items() if v)
        l1 = W("Docterz mein %s" % ad if ad else "Docterz mein X-ray / procedure nahi", "Docterz billed %s" % ad if ad else "Docterz billed no X-ray or procedure")
        l2 = W("Docterz mein %s %s hai, uski parchi nahi" % (what, _rs(h["amt"])), "Docterz billed %s %s, and there is no slip for it" % (what, _rs(h["amt"])))

        def opt(grp, v, left, right, on):
            return ('<button type="button" class="scho%s" data-g="%s" data-v="%s" aria-pressed="%s"><span>%s</span><b>%s</b></button>'
                    % (" on" if on else "", grp, E(str(v)), "true" if on else "false", E(left), E(right)))
        sl = ""
        if len(h["slips"]) > 1:
            lw = {"first": W("X-ray pehle hua", "X-ray taken first"), "later": W("X-ray baad mein hua", "X-ray taken later"), "": ""}[h["word"]]
            sl = '<div class="schq">%s</div>' % E(W("%s ki parchi kaun si hai?" % h["bn"], "Which slip is %s’s?" % h["bn"])) + "".join(
                opt("s", s["id"], str(s["no"]), lw if s["id"] == h["likely"] else "", s["id"] == h["likely"]) for s in h["slips"])
        one = h["opts"][0]["id"] if h["opts"] and h["opts"][0]["id"][0] in "ws" and len([o for o in h["opts"] if o["id"][0] == "s"]) <= 1 else ""
        ol = "".join(opt("o", o["id"], o["n"] + (W(", dono taraf", ", both sides") if o.get("both") else ""), _rs(o["p"]), o["id"] == one) for o in h["opts"])
        fixsid = h["slips"][0]["id"] if len(h["slips"]) == 1 else (h["likely"] or h["slips"][0]["id"])
        out.append(
            '<section class="sch" data-key="%s" data-day="%s" data-sid="%s"><h2>%s%s</h2><div class="schl"><b>%s</b> (%s): %s</div><div class="schl"><b>%s</b> (%s): %s</div>%s'
            '<div class="schq">%s</div>%s%s<div class="sche" aria-live="polite"></div><div class="schb"><button type="button" class="sch-o" data-a="other">%s</button>'
            '<button type="button" class="sch-n" data-a="right">%s</button></div></section>'
            % (E(h["key"]), E(h["day"]), h["slips"][0]["id"] if len(h["slips"]) == 1 else (h["likely"] or ""), E(d), E(ttl),
               E(h["an"]), E(h["a"]), E(l1), E(h["bn"]), E(h["b"]), E(l2), sl,
               E(W("%s ka kya hua tha?" % h["bn"], "What did %s have?" % h["bn"])), ol or '<div class="schl">%s</div>' % E(
                   W("Is daam ki koi line rate list mein nahi -- neeche 'Kuch aur' dabayein.", "No line at this price on the rate page -- use 'Something else' below.")),
               ('<button type="button" class="sch-y" data-a="yes">%s</button>' % E(W("Haan, theek karein", "Yes, put it right"))) if ol else "",
               E(W("Kuch aur", "Something else")), E(W("Dono sahi hain", "Both are right") if h["n"] == 2 else W("Nahi, sahi hai", "No, it is right"))))
    return "".join(out)


CSS = ("<style>.sch{background:#fff8ec;border:2px solid #b7791f;border-radius:12px;padding:10px;margin:0 0 10px;display:flex;flex-direction:column;gap:7px;max-width:620px}"
       ".sch h2{margin:0;font-size:18px;line-height:1.35;color:#5b3600}.schl{font-size:15px}.schq{font-weight:700;font-size:15px}"
       ".scho{display:flex;justify-content:space-between;align-items:center;gap:8px;text-align:left;min-height:46px;border-radius:9px;padding:4px 12px;font-size:16px;"
       "font-weight:600;border:2px solid #9fb0bb;background:#fff;color:#14181c}.scho.on{border-color:#14456e;background:#dbe9f5}"
       ".sch-y{min-height:48px;border-radius:9px;border:2px solid #14456e;background:#14456e;color:#fff;font-weight:700;font-size:16px}"
       ".schb{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.sch-o,.sch-n{min-height:46px;border-radius:9px;background:#fff;font-weight:600;font-size:16px;border:2px solid #14456e;color:#14456e}"
       ".sch-n{border-color:#9aa5b1;color:#3b4a55}.sche{color:#9c2a20;font-weight:600;font-size:15px}.sche:empty{display:none}"
       ".schd{background:#dff0d8;border:2px solid #1e6b3a;border-radius:12px;padding:10px;margin:0 0 10px;color:#14451f;display:flex;align-items:center;justify-content:space-between;gap:8px;max-width:620px}"
       ".schd button{min-height:46px;border-radius:9px;background:#fff;border:2px solid #14456e;color:#14456e;font-weight:600;padding:4px 14px;font-size:16px}</style>")

JS = ('<script>(function(){var A=%(api)s,w=document.getElementById("schw"),D=document.getElementById("schd"),W=%(words)s,busy=false,touched=0;'
      'function post(p,b){return fetch(A+p,{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)})'
      '.then(function(r){return r.json();}).catch(function(){return {ok:false,err:W.net};});}'
      'function load(){if(busy||Date.now()-touched<120000)return;fetch(A+"/box",{credentials:"same-origin"}).then(function(r){return r.json();}).then(function(r){if(r&&r.ok&&!busy)w.innerHTML=r.html||"";}).catch(function(){});}'
      'window.SCH={done:function(t,c){D.innerHTML="";var d=document.createElement("div");d.className="schd";var s=document.createElement("span");s.textContent="\\u2713 "+t;d.appendChild(s);'
      'if(c){var b=document.createElement("button");b.type="button";b.textContent=W.undo;b.onclick=function(){b.disabled=true;post("/undo",{id:c}).then(function(r){if(r.ok){D.innerHTML="";touched=0;load();if(window.DESK)DESK.refresh();}'
      'else{b.disabled=false;s.textContent=r.err||W.net;}});};d.appendChild(b);}D.appendChild(d);touched=0;load();}};'
      'w.addEventListener("click",function(ev){var b=ev.target.closest?ev.target.closest("button"):null;if(!b)return;var c=b.closest(".sch");if(!c)return;touched=Date.now();var e=c.querySelector(".sche");e.textContent="";'
      'if(b.className.indexOf("scho")===0){[].forEach.call(c.querySelectorAll(".scho[data-g=\\""+b.getAttribute("data-g")+"\\"]"),function(x){x.className="scho";x.setAttribute("aria-pressed","false");});b.className="scho on";b.setAttribute("aria-pressed","true");return;}'
      'var so=c.querySelector(".scho.on[data-g=s]"),oo=c.querySelector(".scho.on[data-g=o]"),sid=so?+so.getAttribute("data-v"):+(c.getAttribute("data-sid")||0),a=b.getAttribute("data-a");'
      'if(a==="other"){if(!sid){e.textContent=W.pick;return;}if(window.DESK)DESK.open(c.getAttribute("data-day"),sid);return;}'
      'if(a==="yes"){if(!sid){e.textContent=W.pick;return;}if(!oo){e.textContent=W.picko;return;}}'
      'busy=true;b.disabled=true;post(a==="yes"?"/named":"/right",{key:c.getAttribute("data-key"),id:sid,opt:oo?oo.getAttribute("data-v"):""}).then(function(r){busy=false;b.disabled=false;'
      'if(!r.ok){e.textContent=r.err||W.net;return;}touched=0;if(a==="yes"){SCH.done(r.msg,r.corr);if(window.DESK)DESK.refresh();}else load();});});'
      'setInterval(load,60000);})();</script>')


def desk_box(con, eng=False):
    """What parchi_desk.page() puts at the top of the desk (the wrapper always, so a slip can be named later)."""
    try:
        inner = box_inner(con, eng)
    except Exception as ex:                               # noqa: BLE001 -- the desk stands without it
        inner = ""
        print("slip_correct: the box could not be read (%s)" % type(ex).__name__, file=sys.stderr, flush=True)
    words = (dict(undo="Undo", net="Not done -- try again.", pick="Tap which slip it is.", picko="Tap what was done.") if eng else
             dict(undo="Wapas", net="Nahi hua -- dobara koshish karein.", pick="Pehle parchi chunein.", picko="Kya hua tha, woh chunein."))
    return CSS + '<div id="schd" aria-live="polite"></div><div id="schw">%s</div>' % inner + JS % dict(api=json.dumps(API), words=json.dumps(words))


# ---------------------------------------------------------------------------------------------------------------- the doors
def init(app, db_getter, gate, eng_fn, state_fn, day_fn):
    """Called by parchi_desk.init; touches no database (F-303)."""
    from flask import jsonify, request                    # noqa: PLC0415
    _U.update(db=db_getter, gate=gate, eng=eng_fn, state=state_fn, day=day_fn)

    def door(fn):
        def view():
            u, err = gate()
            if err:
                return err
            SL, con = _SL(), db_getter()
            who, owner, eng = SL._who(u), "checker" in set(u.get("roles") or []), eng_fn(u)
            f = (request.get_json(silent=True) or {}) if request.method == "POST" else {}
            try:
                r = fn(con, who, owner, eng, f)
            except CorrectError as ex:
                r = dict(ok=False, err=ex.en if eng else ex.hi, ask=ex.ask)
            except (TypeError, ValueError, KeyError):
                r = dict(ok=False, err="Wrong form." if eng else "Galat form.")
            except sqlite3.OperationalError:
                r = dict(ok=False, err="Busy -- try again." if eng else "Abhi nahi hua -- dobara koshish karein.")
            if "day" in f:
                d = day_fn(f.get("day"))
                if d:
                    r["state"] = state_fn(con, d, who)
            return jsonify(**r)
        return view

    def save(con, who, owner, eng, f):
        SL = _SL()
        raw = str(f.get("clinic_id") or "").strip()
        cid = SL._clean_id(raw)
        if raw and not cid:
            raise CorrectError("Clinic ID mein sirf number likhein.", "Type the clinic ID -- numbers only.")
        sid = int(f.get("id"))
        add = [a for a in (f.get("add") or []) if isinstance(a, dict)][:12]
        c = correct(con, who, owner, sid, f.get("v"), cid, [int(x) for x in (f.get("keep") or [])], add, bool(f.get("dup_ok")))
        no = con.execute("SELECT slip_no FROM slip WHERE id=?", (sid,)).fetchone()[0]
        return dict(ok=True, corr=c, msg=("Slip %d corrected. The old entry stays in the record." if eng else "Parchi %d theek ho gayi. Purani entry record mein hai.") % no)

    def named(con, who, owner, eng, f):
        c, h, no, rest = apply_hint(con, who, str(f.get("key") or "")[:200], int(f.get("id")), str(f.get("opt") or "")[:20])
        m = ("Slip %d is now %s’s." if eng else "Parchi %d ab %s ki.") % (no, h["bn"])
        if rest:
            m += (" Slip %d stays %s’s." if eng else " Parchi %d %s ki hi.") % (rest[0], h["an"])
        return dict(ok=True, corr=c, msg=m)

    def right(con, who, owner, eng, f):
        both_right(con, who, str(f.get("key") or "")[:200])
        return dict(ok=True)

    def back(con, who, owner, eng, f):
        undo(con, who, owner, int(f.get("id")))
        return dict(ok=True)

    def box(con, who, owner, eng, f):
        return dict(ok=True, html=box_inner(con, eng))

    for path, name, fn, m in (("", "save", save, "POST"), ("/named", "named", named, "POST"), ("/right", "right", right, "POST"),
                              ("/undo", "undo", back, "POST"), ("/box", "box", box, "GET")):
        app.add_url_rule(API + path, "s1438_correct_" + name, door(fn), methods=[m])
    return True
