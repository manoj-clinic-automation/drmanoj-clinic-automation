#!/bin/bash
# undo_s1009.sh · kit S1009_STATEMENT_FROM_FIRST -- purchase_statement.py back from its .bak_S1009_ copy (S1007's 718443fd), finance restarted.
# Refused when a later kit has changed the file since. The three bws_month columns stay: the old file never reads them.
set -u
KIT="S1009_STATEMENT_FROM_FIRST"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/purchase_statement.py 718443fd")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not S1009's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1009_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1009_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1009"
  \cp -p "$ROOT/$n.bak_S1009_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
# AFTER the restart (S1007's file never makes a version without an export): a month listed before Marg's report waits for it again
PYU="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
RB=$("$PYU" -B "$KDIR/reset_s1009.py" "$LIVE_DB" 2>&1 | tail -1)
case "$RB" in "unproved months reset: "*) ;; *) echo "!! could not reset the unproved months ($RB) - the file is back; tell Claude before the lock is used.";; esac
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; $RB -- the statement waits for Amir's month-end report again, as S1007 built it; marks kept)"
