"""shape_s1096 -- kit S1096_AFTERNOON_CHECK. The last 45 real days read by the FROM and the TO code, from the database READ-ONLY,
counts and keys only (no names, no IDs): the evening check's answer (check(): missing count, shape keys, refunds count, error) must
be the same on every day whose current export is an evening one; the 21:45 alert's reading must be the same on every day, save a day
whose only consultation report came in the afternoon (then the TO names it -- counted, never a fail).
Usage: shape_s1096.py <from fin> <from portal> <to fin> <to portal> <db>"""
import datetime as dt
import importlib
import os
import sqlite3
import sys

ff, fp, tf, tp, db = [os.path.abspath(x) for x in sys.argv[1:6]]
db_uri = "file:%s?mode=ro" % db


def load(fin, por):
    for m in ("evening_check", "docterz_missing_alert"):
        sys.modules.pop(m, None)
    sys.path[:0] = [fin, por]
    os.chdir(fin)
    ev = importlib.import_module("evening_check")
    al = importlib.import_module("docterz_missing_alert")
    del sys.path[:2]
    return ev, al


def read(fin, por):
    ev, al = load(fin, por)
    con = sqlite3.connect(db_uri, uri=True)
    con.row_factory = sqlite3.Row
    out = {}
    t = ev.now_ist().date()
    for i in range(1, 46):
        d = t - dt.timedelta(days=i)
        iso = d.isoformat()
        try:
            c = ev.check(con, iso)
            e = ev.current_export(con, iso)
            evening = bool(e) and str(e.get("taken_at") or "")[:10] == iso and str(e.get("taken_at") or "")[11:16] >= "17:00"
            a = None if c is None else [len(c["rows"]), sorted("%s:%s" % (x["shape"], x["kind"]) for x in c.get("shapes") or []),
                                        len(c.get("refunds") or []), c["err"][:40]]
        except Exception as ex:                           # noqa: BLE001
            a, evening = ["ERR " + type(ex).__name__], True
        try:
            st = al.read_day(db, d)
            b = [sorted(al.judge(st)[0]), bool(st.get("cons_noon"))]
        except Exception as ex:                           # noqa: BLE001
            b = ["ERR " + type(ex).__name__, False]
        out[iso] = (a, evening, b)
    con.close()
    return out


A = read(ff, fp)
B = read(tf, tp)
ev_days = [d for d in A if A[d][1] and A[d][0] is not None]
ev_diff = [d for d in ev_days if A[d][0] != (B.get(d) or [None])[0]]
al_diff = [d for d in A if A[d][2] != B[d][2]]
al_noon = [d for d in al_diff if B[d][2][1] and not str(B[d][2][0]).startswith("ERR")]
al_bad = [d for d in al_diff if d not in al_noon]
err = [d for d in B if str((B[d][0] or [""])[0]).startswith("ERR") or str(B[d][2][0]).startswith("ERR")]
ok = ev_days and not ev_diff and not al_bad and not err
print("SHAPE1096 %s evening days %d same %d differ %d . alert days %d same %d afternoon-only named %d other differ %d . errors %d"
      % ("PASS" if ok else "FAIL", len(ev_days), len(ev_days) - len(ev_diff), len(ev_diff), len(A), len(A) - len(al_diff),
         len(al_noon), len(al_bad), len(err)))
