#!/bin/bash
# undo_s1732.sh -- S1732_SLIP_BALANCES back out: the eleven files from their backups, slip_balance.py moved aside, clinic-finance restarted.
# The two tables (slip_balance, slip_balance_pay) and what was marked or received stay in finance.db, unread by the old files; a re-install finds them.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in parchi_desk.py:2fb2a49d slip_correct.py:c8cac696 desk_money.py:d57d7866 not_in_docterz.py:4ad98ab0 evening_check.py:ed78bfd5 day_check.py:7296c6e0 clinic_money.py:06560296 clinic_revenue.py:df8223c9 month_read.py:87d95100 owner_console.py:ac953c02 slip_log.py:7861bb94; do
  f=${p%%:*}; B="$ROOT/finance/$f.bak_S1732_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ -e "$ROOT/finance/slip_balance.py" ] && mv -f "$ROOT/finance/slip_balance.py" "$ROOT/finance/slip_balance.py.undone_S1732" && echo "slip_balance.py moved aside"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
