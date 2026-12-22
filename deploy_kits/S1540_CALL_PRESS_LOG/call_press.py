"""call_press.py -- S1540 (the parent, S754, 22-Dec-2026). Every press of a Call button, written down with its number.

WHY. His question of 22-Dec: three callers still wait, the staff say they called. A call that connected got its number from its recording; one that did not
connect was stored with no number and shown nowhere, and a press the portal refused left no trace at all. So nobody could say whether a button was pressed.
WHO WRITES. call_api.py (the one door to MyOperator, for every button of every page): each call asked, taken or refused. The portal: who pressed, and the
presses it refused itself. WHO READS. calls_fresh.py (the number of an unconnected call), calls_console.py (whose call; the waiting caller's own lines).
The store is the call list's own (call_rules.db, in the nightly state backup), table `press`. Nothing here ever stops a call: every fault is swallowed after one
line in the log. No number is printed."""
import datetime as _dt
import os
import re
import sqlite3
import sys

KIT = "S1540_CALL_PRESS_LOG"
STORE = os.environ.get("PORTAL_CALL_RULES_DB") or "/root/portal/call_rules.db"
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
FMT = "%Y-%m-%d %H:%M:%S"
KEEP_DAYS = 400
QUIET_MIN = 5            # a call asked of MyOperator with no word back after this long is said to be so
_SQL = ("CREATE TABLE IF NOT EXISTS press (ref TEXT PRIMARY KEY, phone TEXT NOT NULL, at TEXT NOT NULL, agent TEXT NOT NULL DEFAULT '', who TEXT NOT NULL DEFAULT '', "
        "ok INTEGER NOT NULL, why TEXT NOT NULL DEFAULT '')", "CREATE INDEX IF NOT EXISTS press_phone ON press(phone, at)")


def now():
    return _dt.datetime.now(IST).replace(tzinfo=None)


def _ph(p):
    d = re.sub(r"\D", "", str(p or ""))
    return d[-10:] if len(d) >= 10 else ""


def _warn(ex):
    print("S1540 press not written/read: %s" % type(ex).__name__, file=sys.stderr)


def init(at=None):
    """The table, and the minute the log began (ref START)."""
    con = sqlite3.connect(STORE, timeout=3)
    try:
        for q in _SQL:
            con.execute(q)
        con.execute("INSERT OR IGNORE INTO press (ref, phone, at, ok) VALUES ('START','',?,1)", ((at or now()).strftime(FMT),))
        con.commit()
    finally:
        con.close()


def put(ref, phone, agent="", who="", ok=True, why="", at=None):
    """One press. ref '' = a press that never reached MyOperator's door. True when written."""
    try:
        ph, at = _ph(phone), at or now()
        if not ph:
            return False
        ref = str(ref or "")[:80] or "NO-%s-%s" % (at.strftime("%Y%m%d%H%M%S%f"), ph[-4:])
        con = sqlite3.connect(STORE, timeout=2)
        try:
            con.execute("INSERT INTO press VALUES (?,?,?,?,?,?,?) ON CONFLICT(ref) DO UPDATE SET agent=CASE WHEN excluded.agent<>'' THEN excluded.agent ELSE agent END, "
                        "who=CASE WHEN excluded.who<>'' THEN excluded.who ELSE who END, why=CASE WHEN excluded.why<>'' THEN excluded.why ELSE why END",
                        (ref, ph, at.strftime(FMT), str(agent or "")[:60], str(who or "")[:40], 1 if ok else 0,
                         re.sub(r"\d{5,}", lambda m: "..." + m.group(0)[-4:], " ".join(str(why or "").split()))[:140]))
            con.execute("DELETE FROM press WHERE at<? AND ref<>'START'", ((at - _dt.timedelta(days=KEEP_DAYS)).strftime(FMT),))
            con.commit()
        finally:
            con.close()
        return True
    except Exception as ex:                                          # noqa: BLE001 -- the call itself goes on
        _warn(ex)
        return False


def _rows(sql, args=()):
    try:
        if not os.path.exists(STORE):
            return []
        con = sqlite3.connect("file:%s?mode=ro" % STORE, uri=True, timeout=1)
        try:
            return con.execute(sql, args).fetchall()
        finally:
            con.close()
    except sqlite3.OperationalError as ex:
        if "no such table" not in str(ex):
            _warn(ex)
        return []
    except Exception as ex:                                          # noqa: BLE001
        _warn(ex)
        return []


def refs():
    """{reference: (number, MyOperator's agent name)} of the calls asked of MyOperator."""
    return {r[0]: (r[1], r[2]) for r in _rows("SELECT ref, phone, agent FROM press WHERE ok=1 AND phone<>''")}


def since():
    r = _rows("SELECT at FROM press WHERE ref='START'")
    return r[0][0] if r else ""


def lines(phone, after, known=(), at=None):
    """What a waiting caller's own row says of the buttons since `after` (a datetime): the presses that became no call. [] = nothing to say;
    ['No Call button has been pressed for this number since then'] only when the log was already kept at that minute."""
    s = since()
    if not s or after is None:
        return []
    at = at or now()
    out, rows = [], _rows("SELECT ref, at, who, agent, ok, why FROM press WHERE phone=? AND at>=? ORDER BY at", (_ph(phone), after.strftime(FMT)))
    for ref, t, who, agent, ok, why in rows:
        h = ("%s/%s " % (t[8:10], t[5:7]) if t[:10] != at.strftime("%Y-%m-%d") else "") + t[11:16]
        w = (who or agent or "somebody").split()[0].title()
        if not ok:
            out.append("%s, %s pressed Call: it did not go out (%s)" % (h, w, why or "no reason given"))
        elif ref not in known and (at - _dt.datetime.strptime(t, FMT)).total_seconds() > QUIET_MIN * 60:
            out.append("%s, %s pressed Call: asked of MyOperator, no word came back" % (h, w))
    if not rows and after.strftime(FMT) >= s:
        out.append("No Call button has been pressed for this number since then")
    return out[-4:]


def backfill(console_db=None):
    """Once, at the install: the unconnected calls of the last weeks whose press the call list still remembers (`calling`: the last press of each number, to the
    second) get their number. A reference 'CC<second>-...' and a mark within 6 seconds after it, and only one such mark, or it is left alone."""
    console_db, n = console_db or os.environ.get("CC_CONSOLE_DB", "/root/wa/console.db"), 0
    marks = [(_dt.datetime.strptime(a, FMT).replace(tzinfo=IST).timestamp(), p, w) for p, w, a in _rows("SELECT phone, who, at FROM calling")]
    con = sqlite3.connect("file:%s?mode=ro" % console_db, uri=True, timeout=5)
    try:
        lost = [r[0] for r in con.execute("SELECT client_ref_id FROM calls WHERE COALESCE(phone10,'')='' AND direction='Out' AND COALESCE(join_key,'')='' AND client_ref_id LIKE 'CC%'")]
    finally:
        con.close()
    have = refs()
    for ref in lost:
        m = re.match(r"CC(\d{10})\b", ref)
        t = int(m.group(1)) if m else 0
        got = [x for x in marks if 0 <= x[0] - t <= 6]
        if t and ref not in have and len(got) == 1:
            n += put(ref, got[0][1], who=got[0][2], at=_dt.datetime.fromtimestamp(t, IST).replace(tzinfo=None))
    return len(lost), n


if __name__ == "__main__":
    init()
    if "backfill" in sys.argv[1:]:
        print("BACKFILL %d calls without a number, %d given back" % backfill())
    print("CALL_PRESS kept since %s" % since())
