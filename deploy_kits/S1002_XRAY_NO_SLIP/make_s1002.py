"""make_s1002 -- kit S1002_XRAY_NO_SLIP (the parent, S562, 29-Nov-2026; D1109 screen 4 of the six, FINAL).
Remakes /root/finance/parchi_desk.py from its live bytes (FROM 7dfc0aab, S998's TO): the box "X-ray hua, parchi nahi" and its two
doors (xray_noslip.py, NEW). Every anchor must be found exactly once, or nothing is written. Usage: make_s1002.py <FROM> <TO>"""
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, "rb").read()
if not hashlib.md5(raw).hexdigest().startswith("7dfc0aab"):
    sys.exit("!! FROM is not 7dfc0aab -- nothing written")
t = raw.decode("utf-8")
R = []
R.append(('''        print("desk_money NOT mounted: %s" % _ex_s998, file=_sys.stderr)
    return bp
''', '''        print("desk_money NOT mounted: %s" % _ex_s998, file=_sys.stderr)
    try:                                                 # S1002 (D1109 screen 4): "X-ray hua, parchi nahi", its two doors
        import xray_noslip                               # noqa: PLC0415
        xray_noslip.init(app, db_getter, require_fn, audit_fn, unit)
    except Exception as _ex_s1002:                       # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("xray_noslip NOT mounted: %s" % _ex_s1002, file=_sys.stderr)
    return bp
'''))
R.append(('''    try:                                                 # S960 (D1080): the evening check at the very top (shown on today only)
''', '''    try:                                                 # S1002 (D1109 screen 4): X-ray photos with no X-ray slip; the film gap
        import xray_noslip                               # noqa: PLC0415
        html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + xray_noslip.desk_box(con, eng), 1)
    except Exception:                                    # noqa: BLE001 -- the desk as it was
        pass
    try:                                                 # S960 (D1080): the evening check at the very top (shown on today only)
'''))
for old, new in R:
    n = t.count(old)
    if n != 1:
        sys.exit("!! anchor found %d times (want 1): %r -- nothing written" % (n, old[:90]))
    t = t.replace(old, new)
import os
_pins = dict(reversed(l.split()) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "TO_PINS.md5")) if l.strip())
if hashlib.md5(t.encode("utf-8")).hexdigest() != _pins.get("to/parchi_desk.py"):
    sys.exit("!! the remade TO is not the kit's (TO_PINS.md5) -- nothing written")
open(dst, "wb").write(t.encode("utf-8"))
print("TO written", hashlib.md5(t.encode("utf-8")).hexdigest()[:8], len(R), "anchors")
