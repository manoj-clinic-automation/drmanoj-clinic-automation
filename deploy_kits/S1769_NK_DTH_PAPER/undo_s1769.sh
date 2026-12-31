#!/bin/bash
# undo_s1769.sh -- S1769_NK_DTH_PAPER back out: lab_dthread.py from its backup, the new lab_dthlook.py set aside, clinic-finance restarted. The answers (table dthlook) stay in lab.db.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/lab_dthread.py.bak_S1769_1f805396"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/lab_dthread.py" && echo "finance/lab_dthread.py restored ($(md5sum "$ROOT/finance/lab_dthread.py" | cut -c1-8))" \
  && { [ ! -e "$ROOT/finance/lab_dthlook.py" ] || mv -f "$ROOT/finance/lab_dthlook.py" "$ROOT/finance/lab_dthlook.py.off_S1769"; }
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
