#!/bin/bash
# undo_s1565.sh -- S1565_SYSORDER_PREVIEW back out: owner_book.py from its backup, sys_preview.py taken away (the preview page gone).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/owner_book.py.bak_S1565_2c2f82df"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/owner_book.py" && echo "owner_book.py restored ($(md5sum "$ROOT/finance/owner_book.py" | cut -c1-8))"
[ -e "$ROOT/finance/sys_preview.py" ] && rm -f "$ROOT/finance/sys_preview.py" && echo "sys_preview.py taken away"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
