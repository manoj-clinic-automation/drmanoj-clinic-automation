#!/bin/bash
# golive_s1304.sh -- THE SWITCH of install 2 (home collection . centre staff . DTH staff). Run only on the owner's word.
#   bash golive_s1304.sh on    -> lab.collect.on = 1 (needs lab.journey.on = 1 too -- install 1's switch)
#   bash golive_s1304.sh off   -> lab.collect.on = 0: the three apps close to staff; reception's pages as before
#   bash golive_s1304.sh show  -> the settings as they are
# Logins come from the code's defaults unless a setting overrides them: lab.collect.logins (collectors), lab.centre.logins
# (centres), lab.dth.logins (DTH), lab.collect.names (login:Name). No restart needed.
set -u
FIN="${FIN:-/root/finance}"; FDB="${FDB:-$FIN/finance.db}"
case "${1:-show}" in on|off|show) ;; *) echo "use: on | off | show"; exit 2;; esac
python3 - "$FDB" "${1:-show}" <<'PY'
import sqlite3
import sys
f = sqlite3.connect(sys.argv[1], timeout=30)
f.execute("PRAGMA busy_timeout=30000")
act = sys.argv[2]
note = "S1304 golive (NK Pathology)"
if act in ("on", "off"):
    f.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('lab.collect.on', ?, ?)",
              ("1" if act == "on" else "0", note))
f.commit()
for k in ("lab.collect.on", "lab.journey.on", "lab.collect.logins", "lab.centre.logins", "lab.dth.logins", "lab.collect.names"):
    r = f.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone()
    print("%-20s %s" % (k, r[0] if r else "(not set -- the code's default)"))
j = f.execute("SELECT value FROM setting WHERE key='lab.journey.on'").fetchone()
if act == "on" and not (j and str(j[0]).strip() == "1"):
    print("NOTE: lab.journey.on is not 1 -- staff see the apps only once install 1 is live too")
print("S1304 SWITCH %s" % act.upper())
PY
