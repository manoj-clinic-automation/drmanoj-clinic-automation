#!/bin/bash
# undo_s1752.sh -- S1752_NK_RETURNED_KITS back out: its rows marked gone (the costs before are in force again, September counts the whole bill), the two files from their
# backups, clinic-finance restarted, the closed months frozen again, the lab's bills read again.
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"; DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LAB="${LAB:-$ROOT/labdata}"; AS="${ASSETS_DB:-$ROOT/assetapp/assets.db}"
py() { (cd /tmp && FINANCE_DB="$DB" LAB_DB="$LAB/lab.db" LAB_HOME="$LAB" ASSETS_DB="$AS" LAB_ASSETS_DB="$AS" TZ=Asia/Kolkata PYTHONPATH="$ROOT/finance:$ROOT/shared:$ROOT/marg_ingest" "$APY" -W ignore -B "$@" 2>&1 | tail -1 | cut -c1-200); }
py "$KDIR/apply_s1752.py" undo
for p in finance/lab_expense.py:2aaa4abd finance/lab_test_costs.py:d78bb6f7; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1752_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
py "$ROOT/finance/lab_volumes.py" refreeze "S1752 taken back"
py -c "import expense_feed as F; print('bills read again:', F.read_all('undo_S1752', only=('lab_bills',), wait=20))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }