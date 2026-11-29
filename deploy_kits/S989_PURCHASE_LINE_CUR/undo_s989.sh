#!/bin/bash
# undo_s989.sh -- puts purchase_app.py (c124adf3) and item_check.py (6f3faf89) back to their files before S989, and clears the marks
# (purchase_line.cur = NULL, so nothing can ever read a stale mark). The column and the view purchase_line_now stay: the old files never read them.
set -u; ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; FIN_PORT="${FIN_PORT:-8106}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing changed. Run it again in five minutes."; exit 3; }
echo "undo_s989 $(date '+%F %T')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
P=("finance/purchase_app.py c124adf3878321c9c8c54f9c819a5698" "finance/item_check.py 6f3faf899df5120af6ee51167604d457")
TODO=()
for e in "${P[@]}"; do n="${e% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S989_${fr:0:8}"
  to=$(awk -v f="$n" '$2==f{print $1}' "$KDIR/TO_PINS.md5")
  if [ "$(m5 "$f")" = "$fr" ]; then echo "   $n is already the old file (${fr:0:8})"; continue; fi
  [ "$(m5 "$f")" = "$to" ] || { echo "!! $n is $(m5 "$f" | cut -c1-8), not this kit's ${to:0:8} - a later kit changed it; NOT undone. Tell Claude."; exit 1; }
  [ "$(m5 "$b")" = "$fr" ] || { echo "!! the backup $b is missing or not the old file - nothing changed. Tell Claude."; exit 1; }
  TODO+=("$e"); done
[ "${#TODO[@]}" -gt 0 ] || { echo "S989 already undone - nothing changed."; exit 0; }
for e in "${TODO[@]}"; do n="${e% *}"; fr="${e#* }"; \cp -p "$ROOT/$n.bak_S989_${fr:0:8}" "$ROOT/$n"; echo "   $n back to $(m5 "$ROOT/$n" | cut -c1-8)"; done
"$SYSTEMCTL" restart "$FSVC" || { echo "!! restart failed - send a photo of this screen to Claude."; exit 1; }
UM=$(cd /tmp && timeout 120 "$VPY" -W ignore -B -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60)
cols=[r[1] for r in c.execute('PRAGMA table_info(purchase_line)')]
if 'cur' in cols: c.execute('UPDATE purchase_line SET cur=NULL'); c.commit()
print('marks cleared' if 'cur' in cols else 'no column')" "$LIVE_DB" 2>&1 | tail -1)
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done
case "$UM" in "marks cleared"|"no column") ;; *) echo "!! files put back, finance healthz $h, but the marks were NOT cleared ($UM) - send a photo of this screen to Claude."; exit 1;; esac
[ "$h" = 200 ] && echo "S989 UNDONE - $FSVC restarted, finance healthz 200; $UM." || { echo "!! files put back ($UM) but finance healthz $h - send a photo of this screen to Claude."; exit 1; }
