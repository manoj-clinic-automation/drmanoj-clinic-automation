#!/usr/bin/env python3
# s1027_tool.py -- kit S1027_ORDER_CROSSCHECK's data step, run by the installer / undo from inside <finance dir> (counts only).
#   set   <db>   the settings S1027 needs (sysorder.push_to + darpan, ready_at 09:30, remind_at 13:00, road_on 1, ortho_card 0); the values
#                found are kept in sysorder.s1027_was for the undo; audited in order_sysorder_act. Prints one line.
#   unset <db>   undo: refused while today's OK is in (order_day_road = darpan); else every value S1027 set and nobody changed since goes back;
#                road_on / ortho_card / s1027_was out; audited.
#   shape <db>   on a COPY: today's mode, the list (medicines · dealers), the decisions open, a Marg sheet of today -- counts only.
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.getcwd())                               # the LIVE finance folder (the caller cds there), never the kit's copies
import order_road as R                                        # noqa: E402
import order_today as OT                                      # noqa: E402

SETS = (("sysorder.ready_at", "09:30"), ("sysorder.remind_at", "13:00"))


def _con(p):
    c = sqlite3.connect(p, timeout=30)
    c.row_factory = sqlite3.Row
    return c


def _get(c, k):
    r = c.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone()
    return None if r is None else r[0]


def _put(c, k, v, note):
    c.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v, note))


def _act(c, action, note):
    c.execute("INSERT INTO order_sysorder_act (day, supplier_norm, action, who, at, note) VALUES (?,?,?,?,?,?)",
              (dt.date.today().isoformat(), "", action, "S1027", dt.datetime.now().replace(microsecond=0).isoformat(), note))


def main(a):
    cmd, db = a[0], a[1]
    c = _con(db)
    OT.ensure(c)
    R.ensure(c)
    if cmd == "set":
        if _get(c, "sysorder.s1027_was") is not None:
            print("S1027 settings there: push_to %s · ready %s · remind %s · road_on %s · ortho_card %s" % (
                OT.setting(c, "sysorder.push_to"), OT.setting(c, "sysorder.ready_at"), OT.setting(c, "sysorder.remind_at"),
                R.setting(c, "sysorder.road_on"), R.setting(c, "sysorder.ortho_card")))
            return
        was = {k: _get(c, k) for k in ("sysorder.push_to", "sysorder.ready_at", "sysorder.remind_at")}
        to = [x.strip() for x in OT.setting(c, "sysorder.push_to").split(",") if x.strip()]
        for d in [x.strip() for x in OT.setting(c, "sysorder.darpan_logins").split(",") if x.strip()]:
            if d.lower() not in [x.lower() for x in to]:
                to.append(d)
        put = {"sysorder.push_to": ",".join(to)}
        put.update(dict(SETS))
        for k, v in put.items():
            _put(c, k, v, "S1027: set by the kit (was %r)" % (was.get(k),))
        _put(c, "sysorder.s1027_was", json.dumps(dict(was=was, put=put)), "S1027: the values found at the install, for its undo")
        _act(c, "s1027_install", json.dumps(dict(was=was, put=put)))
        c.commit()
        print("S1027 settings set: push_to %s · ready %s · remind %s · road_on %s · ortho_card %s" % (
            put["sysorder.push_to"], put["sysorder.ready_at"], put["sysorder.remind_at"], R.setting(c, "sysorder.road_on"),
            R.setting(c, "sysorder.ortho_card")))
    elif cmd == "unset":
        if R.road_of(c, dt.date.today().isoformat()) == "darpan":
            print("S1027 unset refused: today's OK is in -- take it back on the Purchase orders page first, or undo tomorrow")
            return
        raw = _get(c, "sysorder.s1027_was")
        back, kept = 0, 0
        if raw:
            j = json.loads(raw)
            for k, v in (j.get("put") or {}).items():
                if _get(c, k) == v:
                    old = (j.get("was") or {}).get(k)
                    if old is None:
                        c.execute("DELETE FROM setting WHERE key=?", (k,))
                    else:
                        _put(c, k, old, "S1027 undo: back to the value found at its install")
                    back += 1
                else:
                    kept += 1
        n = c.execute("DELETE FROM setting WHERE key IN ('sysorder.road_on','sysorder.ortho_card','sysorder.s1027_was')").rowcount
        _act(c, "s1027_undo", json.dumps(dict(back=back, kept=kept, out=n)))
        c.commit()
        print("S1027 unset: %d setting(s) back, %d changed since (left), %d out" % (back, kept, n))
    elif cmd == "shape":
        os.environ.setdefault("ORDER_PUSH_NONE", "1")
        m = R.mode(c)
        p = OT.payload(c, "owner", "", light=True)
        d = R.today().isoformat()
        pend = R.pending(c)[0] if m else 0
        print("S1027 shape %s: mode %s · list %d medicines %d dealers · decisions %d · Marg sheet today %s · road %s" % (
            d, m or "none (as before)", int(p.get("n_lines") or 0), int(p.get("n_suppliers") or 0), pend, "yes" if R.sheet_today(c, d) else "no",
            R.road_of(c, d) or "-"))
    else:
        raise SystemExit("usage: s1027_tool.py set|unset|shape <db>")
    c.close()


if __name__ == "__main__":
    main(sys.argv[1:])
