#!/bin/bash
# undo_s1024.sh · kit S1024_ORTHO_PAR -- the brace row and the ortho.* settings out of finance.db (only S1024's own row, audited),
# order_rules.py back from its .bak_S1024_280c79d9 copy, ortho_par.py removed, finance restarted. Refused when a later kit has changed a
# file since (it is not at S1024's TO pin).
set -u
KIT="S1024_ORTHO_PAR"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_rules.py 280c79d9" "finance/ortho_par.py NEW")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1024's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
B="$ROOT/finance/order_rules.py.bak_S1024_280c79d9"
[ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = 280c79d9 ] || { echo "!! the backup of order_rules.py is missing - STOP, nothing undone. Tell Claude."; exit 1; }
U=$(cd "$ROOT/finance" && PYTHONDONTWRITEBYTECODE=1 timeout 300 "$VPY" -W ignore -B "$KDIR/s1024_tool.py" unrow "$LIVE_DB" 2>&1 | tail -1)
case "$U" in "S1024 unrow "*) echo "   $U";; *) echo "!! the brace row could not be taken out ($U) - STOP, files untouched. Tell Claude."; exit 1;; esac
T="$ROOT/finance/.order_rules.py.u1024"
\cp -p "$B" "$T" && mv -f "$T" "$ROOT/finance/order_rules.py" || { echo "!! could not put back order_rules.py - send a photo of this screen to Claude."; exit 1; }
rm -f "$ROOT/finance/ortho_par.py"
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
echo "   finance/order_rules.py $(m5 "$ROOT/finance/order_rules.py" | cut -c1-8) (expected 280c79d9) · ortho_par.py $( [ -e "$ROOT/finance/ortho_par.py" ] && echo present || echo gone)"
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; the system's order as before -- no braces)"
