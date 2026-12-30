#!/bin/bash
# undo_s1741.sh -- S1741_EXPENSE_TABLE back out: five files from their backups, the three new ones moved aside, its crontab line out, both services restarted.
# The tables expense_month and expense_run (finance.db) and salary_unit (the register) stay, read by nothing then; a re-install finds them.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; MARK="# S1741_EXPENSE_FEED"
cr_read() { if [ -n "${CRONTAB_FILE:-}" ]; then cat "$CRONTAB_FILE" 2>/dev/null; else crontab -l 2>/dev/null; fi; }
cr_write() { if [ -n "${CRONTAB_FILE:-}" ]; then cat > "$CRONTAB_FILE"; else crontab -; fi; }
for p in finance/lab_costs.py:5e31e50d finance/clinic_money.py:3131b14e finance/month_read.py:ed1d38c2 finance/owner_console.py:38d27445 staff_register/staff_register.py:d3af4a8e; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1741_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
for f in finance/expense_feed.py finance/group_revenue.py staff_register/salary_door.py; do [ -e "$ROOT/$f" ] && mv -f "$ROOT/$f" "$ROOT/$f.undone_S1741" && echo "$f moved aside"; done
CUR="$(cr_read)"
if echo "$CUR" | grep -qF "$MARK"; then echo "$CUR" | grep -vF "$MARK" | cr_write && echo "the crontab line removed"; fi
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && $SYSTEMCTL restart staff-register && echo "clinic-finance and staff-register restarted"; }
