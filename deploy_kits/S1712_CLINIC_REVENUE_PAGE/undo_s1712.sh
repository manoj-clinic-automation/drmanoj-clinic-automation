#!/bin/bash
# undo_s1712.sh -- S1712_CLINIC_REVENUE_PAGE back out: clinic_money.py (ac8e8a7d) from its backup, the new clinic_revenue.py and clinic_rev_old.json
# taken away, clinic-finance restarted. Nothing in finance.db was changed by this kit (the page only reads).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/clinic_money.py.bak_S1712_ac8e8a7d"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/clinic_money.py" && echo "clinic_money.py restored ($(md5sum "$ROOT/finance/clinic_money.py" | cut -c1-8))"
for f in clinic_revenue.py clinic_rev_old.json; do [ -e "$ROOT/finance/$f" ] && rm -f "$ROOT/finance/$f" && echo "$f taken away"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
