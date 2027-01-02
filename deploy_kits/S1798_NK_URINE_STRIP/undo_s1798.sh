#!/bin/bash
# undo_s1798.sh -- S1798_NK_URINE_STRIP back out: lab_urine_later.py from its backup, clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; B="$ROOT/finance/lab_urine_later.py.bak_S1798_c57d80ce"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/lab_urine_later.py" && echo "finance/lab_urine_later.py restored ($(md5sum "$ROOT/finance/lab_urine_later.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
