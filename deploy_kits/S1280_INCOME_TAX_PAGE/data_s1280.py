#!/usr/bin/env python3
"""data_s1280.py -- S1280_INCOME_TAX_PAGE (the parent, S693, 13-Dec-2026): the kit's data step on finance.db, and its undo.
  --check <db>  : prints the state (reads only)
  --apply <db>  : the tax_* tables (income_tax.ensure); settings supplier_msg.local_kinds + 'tax' and supplier_msg.local_callers +
                  'income_tax' (appended to what is there, or to the S1261 door's defaults when unset -- nothing removed; the PLANNED
                  line planned_S693_tax); tax.since = today (IST) when unset. Prints what it did.
  --undo <db>   : takes 'tax' and 'income_tax' out of the two lists (a list that is then exactly the door's default is removed, as it was
                  when unset); tax.* settings and the tax_* tables are LEFT (his data). Prints what it did.
Exit 0 on success; 1 with a reason. Uses income_tax.py beside this script (the kit's TO) for ensure() and the clock."""
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEF_KINDS, DEF_CALLERS = "renewal", "renewals_one"     # the S1261 door's own defaults; read from the door beside finance.db when it is there (review 7)
ADD = {"supplier_msg.local_kinds": ("tax", DEF_KINDS), "supplier_msg.local_callers": ("income_tax", DEF_CALLERS)}


def _door_defaults(db):
    """The door's DEF_KINDS / DEF_CALLERS from reception_phone_queue.py beside finance.db (TAX_DOOR overrides); ours when absent."""
    p = os.environ.get("TAX_DOOR") or os.path.join(os.path.dirname(os.path.abspath(db)), "reception_phone_queue.py")
    if not os.path.isfile(p):
        return DEF_KINDS, DEF_CALLERS, "door not beside the database; its known defaults assumed"
    try:
        import importlib.util                                          # noqa: PLC0415
        sp = importlib.util.spec_from_file_location("rpq_s1280", p)
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        return str(m.DEF_KINDS), str(m.DEF_CALLERS), "the door's own defaults read"
    except Exception as ex:                                            # noqa: BLE001
        return DEF_KINDS, DEF_CALLERS, "door could not be read (%s); its known defaults assumed" % type(ex).__name__


def _put(con, key, value):
    if con.execute("UPDATE setting SET value=? WHERE key=?", (value, key)).rowcount == 0:
        con.execute("INSERT INTO setting (key, value) VALUES (?,?)", (key, value))


def _get(con, key):
    r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    return None if r is None else str(r[0] if r[0] is not None else "")


def _lst(v):
    return [w.strip().lower() for w in str(v or "").split(",") if w.strip()]


def state(con):
    out = {}
    for key, (word, default) in ADD.items():
        v = _get(con, key)
        out[key] = dict(value=v, has=word in _lst(v if v is not None else default))
    out["tax.since"] = _get(con, "tax.since")
    out["tables"] = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'tax_%' ORDER BY name")]
    return out


def main(argv):
    if len(argv) != 2 or argv[0] not in ("--check", "--apply", "--undo"):
        print(__doc__)
        return 2
    mode, db = argv
    if not os.path.isfile(db):
        print("REFUSED: %s is not a file" % db)
        return 1
    sys.path.insert(0, HERE)
    import income_tax as IT                                            # noqa: PLC0415
    dk, dc, dnote = _door_defaults(db)
    ADD["supplier_msg.local_kinds"] = ("tax", dk)
    ADD["supplier_msg.local_callers"] = ("income_tax", dc)
    con = sqlite3.connect(db, timeout=30)
    try:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='setting'").fetchone():
            print("REFUSED: no setting table in %s" % db)
            return 1
        s = state(con)
        if mode == "--check":
            print("kinds %r (tax %s) . callers %r (income_tax %s) . tax.since %r . tables %s . %s" % (
                s["supplier_msg.local_kinds"]["value"], "in" if s["supplier_msg.local_kinds"]["has"] else "OUT",
                s["supplier_msg.local_callers"]["value"], "in" if s["supplier_msg.local_callers"]["has"] else "OUT",
                s["tax.since"], ",".join(s["tables"]) or "none", dnote))
            return 0
        done = []
        con.execute("BEGIN IMMEDIATE")
        if mode == "--apply":
            IT.ensure(con)
            done.append("tables tax_inst tax_month tax_file tax_nudge tax_log")
            for key, (word, default) in ADD.items():
                v = _get(con, key)
                cur = _lst(v if v is not None else default)
                if word in cur:
                    done.append("%s already has %s" % (key.split(".")[1], word))
                    continue
                cur.append(word)
                _put(con, key, ",".join(cur))
                done.append("%s = %s" % (key.split(".")[1], ",".join(cur)))
            if not s["tax.since"]:
                day = IT._today().isoformat()
                _put(con, "tax.since", day)
                done.append("tax.since = %s" % day)
            else:
                done.append("tax.since kept (%s)" % s["tax.since"])
        else:
            for key, (word, default) in ADD.items():
                v = _get(con, key)
                if v is None:
                    done.append("%s unset, nothing to take out" % key.split(".")[1])
                    continue
                if word not in _lst(v):
                    done.append("%s has no %s, left as it is" % (key.split(".")[1], word))
                    continue
                cur = [w for w in _lst(v) if w != word]
                if cur == _lst(default):
                    con.execute("DELETE FROM setting WHERE key=?", (key,))
                    done.append("%s back to unset (the door's default)" % key.split(".")[1])
                else:
                    _put(con, key, ",".join(cur))
                    done.append("%s = %s" % (key.split(".")[1], ",".join(cur) or "(empty)"))
            done.append("tax.* settings and the tax_* tables left as they are (his data)")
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
