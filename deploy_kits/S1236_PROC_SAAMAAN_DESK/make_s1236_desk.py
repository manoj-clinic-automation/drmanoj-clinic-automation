#!/usr/bin/env python3
"""make_s1236_desk.py -- builds the new parchi_desk.py (THE PARENT'S; board line planned_S677_desk) from the LIVE one (md5-pinned) by ONE
exact, counted edit: after the S757 block of the desk page's render, the Scan App's script is included before </body> --
'<script src="/scanapp/procroom/desk.js" defer></script>' (the 'Saamaan' tap and the 'Saamaan baaki N' line; read-only on the desk).
Refuses if the live bytes are not the pinned ones or the anchor is not found exactly once.
    python3 -B make_s1236_desk.py <from: parchi_desk.py or its folder> <out: a file or a folder>"""
import hashlib, os, sys
PIN = "fe370119"
OLD = ('        html = html.replace("</body>", _s757_extra(con, eng, u, up) + "</body>", 1)\n'
       '    except Exception:                                    # noqa: BLE001 -- the desk as it was\n'
       '        pass\n'
       '    return html\n')
NEW = ('        html = html.replace("</body>", _s757_extra(con, eng, u, up) + "</body>", 1)\n'
       '    except Exception:                                    # noqa: BLE001 -- the desk as it was\n'
       '        pass\n'
       '    html = html.replace("</body>", \'<script src="/scanapp/procroom/desk.js" defer></script></body>\', 1)   # S1236 (the Scan App\'s): Saamaan\n'
       '    return html\n')
src, dst = sys.argv[1], sys.argv[2]
if os.path.isdir(src):
    src = os.path.join(src, "parchi_desk.py")
if os.path.isdir(dst):
    dst = os.path.join(dst, "parchi_desk.py")
b = open(src, "rb").read()
if hashlib.md5(b).hexdigest()[:8] != PIN:
    sys.exit("REFUSED: %s is %s, not the pinned %s" % (src, hashlib.md5(b).hexdigest()[:8], PIN))
t = b.decode("utf-8")
if t.count(OLD) != 1:
    sys.exit("REFUSED: the anchor is found %d times (expected 1)" % t.count(OLD))
t = t.replace(OLD, NEW, 1)
open(dst, "w", encoding="utf-8", newline="").write(t)
print("made %s: %s -> %s (1 edit)" % (dst, PIN, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))
