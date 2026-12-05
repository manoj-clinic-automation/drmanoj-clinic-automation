#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""relink_s1095.py -- kit S1095_SCAN_RELINK (Sanjeevni S615, 05-Dec-2026). Two November bills get their right scans.

  python relink_s1095.py FINANCE_DIR DB check|walk|apply|undo [LOGDIR]

His word 15:33 + 15:39 IST 05-Dec:
  * YUVIKA SURGICALS 803 (06-Nov): the dealer re-issued the bill. B-0262 (06-Nov, 'Duplicate Copy', XL 2 + XXL 1 = Rs 1,380) is the OLD
    paper; B-0272 (08-Nov, 'Original Copy', XL 1 + XXL 2 = Rs 1,410) is the corrected one, and Marg now carries Rs 1,410. The bill is
    paired with B-0272 (the owner's own pair, s749_pair -- audited, Undo on his page); B-0262 becomes its second scan, its old paper
    reading (Rs 1,380, 'Marg wrong') taken off so nothing sends Amir back to Rs 1,380.
  * SAISUN PHARMA IP009290 (27-Nov, Rs 4,774): scan B-0377 (01-Dec) was set aside as a 'second scan' of IP007443 (07-Oct, also Rs 4,774)
    and confirmed so; it is this bill's paper. The set-aside answer is taken off and the bill paired with B-0377 (s749_pair).
check : 'CHECK as found' when the live rows are exactly as read on 05-Dec, 'CHECK done' when already applied, else what differs.
walk  : the whole apply on a COPY of DB (the live database is never opened for writing), a second pass, the month's register read; then the
        undo on a second copy. Prints 'WALK n/n' (and 'CONTROL red k' -- the untouched copy shows both faults).
apply : writes LIVE; the before-rows are kept in LOGDIR/s1095_before.json. undo: puts every row back from that file.
Never prints a patient detail (there is none in these tables)."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile

FIN, DB, ACT = sys.argv[1], sys.argv[2], sys.argv[3]
LOGDIR = sys.argv[4] if len(sys.argv) > 4 else os.path.join(FIN, "logs")
sys.path.insert(0, FIN)
WHO = "owner (S615 kit S1095, 05-Dec-2026)"
KIT = "S1095_SCAN_RELINK"
MONTH = "2026-11"
OLD, NEW, SAI = 262, 272, 377                       # the scans: Yuvika's old paper, Yuvika's corrected paper, Saisun's paper
SAI_WAS_DUP = 141                                   # IP007443's scan, the set-aside answer on B-0377
STATE_COLS = ("why", "detail", "dup_cand", "dup_bill", "hint_bill", "checked_at", "likely_bill", "confirmed_by", "confirmed_at",
              "paper_amount", "chosen_vendor", "hint_no", "amount_state", "dup_ok")


def now():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def mods():
    import purchase_app as P                       # noqa: PLC0415
    import scan_register as SR                     # noqa: PLC0415
    return P, SR


def bill_id(con, sup_like, no):
    P, _ = mods()
    r = con.execute("SELECT b.id FROM purchase_bill b WHERE b.supplier_norm LIKE ? AND b.bill_no=? AND b.month=? AND " + P.EFF_BILL,
                    (sup_like, no, MONTH)).fetchall()
    return int(r[0][0]) if len(r) == 1 else None


def ids(con):
    return bill_id(con, "YUVIKA%", "803"), bill_id(con, "SAISUN%", "IP009290")


def link_of_bill(con, b):
    r = con.execute("SELECT asset_bill_id, grade, matched_on, linked_at FROM purchase_scan_link WHERE bill_id=?", (b,)).fetchall()
    return [list(x) for x in r]


def link_of_scan(con, s):
    return [int(x[0]) for x in con.execute("SELECT bill_id FROM purchase_scan_link WHERE asset_bill_id=?", (s,))]


def state(con, s):
    r = con.execute("SELECT %s FROM purchase_scan_state WHERE asset_bill_id=?" % ", ".join(STATE_COLS), (s,)).fetchone()
    return dict(zip(STATE_COLS, r)) if r else None


def parts(con):
    """-> (yuvika, saisun, why): each 'todo' (as found on 05-Dec), 'done' (the right scan already on the bill) or 'bad'."""
    y, k = ids(con)
    if y is None or k is None:
        return "bad", "bad", "bill missing (803 %s . IP009290 %s)" % ("ok" if y else "not found", "ok" if k else "not found")
    why = []
    ly = [x[0] for x in link_of_bill(con, y)]
    if ly == [NEW]:
        yv = "done"
    elif ly == [OLD] and not link_of_scan(con, NEW):
        yv = "todo"
    else:
        yv = "bad"
        why.append("803 linked to %s, B-0272 to %s" % (ly, link_of_scan(con, NEW)))
    lk = [x[0] for x in link_of_bill(con, k)]
    if lk == [SAI]:
        kv = "done"                                    # the pass may pair it by itself before the install: then only 803 is done here
    elif not lk and not link_of_scan(con, SAI):
        kv = "todo"
    else:
        kv = "bad"
        why.append("IP009290 linked to %s, B-0377 to %s" % (lk, link_of_scan(con, SAI)))
    return yv, kv, "; ".join(why)


def check(con):
    yv, kv, why = parts(con)
    if "bad" in (yv, kv):
        return "CHECK differs: " + why
    if yv == kv == "done":
        return "CHECK done"
    return "CHECK as found (803 %s . IP009290 %s)" % (yv, kv)


def audit(con, action, ref, detail):
    P, _ = mods()
    try:
        P._audit(con, WHO, action, ref, dict(detail, kit=KIT))
    except Exception:                              # noqa: BLE001 -- the before-file is the record
        pass


def apply(con):
    """-> (ok, message, before)."""
    P, SR = mods()
    yv, kv, why = parts(con)
    if "bad" in (yv, kv) or (yv, kv) == ("done", "done"):
        return False, check(con), None
    y, k = ids(con)
    SR.s749_ensure(con)
    before = dict(kit=KIT, at=now(), bills=dict(yuvika=y, saisun=k),
                  links={str(y): link_of_bill(con, y), str(k): link_of_bill(con, k)},
                  scan_bill={str(b): con.execute("SELECT scan_bill_id FROM purchase_bill WHERE id=?", (b,)).fetchone()[0] for b in (y, k)},
                  state={str(s): state(con, s) for s in (OLD, NEW, SAI)},
                  act_max=int(con.execute("SELECT COALESCE(MAX(id),0) FROM s749_act").fetchone()[0]))
    before["parts"] = [yv, kv]
    t = now()
    if kv == "todo":
        # Saisun: the set-aside answer off, then the owner's pair
        con.execute("UPDATE purchase_scan_state SET dup_ok=NULL, confirmed_by=?, confirmed_at=? WHERE asset_bill_id=?", (WHO, t, SAI))
        audit(con, "s1095_setaside_off", k, dict(scan=SAI, was_dup_ok=(before["state"][str(SAI)] or {}).get("dup_ok"),
                                                 why="B-0377 is IP009290's paper (27-Nov), not IP007443's"))
        con.commit()
        ok, msg = SR.s749_pair(con, WHO, SAI, k)
        if not ok:
            return False, "Saisun pair refused: %s" % msg, before
    if yv != "todo":
        P._rematch(con, WHO)
        return True, "APPLIED", before
    # Yuvika: the old paper off the bill (its verdict stays as history), then the owner's pair with the corrected paper
    con.execute("DELETE FROM purchase_scan_link WHERE bill_id=? AND asset_bill_id=?", (y, OLD))
    con.execute("UPDATE purchase_bill SET scan_bill_id=NULL WHERE id=? AND scan_bill_id=?", (y, OLD))
    audit(con, "s1095_unpaired", y, dict(scan=OLD, why="B-0262 is the dealer's old paper (Rs 1,380); B-0272 is the corrected bill (Rs 1,410)"))
    con.commit()
    ok, msg = SR.s749_pair(con, WHO, NEW, y)
    if not ok:
        return False, "Yuvika pair refused: %s" % msg, before
    # the old paper: a second scan of the corrected one; its old reading (Rs 1,380, 'Marg wrong') taken off
    if con.execute("SELECT 1 FROM purchase_scan_state WHERE asset_bill_id=?", (OLD,)).fetchone() is None:
        con.execute("INSERT INTO purchase_scan_state (asset_bill_id, why, detail, checked_at) VALUES (?,?,?,?)", (OLD, "dup", "S1095", t))
    con.execute("UPDATE purchase_scan_state SET dup_ok=?, paper_amount=NULL, amount_state=NULL, confirmed_by=?, confirmed_at=? WHERE asset_bill_id=?",
                (NEW, WHO, t, OLD))
    audit(con, "s1095_old_paper", y, dict(scan=OLD, dup_ok=NEW, was_paper_p=(before["state"][str(OLD)] or {}).get("paper_amount")))
    con.commit()
    P._rematch(con, WHO)
    return True, "APPLIED", before


def undo(con, before):
    P, SR = mods()
    SR.s749_ensure(con)
    t = now()
    con.execute("UPDATE s749_act SET undone_at=?, undone_by=? WHERE id>? AND by=? AND undone_at IS NULL", (t, WHO, int(before["act_max"]), WHO))
    for b, rows in before["links"].items():
        con.execute("DELETE FROM purchase_scan_link WHERE bill_id=?", (int(b),))
        for r in rows:
            con.execute("DELETE FROM purchase_scan_link WHERE asset_bill_id=?", (int(r[0]),))
            con.execute("INSERT INTO purchase_scan_link (bill_id, asset_bill_id, grade, matched_on, linked_at) VALUES (?,?,?,?,?)",
                        (int(b), int(r[0]), r[1], r[2], r[3]))
    for b, sid in before["scan_bill"].items():
        con.execute("UPDATE purchase_bill SET scan_bill_id=? WHERE id=?", (sid, int(b)))
    for s in (NEW, SAI):
        con.execute("DELETE FROM purchase_scan_link WHERE asset_bill_id=? AND bill_id NOT IN (%s)" % ",".join(before["links"].keys()), (s,))
    for s, st in before["state"].items():
        con.execute("DELETE FROM purchase_scan_state WHERE asset_bill_id=?", (int(s),))
        if st:
            con.execute("INSERT INTO purchase_scan_state (asset_bill_id, %s) VALUES (?%s)" % (", ".join(STATE_COLS), ",?" * len(STATE_COLS)),
                        [int(s)] + [st[c] for c in STATE_COLS])
    audit(con, "s1095_undone", before["bills"]["yuvika"], dict(saisun=before["bills"]["saisun"]))
    con.commit()
    P._rematch(con, WHO)
    return "UNDONE"


def copy_db(src, d, name):
    dst = os.path.join(d, name)
    a = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=30)
    b = sqlite3.connect(dst)
    a.backup(b)
    a.close()
    b.close()
    return dst


