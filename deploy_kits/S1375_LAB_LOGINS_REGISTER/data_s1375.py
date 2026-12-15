#!/usr/bin/env python3
"""data_s1375.py <staff_register.db> check|do|undo -- S1375 (the owner, 15-Dec-2026): the lab staff's portal logins named on their own rows of
the staff register, so 'Meri attendance' opens for them. The machine spells two of them otherwise (Ranjeet, Sandip).
A row is named only when EXACTLY ONE active person's first name fits, and its present login name is empty or only his own first name.
Nothing else in the row, no attendance, no salary. Every change is in the register's audit_log; undo puts back what stood there."""
import datetime as dt, sqlite3, sys
WHO = (("sukhveer", ("sukhveer", "sukhbir", "sukhvir")), ("ranjit", ("ranjit", "ranjeet")), ("sandeep", ("sandeep", "sandip")),
       ("surendra", ("surendra", "surender")), ("vikky", ("vikky", "vicky", "vikki", "vikkey")))
MARK = "S1375"
def first(n):
    w = str(n or "").strip().lower().split(); return w[0] if w else ""
def main(db, mode):
    con = sqlite3.connect(db, timeout=30); con.row_factory = sqlite3.Row
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"); out, n = [], 0
    def log(sid, act, a, b):
        con.execute("INSERT INTO audit_log(entity,entity_ref,action,old_value,new_value,actor,ts,note) VALUES('staff',?,?,?,?,'manoj',?,?)", (str(sid), act, a, b, now, MARK))
    if mode == "undo":
        for r in con.execute("SELECT entity_ref, old_value, new_value FROM audit_log WHERE action='s1375_login_name' AND note=? ORDER BY rowid DESC", (MARK,)).fetchall():
            k = con.execute("UPDATE staff SET username=? WHERE staff_id=? AND LOWER(COALESCE(username,''))=?", (r[1] or None, int(r[0]), r[2])).rowcount
            if k:
                log(r[0], "s1375_login_name_undo", r[2], r[1]); n += k
        con.commit(); print("DATA S1375 ok: %d put back" % n); return 0
    rows = con.execute("SELECT staff_id, name, LOWER(COALESCE(username,'')) u FROM staff WHERE active=1").fetchall()
    for login, names in WHO:
        have = [r for r in rows if r["u"] == login]
        if len(have) == 1:
            out.append("%s ok" % login); continue
        fit = [r for r in rows if first(r["name"]) in names]
        if have or len(fit) != 1:
            out.append("%s NOT NAMED (%d people fit)" % (login, len(fit))); continue
        r = fit[0]
        if r["u"] not in ("",) + tuple(names):
            out.append("%s NOT NAMED (his row has another login)" % login); continue
        if mode == "do":
            con.execute("UPDATE staff SET username=? WHERE staff_id=?", (login, r["staff_id"])); log(r["staff_id"], "s1375_login_name", r["u"], login); n += 1
        out.append("%s -> %s%s" % (login, r["name"], "" if mode == "do" else " (to name)"))
    con.commit(); print("DATA S1375 ok: %s . %d named" % (" . ".join(out), n)); con.close(); return 0
sys.exit(main(sys.argv[1], sys.argv[2]))
