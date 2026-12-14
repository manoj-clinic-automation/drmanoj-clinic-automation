#!/usr/bin/env python3
"""settings_s1345.py -- S1345: adds logins to two finance settings (never removes one) and keeps what was there for the undo.
  python3 settings_s1345.py apply <finance.db> <before.json> <staff_add>   -- staff_add: logins, comma separated, or '-'
  python3 settings_s1345.py undo  <finance.db> <before.json>
lab.balance.readers: + shivani, alisha (the row is absent today: the code's default 'shavez' is written with them).
lab.staff.logins:    + the logins he named (none while staff_add is '-')."""
import json
import os
import sqlite3
import sys

DEFAULTS = {"lab.balance.readers": "shavez", "lab.staff.logins": "ranjit,sukhveer"}


def words(v):
    out = []
    for w in str(v or "").split(","):
        w = w.strip().lower()
        if w and w not in out:
            out.append(w)
    return out


def apply(db, before, staff_add):
    add = {"lab.balance.readers": ["shivani", "alisha"],
           "lab.staff.logins": [] if staff_add in ("", "-") else words(staff_add)}
    c = sqlite3.connect(db, timeout=30)
    try:
        was = {}
        for k in add:
            r = c.execute("SELECT value, note FROM setting WHERE key=?", (k,)).fetchone()
            was[k] = None if r is None else {"value": r[0], "note": r[1]}
        if not os.path.exists(before):
            with open(before, "w", encoding="utf-8") as fh:
                json.dump(was, fh)
        for k, extra in add.items():
            if not extra:
                print("      %s unchanged: %s" % (k, (was[k] or {}).get("value", "(default %s)" % DEFAULTS[k])))
                continue
            cur = words((was[k] or {}).get("value") or DEFAULTS[k])
            new = cur + [x for x in extra if x not in cur]
            if was[k] is None:
                c.execute("INSERT INTO setting (key, value, note) VALUES (?, ?, 'S1345 (NK Pathology)')", (k, ",".join(new)))
            else:
                c.execute("UPDATE setting SET value=? WHERE key=?", (",".join(new), k))
            print("      %s = %s" % (k, c.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone()[0]))
        c.commit()
    finally:
        c.close()


def undo(db, before):
    if not os.path.exists(before):
        print("      no S1345 settings record - settings left as they are")
        return
    with open(before, encoding="utf-8") as fh:
        was = json.load(fh)
    c = sqlite3.connect(db, timeout=30)
    try:
        for k, v in was.items():
            if v is None:
                c.execute("DELETE FROM setting WHERE key=?", (k,))
                print("      %s removed (it was not set before S1345)" % k)
            else:
                c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?, ?, ?)", (k, v["value"], v["note"]))
                print("      %s back to %s" % (k, v["value"]))
        c.commit()
    finally:
        c.close()
    os.rename(before, before + ".undone")


if __name__ == "__main__":
    if sys.argv[1] == "apply":
        apply(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "-")
    else:
        undo(sys.argv[2], sys.argv[3])
