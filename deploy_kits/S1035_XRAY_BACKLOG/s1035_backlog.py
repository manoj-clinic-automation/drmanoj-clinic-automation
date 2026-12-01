#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s1035_backlog.py -- kit S1035_XRAY_BACKLOG (the parent, S584, 01-Dec-2026). The ONE audited step of the X-ray backlog cut-off
(his word 10:09 IST: "pick from 1st Oct"). Run from the kit, by the installer and the undo only.
  --dry    counts only: X-rays with no photo before / from the cut-off (records' own list), and the one-time photo sweep -- a photo
           of the same clinic ID anywhere in time that serves no X-ray day yet (outside the -3 .. +14 window too); nothing written
  --apply  record_setting xray_chase_from = CUT (the value before kept in the audit file); the audit file names every X-ray it
           takes off the lists (its key) and the sweep's count -- on the server only: /root/finance/logs/xray_backlog_S1035.json
  --undo   the setting back to what it was before (removed when it was not there); the audit file gets an 'undone' line
FINANCE_DB (default /root/finance/finance.db); the finance modules from FINANCE_DIR (default /root/finance). Stdout: counts only.
No patient name, number or ID in this file (F-185)."""
import datetime as dt
import json
import os
import sqlite3
import sys

CUT = "2026-10-01"
KEY = "xray_chase_from"
DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
FIN = os.environ.get("FINANCE_DIR", "/root/finance")
AUDIT = os.environ.get("S1035_AUDIT", "/root/finance/logs/xray_backlog_S1035.json")
sys.path.insert(0, FIN)


def _now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def counts(con, R):
    """(open before CUT [keys], open from CUT n, sweep: photos serving no X-ray day whose ID has an open day before CUT)."""
    raw = R._s1035_check_items_before(con) if hasattr(R, "_s1035_check_items_before") else R.check_items(con)
    miss = [i for i in raw if i.get("kind") == "xray_missing"]
    old = sorted(i["key"] for i in miss if str(i.get("day") or "") < CUT)
    new = sum(1 for i in miss if str(i.get("day") or "") >= CUT)
    m = R.s1025_match(con)
    used = set(m.photo_day)
    ids = {k.split(":")[2] for k in old}
    free = 0
    for r in con.execute("SELECT id, clinic_id FROM record_file WHERE kind='xray' AND state='ok'"):
        if str(r[1]) in ids and int(r[0]) not in used:
            free += 1
    return old, new, free


def main(argv):
    if argv not in (["--dry"], ["--apply"], ["--undo"]):
        print("usage: s1035_backlog.py --dry | --apply | --undo")
        return 2
    import records as R                                  # noqa: PLC0415
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    R.ensure(con)
    cur = con.execute("SELECT value FROM record_setting WHERE key=?", (KEY,)).fetchone()
    cur = cur[0] if cur else None
    if argv == ["--undo"]:
        try:
            a = json.load(open(AUDIT))
        except Exception:                                # noqa: BLE001
            a = {}
        before = a.get("setting_before", None)
        if before is None:
            con.execute("DELETE FROM record_setting WHERE key=?", (KEY,))
        else:
            con.execute("UPDATE record_setting SET value=?, set_at=? WHERE key=?", (before, _now(), KEY))
        con.commit()
        a.setdefault("log", []).append("%s undone: setting back to %s" % (_now(), "absent" if before is None else before))
        try:
            json.dump(a, open(AUDIT, "w"), indent=1)
        except Exception:                                # noqa: BLE001
            pass
        print("S1035 backlog UNDONE: %s %s" % (KEY, "removed" if before is None else "restored"))
        return 0
    old, new, free = counts(con, R)
    if argv == ["--dry"]:
        print("S1035 backlog DRY: before %s %d . from it %d . sweep free photos %d . setting now %s" % (
            CUT, len(old), new, free, cur if cur else "absent"))
        return 0
    if cur == CUT:
        print("S1035 backlog: already applied (%s = %s)" % (KEY, CUT))
        return 0
    a = {"kit": "S1035_XRAY_BACKLOG", "at": _now(), "why": "the owner's word 01-Dec-2026 10:09 IST: 'pick from 1st Oct'",
         "setting": KEY, "value": CUT, "setting_before": cur, "closed_keys": old, "from_cut_open": new, "sweep_free_photos": free,
         "log": []}
    os.makedirs(os.path.dirname(AUDIT), exist_ok=True)
    with open(AUDIT, "w") as fh:
        json.dump(a, fh, indent=1)
    con.execute("INSERT INTO record_setting(key, value, set_at) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, "
                "set_at=excluded.set_at", (KEY, CUT, _now()))
    con.commit()
    left = [i for i in R.check_items(con) if i.get("kind") == "xray_missing" and str(i.get("day") or "") < CUT]
    print("S1035 backlog APPLIED: %s = %s . closed %d (old, not chased) . from it %d . sweep free photos %d . still listed before it %d" % (
        KEY, CUT, len(old), new, free, len(left)))
    return 0 if not left else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
