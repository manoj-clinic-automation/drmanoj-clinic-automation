#!/bin/bash
# undo_s1000.sh -- S1000_STOCK_RETURN_NAME, under the installer's build lock: the five files back to their FROM bytes (S982) FIRST
# (atomic: copy beside, read back, rename) and the finance service restarted, so the half-hourly re-sync can no longer book a STOCK
# row by the new rule; THEN the re-sync's rows out (every day it claimed, still unapproved -- rows the half-hourly re-sync booked
# before the one-time re-sync included; Darpan's stored handover as it was). A day approved since the re-sync is listed, never undone.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FILES=("finance/stock_adj.py 834b7c66" "finance/day_resync.py 2786a17b" "finance/returns_kinds.py 4f085370" "finance/sanjeevni_day.py af5f979c"
       "finance/finance_ui/finance_approvals.html 34141b06")
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1000_$fr"
  [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$fr" ] || { echo "!! the backup $b is missing or changed - nothing undone. Tell Claude."; exit 1; }; done
K="$(cd "$(dirname "$0")" && pwd)"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; cur="$(md5sum "$ROOT/$n" | cut -c1-32)"; to="$(awk -v f="$n" '$2==f{print $1}' "$K/TO_PINS.md5")"
  [ "$cur" = "$to" ] || [ "${cur:0:8}" = "$fr" ] || { echo "!! $n is neither this kit's nor its FROM ($cur) - a later kit changed it. Nothing undone. Tell Claude."; exit 1; }; done
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing undone. Run it again in five minutes."; exit 3; }
echo "S1000_STOCK_RETURN_NAME undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"
unlock() { rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; }
trap unlock EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; t="$ROOT/$(dirname "$n")/.$(basename "$n").s1000back"
  { \cp -p "$ROOT/$n.bak_S1000_$fr" "$t" && [ "$(md5sum "$t" | cut -c1-8)" = "$fr" ] && mv -f "$t" "$ROOT/$n"; } || { rm -f "$t"; echo "!! could not put $n back - Tell Claude."; exit 1; }
  echo "   $n $(md5sum "$ROOT/$n" | cut -c1-8)"; done
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' http://127.0.0.1:8106/finance/healthz; fi; }
"$SYSTEMCTL" restart "$FSVC"; sleep "${NAP:-5}"; echo "   $FSVC restarted; finance healthz $(hz)"
RS=$(cd /tmp && FINANCE_DB="$LIVE_DB" timeout 600 "$VPY" -W ignore -B "$K/resync_s1000.py" undo "$ROOT/finance" "$LIVE_DB" 2>&1)
echo "$RS" | sed 's/^/   /' | cut -c1-240
case "$(echo "$RS" | tail -1)" in "RESYNC undo ok=1 "*) ;; *) echo "!! the files ARE back, but the re-sync's rows are not taken out. Tell Claude."; exit 1;; esac
echo "S1000_STOCK_RETURN_NAME: UNDONE (the files back, $FSVC restarted, the re-sync's rows out)."
