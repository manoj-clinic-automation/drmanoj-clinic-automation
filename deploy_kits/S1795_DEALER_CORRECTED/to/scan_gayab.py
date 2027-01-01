#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_gayab.py -- S1253_SCAN_LINK_GAYAB (13-Dec-2026, Sanjeevni session 681; the owner's "ok build" 10:05 IST on mock-up
https://claude.ai/artifact/YUW2TsQBPwgG71c3sLrhNV v1, artboard "2 · Bill entry").

WHY (his 09:57, Amir's report): a bill Amir had put into Marg was later called "not in Marg". The 10-Dec case: Marg's November bill-wise
report of 09-Dec 20:08 and 10-Dec 09:35 came WITHOUT four bills of 10-Nov that had been in Marg (and joined to their scans) since 11-Nov.
purchase_app._rematch (S439 step 1) then UNLINKED their scans ("the bill left the live exports"); the scans fell back on Amir's enter list and
into the S849 question, which offered the wrong bills. The 11-Dec 18:28 report brought them back and they re-joined by themselves.

WHAT:
  * keep(con, bill, scan, who) -- called by the S439 pass (one counted edit) when a linked bill has left the live exports but its row and its
    scan are still there: the link STAYS, and ONE open row in s1253_gayab says so ("Marg ki report se bill gayab"). Never a 'daal dijiye'.
    Returns False (the old unlink) when the switch is off, or when Amir answered 'hata di' (the Marg entry was removed on purpose).
  * sweep(con) -- after every pass: a gayab bill back in a live export closes by itself ('back'); a 'pehle se hai' tap whose scan is now
    linked closes ('linked'); one that a NEWER bill-wise export still does not carry comes back to Amir flagged ('not_found').
  * gayab_rows(con) / answer(con, gid, ans, who) -- Amir's card: 'Marg mein hai' . 'Dobara daala' . 'Hata di thi'. An answer hides the row
    until a newer report that covers the bill's date still lacks it; then it shows again ("abhi bhi report mein nahi").
  * said(con, scan, who) / said_state(con) -- step 2's "Marg mein pehle se hai" tap: the scan leaves his enter list until the next bill-wise
    export; still unlinked after it -> back on the list, flagged.
Writes ONLY its own two tables + purchase_audit lines (+ the 'hata di' unlink, exactly as S439 would have done it).
OFF: /root/finance/_off/ALL_OFF or /root/finance/_off/S1253_OFF -- keep() says False (the old behaviour), nothing listed, no tap taken.
No phone number, no patient detail is read or printed here.
"""
import datetime as dt
import json
import os
import sqlite3

KIT = "S1253_SCAN_LINK_GAYAB"
VERSION = "1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
OFF_FLAGS = (os.path.join(HERE, "_off", "ALL_OFF"), os.path.join(HERE, "_off", "S1253_OFF"))
ANSWERS = ("in_marg", "reentered", "removed")
DDL = (
    "CREATE TABLE IF NOT EXISTS s1253_gayab (id INTEGER PRIMARY KEY AUTOINCREMENT, bill_id INTEGER NOT NULL, scan INTEGER NOT NULL, "
    "supplier_norm TEXT, bill_no TEXT, bill_date TEXT, amount_p INTEGER, since TEXT NOT NULL, answer TEXT, answered_at TEXT, answered_by TEXT, "
    "cleared_at TEXT, cleared_how TEXT)",
    "CREATE INDEX IF NOT EXISTS s1253_gayab_open ON s1253_gayab (bill_id, cleared_at)",
    "CREATE TABLE IF NOT EXISTS s1253_said (id INTEGER PRIMARY KEY AUTOINCREMENT, scan INTEGER NOT NULL, at TEXT NOT NULL, by_user TEXT, "
    "cleared_at TEXT, cleared_how TEXT)",
    "CREATE INDEX IF NOT EXISTS s1253_said_open ON s1253_said (scan, cleared_at)",
)
EFF = ("EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND (e.md5=b.bw_md5 OR e.md5=b.sw_md5))")


def is_off():
    return next((f for f in OFF_FLAGS if os.path.exists(f)), None)


def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def ensure(con):
    for s in DDL:
        con.execute(s)


def _audit(con, who, action, ref="", detail=None):
    try:
        con.execute("INSERT INTO purchase_audit (at, who, action, ref, detail) VALUES (?,?,?,?,?)",
                    (now_iso(), who or "", action, str(ref or ""), json.dumps(detail, ensure_ascii=False) if detail is not None else None))
    except sqlite3.Error:
        pass


def _bill(con, bid):
    r = con.execute("SELECT id, supplier_norm, bill_no, bill_date, amount_p FROM purchase_bill WHERE id=?", (int(bid),)).fetchone()
    return dict(id=r[0], supplier_norm=r[1], bill_no=r[2], bill_date=r[3], amount_p=r[4]) if r else None


def _effective(con, bid):
    return con.execute("SELECT 1 FROM purchase_bill b WHERE b.id=? AND " + EFF, (int(bid),)).fetchone() is not None


def _newer_cover(con, day, after):
    """A live BILLWISE export received after `after` whose period covers `day` (the bill's date)."""
    if not day or not after:
        return False
    return con.execute("SELECT 1 FROM purchase_export WHERE type='BILLWISE' AND superseded_by IS NULL AND period_from<=? AND period_to>=? "
                       "AND received_at>?", (str(day)[:10], str(day)[:10], str(after))).fetchone() is not None


def _current_after(con, at):
    """A bill-wise export received after the tap whose period reaches the tap's day (a report of now, not a re-export of an old month)."""
    day = (dt.datetime.fromisoformat(str(at)[:19]) - dt.timedelta(days=1)).date().isoformat() if at else ""
    return bool(day) and con.execute("SELECT 1 FROM purchase_export WHERE type='BILLWISE' AND received_at>? AND period_to>=?",
                                     (str(at), day)).fetchone() is not None


def _corrected(con, b):
    """S1795: the live bill this gone one became when its dealer was corrected in Marg: the same number and amount (Rs 1), dated within 45 days of it, with no
    scan yet -- its id, when there is exactly one; else None."""
    no = "".join(c for c in str(b["bill_no"] or "") if c.isdigit()).lstrip("0")
    try:
        day = dt.date.fromisoformat(str(b["bill_date"])[:10])
    except ValueError:
        return None
    if not no or not b["amount_p"]:
        return None
    hit = [r[0] for r in con.execute("SELECT b.id, b.bill_no FROM purchase_bill b WHERE b.id<>? AND b.amount_p BETWEEN ? AND ? AND b.bill_date BETWEEN ? AND ? "
                                     "AND NOT EXISTS (SELECT 1 FROM purchase_scan_link l WHERE l.bill_id=b.id) AND " + EFF,
                                     (b["id"], b["amount_p"] - 100, b["amount_p"] + 100, (day - dt.timedelta(days=45)).isoformat(), (day + dt.timedelta(days=45)).isoformat()))
           if "".join(c for c in str(r[1] or "") if c.isdigit()).lstrip("0") == no]
    return hit[0] if len(hit) == 1 else None


# ---------------------------------------------------------------------------------------------------------------- the S439 pass's call
def keep(con, bill_id, scan, who="system"):
    """True: the link stays (an open gayab row exists or is made). False: unlink as before (off, or 'hata di')."""
    try:
        if is_off():
            return False
        ensure(con)
        b = _bill(con, bill_id)
        if b is None:
            return False
        r = con.execute("SELECT id, answer FROM s1253_gayab WHERE bill_id=? AND cleared_at IS NULL ORDER BY id DESC LIMIT 1", (int(bill_id),)).fetchone()
        new = _corrected(con, b)
        if new:                                                # S1795 (F-2574): it did not go missing, it was corrected -- the same pass pairs the paper with it
            if r:
                con.execute("UPDATE s1253_gayab SET cleared_at=?, cleared_how='corrected' WHERE id=?", (now_iso(), r[0]))
            _audit(con, who, "s1253_corrected", bill_id, dict(scan=int(scan), to=new, kit="S1795", note="the same number and amount stand in Marg under another dealer now"))
            return False
        if r and r[1] == "removed":
            con.execute("UPDATE s1253_gayab SET cleared_at=?, cleared_how='removed' WHERE id=?", (now_iso(), r[0]))
            return False
        if r is None:
            con.execute("INSERT INTO s1253_gayab (bill_id, scan, supplier_norm, bill_no, bill_date, amount_p, since) VALUES (?,?,?,?,?,?,?)",
                        (int(bill_id), int(scan), b["supplier_norm"], b["bill_no"], b["bill_date"], b["amount_p"], now_iso()))
            _audit(con, who, "s1253_gayab", bill_id, dict(scan=int(scan), supplier=b["supplier_norm"], bill_no=b["bill_no"],
                                                          bill_date=b["bill_date"], kit=KIT, note="the bill left Marg's live report; the scan link is kept"))
        return True
    except sqlite3.Error:
        return False


def sweep(con, who="system"):
    """After a pass: close what resolved itself. Returns the counts."""
    out = dict(back=0, said_linked=0, said_not_found=0)
    if is_off():
        return out
    try:
        ensure(con)
        t = now_iso()
        for gid, bid in con.execute("SELECT id, bill_id FROM s1253_gayab WHERE cleared_at IS NULL").fetchall():
            if _effective(con, bid):
                con.execute("UPDATE s1253_gayab SET cleared_at=?, cleared_how='back' WHERE id=?", (t, gid))
                _audit(con, who, "s1253_back", bid, dict(kit=KIT, note="the bill is in Marg's live report again"))
                out["back"] += 1
        linked = {int(r[0]) for r in con.execute("SELECT asset_bill_id FROM purchase_scan_link")}
        for sid_, scan, at in con.execute("SELECT id, scan, at FROM s1253_said WHERE cleared_at IS NULL").fetchall():
            if int(scan) in linked:
                con.execute("UPDATE s1253_said SET cleared_at=?, cleared_how='linked' WHERE id=?", (t, sid_))
                out["said_linked"] += 1
            elif _current_after(con, at):
                con.execute("UPDATE s1253_said SET cleared_at=?, cleared_how='not_found' WHERE id=?", (t, sid_))
                _audit(con, who, "s1253_said_not_found", scan, dict(kit=KIT, note="Amir said 'already in Marg'; the next bill-wise report has no such bill"))
                out["said_not_found"] += 1
    except sqlite3.Error:
        pass
    return out


# ---------------------------------------------------------------------------------------------------------------- Amir's card
def gayab_rows(con):
    """The open gayab bills Amir must look at, oldest first: dict(id, bill_id, scan, supplier_norm, bill_no, bill_date, amount_p, since, again)."""
    if is_off():
        return []
    try:
        ensure(con)
        out = []
        for r in con.execute("SELECT id, bill_id, scan, supplier_norm, bill_no, bill_date, amount_p, since, answer, answered_at FROM s1253_gayab "
                             "WHERE cleared_at IS NULL ORDER BY bill_date, id").fetchall():
            d = dict(id=r[0], bill_id=r[1], scan=r[2], supplier_norm=r[3] or "", bill_no=r[4] or "", bill_date=r[5] or "", amount_p=r[6] or 0,
                     since=r[7] or "", answer=r[8], answered_at=r[9], again=False)
            if d["answer"]:
                if not _newer_cover(con, d["bill_date"], d["answered_at"]):
                    continue                                   # answered; waits for a newer report that covers its date
                d["again"] = True
            out.append(d)
        return out
    except sqlite3.Error:
        return []


def answer(con, gid, ans, who):
    """His tap on a gayab row. 'removed' unlinks the scan now (the matcher then tries it again)."""
    if is_off() or ans not in ANSWERS:
        return False
    ensure(con)
    r = con.execute("SELECT bill_id, scan FROM s1253_gayab WHERE id=? AND cleared_at IS NULL", (int(gid),)).fetchone()
    if not r:
        return False
    t = now_iso()
    con.execute("UPDATE s1253_gayab SET answer=?, answered_at=?, answered_by=? WHERE id=?", (ans, t, who, int(gid)))
    _audit(con, who, "s1253_answer", r[0], dict(scan=r[1], answer=ans, kit=KIT))
    if ans == "removed":
        con.execute("DELETE FROM purchase_scan_link WHERE bill_id=? AND asset_bill_id=?", (r[0], r[1]))
        con.execute("UPDATE purchase_bill SET scan_bill_id=NULL WHERE id=? AND scan_bill_id=?", (r[0], r[1]))
        con.execute("UPDATE s1253_gayab SET cleared_at=?, cleared_how='removed' WHERE id=?", (t, int(gid)))
        _audit(con, who, "scan_unlink", r[0], dict(scan=r[1], kit=KIT, why="Amir: the Marg entry was removed on purpose"))
    con.commit()
    return True


def said(con, scan, who):
    """Step 2's 'Marg mein pehle se hai': one open row per scan."""
    if is_off():
        return False
    ensure(con)
    if con.execute("SELECT 1 FROM s1253_said WHERE scan=? AND cleared_at IS NULL", (int(scan),)).fetchone():
        return True
    con.execute("INSERT INTO s1253_said (scan, at, by_user) VALUES (?,?,?)", (int(scan), now_iso(), who))
    _audit(con, who, "s1253_said", scan, dict(kit=KIT, note="Amir: this bill is already in Marg"))
    con.commit()
    return True


def said_state(con):
    """(waiting: {scan}, not_found: {scan}) -- waiting leaves his enter list; not_found shows on it flagged (the newest such row decides)."""
    if is_off():
        return set(), set()
    try:
        ensure(con)
        waiting = {int(r[0]) for r in con.execute("SELECT scan FROM s1253_said WHERE cleared_at IS NULL")}
        nf = {int(r[0]) for r in con.execute(
            "SELECT s.scan FROM s1253_said s WHERE s.cleared_how='not_found' AND s.id=(SELECT MAX(id) FROM s1253_said x WHERE x.scan=s.scan)")}
        return waiting, nf - waiting
    except sqlite3.Error:
        return set(), set()


if __name__ == "__main__":                                      # python3 scan_gayab.py <finance.db> -- read only: what is open
    import sys
    c = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True)
    try:
        print("gayab:", [(g["supplier_norm"], g["bill_no"], g["bill_date"], g["again"]) for g in gayab_rows(c)])
        w, nf = said_state(c)
        print("said waiting:", sorted(w), "not found:", sorted(nf))
    except sqlite3.OperationalError as e:
        print("tables not made yet:", e)
