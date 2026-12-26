#!/usr/bin/env python3
"""stk_env.py -- S1651_ENVELOPES_AND_WINDOWS (Scan App S786, 26-Dec-2026). C9 and C12 of S780_STATIONERY_REVIEW: the X-ray
envelopes counted right. Mounted LAST, from stk_sets.mount (one guarded line); if it cannot load, everything runs as before.
It re-binds two functions by name:

  C9   stationery.s1214_xrays -- the X-ray slips (state ok) since a moment, one envelope per slip:
         * each study's size is its NEWEST xf_study row (the parent's xray_film reads it so); the old reader took every size the
           study ever had, so a study moved from 11x14 to 8x10 still counted large;
         * a slip whose studies have no size is counted SMALL (and the number said), never dropped;
         * a Free X-ray (no slip: the desk's answer 'free', or Check karein's 'free X-ray') is one small envelope;
         * the count day: a count's own moment (stationery_count.ts) cuts the day by slip.logged_at -- the X-rays after the count on
           its day are counted, those before are not. A plain day (the old call) cuts at the end of that day, as before.
       Returns {'11x14': n, '8x10': n, '': 0, 'unsized': n, 'free': n}; 'unsized' and 'free' are inside '8x10'.
  C12  stk_history._facts -- an envelope's 'In stock now' is the page's own figure, 'less N X-rays since dd-mm'.

The parent's finance.db is read only (slip, slip_item, xf_study, xray_noslip_answer, record_check, xray_filing): ids, days and
times only, never a name or a number of a patient. No number in this file."""
import datetime
import sqlite3
import sys

VERSION = "S1651"
MOUNTED = False
ST = None
_OLD = {}
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
WORDS = {"less": "less %d X-ray%s since %s", "unsized": "%d without a film size, counted small", "free": "%d free X-ray%s"}


def _cut(x, end=False):
    """(day, 'YYYY-MM-DD HH:MM:SS') of a moment: an epoch (a count's ts) or a day. A plain day is its end (the old rule)."""
    if x is None or x == "":
        return None
    if isinstance(x, (int, float)):
        t = datetime.datetime.fromtimestamp(float(x), IST)
        return t.date().isoformat(), t.strftime("%Y-%m-%d %H:%M:%S")
    d = str(x).strip()[:10]
    return d, d + " 23:59:59"


def _has(c, t):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def _inside(day, when, a, b):
    """day/when after the moment a and up to the moment b (either may be None)."""
    w = when or (day + " 23:59:59")
    if a is not None and not (day > a[0] or (day == a[0] and w > a[1])):
        return False
    if b is not None and not (day < b[0] or (day == b[0] and w <= b[1])):
        return False
    return True


def s1214_xrays(after, upto=None, cut=None, cut_to=None):
    """C9 -- one envelope per X-ray slip after `after` (a day or a count's ts), up to `upto`; `cut`/`cut_to` (the counts' own ts)
    win over the days when given."""
    a = _cut(cut) if cut not in (None, "") else _cut(after)
    b = (_cut(cut_to) if cut_to not in (None, "") else _cut(upto)) if (upto is not None or cut_to is not None) else None
    out = {"11x14": 0, "8x10": 0, "": 0, "unsized": 0, "free": 0}
    c = ST._s1214_fin()
    if c is None:
        return None
    try:
        size = {}
        for sid, sz in c.execute("SELECT s.service_id, s.size FROM xf_study s WHERE s.id = (SELECT MAX(q.id) FROM xf_study q "
                                 "WHERE q.service_id = s.service_id)"):
            size[sid] = (sz or "").strip()
        lo = a[0] if a else "0000-00-00"
        hi = b[0] if b else "9999-12-31"
        per = {}
        for slip_id, day, when, sid in c.execute(
                "SELECT s.id, s.day, s.logged_at, i.service_id FROM slip_item i JOIN slip s ON s.id=i.slip_id WHERE i.kind='xray' "
                "AND s.state='ok' AND s.day>=? AND s.day<=?", (lo, hi)):
            if _inside(day, when, a, b):
                per.setdefault(slip_id, []).append(size.get(sid, ""))
        for zs in per.values():
            if "11x14" in zs:
                out["11x14"] += 1
            else:
                out["8x10"] += 1
                if not all(z == "8x10" for z in zs):
                    out["unsized"] += 1
        free = {}
        if _has(c, "xray_noslip_answer"):
            q = "SELECT a.clinic_id, a.day, MIN(f.file_time) FROM xray_noslip_answer a LEFT JOIN xray_filing f ON f.clinic_id=a.clinic_id " \
                "AND f.day=a.day AND a.clinic_id<>'' WHERE a.kind='photo' AND a.act='free' AND a.day>=? AND a.day<=? GROUP BY a.clinic_id, a.day" \
                if _has(c, "xray_filing") else \
                "SELECT clinic_id, day, '' FROM xray_noslip_answer WHERE kind='photo' AND act='free' AND day>=? AND day<=?"
            for cid, day, when in c.execute(q, (lo, hi)):
                free[(cid or "", day)] = when or ""
        if _has(c, "record_check") and _has(c, "xray_filing"):
            for cid, day, src, when in c.execute(
                    "SELECT f.clinic_id, f.day, f.src_id, f.file_time FROM record_check k JOIN xray_filing f ON k.key='pg:' || f.src_id "
                    "WHERE k.answer='explained' AND k.note LIKE 'free X-ray%' AND f.day>=? AND f.day<=?", (lo, hi)):
                key = ((cid or "").strip() or "src:" + str(src), day)
                if key not in free or (when and (not free[key] or when < free[key])):
                    free[key] = when or ""
        for (cid, day), when in free.items():
            ok = _inside(day, when, a, b) if when else (_inside(day, None, a, b) and (a is None or day > a[0]))
            if ok:
                out["8x10"] += 1
                out["free"] += 1
    except sqlite3.Error:
        return None
    finally:
        c.close()
    return out


