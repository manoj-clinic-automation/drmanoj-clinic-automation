"""calls_fresh.py -- S1394_CALLS_AT_ONCE (the parent, S717, 15-Dec-2026; his 20:33: Shavez called a missed caller back, they spoke, and the
portal went on showing the call as missed for five minutes and more).

CAUSE. The Call Console, the staff console, Shavez's home and the callback clock read /root/wa/console.db. Its builder takes about a minute and a
half, runs every ten minutes, and between those at most six times an hour (console_kick.py), never in the minutes :X7-:X0. The call itself is in
/root/wa/calls.db (table call_log_raw, S949: the webhook writes it as the call ends) at once.

THIS FILE. overlay(conn): on a READ-ONLY console.db connection, the calls written since the last reading are laid over the table `calls` for that
connection alone (a TEMP view of the same name, kept in memory). Every reader's own SQL then sees them, with no change to it. At the next
reading the builder has the same calls and the overlay finds nothing to add: one call is never two.
  . a call the reading already holds is left alone -- the builder's own four keys say 'the same call' (uuid, recording, session, number + end);
    only when it was read as NOT answered and the record now says answered does the newer record stand in its place, under the same id;
  . direction / answered / the number: the builder's own rules (portal_console.derive_direction, derive_answered, norm_phone10), `probe` left out.
    The two copies are compared by the walk;
  . nothing is written to either file; any fault, a missing calls.db or the switch /root/finance/_off/S1394_OFF = the connection as it was.
is_live(conn): True when the record of calls was read for this connection (so the page may say 'now').
Standard library only. Prints no number."""
import datetime as _dt
import os
import sqlite3
import sys

KIT = "S1394_CALLS_AT_ONCE"
CALLS_DB = os.environ.get("CALLS_FRESH_DB", "/root/wa/calls.db")
OFF = os.environ.get("CALLS_FRESH_OFF", "/root/finance/_off/S1394_OFF")
BACK_MIN = 20            # the builder stamps built_at at its END, a minute and a half after it read the sheet; the keys drop what it has
COLS = ("client_ref_id", "ref_id", "session_id", "category", "status", "total_duration", "customer_result", "customer_talk_duration",
        "customer_ring_duration", "recording_filename", "ended_at_ist", "captured_at_ist", "source_event", "phone10")


def _s(v):
    return "" if v is None else str(v).strip()


def direction(category):
    return {"incoming": "In", "obd": "Out", "oneway": "Out"}.get(_s(category).lower(), "?")


def answered(status):
    return {"bridged": 1, "missed": 0}.get(_s(status).lower())


def phone(s):
    d = "".join(ch for ch in _s(s) if ch.isdigit())
    return d[-10:] if len(d) >= 10 else ""


def keys(d):
    """The builder's fold_keys: what says 'the same call'."""
    out = [(n, _s(d.get(c))) for n, c in (("ref", "ref_id"), ("rec", "recording_filename"), ("ses", "session_id")) if _s(d.get(c))]
    who, end = phone(d.get("phone10")) or _s(d.get("client_ref_id")), _s(d.get("ended_at_ist"))
    if who and end:
        out.append(("end", "%s|%s|%s" % (who, _s(d.get("category")).lower(), end)))
    if _s(d.get("client_ref_id")):
        out.append(("key", _s(d.get("client_ref_id"))))
    return out


def _read(since):
    """The records written at or after `since` ('YYYY-mm-ddTHH:MM:SS'), oldest first."""
    con = sqlite3.connect("file:%s?mode=ro" % CALLS_DB, uri=True, timeout=1)
    try:
        return [dict(zip(COLS, r)) for r in con.execute(
            "SELECT %s FROM call_log_raw WHERE substr(written_at,1,19)>=? AND COALESCE(ended_at_ist,'')<>'' ORDER BY ended_at_ist" % ", ".join(COLS),
            (since,)).fetchall()]
    finally:
        con.close()


