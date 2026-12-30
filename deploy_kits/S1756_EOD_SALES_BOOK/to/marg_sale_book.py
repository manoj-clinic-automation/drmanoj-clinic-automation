#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""marg_sale_book.py -- S1756_EOD_SALES_BOOK (Sanjeevni S830, 30-Dec-2026; D1775, the owner 20:59: Darpan "will export only this report").

Marg's CONSOLIDATED SALES BOOK (one line a bill: day, number, party, amount; the credit notes negative) as the medical PC's marg_txt S1756
writes it: name-free -- a LABEL (HOME MEDICINE / a procedure word / STOCK) or nothing stands for the party. Kept here per file:
  mi_sale_book(md5, ok, note, d_from, d_to, stamp, stored_at, n, total_p)      mi_sale_book_line(md5, seq, day, bill_no, is_return, label, amount_p)
The evening sheet (darpan_eod.py) reads the newest sound book covering its day. It is NEVER the day's sale report: no day_entry, no sale_item,
no mi_sale_line comes from it -- the next morning's BILL WISE statement files the day exactly as before.
Every sheet is proved again (the PC is not trusted): days inside the title, one row a bill and day, the rows = the TOTAL's count and amount."""
import re

NOT_READ, FAILED = "not read: ", "failed: "
HEAD = ["DATE", "BILL NO.", "LABEL", "BILL AMT."]
RE_T = re.compile(r"^\s*CONSOLIDATED SALES BOOK FROM (\d{2})-(\d{2})-(\d{4}) TO (\d{2})-(\d{2})-(\d{4})\s*$")
RE_D = re.compile(r"^(\d{2})-(\d{2})-(\d{4})$")
RE_B = re.compile(r"^(?:A|CN)\d{1,9}$")
RE_L = re.compile(r"^(?:|HOME MEDICINE|STOCK|PR[OU][SCZ][IEY][A-Z]{0,20})$")
DDL = (
    "CREATE TABLE IF NOT EXISTS mi_sale_book (md5 TEXT PRIMARY KEY, ok INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '', d_from TEXT NOT NULL DEFAULT '',"
    " d_to TEXT NOT NULL DEFAULT '', stamp TEXT NOT NULL DEFAULT '', stored_at TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, total_p INTEGER NOT NULL DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS mi_sale_book_line (md5 TEXT NOT NULL, seq INTEGER NOT NULL, day TEXT NOT NULL, bill_no TEXT NOT NULL,"
    " is_return INTEGER NOT NULL, label TEXT NOT NULL DEFAULT '', amount_p INTEGER NOT NULL, PRIMARY KEY (md5, seq))",
    "CREATE INDEX IF NOT EXISTS ix_mi_sale_book_line_day ON mi_sale_book_line (day)",
)


def ensure(con):
    for d in DDL:
        con.execute(d)


def _p(v):
    return int(round(float(v) * 100))


def read(sh):
    """The sheet -> (d_from, d_to, lines, total_p); ValueError with the reason."""
    rows = [[sh.cell_value(r, c) for c in range(sh.ncols)] for r in range(sh.nrows)]
    rows = [r for r in rows if any(str(x).strip() for x in r)]
    ti = next((i for i, r in enumerate(rows) if RE_T.match(str(r[0]))), None)
    if ti is None:
        raise ValueError("no title")
    m = RE_T.match(str(rows[ti][0]))
    f, t = "%s-%s-%s" % (m.group(3), m.group(2), m.group(1)), "%s-%s-%s" % (m.group(6), m.group(5), m.group(4))
    if f > t or len(rows) < ti + 3 or [str(x).strip() for x in rows[ti + 1][:4]] != HEAD:
        raise ValueError("the title's days or the heads")
    if str(rows[-1][0]).strip() != "TOTAL":
        raise ValueError("no TOTAL")
    out, seen = [], set()
    for i, r in enumerate(rows[ti + 2:-1], 1):
        d, b, lab = RE_D.match(str(r[0]).strip()), str(r[1]).strip().upper(), str(r[2]).strip().upper()
        if not d or not RE_B.match(b) or not RE_L.match(lab) or not isinstance(r[3], (int, float)):
            raise ValueError("row %d" % i)
        day, a, cn = "%s-%s-%s" % (d.group(3), d.group(2), d.group(1)), _p(r[3]), b.startswith("CN")
        if not f <= day <= t or (day, b) in seen or (a > 0 if cn else a < 0):
            raise ValueError("row %d: its day, a number twice, or its sign" % i)
        seen.add((day, b))
        out.append((day, b, int(cn), lab, abs(a)))
    n, tot = int(rows[-1][1]), _p(rows[-1][3])
    if n != len(out) or tot != sum(-a if cn else a for _d, _b, cn, _l, a in out):
        raise ValueError("the TOTAL does not hold")
    return f, t, out, tot


def store_path(con, md5, path, when, open_sheet, stamp=""):
    """The doors' call: never raises -> (lines, note); 'not read: ...' = nothing usable, no file of it is kept."""
    try:
        ensure(con)
        f, t, ls, tot = read(open_sheet(path))
        con.execute("DELETE FROM mi_sale_book_line WHERE md5=?", (md5,))
        con.executemany("INSERT INTO mi_sale_book_line (md5, seq, day, bill_no, is_return, label, amount_p) VALUES (?,?,?,?,?,?,?)",
                        [(md5, i) + x for i, x in enumerate(ls, 1)])
        con.execute("INSERT OR REPLACE INTO mi_sale_book (md5, ok, note, d_from, d_to, stamp, stored_at, n, total_p) VALUES (?,1,'',?,?,?,?,?,?)",
                    (md5, f, t, stamp or "", when, len(ls), tot))
        return len(ls), ""
    except Exception as e:                                    # noqa: BLE001
        return 0, NOT_READ + str(e)[:160]
