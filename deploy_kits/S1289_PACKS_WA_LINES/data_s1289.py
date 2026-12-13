#!/usr/bin/env python3
"""data_s1289.py -- S1289_PACKS_WA_LINES (the parent, S693, 13-Dec-2026): the kit's data step on finance.db, and its undo.
  --check <db>  : prints the state (reads only)
  --apply <db>  : settings supplier_msg.local_kinds + 'pack' and supplier_msg.local_callers + 'packs' (appended to what is there, or to
                  the S1261 door's own defaults when unset -- nothing removed; board line planned_S693_pack). Prints what it did.
  --undo <db>   : takes out ONLY what --apply added (its record: setting s1289.added) -- the one word, the rest of the value as it was;
                  a row --apply created is removed again. The numbers typed on the page and the pack_wa table are LEFT (his data).
The door's defaults are read from reception_phone_queue.py beside finance.db (PACKS_WA_DOOR overrides); its known ones when absent.
Exit 0 on success; 1 with a reason."""
import importlib.util
import os
import sqlite3
import sys

DEF_KINDS, DEF_CALLERS = "renewal", "renewals_one"
ADD = {"supplier_msg.local_kinds": ["pack", DEF_KINDS], "supplier_msg.local_callers": ["packs", DEF_CALLERS]}
MARK = "s1289.added"                                                   # review 6: what --apply added, so --undo takes out only that


def _door_defaults(db):
    p = os.environ.get("PACKS_WA_DOOR") or os.path.join(os.path.dirname(os.path.abspath(db)), "reception_phone_queue.py")
    if not os.path.isfile(p):
        return DEF_KINDS, DEF_CALLERS, "door not beside the database; its known defaults assumed"
    try:
        sp = importlib.util.spec_from_file_location("rpq_s1289", p)
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        return str(m.DEF_KINDS), str(m.DEF_CALLERS), "the door's own defaults read"
    except Exception as ex:                                            # noqa: BLE001
        return DEF_KINDS, DEF_CALLERS, "door could not be read (%s); its known defaults assumed" % type(ex).__name__


def _get(con, key):
    r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    return None if r is None else str(r[0] if r[0] is not None else "")


def _put(con, key, value):
    if con.execute("UPDATE setting SET value=? WHERE key=?", (value, key)).rowcount == 0:
        con.execute("INSERT INTO setting (key, value) VALUES (?,?)", (key, value))


def _lst(v):
    return [w.strip().lower() for w in str(v or "").split(",") if w.strip()]


def main(argv):
    if len(argv) != 2 or argv[0] not in ("--check", "--apply", "--undo"):
        print(__doc__)
        return 2
    mode, db = argv
    if not os.path.isfile(db):
        print("REFUSED: %s is not a file" % db)
        return 1
    dk, dc, dnote = _door_defaults(db)
    ADD["supplier_msg.local_kinds"][1] = dk
    ADD["supplier_msg.local_callers"][1] = dc
    con = sqlite3.connect(db, timeout=30)
    try:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='setting'").fetchone():
            print("REFUSED: no setting table in %s" % db)
            return 1
        st = {k: (_get(con, k), w in _lst(_get(con, k) if _get(con, k) is not None else d)) for k, (w, d) in ADD.items()}
        if mode == "--check":
            print("kinds %r (pack %s) . callers %r (packs %s) . %s" % (
                st["supplier_msg.local_kinds"][0], "in" if st["supplier_msg.local_kinds"][1] else "OUT",
                st["supplier_msg.local_callers"][0], "in" if st["supplier_msg.local_callers"][1] else "OUT", dnote))
            return 0
        done = []
        con.execute("BEGIN IMMEDIATE")
        rec = [x for x in str(_get(con, MARK) or "").split(";") if x]          # 'key|created' or 'key|added'
        if mode == "--apply":
            for key, (word, default) in ADD.items():
                v = _get(con, key)
                short = key.split(".")[1]
                if word in _lst(v if v is not None else default):
                    done.append("%s already has %s" % (short, word))
                    continue
                base = (v if v is not None else default).strip().rstrip(",").strip()
                _put(con, key, (base + "," + word) if base else word)
                rec = [x for x in rec if not x.startswith(key + "|")] + ["%s|%s" % (key, "created" if v is None else "added")]
                done.append("%s = %s" % (short, _get(con, key)))
            if rec:
                _put(con, MARK, ";".join(rec))
        else:
            if not rec:
                done.append("nothing was added by S1289 -- the lists are left as they are")
            for item in rec:
                key, how = (item.split("|") + [""])[:2]
                if key not in ADD:
                    continue
                word, default = ADD[key]
                short = key.split(".")[1]
                v = _get(con, key)
                if v is None:
                    continue
                parts = [x for x in v.split(",") if x.strip().lower() != word]
                left = ",".join(parts)
                if how == "created" and _lst(left) == _lst(default):
                    con.execute("DELETE FROM setting WHERE key=?", (key,))
                    done.append("%s back to unset (as before S1289)" % short)
                else:
                    _put(con, key, left)
                    done.append("%s = %s" % (short, left or "(empty)"))
            con.execute("DELETE FROM setting WHERE key=?", (MARK,))
        con.execute("COMMIT")
        print("%s: %s" % (mode, " . ".join(done)))
        return 0
    except sqlite3.Error as ex:
        try:
            con.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        print("REFUSED: %s" % type(ex).__name__)
        return 1
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
