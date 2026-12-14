#!/bin/bash
# undo_s1339.sh -- S1339_HUB_SECTION_LINES back out: sanjeevni_approvals.py from its backup (S1315's file, a475de39).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/sanjeevni_approvals.py.bak_S1339_a475de39"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/sanjeevni_approvals.py" && echo "sanjeevni_approvals.py restored ($(md5sum "$ROOT/finance/sanjeevni_approvals.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
