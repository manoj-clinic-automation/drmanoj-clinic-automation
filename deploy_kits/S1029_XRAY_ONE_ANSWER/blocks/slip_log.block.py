

# ================================================================ S1029 (S582, 01-Dec-2026; his "do 4 and 5 first" 06:47 -- the X-ray work completed):
# ONE ANSWER FOR AN X-RAY WITH NO PHOTO. "X-ray nahi hua" on Report baaki already answers the same item in Check karein (_record_answer ->
# record_check). The other way round was missing: "X-ray nahi hua" given on Check karein (Shavez, a doctor) left the row on reception's
# Report baaki. Now Report baaki's list and its count leave out an X-ray whose Check karein answer is "X-ray nahi hua" (record_check, key
# 'xm:<day>:<id>') -- the rule the 3 pm / 6 pm push and Aaj ka kaam (alisha.xray_photo) already use. THE SAFETY NET (second look): for 2 days
# such an X-ray still shows on Report baaki's X-ray tab in its own closed section, "Check karein par 'X-ray nahi hua' likha", with who wrote it
# and when, and reception's two buttons: "Photo daal di" (the photo is there after all -- the item opens again everywhere) or "X-ray nahi hua"
# (agreed -- gone). Nothing is written by this block. A fault: the list as it was.
S1029_KEEP_DAYS = 2


def _s1029_split(con):
    """(open rows, rows answered 'not_done' on Check karein within S1029_KEEP_DAYS) from the rows before this block."""
    rows = _s1029_xray_pending_before(con)
    try:
        nd = {r[0]: (r[1], r[2]) for r in con.execute("SELECT key, answered_by, answered_at FROM record_check "
                                                       "WHERE key LIKE 'xm:%' AND answer='not_done'")}
    except Exception:                                    # noqa: BLE001 -- no records table on this box: the list as it was
        return rows, []
    since = (_now() - dt.timedelta(days=S1029_KEEP_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    keep, ans = [], []
    for o in rows:
        a = nd.get(o.get("key"))
        if a is None:
            keep.append(o)
        elif str(a[1] or "") >= since:
            ans.append(dict(o, st="answered", word="X-ray nahi hua — %s ne %s likha (Check karein)" % (a[0] or "?", ("%s %s" % (_dmy(a[1])[:6], _hm(a[1]))) if a[1] else "")))
    return keep, ans


_s1029_xray_pending_before = xray_pending


def xray_pending(con):                                   # noqa: F811 -- S1029
    try:
        return _s1029_split(con)[0]
    except Exception:                                    # noqa: BLE001
        return _s1029_xray_pending_before(con)


_s1029_pend_xray_html_before = _pend_xray_html


def _pend_xray_html(con, u, xs):                         # noqa: F811 -- S1029: + the 2-day safety net below the list
    h = _s1029_pend_xray_html_before(con, u, xs)
    try:
        ans = _floor_pend(con, u, _s1029_split(con)[1])[0]
        if not ans:
            return h
        body = _s1029_pend_xray_html_before(con, u, ans)
        i, j = body.find('<div class="body">'), body.rfind("</div></details>")
        rows = body[i + len('<div class="body">'):j] if i >= 0 and j > i else ""
        rows = rows.replace('<p class="sm">Photo "X-ray test" folder mein, naam mein clinic ID ke saath.</p>', "", 1)
        h += _sec("xa", "Check karein par 'X-ray nahi hua' likha (2 din)", "%d" % len(ans),
                  '<p class="sm">X-ray hua tha aur photo hai to "Photo daal di" dabaiye — kaam phir khul jayega. '
                  'Sahi hai to "X-ray nahi hua".</p>' + rows)
    except Exception:                                    # noqa: BLE001 -- the list as it was
        pass
    return h
