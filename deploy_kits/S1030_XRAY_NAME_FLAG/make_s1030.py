"""make_s1030.py -- S1030_XRAY_NAME_FLAG (S582, 01-Dec-2026): the reception agent S961.1 (5896d665) + the X-ray name flag -> S1030.1.
usage: python make_s1030.py <from reception_agent.py> <block file> <out reception_agent.py>. Refuses on a wrong FROM or an anchor not found once."""
import hashlib, sys
FROM = "5896d665e6ed7a9fc4bcb343ab8301e0"
EDITS = [
    ('AGENT_VERSION = "S961.1"\n', 'AGENT_VERSION = "S1030.1"\n'),
    ('              "upload_days", "upload_max_files"):\n',
     '              "upload_days", "upload_max_files",\n'
     '              "xray_name_every_seconds", "xray_name_settle_seconds"):   # S1030\n'),
    ('    "fast_hold_seconds": 60,      # S961: after a failed fast post, wait this long (doubling, min 30 s, max 30 min)\n',
     '    "fast_hold_seconds": 60,      # S961: after a failed fast post, wait this long (doubling, min 30 s, max 30 min)\n'
     '    "xray_name_flag": True,       # S1030: a message box on this PC for an X-ray photo whose name has no / two clinic IDs\n'
     '    "xray_name_every_seconds": 10,\n'
     '    "xray_name_settle_seconds": 20,\n'),
    ('            except Exception as ex:                            # noqa: BLE001\n'
     '                st["fast"]["hold_until"] = time.time() + 60\n'
     '                log("fast upload FAILED: %s: %s" % (ex.__class__.__name__, ex))\n',
     '            except Exception as ex:                            # noqa: BLE001\n'
     '                st["fast"]["hold_until"] = time.time() + 60\n'
     '                log("fast upload FAILED: %s: %s" % (ex.__class__.__name__, ex))\n'
     '            try:                                               # S1030: the X-ray name flag\n'
     '                xray_name_pass(st, cfg)\n'
     '            except Exception as ex:                            # noqa: BLE001\n'
     '                log("x-ray name check FAILED: %s" % ex.__class__.__name__)\n'),
]
def main(src, blk, out):
    b = open(src, "rb").read()
    if hashlib.md5(b).hexdigest() != FROM:
        sys.exit("REFUSED: FROM is %s, expected %s" % (hashlib.md5(b).hexdigest(), FROM))
    s = b.decode("utf-8")
    if "S1030" in s:
        sys.exit("REFUSED: S1030 is already there")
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
