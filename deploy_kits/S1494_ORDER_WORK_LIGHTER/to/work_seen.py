#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""work_seen.py -- S1494_ORDER_WORK_LIGHTER (19-Dec-2026, Sanjeevni session 718) -- "has anything this work reads changed since it was last done?"

A job that runs every few minutes asks here first. The answer is a short mark (a hash) of what is IN the tables the job reads -- never of
file times, which move every ten minutes though nothing in them changed (the spine and the order book are built again each time).
  tables(con, names, memo, tag)  one mark for these tables of one database
  finance(con, names, memo)      the same for finance.db, with the stamps left out of `setting`
  spine(path, memo)              one mark for the spine: the exports it was made from, its aliases, its rules, the size of every table
  load(con, name) / save(con, name, mark, until)   the last mark of a job, in order_work_seen (this file's own small table)
A small table is read whole. A large one (BIG rows and more) is read by its sums: count, last row, and for every column its total, its length
and its highest value, each also weighted by the row's place -- a changed, moved, added or deleted row changes them.
Any fault raises: the caller then does its work as it always did. Nothing here decides anything, and only save() writes.
"""
import hashlib
import re
import sqlite3

KIT = "S1494_ORDER_WORK_LIGHTER"
BIG = 1500
SKIP_COLS = {"built_at"}                                       # a builder's own stamp on every row
DDL = "CREATE TABLE IF NOT EXISTS order_work_seen (name TEXT PRIMARY KEY, mark TEXT NOT NULL, until TEXT, at TEXT, kit TEXT)"
# setting rows that only say when or what some job last looked at: they change though no rule did
STAMP_KEYS = ("names.last_learn", "names.learn_last", "purchase.rematch_seen", "arrival.s952_repair_fp", "billchange.sig", "hand.built_seen",
              "hand.last_run", "supplier_msg.phone_last", "supplier_msg.phone_done_last")
STAMP_VALUE = re.compile(r'^(\{"at": ?")?\d{4}-\d\d-\d\d[T ]\d\d:\d\d')


def _q(name):
    if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
        raise ValueError("not a table or column name: %r" % name)
    return '"%s"' % name


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone() is not None


def table(con, t, where=""):
    """The mark of one table; 'absent' when it is not there (a table made later changes the mark)."""
    if not _has(con, t):
        return "absent"
    cols = [r[1] for r in con.execute("PRAGMA table_info(%s)" % _q(t)) if r[1] not in SKIP_COLS]
    n = con.execute("SELECT COUNT(*) FROM %s%s" % (_q(t), where)).fetchone()[0]
    h = hashlib.sha1(("%s|%d|%s" % (t, n, ",".join(cols))).encode("utf-8"))
    if n < BIG:
        for r in con.execute("SELECT %s FROM %s%s ORDER BY 1, 2" % (", ".join(_q(c) for c in cols), _q(t), where) if len(cols) > 1
                             else "SELECT %s FROM %s%s ORDER BY 1" % (_q(cols[0]), _q(t), where)):
            h.update(repr(tuple(r)).encode("utf-8", "surrogatepass"))
        return h.hexdigest()
    parts = ["MAX(rowid)", "TOTAL(rowid)"]
    for c in cols:
        c = _q(c)
        parts += ["TOTAL(%s)" % c, "TOTAL(LENGTH(%s))" % c, "MAX(%s)" % c, "TOTAL((rowid %% 9973) * CAST(%s AS REAL))" % c,
                  "TOTAL((rowid %% 9973) * COALESCE(LENGTH(%s), -1))" % c, "TOTAL((rowid %% 997) * COALESCE(UNICODE(SUBSTR(%s, -1)), -1))" % c]
    for i in range(0, len(parts), 60):
        h.update(repr(tuple(con.execute("SELECT %s FROM %s%s" % (", ".join(parts[i:i + 60]), _q(t), where)).fetchone())).encode("utf-8", "surrogatepass"))
    return h.hexdigest()


def settings(con):
    """The mark of `setting` without the stamps."""
    h = hashlib.sha1()
    for k, v in con.execute("SELECT key, value FROM setting ORDER BY key"):
        if k in STAMP_KEYS or str(k).endswith("_checked_at") or STAMP_VALUE.match(str(v or "")):
            continue
        h.update(repr((k, v)).encode("utf-8", "surrogatepass"))
    return h.hexdigest()


def tables(con, names, memo=None, tag=""):
    memo = {} if memo is None else memo
    h = hashlib.sha1()
    for t in sorted(set(names)):
        k = (tag, t)
        if k not in memo:
            memo[k] = settings(con) if (t == "setting" and tag == "finance") else table(con, t)
        h.update(("%s=%s;" % (t, memo[k])).encode("ascii"))
    return h.hexdigest()


def finance(con, names, memo=None):
    return tables(con, names, memo, "finance")


def load(con, name):
    """(mark, until) of the job's last finished run, or (None, None)."""
    if not _has(con, "order_work_seen"):
        return None, None
    r = con.execute("SELECT mark, until FROM order_work_seen WHERE name=?", (name,)).fetchone()
    return (r[0], r[1]) if r else (None, None)


def save(con, name, mark, until, at):
    if not _has(con, "order_work_seen"):
        con.execute(DDL)
    con.execute("INSERT INTO order_work_seen (name, mark, until, at, kit) VALUES (?,?,?,?,?) ON CONFLICT(name) DO UPDATE SET "
                "mark=excluded.mark, until=excluded.until, at=excluded.at, kit=excluded.kit", (name, mark, until, at, KIT))
    con.commit()


def forget(con, name):
    if _has(con, "order_work_seen"):
        con.execute("DELETE FROM order_work_seen WHERE name=?", (name,))
        con.commit()


def spine(path, memo=None):
    """The mark of the spine: it is made only from the exports it lists (by their md5), its aliases and its rules, so those and the size of
    every table say whether its content moved. Its own build time is left out."""
    memo = {} if memo is None else memo
    if ("spine", "*") not in memo:
        con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=10)
        try:
            h = hashlib.sha1()
            for t in ("sp_export", "sp_alias"):
                h.update(table(con, t).encode("ascii"))
            h.update(repr([tuple(r) for r in con.execute("SELECT key, value FROM sp_meta WHERE key<>'built' ORDER BY key")]).encode("utf-8", "surrogatepass"))
            for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'sp@_%' ESCAPE '@' ORDER BY name").fetchall():
                h.update(("%s=%d;" % (t, con.execute("SELECT COUNT(*) FROM %s" % _q(t)).fetchone()[0])).encode("ascii"))
        finally:
            con.close()
        memo[("spine", "*")] = h.hexdigest()
    return memo[("spine", "*")]
