# S1036 edits to xray_settle.py (its own file, S1032): exact anchors, each once.
EDITS = [
('''  6. anywhere else in Drive -> 'elsewhere' (the owner); Drive unreadable -> 'error' (the owner; looked at again next run);''',
 '''  5b. (S1036) its X-ray day already has the SAME photo filed (the picture's md5 = a filed copy's md5) -> 'superseded': the stuck
     row leaves the plan (state 'gone', its verdict says why). Nobody is told. Only identical bytes: a second, different film of
     that day, or a picture that is gone, is never closed this way; nor a picture still in X-ray check / inbox / test (the plan reads those folders).
  6. anywhere else in Drive -> 'elsewhere' (the owner); Drive unreadable -> 'error' (the owner; looked at again next run);'''),
('''VERSION = "S1032 1"''', '''VERSION = "S1036 1"'''),
('''def meta_of(R, sid):''', '''def superseded(con, d, row, meta, cache, now):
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


def meta_of(R, sid):'''),
('''            elif meta is None and many > 1:
                outcome, detail = "ambiguous", "the photo is gone; %d files of its name in the day folder" % many
            else:
                outcome, detail = where(con, d, sid, cache, meta)''',
 '''            else:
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
                    outcome, detail = where(con, d, sid, cache, meta)'''),
]
