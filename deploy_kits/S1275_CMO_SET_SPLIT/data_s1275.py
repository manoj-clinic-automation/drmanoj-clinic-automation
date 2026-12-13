#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_s1275.py -- kit S1275_CMO_SET_SPLIT (Scan App S689, 13-Dec-2026, his word 18:03): the two CMO 'Papers submitted in 2025' sets
(S1273) put one paper per line, and three kinds of file taken off their lines so the right paper can go on:
  split   Photo and signature -> Photo . Signature (both sets) . MBBS degree and registration -> MBBS degree . MBBS registration (UPMC)
          . Aadhaar and HPR card -> Aadhaar . HPR card . Paramedic Parvesh Kumari: 8 certificates -> one line each (8)
  cleared the typed DRAFT affidavits (owner's, doctor's; NK's paramedic) -- the signed, stamped copies go on when scanned; NK's 2 KB
          'HFR' stub -- the real certificate goes on. A split line's own file (the joined PDF) is cleared too: each part gets its own.
Rows only (lic_set_paper; one lic_event line per licence). No file on disk is removed. A second run changes nothing; a set that is not
in the shape S1273 made (or this kit left) is refused, nothing written for it.
    python3 data_s1275.py --db /root/assetapp/assets.db [--dry]       prints what it does; the last line 'DONE n' (or 'REFUSED: ...')
    python3 data_s1275.py --db ... --check                              'CHECK OK' when both sets are in the new shape, else 'CHECK RED ...'
"""
import datetime, sqlite3, sys

WHO = "S1275 (his word 18:03 13-Dec)"
P = "Paramedic Parvesh Kumari: "
SETS = (
    ("Clinic", "clinic registration cmo%", {
        "Photo and signature": (("Photo", None), ("Signature", 1)),
    }, ("Owner’s affidavit", "Doctor’s affidavit")),
    ("NK Pathology", "nk pathology registration cmo%", {
        "MBBS degree and registration": (("MBBS degree", None), ("MBBS registration (UPMC)", 0)),
        "Aadhaar and HPR card": (("Aadhaar", None), ("HPR card", 0)),
        P + "8 certificates": ((P + "Aadhaar", None), (P + "high school", 0), (P + "intermediate", 0), (P + "internship completion", 0),
                               (P + "provisional registration", 0), (P + "SMF registration", 0), (P + "AHPR details", 0), (P + "signature", 0)),
        "Photo and signature": (("Photo", None), ("Signature", 1)),
    }, ("Owner’s affidavit", "Doctor’s affidavit", P + "affidavit", "HFR")),
)
TITLE = "Papers submitted in 2025"
CUTOFF = "2026-12-13 18:05:00"                       # only files put on before his word 18:03 are taken off (review of S1275)
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def now_s():
    return datetime.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def the_set(db, grp, like):
    rows = db.execute("SELECT s.* FROM lic_set s JOIN renewal_item i ON i.id=s.item_id WHERE s.voided_at IS NULL AND s.title=? "
                      "AND i.grp=? AND lower(i.what) LIKE ?", (TITLE, grp, like)).fetchall()
    return rows[0] if len(rows) == 1 else None


def papers(db, sid):
    return db.execute("SELECT * FROM lic_set_paper WHERE set_id=? AND voided_at IS NULL ORDER BY sort, id", (sid,)).fetchall()


def state(db, grp, like, splits, clears):
    """'old' (as S1273 made it) . 'new' (as this kit leaves it) . or a reason it is neither."""
    s = the_set(db, grp, like)
    if s is None:
        return None, "no single '%s' set on the %s CMO row" % (TITLE, grp)
    names = [p["name"] for p in papers(db, s["id"])]
    if len(set(names)) != len(names):
        return s, "a name is there twice"
    old = all(n in names for n in splits) and not any(part for parts in splits.values() for part, _f in parts[1:] if part in names)
    new = not any(n in names for n in splits) and all(part in names for parts in splits.values() for part, _f in parts)
    if old:
        return s, "old"
    if new:
        cl = [p for p in papers(db, s["id"]) if p["name"] in clears or p["name"] in [parts[0][0] for parts in splits.values()]]
        return s, "new" if all(p["file"] == "" or p["file_by"] != WHO for p in cl) else "half"
    return s, "neither the shape S1273 made nor the one this kit leaves"


def apply(db, dry=False):
    out = []
    for grp, like, splits, clears in SETS:
        s, st = state(db, grp, like, splits, clears)
        if st == "new":
            continue
        if st != "old":
            out.append("REFUSED %s: %s -- nothing written for it" % (grp, st))
            continue
        rows = papers(db, s["id"])
        order = []
        for p in rows:
            if p["name"] in splits:
                parts = splits[p["name"]]
                order.append(("rename", p, parts[0][0]))
                for nm, fr in parts[1:]:
                    order.append(("add", p, (nm, fr)))
            else:
                order.append(("keep", p, None))
        n = 0
        for i, (kind, p, x) in enumerate(order, 1):
            if kind == "rename":
                out.append("%s: '%s' -> '%s' (its joined file taken off; each part gets its own)" % (grp, p["name"], x))
                if not dry:
                    db.execute("UPDATE lic_set_paper SET name=?, file='', file_at=NULL, file_by=?, sort=? WHERE id=?", (x, WHO, i, p["id"]))
                n += 1
            elif kind == "add":
                fr = p["fresh"] if x[1] is None else x[1]
                out.append("%s:   + '%s'%s" % (grp, x[0], " (fresh)" if fr else ""))
                if not dry:
                    db.execute("INSERT INTO lic_set_paper(set_id, name, fresh, file, sort, at, by_whom) VALUES(?,?,?,?,?,?,?)",
                               (s["id"], x[0], 1 if fr else 0, "", i, now_s(), WHO))
                n += 1
            else:
                if p["name"] in clears and p["file"] and (p["file_at"] or "") <= CUTOFF:
                    out.append("%s: '%s' -- the %s taken off (the right paper goes on)" % (
                        grp, p["name"], "2 KB stub" if p["name"] == "HFR" else "typed draft"))
                    if not dry:
                        db.execute("UPDATE lic_set_paper SET file='', file_at=NULL, file_by=?, sort=? WHERE id=?", (WHO, i, p["id"]))
                    n += 1
                elif not dry:
                    db.execute("UPDATE lic_set_paper SET sort=? WHERE id=?", (i, p["id"]))
        if not dry:
            db.execute("INSERT INTO lic_event(item_id, at, what, channel, by_whom, text) VALUES(?,?,?,?,?,?)",
                       (s["item_id"], now_s(), "paper kept", "", WHO, "the 2025 set put one paper per line; drafts and the HFR stub taken off (%d changes)" % n))
    if not dry:
        db.commit()
    return out


def check(db):
    bad = []
    for grp, like, splits, clears in SETS:
        s, st = state(db, grp, like, splits, clears)
        if st != "new":
            bad.append("%s: %s" % (grp, st))
            continue
        ps = papers(db, s["id"])
        sorts = [p["sort"] for p in ps]
        if sorts != list(range(1, len(ps) + 1)):
            bad.append("%s: the order is not 1..%d" % (grp, len(ps)))
        if any(p["file"] and (p["file_at"] or "") <= CUTOFF for p in ps if p["name"] in clears):
            bad.append("%s: a draft or the stub is still on its line" % grp)
    return bad


if __name__ == "__main__":
    a = sys.argv[1:]
    db = sqlite3.connect(a[a.index("--db") + 1], timeout=60)
    db.row_factory = sqlite3.Row
    if "--check" in a:
        b = check(db)
        print("CHECK OK" if not b else "CHECK RED " + " | ".join(b))
        sys.exit(0 if not b else 1)
    lines = apply(db, dry="--dry" in a)
    for ln in lines:
        print("      " + ln)
    ref = [ln for ln in lines if ln.startswith("REFUSED")]
    print(("REFUSED: " + ref[0]) if ref else "DONE %d" % len(lines))
    sys.exit(1 if ref else 0)
