"""walk_s1233.py -- kit S1233_RECEPTION_PHONE_DOOR (Sanjeevni S670, 12-Dec-2026). The walk, on a COPY of the live finance.db.

    python walk_s1233.py CODE_DIR DB_COPY

CODE_DIR is /root/finance laid out, with the supplier_msg.py under test. The module is mounted on a bare Flask app exactly as
purchase_app.init mounts it (init(app, db, require)); the login is a made-up header the stub require reads. Writes only into DB_COPY.
  A  the owner queues a stationery message: 200, status queued; the row holds the number and the text.
  B  the same message again within 10 minutes: the first row's id, already.
  C  a login that is not a sender (darpan): refused 403.
  D  a kind not on the list (neft): refused 400.
  E  no usable number: refused 400.
  F  switched off (supplier_msg.ext_on = 0): refused 403.
  G  the reception phone sends it (/done ok=1 with the phone token): status answers 'sent'.
  H  no answer of the door ever carries the number's digits.
Prints PASS/FAIL per case and FAILS n.
"""
import os
import sqlite3
import sys

NUM = "98" + "765" + "43210"           # made up; split so no file holds a ten-digit run
TEXT = "Variety Stationers: demand order test S1233. Kripya bhejiye."


def main():
    code, dbp = sys.argv[1:3]
    sys.path.insert(0, code)
    os.environ["FINANCE_DB"] = dbp
    from flask import Flask, jsonify, request, g          # noqa: PLC0415
    import supplier_msg as SM                              # noqa: PLC0415

    def db():
        if "c" not in g:
            g.c = sqlite3.connect(dbp)
            g.c.row_factory = sqlite3.Row
        return g.c

    def require(*roles):
        who = request.headers.get("X-Walk-User", "")
        if not who:
            return None, (jsonify(ok=False, error="login"), 401)
        role = "checker" if who == "manoj" else "maker"
        return dict(user=who, role=role, roles=[role]), None

    app = Flask("walk1233")

    @app.teardown_appcontext
    def _close(_e):
        c = g.pop("c", None)
        if c is not None:
            c.close()

    SM.init(app, db, require)
    cl = app.test_client()
    con = sqlite3.connect(dbp)
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('supplier_msg.phone_token', 'walktok1233')")
    con.commit()
    con.close()
    fails = 0
    bodies = []

    def v(c, ok, why):
        nonlocal fails
        print("%s %s  %s" % ("PASS" if ok else "FAIL", c, why))
        fails += 0 if ok else 1

    def post(user, js):
        r = cl.post("/finance/api/supplier-msg/queue", json=js, headers={"X-Walk-User": user})
        bodies.append(r.get_data(as_text=True))
        return r.status_code, (r.get_json(silent=True) or {})

    msg = dict(kind="stationery", vendor="Variety Stationers", to=NUM, text=TEXT)
    s, j = post("manoj", msg)
    mid = j.get("id")
    row = None
    if mid:
        c = sqlite3.connect(dbp)
        row = c.execute("SELECT kind, to_number, body, status FROM supplier_msg WHERE id=?", (mid,)).fetchone()
        c.close()
    v("A", s == 200 and j.get("status") == "queued" and row and row[0] == "stationery" and row[1] == "91" + NUM and row[2] == TEXT,
      "queued: http %s, row %s" % (s, (row[0], row[3]) if row else None))
    s, j = post("manoj", msg)
    v("B", s == 200 and j.get("already") and j.get("id") == mid, "again within 10 min: http %s, same id %s" % (s, j.get("id") == mid))
    s, j = post("darpan", msg)
    v("C", s == 403, "not a sender: http %s" % s)
    s, j = post("manoj", dict(msg, kind="neft"))
    v("D", s == 400 and j.get("error") == "kind", "kind not on the list: http %s %s" % (s, j.get("error")))
    s, j = post("manoj", dict(msg, to="12345", text=TEXT + " 2"))
    v("E", s == 400 and j.get("error") == "no_number", "no usable number: http %s %s" % (s, j.get("error")))
    c = sqlite3.connect(dbp)
    c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('supplier_msg.ext_on', '0')")
    c.commit()
    s, j = post("manoj", dict(msg, text=TEXT + " 3"))
    c.execute("DELETE FROM setting WHERE key='supplier_msg.ext_on'")
    c.commit()
    c.close()
    v("F", s == 403 and j.get("error") == "off", "switched off: http %s %s" % (s, j.get("error")))
    st = "-"
    if mid:
        d = cl.post("/finance/api/supplier-msg/done", json=dict(id=mid, ok=1), headers={"X-Phone-Token": "walktok1233"})
        r = cl.get("/finance/api/supplier-msg/status?id=%s" % mid, headers={"X-Walk-User": "manoj"})
        bodies.append(r.get_data(as_text=True))
        st = (r.get_json(silent=True) or {}).get("status")
    v("G", st == "sent", "the phone's 'sent' reaches the status door: %s" % st)
    leak = [b for b in bodies if NUM[-7:] in b]
    v("H", bodies and not leak, "%d answers read, %d carry the number" % (len(bodies), len(leak)))
    print("FAILS %d" % fails)


if __name__ == "__main__":
    main()
