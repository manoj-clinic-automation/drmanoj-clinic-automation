#!/bin/bash
# install_S1684_OLD_LANES_CLOSE.sh -- S1684 (the parent, S799, 26-Dec-2026; D12 §3 C; his YES 21:03 IST). A DATA STEP on finance.db, no code
#   placed, no restart: the 19 recon_exception 'return_flagged' and the 10 'clinic_holiday' open rows resolved with a reason, the Sunday
#   'not_filled' clinic money flags (2) reconciled -- by close_old_lanes.py (run from this kit). The September-October money flags and
#   docterz_vs_upi are left as they are.
#   [1/5] kit sums  [2/5] the dry count (refused if it is not the reviewed shape)  [3/5] finance.db backed up (sqlite backup, read back)
#   [4/5] applied in one transaction, the undo file written first  [5/5] read back: none of them left open.
#   --undo: bash /root/deploy/repo/deploy_kits/S1684_OLD_LANES_CLOSE/install_S1684_OLD_LANES_CLOSE.sh --undo
set -u
KIT="S1684_OLD_LANES_CLOSE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; DB="${DB:-$FD/finance.db}"; SPY="${SPY:-$ROOT/wa/venv/bin/python3}"
UNDO="$FD/_s1684_undo.json"; BAK="$FD/finance.db.bak_S1684_$(TZ=Asia/Kolkata date +%Y%m%d_%H%M%S)"
say() { echo "$@"; }; stop() { say "$1"; exit 1; }
py() { PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata "$SPY" -B "$KDIR/to/close_old_lanes.py" "$@" 2>&1; }
cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing done"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing done"
[ -x "$SPY" ] && [ -f "$DB" ] || stop "!! [1/5] $SPY or $DB is not there - STOP. Tell Claude."
if [ "${1:-}" = "--undo" ]; then
  [ -f "$UNDO" ] || { say "-- $KIT: no undo file ($UNDO) - nothing to undo"; exit 0; }
  R="$(py --undo "$DB" "$UNDO")"; say "   $R"
  echo "$R" | grep -q "^UNDONE" || stop "!! --undo did not finish - tell Claude"
  mv -f "$UNDO" "$UNDO.undone_$(date +%s)"; say "$KIT: UNDONE"; exit 0
fi
say "   [1/5] kit sums ok"
[ -f "$UNDO" ] && { say "$KIT: ALREADY applied ($UNDO) - nothing to do"; exit 0; }
D="$(py --dry "$DB")"; say "   [2/5] ${D}"
echo "$D" | grep -qE "^DRY .*return_flagged ([0-9]|1[0-9]) " && echo "$D" | grep -qE "Sunday not_filled [0-2] " || stop "!! [2/5] the count is not the reviewed shape - nothing done. Tell Claude."
"$SPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()' "$DB" "$BAK" \
  && chmod 600 "$BAK" && "$SPY" -c 'import sqlite3,sys; c=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); assert c.execute("PRAGMA integrity_check").fetchone()[0]=="ok"; print(c.execute("SELECT COUNT(*) FROM recon_exception").fetchone()[0])' "$BAK" >/dev/null \
  || stop "!! [3/5] the backup of finance.db did not read back - nothing done"
say "   [3/5] backed up: $BAK"
A="$(py --apply "$DB" "$UNDO")"; say "   [4/5] ${A}"
echo "$A" | grep -q "^APPLIED .* left open of these: 0$" || stop "!! [4/5] not applied cleanly - Send a photo to Claude (the backup is $BAK; --undo puts it back)"
D2="$(py --dry "$DB")"; echo "$D2" | grep -qE "^DRY Sunday not_filled 0 \(\)$" || stop "!! [5/5] read back: still open: $D2 - tell Claude"
say "   [5/5] read back: none of them open . the Doctor's money-flags closes its two lane findings at its next run"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
