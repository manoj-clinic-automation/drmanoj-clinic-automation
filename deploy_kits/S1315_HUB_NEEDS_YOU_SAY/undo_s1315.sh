#!/bin/bash
# undo_s1315.sh -- S1315_HUB_NEEDS_YOU_SAY back out: sanjeevni_approvals.py from its backup.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/sanjeevni_approvals.py.bak_S1315_4943215d"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/sanjeevni_approvals.py" && echo "sanjeevni_approvals.py restored ($(md5sum "$ROOT/finance/sanjeevni_approvals.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
