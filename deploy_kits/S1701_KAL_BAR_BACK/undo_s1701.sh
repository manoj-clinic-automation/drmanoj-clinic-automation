#!/bin/bash
# undo_s1701.sh -- S1701_KAL_BAR_BACK back out: darpan_kal.py from its backup (the live file of 28-Dec, af3c90f4), clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/darpan_kal.py.bak_S1701_af3c90f4"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/darpan_kal.py" && echo "darpan_kal.py restored ($(md5sum "$ROOT/finance/darpan_kal.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