def month_read(con):
    """-> (the 803 row's state, the IP009290 row's state, 803 on Amir's fixes?, the links of every OTHER November bill)."""
    _, SR = mods()
    y, k = ids(con)
    r = SR.register(con, MONTH)
    st = {int(x["id"]): x.get("state") for x in r["rows"]}
    fixes = {int(f["bill_id"]) for f in SR.s738_fixes(con)}
    others = sorted((int(a), int(b)) for a, b in con.execute("SELECT bill_id, asset_bill_id FROM purchase_scan_link") if int(a) not in (y, k))
    return st.get(y), st.get(k), (y in fixes), others


def walk():
    P, SR = mods()
    d = tempfile.mkdtemp(prefix="s1095walk_")
    res, red = [], 0
    try:
        c0 = copy_db(DB, d, "control.db")
        os.environ["FINANCE_DB"] = c0                              # anything that opens its own connection opens the copy
        con0 = sqlite3.connect(c0, timeout=30)
        con0.row_factory = sqlite3.Row
        res.append(("W01 the live rows are as found (%s)" % check(con0), check(con0).startswith("CHECK as found")))
        P._rematch(con0, "walk")                                   # the control: a pass, nothing else
        y0, k0, fix0, others0 = month_read(con0)
        ctl = [y0 not in SR.S749_SETTLED, k0 not in SR.S749_SETTLED, fix0]
        red = sum(1 for v in ctl if v)
        con0.close()

        c1 = copy_db(DB, d, "walk.db")
        os.environ["FINANCE_DB"] = c1
        con = sqlite3.connect(c1, timeout=30)
        con.row_factory = sqlite3.Row
        ok, msg, before = apply(con)
        res.append(("W02 apply on the copy: %s" % msg, ok))
        y, k = ids(con)
        res.append(("W03 803 paired with B-0272 only", [x[0] for x in link_of_bill(con, y)] == [NEW]))
        res.append(("W04 B-0262 paired with nothing", link_of_scan(con, OLD) == []))
        res.append(("W05 IP009290 paired with B-0377", [x[0] for x in link_of_bill(con, k)] == [SAI]))
        P._rematch(con, "walk")                                    # the next pass (the page, the nightly) keeps it
        P._rematch(con, "walk")
        res.append(("W06 two more passes keep both pairs", [x[0] for x in link_of_bill(con, y)] == [NEW] and [x[0] for x in link_of_bill(con, k)] == [SAI]))
        st_old = state(con, OLD) or {}
        res.append(("W07 B-0262 is a second scan, no old paper figure", st_old.get("why") == "dup" and st_old.get("paper_amount") is None
                    and str(st_old.get("dup_ok")) == str(NEW)))
        ys, ks, yfix, others = month_read(con)
        res.append(("W08 803 settled on the register (%s)" % ys, ys in SR.S749_SETTLED))
        res.append(("W09 IP009290 has its paper on the register (%s)" % ks, ks not in ("no_scan",)))
        res.append(("W10 803 off Amir's corrections", not yfix))
        res.append(("W11 every other November link unchanged", others == others0))
        res.append(("W12 check now reads done", check(con) == "CHECK done"))
        con.close()

        c2 = copy_db(DB, d, "undo.db")
        os.environ["FINANCE_DB"] = c2
        con2 = sqlite3.connect(c2, timeout=30)
        con2.row_factory = sqlite3.Row
        ok2, _m, before2 = apply(con2)
        u = undo(con2, before2) if ok2 else "no apply"
        y2, _k2 = ids(con2)
        res.append(("W13 undo puts 803 back on B-0262 (%s)" % u, [x[0] for x in link_of_bill(con2, y2)] == [OLD] and not link_of_scan(con2, NEW)))
        sai_ok = True
        if before2 and before2.get("parts", ["", ""])[1] == "todo":     # the set-aside answer comes back only if this kit took it off
            sai_ok = str((state(con2, SAI) or {}).get("dup_ok")) == str((before2["state"][str(SAI)] or {}).get("dup_ok"))
        res.append(("W14 undo puts B-0377's set-aside answer and B-0262's reading back",
                    bool(before2) and sai_ok
                    and (state(con2, OLD) or {}).get("paper_amount") == (before2["state"][str(OLD)] or {}).get("paper_amount")))
        con2.close()
    except Exception as e:                                        # noqa: BLE001
        res.append(("W99 the walk raised %r" % (e,), False))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for n, v in res:
        print("%s %s" % ("ok  " if v else "RED ", n))
    print("CONTROL red %d of 3" % red)
    print("WALK %d/%d" % (sum(1 for _, v in res if v), len(res)))


if __name__ == "__main__":
    if ACT == "walk":
        walk()
        sys.exit(0)
    if ACT == "check":
        con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=30)
        con.row_factory = sqlite3.Row
        print(check(con))
        sys.exit(0)
    con = sqlite3.connect(DB, timeout=60)
    con.row_factory = sqlite3.Row
    os.makedirs(LOGDIR, exist_ok=True)
    bf = os.path.join(LOGDIR, "s1095_before.json")
    if ACT == "apply":
        ok, msg, before = apply(con)
        if before is not None:
            json.dump(before, open(bf, "w"), indent=1)
        if not ok:
            if before is not None:
                print("REFUSED %s -- put back: %s" % (msg, undo(con, before)))
            else:
                print("REFUSED %s" % msg)
            sys.exit(1)
        print("APPLIED %s" % check(con))
    elif ACT == "undo":
        if not os.path.exists(bf):
            print("UNDO nothing to undo (no %s)" % bf)
            sys.exit(1)
        print("%s %s" % (undo(con, json.load(open(bf))), check(con)))