def overlay(conn):
    """Lay the newest calls over `calls` on this connection. Returns the same connection, always."""
    if conn is None:
        return conn
    try:
        if os.path.exists(OFF) or not os.path.exists(CALLS_DB):
            return conn
        r = conn.execute("SELECT v FROM main.meta WHERE k='built_at'").fetchone()
        if not r or not r[0]:
            return conn
        built = _dt.datetime.strptime(str(r[0]).replace(" ", "T")[:19], "%Y-%m-%dT%H:%M:%S")
        recs = _read((built - _dt.timedelta(minutes=BACK_MIN)).strftime("%Y-%m-%dT%H:%M:%S"))
        conn.execute("PRAGMA temp_store=MEMORY")                     # numbers never reach a temp file
        have, rows, hide, nid = {}, [], [], 0
        cols = [x[1] for x in conn.execute("PRAGMA main.table_info(calls)").fetchall()]
        if recs:
            day = min(_s(d["ended_at_ist"])[:10] for d in recs)
            pick = ("id", "answered", "join_key", "client_ref_id", "ref_id", "session_id", "recording_filename", "category", "ended_at_ist", "phone10")
            for m in conn.execute("SELECT %s FROM main.calls WHERE substr(ended_at_ist,1,10)>=?" % ", ".join(pick), (day,)).fetchall():
                m = dict(zip(pick, tuple(m)))
                for k in keys(m):
                    have.setdefault(k, m)
            nid = conn.execute("SELECT COALESCE(MAX(id),0) FROM main.calls").fetchone()[0]
        for d in recs:
            if _s(d["status"]).lower() == "probe":
                continue
            a = answered(d["status"])
            ks = keys(d)
            old = next((have[k] for k in ks if k in have), None)
            if old is not None and not (a == 1 and old["answered"] != 1):
                continue
            row = {c: d[c] for c in COLS}
            row.update(direction=direction(d["category"]), answered=a, phone10=phone(d["phone10"]))
            if old is not None:
                if old["id"] in hide or old.get("_new"):
                    continue
                hide.append(old["id"])
                row.update(id=old["id"], join_key=old["join_key"])
            else:
                nid += 1
                row.update(id=nid, join_key=None)
            rows.append(row)
            for k in ks:
                have[k] = dict(row, _new=1)
        if rows:
            conn.execute("CREATE TEMP TABLE s1394_new AS SELECT * FROM main.calls WHERE 0")
            conn.executemany("INSERT INTO temp.s1394_new (%s) VALUES (%s)" % (", ".join(cols), ", ".join("?" * len(cols))),
                             [[row.get(c) for c in cols] for row in rows])
            conn.execute("CREATE TEMP VIEW calls AS SELECT %s FROM main.calls%s UNION ALL SELECT %s FROM temp.s1394_new" % (
                ", ".join(cols), (" WHERE id NOT IN (%s)" % ",".join(str(int(i)) for i in hide)) if hide else "", ", ".join(cols)))
        conn.execute("CREATE TEMP TABLE s1394_live (n INTEGER)")
        conn.execute("INSERT INTO temp.s1394_live VALUES (?)", (len(rows),))
        conn.commit()
    except Exception as ex:                                          # noqa: BLE001 -- the reading alone, as before this kit
        print("S1394 fresh calls not read: %s" % type(ex).__name__, file=sys.stderr)
        for q in ("DROP VIEW IF EXISTS temp.calls", "DROP TABLE IF EXISTS temp.s1394_live"):
            try:
                conn.execute(q)
            except Exception:                                        # noqa: BLE001
                pass
    return conn


def is_live(conn):
    try:
        return conn.execute("SELECT COUNT(*) FROM temp.s1394_live").fetchone()[0] > 0
    except Exception:                                                # noqa: BLE001
        return False


def wrap(opener):
    """The console's own connection opener, its connections with the newest calls laid over."""
    def opened(*a, **k):
        return overlay(opener(*a, **k))
    opened.s1394 = True
    return opened if callable(opener) and not getattr(opener, "s1394", False) else opener
