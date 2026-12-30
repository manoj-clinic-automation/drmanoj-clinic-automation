#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""salary_door.py -- S1741_EXPENSE_TABLE (the parent, session 828, 30-Dec-2026; D1768). THE REGISTER'S READ-ONLY SALARY DOOR.

  GET /register/salary/api/month?ym=YYYY-MM      the owner's login only
      {ok, ym, locked, locked_at, people: [{name, unit, base_p}], units: {clinic, lab, sanjeevni, shared, unplaced}, total_p, adds_up, note}

A month is given only while it is LOCKED (locked_run.status = 'locked'), and only from what the lock froze (locked_run.report_html): the base salary of
Sheet 3's 'Salary' column, and of a person who had a sheet of his own that month (Sheet 5). Nothing is computed again and nothing is written here.
A month not locked answers locked: false and no figure -- the salary of a running month is not known until its lock.

WHO WORKS FOR WHICH BUSINESS -- the register's own small table salary_unit (first name, small letters -> clinic | lab | sanjeevni), his words of 30-Dec-2026
(11:06: Alisha is lab staff; 17:23: Pravesh was the lab's). A name that is not in it is never guessed: it comes as 'unplaced', and the reader says so.
A PERSON WHO WORKS FOR ALL THREE (S1744, his word 17:23: Arjun, the cleaner, is shared) stands in salary_shared: he comes as 'shared', his whole pay in
units.shared and in nobody else's; the reader divides it in three equal parts.

BEFORE ANY INSTALMENT (his word 16:16, 30-Dec-2026: Darpan's salary is 20,000 a month; the sheet prints 15,000 because his loan's 5,000 is kept off it, D682).
An advance or a loan instalment is never taken off here: the printed 'Salary' is before them for everybody but a person whose loan has a private page
(salary_unit.loan_private = 1). For him the register's own full salary (staff.base_salary) is given when it is more than the printed one, and it is said.

month(con, ym) is the same answer for a reader on this machine (the nightly expense_feed opens staff_register.db mode=ro).
  python3 salary_door.py --seed <staff_register.db>      the kit's data step: the two tables and their thirteen names, each only if absent"""
import html
import re
import sqlite3
import sys

KIT = "S1744_SHARED_STAFF_PAY"
UNITS = ("clinic", "lab", "sanjeevni")
LOAN_PRIVATE = ("darpan",)
SEED = (("alisha", "lab"), ("sukhveer", "lab"), ("ranjeet", "lab"), ("surendra", "lab"), ("sandip", "lab"), ("vikki", "lab"), ("pravesh", "lab"),
        ("darpan", "sanjeevni"), ("amir", "sanjeevni"), ("shavez", "clinic"), ("shivani", "clinic"), ("awdhesh", "clinic"))
SHARED = ("arjun",)
DDL2 = "CREATE TABLE IF NOT EXISTS salary_shared (name_key TEXT PRIMARY KEY, by_user TEXT, at TEXT)"
DDL = "CREATE TABLE IF NOT EXISTS salary_unit (name_key TEXT PRIMARY KEY, unit TEXT NOT NULL CHECK (unit IN ('clinic','lab','sanjeevni')), loan_private INTEGER NOT NULL DEFAULT 0, by_user TEXT, at TEXT)"
YM = re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")


def _num(t):
    try:
        return float(html.unescape(re.sub(r"<[^>]*>", "", str(t))).replace(",", "").replace("−", "-").strip())
    except ValueError:
        return None


def frozen(doc):
    """[(name, base rupees, net rupees)] from a locked month's frozen sheets; ValueError in words when they cannot be read."""
    out, doc = [], doc or ""
    for t in re.findall(r"<table[^>]*>(.*?)</table>", doc, re.S):
        head = [html.unescape(re.sub(r"<[^>]*>", "", x)).strip() for x in re.findall(r"<th[^>]*>(.*?)</th>", t, re.S)]
        if len(head) < 3 or head[0] != "Name" or "Salary" not in head or "NET PAYABLE" not in head:
            continue
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
            c = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
            if len(c) != len(head) or "<b>" not in c[0]:
                continue
            base, net = _num(c[head.index("Salary")]), _num(c[head.index("NET PAYABLE")])
            if base is None or net is None:
                raise ValueError("a figure of the frozen sheet could not be read")
            out.append((html.unescape(re.sub(r"<[^>]*>", "", c[0])).strip(), base, net))
        break
    for nm, t in re.findall(r"SHEET 5 · (.*?) — FULL WORKING.*?<table[^>]*>(.*?)</table>", doc, re.S):
        b = re.search(r"<td>Salary</td><td class='n'>(.*?)</td>", t)
        n = re.search(r"NET PAYABLE</b></td><td class='n'>(.*?)</td>", t, re.S)
        base, net = _num(b.group(1)) if b else None, _num(n.group(1)) if n else None
        if base is None or net is None:
            raise ValueError("a frozen sheet of one person could not be read")
        out.append((html.unescape(nm).strip().title(), base, net))
    if not out:
        raise ValueError("the frozen sheet has no staff rows")
    return out


def unit_map(con):
    out = {}
    for q in ("SELECT name_key, unit FROM salary_unit", "SELECT name_key, 'shared' FROM salary_shared"):
        try:
            out.update((r[0], r[1]) for r in con.execute(q))
        except sqlite3.OperationalError:                                  # the table is not made yet: nobody is placed by it
            pass
    return out


def full_salary(con, key):
    """The register's own salary of a person whose loan has a private page; None for everybody else, or when it cannot be told."""
    try:
        if not con.execute("SELECT 1 FROM salary_unit WHERE name_key=? AND loan_private=1", (key,)).fetchone():
            return None
        r = con.execute("SELECT base_salary FROM staff WHERE lower(name)=? OR lower(name) LIKE ?", (key, key + " %")).fetchall()
    except sqlite3.OperationalError:
        return None
    return float(r[0][0]) if len(r) == 1 and r[0][0] else None


def month(con, ym):
    if not YM.match(str(ym or "")):
        return dict(ok=False, error="month")
    r = con.execute("SELECT total_payout, report_html, locked_ts, status FROM locked_run WHERE ym=?", (ym,)).fetchone()
    if r is None or r[3] != "locked":
        return dict(ok=True, ym=ym, locked=False, locked_at=None, people=[], units={}, total_p=None, adds_up=None, note="this month's salary is not locked")
    try:
        rows = frozen(r[1])
    except ValueError as ex:
        return dict(ok=False, ym=ym, locked=True, locked_at=r[2], error="frozen", note=str(ex))
    M, people, units, said = unit_map(con), [], dict.fromkeys(UNITS + ("shared", "unplaced"), 0), []
    for nm, base, _net in rows:
        u = M.get(nm.lower()) or M.get((nm.lower().split() or [""])[0]) or "unplaced"
        full = full_salary(con, (nm.lower().split() or [""])[0])
        if full and full > base:
            said.append("%s: the full salary, before his loan's instalment (the sheet prints %d)" % (nm.split()[0], base))
            base = full
        p = int(round(base * 100))
        people.append(dict(name=nm, unit=u, base_p=p))
        units[u] += p
    up = abs(sum(x[2] for x in rows) - float(r[0] or 0)) < 1.01
    return dict(ok=True, ym=ym, locked=True, locked_at=r[2], people=people, units=units, total_p=sum(x["base_p"] for x in people), adds_up=up,
                note=" · ".join(said + ([] if up else ["the frozen nets do not add up to the locked total"])))


def first_locked(con):
    r = con.execute("SELECT MIN(ym) FROM locked_run WHERE status='locked'").fetchone()
    return r[0] if r else None


def seed(path, say=print):
    con = sqlite3.connect(path, timeout=30)
    try:
        con.execute(DDL)
        con.execute(DDL2)
        n = 0
        for k, u in SEED:
            n += con.execute("INSERT OR IGNORE INTO salary_unit(name_key, unit, loan_private, by_user, at) VALUES (?,?,?,?,datetime('now','+330 minutes'))", (k, u, int(k in LOAN_PRIVATE), KIT)).rowcount
        for k in SHARED:
            n += con.execute("INSERT OR IGNORE INTO salary_shared(name_key, by_user, at) VALUES (?,?,datetime('now','+330 minutes'))", (k, KIT)).rowcount
        con.commit()
        say("SEED %d name(s) added: %d placed with one business, %d shared by the three" % (n, con.execute("SELECT COUNT(*) FROM salary_unit").fetchone()[0], con.execute("SELECT COUNT(*) FROM salary_shared").fetchone()[0]))
    finally:
        con.close()


def install(app, SR):
    """Mounted from the end of staff_register.py (guarded there)."""
    from flask import jsonify, request                                    # noqa: PLC0415

    def view():
        u = SR.current_user(request) or {}
        if str(u.get("user") or "").strip().lower() != "manoj":
            return jsonify(ok=False, error="not_permitted"), 403
        con = sqlite3.connect("file:%s?mode=ro" % SR.DB_PATH, uri=True, timeout=10)
        try:
            d = month(con, request.args.get("ym"))
        finally:
            con.close()
        out = jsonify(d)
        out.headers["Cache-Control"] = "no-store"
        return out, (200 if d.get("ok") else 400 if d.get("error") == "month" else 503)
    app.add_url_rule(SR.APP_PREFIX + "/salary/api/month", "s1741_salary_month", view)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--seed":
        seed(sys.argv[2])
    else:
        print(__doc__.split("\n")[0])
        sys.exit(2)
