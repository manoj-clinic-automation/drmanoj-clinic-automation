#!/bin/bash
# undo_s1042.sh · kit S1042_CHECK_CARDS -- the photo records the step moved put back (s1042_refile.py --undo, from the audit file), then
# the two files back from their .bak_S1042_<from8> copies, finance restarted. Refused when a later kit changed a file. Answers given on the
# new cards stay (they are the staff's own work, each in audit_log). Nothing deleted.
set -u
KIT="S1042_CHECK_CARDS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/records.py e3e04fb9" "finance/check_screens.py f2809795")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1042's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1042_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1042_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
VPY="${VPY:-/root/wa/venv/bin/python3}"; DBF="${DBF:-/root/finance/finance.db}"
UD=$(cd /tmp && FINANCE_DB="$DBF" FINANCE_DIR="$ROOT/finance" S1042_AUDIT="$ROOT/finance/logs/xray_refile_S1042.json" timeout 120 "$VPY" -W ignore -B "$KDIR/s1042_refile.py" --undo 2>&1 | tail -1)
case "$UD" in "S1042 refile UNDONE: "*) echo "   $UD";; *) echo "!! the photo records could not be put back ($UD) - STOP, the files not touched. Tell Claude."; exit 1;; esac
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1042"
  \cp -p "$ROOT/$n.bak_S1042_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
BAD=""; for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$fr" ] || BAD="$BAD $n"; done
[ -z "$BAD" ] || echo "!! not every file is back at its old version:$BAD -- the services are restarted anyway; send a photo of this screen to Claude."
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ -z "$BAD" ] && [ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; Check karein as before, the moved photo records back)"
