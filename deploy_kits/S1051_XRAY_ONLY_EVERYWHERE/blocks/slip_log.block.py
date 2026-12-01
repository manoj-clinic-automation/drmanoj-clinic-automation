

# ================================================================ S1051 (S588, 01-Dec-2026; his 18:34): 'SIRF X-RAY' CLOSES THE X-RAY HERE TOO.
# A parchi with only a name settled on Check karein as "Sirf X-ray -- Docterz mein nahi" (record_check answer 'xray_only', S1049) leaves
# Report baaki's X-ray list, its count and the evening message's total, as "X-ray nahi hua" does. Nothing is written here. A fault:
# the list as it was.
_s1051_split_before = _s1029_split


def _s1029_split(con):                                   # noqa: F811 -- S1051
    keep, ans = _s1051_split_before(con)
    try:
        done = {r[0] for r in con.execute("SELECT key FROM record_check WHERE key LIKE 'xm:%' AND answer='xray_only'")}
        if done:
            keep = [o for o in keep if o.get("key") not in done]
    except Exception:                                    # noqa: BLE001
        pass
    return keep, ans
