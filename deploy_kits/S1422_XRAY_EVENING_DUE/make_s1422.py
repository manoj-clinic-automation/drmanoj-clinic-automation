#!/usr/bin/env python3
"""make_s1422.py <old dir> <new dir> -- S1422: the evening X-ray's due hour, in slip_log.py and in DUTY_MAP.json; counted anchors, each exactly once."""
import hashlib, json, sys
O, N = sys.argv[1:3]
FROM = {"slip_log.py": "664795394e01e134491ab8cda89b46cc", "DUTY_MAP.json": "bc165b8f"}
def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:90]); return s.replace(a, b)
def load(n):
    b = open(O + "/" + n, "rb").read(); assert hashlib.md5(b).hexdigest().startswith(FROM[n]), n; return b.decode("utf-8")
def save(n, s): open(N + "/" + n, "wb").write(s.encode("utf-8")); print(n, hashlib.md5(s.encode("utf-8")).hexdigest())
RULE = ("ELSE date(s.day, '+1 day') || ' 15:00:00' END", "ELSE date(s.day, '+1 day') || ' 08:00:00' END")
s = load("slip_log.py")
s = rep(s, RULE[0], RULE[1])
s = rep(s, "# records.py (the S834 walk proves it).\n", """# records.py (the S834 walk proves it).
# S1422_XRAY_EVENING_DUE (S726, 16-Dec-2026; the owner 17:20: Shivani files the previous evening's X-rays, Alisha the day's morning ones): an EVENING
# X-ray falls due at 08:00 the next day, not at 15:00 -- it stands on the morning list of the one whose work it is. The same in DUTY_MAP
# alisha.xray_photo. Check karein (records.py) keeps 15:00, when a photo still missing becomes a question; the 15:00 / 18:00 push reads the same either way.
""")
save("slip_log.py", s)
d = load("DUTY_MAP.json")
d = rep(d, RULE[0], RULE[1])
d = rep(d, "an evening one the next day (S834)", "an evening one from 08:00 the next day (S834, S1422)")
d = rep(d, '"version": 37,', '"version": 38,'); d = rep(d, '"kit": "S1413_RETURNS_NOT_BILLS",\n "_note"', '"kit": "S1422_XRAY_EVENING_DUE",\n "_note"')
json.loads(d); save("DUTY_MAP.json", d)
