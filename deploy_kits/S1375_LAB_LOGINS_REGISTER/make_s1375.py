#!/usr/bin/env python3
"""make_s1375.py <dir with the live staff_home.py> <out dir> -- 'Aaj ka kaam' is shown only to a person whose list has been started."""
import hashlib, os, sys
b = open(os.path.join(sys.argv[1], "staff_home.py"), "rb").read(); h = hashlib.md5(b).hexdigest()
if h != "14fa6f920deae5b0e82015030aa332f6":
    sys.exit("!! staff_home.py is %s, not 14fa6f92" % h[:8])
s = b.decode("utf-8")
def one(s, a, b):
    if s.count(a) != 1:
        sys.exit("!! %d hits for %r" % (s.count(a), a[:70]))
    return s.replace(a, b)
s = one(s, 'VERSION = "S1373"\n', 'VERSION = "S1375"\n')
s = one(s, "if(!d||!d.ok||!d.person_on){k.textContent='Aaj ka kaam \\u2192';return;}" if "\\u2192';return;}\n var n=" in s else "if(!d||!d.ok||!d.person_on){k.textContent='Aaj ka kaam →';return;}",
        "var off=!!d&&(d.error==='off'||(d.ok&&!d.person_on));k.hidden=off;if(off)return;   /* S1375: a list never started (Ranjit) has no button */\n if(!d||!d.ok){k.textContent='Aaj ka kaam \\u2192';return;}")
compile(s, "staff_home.py", "exec"); o = s.encode("utf-8"); open(os.path.join(sys.argv[2], "staff_home.py"), "wb").write(o); print("staff_home.py", hashlib.md5(o).hexdigest())
