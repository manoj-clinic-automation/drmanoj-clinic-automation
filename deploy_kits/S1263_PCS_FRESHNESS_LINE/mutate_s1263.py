#!/usr/bin/env python3
"""mutate_s1263.py <layout dir> <m1..m8> -- one fault in the copy's pc_kits.py; each turns its own case red."""
import os, sys
p = os.path.join(sys.argv[1], "pc_kits.py"); s = open(p, encoding="utf-8").read(); m = sys.argv[2]
SUB = {
 "m1": ("S1263_HB_STALE_H = 2.0 ", "S1263_HB_STALE_H = 99.0 "),                                              # P9
 "m2": ('extra = "; the Wi-Fi dongle is not connected"', 'extra = ""'),                                      # P2
 "m3": ('    if pc_id != "medical":\n        return base', '    if True:\n        return base'),                # P7
 "m4": ("if ok_agent and not behind and files:", "if ok_agent and files:"),                                    # P10
 "m5": ('if n.get("medical_reached") is False:', 'if False:'),                                                  # P3
 "m6": ('("<p class=said><b>Up to date?</b> %s</p>" % html.escape(t))', '("<p class=said><b>Up to date?</b> %s</p>" % t)'),  # P13
 "m7": ('for k in ("agent", "version", "agent_version")', 'for k in ("version",)'),                            # P6
 "m8": ('k = re.search(r"(\\d+) pinned files", text)', 'k = None'),                                             # P4
}
a, b = SUB[m]
if s.count(a) != 1:
    sys.exit("mutant %s: anchor found %d times" % (m, s.count(a)))
open(p, "w", encoding="utf-8").write(s.replace(a, b)); print("mutant", m)
