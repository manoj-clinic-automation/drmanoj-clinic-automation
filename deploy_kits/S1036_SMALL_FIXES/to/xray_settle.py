#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xray_settle.py -- kit S1032_STUCK_SELF_SETTLE (the parent, session S584, 01-Dec-2026). NEW. D1196 (his words 08:33-08:37:
"a flow like clinic-doctor ... it finds, settles, and if some intervention is needed then that flow is triggered").

A STUCK X-RAY FILING IS LOOKED FOR IN DRIVE BEFORE ANY PERSON IS ASKED. "Stuck" is xray_match's own answer (filing_rows: planned,
re-planned once by records, still planned a day later -- A-D193: every X-ray question goes through xray_match). For each stuck
picture, at most once every RECHECK_HOURS, at most LIMIT a run, in this order:
  1. the copy in the patient's X-ray day folder (Clinic Records / X-ray / Mon YYYY / DD-Mon, records._xray_path): its planned
     name AND the picture's own md5 (Drive keeps it on a copy), not already some record's file, not claimed this run -- or, when
     the picture itself is gone, the ONE unrecorded file of that name -> filed through records.xray_done, exactly as the filing
     run reports it (one record_file, source xray_inbox, source_ref = the picture's own Drive id). Nobody is told.
  2. the picture itself (records.drive_meta): gone or in Drive's bin -> 'nowhere' (Shavez: make it again, step 4)
  3. still in X-ray inbox / X-ray test -> 'inbox' (the filing run is not running: the owner, and the health leg on the run)
  4. in X-ray check (its ID given) -> 'check' (the owner): the filing run is handed it on every run already (S752), so a re-try
     would add nothing (cold review)
  5. in X-ray inbox / _filed (or a day folder under it) with no copy -> 'filed_nocopy' (the owner)
  5b. (S1036) its X-ray day already has the SAME photo filed (the picture's md5 = a filed copy's md5) -> 'superseded': the stuck
     row leaves the plan (state 'gone', its verdict says why). Nobody is told. Only identical bytes: a second, different film of
     that day, or a picture that is gone, is never closed this way; nor a picture still in X-ray check / inbox / test (the plan reads those folders).
  6. anywhere else in Drive -> 'elsewhere' (the owner); Drive unreadable -> 'error' (the owner; looked at again next run);
     the picture gone but TWO or more unrecorded files of its name in the day folder -> 'ambiguous' (the owner; never Shavez,
     never a guess)
records shows the outcome on the item (only an outcome found since the picture's last re-plan); Shavez sees only 'nowhere'.
Each run writes xray_settle.state.json (last_ok_iso / last_fail_iso), watched by the health leg "x-ray stuck-filing check". Drive is only READ (records_drive.py, drive.readonly).
Writes: xray_settle (one row per picture), and through records.xray_done, xray_filing + record_file.
Nothing deleted. Stdout: counts only. No patient name, number or ID in this file (F-185).
CLI:  xray_settle.py --run     look and settle (cron # S1032_XRAY_SETTLE, every 30 minutes 07:00-22:30 IST)
      xray_settle.py --dry     look only: counts of what it would do; nothing written
"""
import datetime as dt
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

VERSION = "S1036 1"
DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
STATE = os.environ.get("XS_STATE", "/root/finance/xray_settle.state.json")
RECHECK_HOURS = 2
LIMIT = 25                                            # a run looks at no more than this (cron: every 30 minutes)
FOLDER = "application/vnd.google-apps.folder"


def _R():
    import records                                       # noqa: PLC0415
    return records


def _xm():
    import xray_match                                    # noqa: PLC0415
    return xray_match


def ensure(con):
    con.execute(_R().S1032_DDL)
    con.commit()


class Drive(object):
    """The run's Drive reads, each folder read once."""

    def __init__(self, R):
        self.R, self.sub, self.files = R, {}, {}

    def folders(self, fid):
        if fid not in self.sub:
            fl, why = self.R.drive_folders(fid)
            if fl is None:
                raise IOError(why or "Drive helper failed")
            self.sub[fid] = fl
        return self.sub[fid]

    def listing(self, fid):
        if fid not in self.files:
            fl, why = self.R.drive_list(fid)
            if fl is None:
                raise IOError(why or "Drive helper failed")
            self.files[fid] = fl
        return self.files[fid]

    def path(self, root, names):
        """Every folder id at the end of `names` under `root` (Apps Script's folder-by-name may have made two)."""
        at = [root]
        for nm in names:
            at = [f["id"] for fid in at for f in self.folders(fid) if f.get("name") == nm and f.get("id")]
            if not at:
                return []
        return at


def find_copy(con, d, row, known, meta):
    """(the copy's Drive id or '', how many unrecorded files carry the planned name) in the X-ray day folder: the planned name and
    the picture's md5 (meta None: the picture is gone -- then only the ONE unrecorded file of that name). Raises IOError when Drive
    cannot be read."""
    R = d.R
    root = R.setting(con, "root_id")
    name = str(row.get("new_name") or "")
    if not root or not name:
        return "", 0
    cands = []
    for fid in d.path(root, R._xray_path(row["day"])):
        cands.extend(f for f in d.listing(fid) if f.get("name") == name and f.get("id") and f["id"] not in known)
    if meta is None:
        return (cands[0]["id"] if len(cands) == 1 else ""), len(cands)
    want = str(meta.get("md5Checksum") or "")
    if not want:
        return "", len(cands)                            # no checksum to prove it: never filed on a name alone
    hit = [f for f in cands if str(f.get("md5Checksum") or "") == want]
    return (hit[0]["id"] if hit else ""), len(cands)


def where(con, d, sid, cache, m):
    """(outcome, detail) from the picture's own place in Drive (m = its meta; None = gone)."""
    R = d.R
    if m is None:
        return "nowhere", "not in Drive"
    if m.get("trashed"):
        return "nowhere", "in Drive's bin"
    parents = set(m.get("parents") or [])
    ids = {k: R.setting(con, k) for k in ("xray_inbox_id", "xray_test_id", "xray_check_id")}
    if parents & {ids["xray_inbox_id"], ids["xray_test_id"]} - {""}:
        return "inbox", "still in the X-ray inbox"
    if ids["xray_check_id"] and ids["xray_check_id"] in parents:
        return "check", "parked in X-ray check with its ID; handed to the filing run every run, still not filed"
    if "filed" not in cache:
        fset = set()
        for box in (ids["xray_inbox_id"], ids["xray_test_id"]):
            if not box:
                continue
            for f in d.folders(box):
                if f.get("name") == "_filed" and f.get("id"):
                    fset.add(f["id"])
                    fset.update(g["id"] for g in d.folders(f["id"]) if g.get("id"))
        cache["filed"] = fset
    if parents & cache["filed"]:
        return "filed_nocopy", "in _filed, no copy in the day folder"
    return "elsewhere", "in another Drive folder"


def superseded(con, d, row, meta, cache, now):
    """S1036: why this stuck row is no longer needed ('' it still is): the picture exists, is not parked in X-ray check, and its
    X-ray day (xray_match) already has a filed photo with the SAME md5 (identical bytes: the same film). Raises IOError on Drive."""
    if meta is None or meta.get("trashed"):
        return ""                                        # cold review: a gone picture is never closed on a guess
    par = set(meta.get("parents") or [])
    if par & {d.R.setting(con, k) for k in ("xray_check_id", "xray_inbox_id", "xray_test_id")} - {""}:
        return ""                                        # reviews: a picture the plan still lists (check / inbox / test) is left to it
    xm = _xm()
    if "match" not in cache:
        cache["match"] = xm.compute(con, now)
    pids = cache["match"].filed.get((row.get("day"), str(row.get("clinic_id") or ""))) or []
    if not pids:
        return ""
    files = con.execute("SELECT id, drive_id, added_at FROM record_file WHERE id IN (%s)" % ",".join("?" * len(pids)),
                        [int(p) for p in pids]).fetchall()
    want = str(meta.get("md5Checksum") or "")
    if not want:
        return ""
    for f in files:
        if not f[1]:
            continue
        fm, why = d.R.drive_meta(str(f[1]))
        if fm is None:
            if "404" in str(why or ""):
                continue
            raise IOError(why or "Drive helper failed")
        if str(fm.get("md5Checksum") or "") == want:
            return "the same photo is already filed for its X-ray day"
    return ""


def meta_of(R, sid):
    """The picture's meta, or None when Drive says it is not there; raises IOError when Drive cannot be read."""
    m, why = R.drive_meta(sid)
    if m is None:
        if "404" in str(why or ""):
            return None
        raise IOError(why or "Drive helper failed")
    return m


def run(con, dry=False, now=None, limit=LIMIT):
    """One pass. Returns {outcome: count} for the pictures looked at."""
    R, xm = _R(), _xm()
    R.xray_ensure(con)
    if not dry:
        ensure(con)
    now = now or R._stamp()
    _f, _i, stuck = xm.filing_rows(con, now)
    rp = xm.replan_rows(con)
    have = {}
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='xray_settle'").fetchone():
        have = {str(r[0]): (str(r[1] or ""), str(r[2] or "")) for r in
                con.execute("SELECT src_id, outcome, checked_at FROM xray_settle")}
    cut = (dt.datetime.fromisoformat(now) - dt.timedelta(hours=RECHECK_HOURS)).strftime("%Y-%m-%d %H:%M:%S")
    known = {str(r[0]) for r in con.execute("SELECT drive_id FROM record_file WHERE kind='xray' AND drive_id<>''")}
    d, cache, counts, n = Drive(R), {}, {}, 0
    for x in stuck:
        sid = x["src_id"]
        prev = have.get(sid, ("", ""))
        if prev[1] and prev[1] >= str(rp.get(sid) or "") and prev[1] > cut and prev[0] not in ("", "error"):
            continue                                     # looked at lately in this stuck spell: again after RECHECK_HOURS
        if n >= limit:
            break
        r = con.execute("SELECT * FROM xray_filing WHERE src_id=?", (sid,)).fetchone()
        row = dict(r) if r is not None else None         # records' connections are sqlite3.Row
        if not row or row.get("state") != "planned":
            continue
        n += 1
        try:
            meta = meta_of(R, sid)
            copy, many = find_copy(con, d, row, known, meta)
            if copy:
                known.add(copy)                          # cold review: one copy serves one picture
                outcome, detail = "filed", "copy found in the day folder"
                if not dry:
                    done = R.xray_done(con, [{"id": sid, "action": "file", "dest_id": copy, "name": row.get("new_name") or ""}])
                    if not done:
                        outcome, detail = "error", "the filing report was not taken"
            else:
                sup = superseded(con, d, row, meta, cache, now)        # S1036
                if sup:
                    outcome, detail = "superseded", sup
                    if not dry:
                        con.execute("UPDATE xray_filing SET state='gone', verdict=COALESCE(verdict, '') || ? WHERE src_id=? AND state='planned'",
                                    (" · S1036: " + sup, sid))
                        con.commit()
                elif meta is None and many > 1:
                    outcome, detail = "ambiguous", "the photo is gone; %d files of its name in the day folder" % many
                else:
                    outcome, detail = where(con, d, sid, cache, meta)
        except Exception as ex:                          # noqa: BLE001 -- Drive could not be read: the owner, and the next run
            outcome, detail = "error", type(ex).__name__
        counts[outcome] = counts.get(outcome, 0) + 1
        if not dry:
            con.execute("INSERT INTO xray_settle(src_id, outcome, detail, checked_at) VALUES (?,?,?,?) "
                        "ON CONFLICT(src_id) DO UPDATE SET outcome=excluded.outcome, detail=excluded.detail, "
                        "checked_at=excluded.checked_at", (sid, outcome, detail[:120], now))
            con.commit()
    counts["_stuck"] = len(stuck)
    counts["_looked"] = n
    return counts


def write_state(ok, now, counts=None, path=None):
    path = path or STATE
    try:
        st = json.load(open(path))
    except Exception:                                    # noqa: BLE001
        st = {}
    st["version"] = VERSION
    st["last_ok_iso" if ok else "last_fail_iso"] = now.replace(" ", "T")
    if counts is not None:
        st["last_counts"] = counts
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(st, fh)
    os.replace(tmp, path)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv not in (["--run"], ["--dry"]):
        print("usage: xray_settle.py --run | --dry")
        return 2
    dry = argv == ["--dry"]
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    now = _R()._stamp()
    try:
        c = run(con, dry=dry, now=now)
    except Exception as ex:                              # noqa: BLE001
        print("%s S1032 xray_settle: FAILED %s" % (now, type(ex).__name__))
        if not dry:
            write_state(False, now)
        return 1
    words = " . ".join("%s %d" % (k, v) for k, v in sorted(c.items()))
    if c.get("_looked") and c.get("error", 0) == c["_looked"]:   # second look: Drive not read at all -- a FAILED run (health leg)
        print("%s S1032 xray_settle%s: FAILED every look (Drive, or the filing report) (%s)" % (now, " (dry)" if dry else "", words))
        if not dry:
            write_state(False, now, c)
        return 1
    print("%s S1032 xray_settle%s: %s" % (now, " (dry)" if dry else "", words))
    if not dry:
        write_state(True, now, c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