# ---------------------------------------------------------------------------------------------- C12: the history's 'In stock now'
def _env_src(db, iid):
    try:
        r = db.execute("SELECT src FROM stk_meta WHERE item_id=?", (iid,)).fetchone()
    except sqlite3.Error:
        return None
    s = r[0] if r else None
    return s if s in ST.ENV_SRC_S1214 else None


def _facts(db, it, kind, src, size, ev, lab, w):
    f = _OLD["_facts"](db, it, kind, src, size, ev, lab, w)
    try:
        s = src if src in ST.ENV_SRC_S1214 else _env_src(db, it["id"])
        if not s or kind != "counted":
            return f
        row = next((r for r in (ST.s1214_model(db).get("cnt") or []) if r["id"] == it["id"]), None)
        if row is None or row.get("now") is None:
            return f
        sz = ST.ENV_SRC_S1214[s][0]
        sub = []
        exp = row.get("exp") or {}
        if exp.get("n") is not None:
            sub.append(WORDS["less"] % (exp["n"], "" if exp["n"] == 1 else "s", exp.get("since", "")))
            last = db.execute("SELECT ts FROM stationery_count WHERE item_id=? ORDER BY ts DESC, id DESC LIMIT 1", (it["id"],)).fetchone()
            xs = ST.s1214_xrays(last[0] if last else None) if last else None
            if xs is not None and sz == "8x10":
                if xs.get("unsized"):
                    sub.append(WORDS["unsized"] % xs["unsized"])
                if xs.get("free"):
                    sub.append(WORDS["free"] % (xs["free"], "" if xs["free"] == 1 else "s"))
        for k, x in enumerate(f):
            if x.get("k") == w.get("f_now"):
                f[k] = {"k": x["k"], "v": "%s %s" % (ST._s1214_n(row["now"]), it.get("unit") or ""), "s": " · ".join(sub)}
                break
    except Exception as ex:                                          # noqa: BLE001 -- the history as before
        print("stk_env S1651: history 'In stock now' left as it was (%r)" % ex, file=sys.stderr)
    return f


# ---------------------------------------------------------------------------------------------- the mount
def bind(st):
    global ST
    if _OLD:
        return
    ST = st
    _OLD["s1214_xrays"] = st.s1214_xrays
    st.s1214_xrays = s1214_xrays
    try:
        import stk_history as H                                       # noqa: PLC0415
        if getattr(H, "_facts", None) is not None and not getattr(H._facts, "_s1651", False):
            _OLD["_facts"] = H._facts
            _facts._s1651 = True
            H._facts = _facts
    except Exception as ex:                                          # noqa: BLE001
        print("stk_env S1651: the history is not re-bound (%r)" % ex, file=sys.stderr)


def mount(st, ar):
    global MOUNTED
    if MOUNTED:
        return VERSION
    bind(st)
    MOUNTED = True
    return VERSION


if __name__ == "__main__":
    print(__doc__)
    sys.exit(2)
