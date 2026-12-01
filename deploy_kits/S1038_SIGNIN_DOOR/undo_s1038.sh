#!/bin/bash
# undo_s1038.sh · kit S1038_SIGNIN_DOOR -- the five files back from their .bak_S1038_<from8> copies, signin_guard.py set aside
# (renamed, not deleted), the six services restarted. Refused when a later kit has changed any of them since (not at S1038's TO pin).
# Kept: the record /root/portal/signin_log.db, and any "tokens_from" a password change wrote into the user store (the old code
# does not read it). Nobody is signed out by the undo.
set -u
KIT="S1038_SIGNIN_DOOR"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
SVCS=(clinic-portal clinic-finance staff-register assetapp attendance-dashboard staff-ledger)
FILES=("portal/clinic_users.py 2e85a7c8" "portal/clinic_sso.py 6344e09c" "portal/portal.py 12f60b11"
       "staff_register/staff_register.py eccef586" "wa/clinic_health_report.py 02b909e7")
NEWF="portal/signin_guard.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}" "$NEWF -"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1038's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1038_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1038_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1038"
  \cp -p "$ROOT/$n.bak_S1038_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1038_$(date +%Y%m%d_%H%M%S)" || echo "!! could not set aside $NEWF (it is no longer read by the old files)"
BAD=""; for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$fr" ] || BAD="$BAD $n"; done
[ -z "$BAD" ] || echo "!! not every file is back at its old version:$BAD -- the services are restarted anyway; send a photo of this screen to Claude."
for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s"; done
h1=$(wait200 8099 /portal/login); h2=$(wait200 8106 /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ -z "$BAD" ] && [ "$h1" = 200 ] && [ "$h2" = 200 ] || { echo "!! UNDONE but portal $h1 / finance $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (portal $h1, finance $h2; the sign-in doors as before; the record signin_log.db kept)"
