#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s1039_sept.py -- kit S1039_SEPT_PHOTOS (the parent, S587, 01-Dec-2026). His word 11:11 IST: "Close them" -- the X-ray photos
parked in the X-ray check folder with no clinic ID from before 01-Oct (the same cut-off as S1035's backlog) are closed as "old, not
chased". Each gets the answer every list already honours ('not_xray' in record_check -- what a staff tap on "Yeh X-ray nahi /
bekaar" writes), with a note saying why and by whose word; the photo itself stays where it is in Drive.
  --dry    counts only: the open parked photos before / from the cut-off; nothing written
  --apply  writes the answer for each one before the cut-off (refused when more than MAX -- not what he was shown); the answer
           each had before (if any) kept in the audit file /root/finance/logs/xray_sept_S1039.json (server only)
  --undo   every answer S1039 wrote and nobody has changed since is put back as it was (removed when there was none)
FINANCE_DB (default /root/finance/finance.db). Stdout: counts only. No patient name, number or ID in this file (F-185)."""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

CUT = "2026-10-01"
MAX = 10
DONE = ("not_xray", "id_fixed", "no_docterz")
BY = "system · S1039: an old photo with no matching ID, not chased (Dr Manoj's word, 01-Dec)"
NOTE = "S1039: parked before %s, its name matched no patient's X-ray; closed as old, not chased" % CUT
DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
AUDIT = os.environ.get("S1039_AUDIT", "/root/finance/logs/xray_sept_S1039.json")


def _now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _day(r):
    d = r["day"] or ""
    return d if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else str(r["planned_at"] or "")[:10]


def open_parked(con):
    ans = {r["key"]: r for r in con.execute("SELECT * FROM record_check WHERE key LIKE 'xf:%'")}
    out = []
    for r in con.execute("SELECT src_id, clinic_id, day, planned_at FROM xray_filing WHERE state='check'"):
        a = ans.get("xf:" + r["src_id"])
        if a is not None and a["answer"] in DONE:
            continue
        out.append({"key": "xf:" + r["src_id"], "clinic_id": r["clinic_id"] or "", "day": _day(r),
                    "before": dict(a) if a is not None else None})
    return out


def main(argv):
    if argv not in (["--dry"], ["--apply"], ["--undo"]):
        print("usage: s1039_sept.py --dry | --apply | --undo")
        return 2
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    if argv == ["--undo"]:
        try:
            a = json.load(open(AUDIT))
        except Exception:                                # noqa: BLE001
            print("S1039 UNDO: no audit file -- nothing to undo")
            return 0
        back = kept = 0
        for it in a.get("closed", []):
            cur = con.execute("SELECT answered_by FROM record_check WHERE key=?", (it["key"],)).fetchone()
            if cur is None or cur[0] != BY:
                kept += 1                                # someone answered it since: theirs stays
                continue
            b = it.get("before")
            if b is None:
                con.execute("DELETE FROM record_check WHERE key=?", (it["key"],))
            else:
                con.execute("UPDATE record_check SET kind=?, clinic_id=?, answer=?, note=?, answered_by=?, answered_at=? WHERE key=?",
                            (b["kind"], b["clinic_id"], b["answer"], b["note"], b["answered_by"], b["answered_at"], it["key"]))
            back += 1
        con.commit()
        a.setdefault("undone", []).extend(a.get("closed", []))
        a["closed"] = []
        a.setdefault("log", []).append("%s undone: %d put back, %d answered by someone since (kept)" % (_now(), back, kept))
        json.dump(a, open(AUDIT, "w"), indent=1)
        print("S1039 UNDONE: %d put back . %d kept (answered since)" % (back, kept))
        return 0
    items = open_parked(con)
    old = [i for i in items if i["day"] < CUT]
    if argv == ["--dry"]:
        print("S1039 DRY: open parked photos before %s %d (days %s) . from it %d" % (
            CUT, len(old), ",".join(sorted({i["day"] for i in old})) or "-", len(items) - len(old)))
        return 0
    if not old:
        print("S1039: nothing open before %s -- already closed (or answered)" % CUT)
        return 0
    if len(old) > MAX:
        print("S1039 REFUSED: %d open before %s, more than %d -- not what he was shown; nothing written" % (len(old), CUT, MAX))
        return 1
    try:
        a = json.load(open(AUDIT))
    except Exception:                                    # noqa: BLE001
        a = {}
    at = _now()
    for i in old:
        con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                    "ON CONFLICT(key) DO UPDATE SET kind=excluded.kind, answer=excluded.answer, note=excluded.note, "
                    "answered_by=excluded.answered_by, answered_at=excluded.answered_at",
                    (i["key"], "xray_file", i["clinic_id"], "not_xray", NOTE, BY, at))
    os.makedirs(os.path.dirname(AUDIT) or ".", exist_ok=True)
    keys = {i["key"] for i in old}
    a["closed"] = [c for c in a.get("closed", []) if c.get("key") not in keys] + [
        {"key": i["key"], "day": i["day"], "before": i["before"]} for i in old]
    a.setdefault("log", []).append("%s applied: %d closed (before %s)" % (at, len(old), CUT))
    json.dump(a, open(AUDIT, "w"), indent=1)
    con.commit()
    try:
        os.chmod(AUDIT, 0o600)
    except OSError:
        pass
    print("S1039 APPLIED: %d closed (before %s) . %d from it left open" % (len(old), CUT, len(items) - len(old)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
