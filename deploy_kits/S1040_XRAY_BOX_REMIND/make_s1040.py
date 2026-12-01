"""make_s1040.py -- S1040_XRAY_BOX_REMIND (S587, 01-Dec-2026): the reception agent S1030.1 (f289bedb) + the box comes back -> S1040.1.
usage: python make_s1040.py <from reception_agent.py> <block file> <out reception_agent.py>. Refuses on a wrong FROM or an anchor not found once."""
import hashlib, sys
FROM = "f289bedb7e0b7f75230b4eaa7b69422f"
EDITS = [
    ('AGENT_VERSION = "S1030.1"\n', 'AGENT_VERSION = "S1040.1"\n'),
    ('              "xray_name_every_seconds", "xray_name_settle_seconds"):   # S1030\n',
     '              "xray_name_every_seconds", "xray_name_settle_seconds",   # S1030\n'
     '              "xray_name_remind_seconds", "xray_name_remind_max"):   # S1040\n'),
    ('    "xray_name_settle_seconds": 20,\n',
     '    "xray_name_settle_seconds": 20,\n'
     '    "xray_name_remind_seconds": 120,   # S1040: a box closed while its photo is still badly named comes back after this long\n'
     '    "xray_name_remind_max": 5,         # S1040: ... at most this many times\n'),
]
def main(src, blk, out):
    b = open(src, "rb").read()
    if hashlib.md5(b).hexdigest() != FROM:
        sys.exit("REFUSED: FROM is %s, expected %s" % (hashlib.md5(b).hexdigest(), FROM))
    s = b.decode("utf-8")
    if "S1040" in s:
        sys.exit("REFUSED: S1040 is already there")
    for a, c in EDITS:
        if s.count(a) != 1:
            sys.exit("REFUSED: an anchor is not there exactly once: %r" % a[:60])
        s = s.replace(a, c)
    anchor = "\ndef new_state():\n"
    if s.count(anchor) != 1:
        sys.exit("REFUSED: new_state not found once")
    s = s.replace(anchor, "\n" + open(blk, encoding="utf-8").read() + "def new_state():\n")
    t = s.encode("utf-8")
    open(out, "wb").write(t)
    print("%s  reception_agent.py" % hashlib.md5(t).hexdigest())
if __name__ == "__main__":
    main(*sys.argv[1:4])
