#!/bin/bash
# golive_s1281.sh -- THE SWITCH of the NK lab journey (install 1). Run only on the owner's word.
#   bash golive_s1281.sh on    -> lab.journey.on = 1, lab.journey.since = today (IST), lab.reception.logins =
#                                 shivani,alisha,shavez (only if not set), lab.desk.logins = bhawna (only if not set).
#                                 /finance/lab/aaya and /slips then lead to the new pages; the Lab tile routes each login.
#   bash golive_s1281.sh off   -> lab.journey.on = 0 and the two logins it set taken out: every old page exactly as
#                                 before (entries kept).
#   bash golive_s1281.sh show  -> the settings as they are.
# No restart needed: the pages read the switch on every request. The portal's Lab tile for reception and Dr Bhawna is
# the parent's tile_grants.json -- a separate step, not here.
set -u
FIN="${FIN:-/root/finance}"; FDB="${FDB:-$FIN/finance.db}"
case "${1:-show}" in on|off|show) ;; *) echo "use: on | off | show"; exit 2;; esac
python3 - "$FDB" "${1:-show}" <<'PY'
import datetime as dt
import sqlite3
import sys
f = sqlite3.connect(sys.argv[1], timeout=30)
f.execute("PRAGMA busy_timeout=30000")
act = sys.argv[2]
today = (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).date().isoformat()
note = "S1281 golive (NK Pathology)"
if act == "on":
    f.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('lab.journey.on', '1', ?)", (note,))
    f.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('lab.journey.since', ?, ?)", (today, note))
    f.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('lab.reception.logins', 'shivani,alisha,shavez', ?)",
              (note,))
    f.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('lab.desk.logins', 'bhawna', ?)", (note,))
elif act == "off":
    f.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('lab.journey.on', '0', ?)", (note,))
    f.execute("DELETE FROM setting WHERE key IN ('lab.reception.logins', 'lab.desk.logins') AND note=?", (note,))
f.commit()
for k in ("lab.journey.on", "lab.journey.since", "lab.reception.logins", "lab.desk.logins", "lab.staff.logins",
          "lab.staff.on"):
    r = f.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone()
    print("%-22s %s" % (k, r[0] if r else "(not set)"))
print("S1281 SWITCH %s" % act.upper())
PY
