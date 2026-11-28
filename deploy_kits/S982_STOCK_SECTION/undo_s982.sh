#!/bin/bash
# undo_s982.sh -- S982_STOCK_SECTION: the fifteen files back to their FROM bytes, stock_adj.py moved aside, the finance service restarted.
# Rows already written for STOCK bills stay (head 'other' -- the drawer still never counts them; a page then shows them as 'other').
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; STAMP="$(date +%Y%m%d_%H%M%S)"
FILES=("finance/day_resync.py 0480d1cc" "finance/returns_kinds.py a1b9ea77" "finance/sanjeevni_cash.py 818ed0a2" "finance/sanjeevni_approvals.py b9d27f27"
       "finance/finance_ui/finance_approvals.html 0f1a517e" "finance/sanjeevni_day.py c0f11163" "finance/darpan_app.py e9e69393"
       "finance/darpan_kal.py b9967ca6" "finance/darpan_kal.html f9fc6cfe" "finance/darpan_month.html cee5478b" "finance/bank_match.py 6ada9a34"
       "finance/batch_swap.py 5ed7cdc7" "finance/sale_check.html 53cf611f" "finance/darpan_card.html 8510c9cb" "finance/sale_check.py 5a0bf967")
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S982_$fr"
  [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$fr" ] || { echo "!! the backup $b is missing or changed - nothing undone. Tell Claude."; exit 1; }; done
K="$(cd "$(dirname "$0")" && pwd)"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; cur="$(md5sum "$ROOT/$n" | cut -c1-32)"; to="$(awk -v f="$n" '$2==f{print $1}' "$K/TO_PINS.md5")"
  [ "$cur" = "$to" ] || [ "${cur:0:8}" = "$fr" ] || { echo "!! $n is neither this kit's nor its FROM ($cur) - a later kit changed it. Nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; \cp -p "$ROOT/$n.bak_S982_$fr" "$ROOT/$n"; echo "   $n $(md5sum "$ROOT/$n" | cut -c1-8)"; done
[ -f "$ROOT/finance/stock_adj.py" ] && mv -f "$ROOT/finance/stock_adj.py" "$ROOT/finance/stock_adj.py.undone_S982_$STAMP"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' http://127.0.0.1:8106/finance/healthz; fi; }
"$SYSTEMCTL" restart "$FSVC" && sleep "${NAP:-5}" && echo "S982_STOCK_SECTION: UNDONE ($FSVC restarted; finance healthz $(hz))."
