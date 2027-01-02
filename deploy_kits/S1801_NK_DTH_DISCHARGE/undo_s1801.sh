#!/bin/bash
# undo_s1801.sh -- S1801_NK_DTH_DISCHARGE back out: the switch off, lab_door.py and lab_slip.py from their backups, the new module away, clinic-finance restarted. The entries and photos stay.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; F="$ROOT/finance"; APY="${APY:-/usr/bin/python3}"
"$APY" -B -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1],timeout=20); c.execute(\"UPDATE setting SET value='0' WHERE key='lab.dthdis.on'\"); c.commit()" "${LIVE_DB:-$F/finance.db}" && echo "switch off"
for p in lab_door.py:3aac6f19 lab_slip.py:4a87e7a5; do n=${p%%:*}; B="$F/$n.bak_S1801_${p##*:}"; [ -s "$B" ] && \cp -p "$B" "$F/$n" && echo "finance/$n restored ($(md5sum "$F/$n" | cut -c1-8))"; done
[ -e "$F/lab_dthdis.py" ] && mv -f "$F/lab_dthdis.py" "$F/lab_dthdis.py.out_S1801" && echo "finance/lab_dthdis.py taken out"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
