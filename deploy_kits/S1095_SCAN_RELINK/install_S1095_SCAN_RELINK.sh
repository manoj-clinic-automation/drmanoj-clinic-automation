#!/bin/bash
# install_S1095_SCAN_RELINK.sh -- kit S1095 (05-Dec-2026, Sanjeevni S615). The owner 15:33 + 15:39 IST: YUVIKA 803's corrected paper is
# B-0272 (Rs 1,410 = Marg), not the old B-0262 (Rs 1,380); SAISUN IP009290 (27-Nov) is scan B-0377, wrongly set aside as a second scan of
# IP007443. Database only (the owner's own pair door, s749_pair; audited; Undo); no code, no restart.
# One line:
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1095kit && \cp -rp /root/deploy/repo/deploy_kits/S1095_SCAN_RELINK /tmp/s1095kit && bash /tmp/s1095kit/install_S1095_SCAN_RELINK.sh
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; VPY="${VPY:-/root/wa/venv/bin/python3}"; ROOT="${ROOT:-/root}"; DB="${LIVE_DB:-$ROOT/finance/finance.db}"
LOG="$ROOT/finance/logs"
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 || { echo "!! [1/4] SUMS.md5 gate failed - nothing done"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "S1095_SCAN_RELINK" ] || { echo "!! [1/4] KIT_ID names another kit - nothing done"; exit 1; }
[ -s "$DB" ] || { echo "!! [1/4] no database at $DB - nothing done"; exit 1; }
run() { (cd /tmp && FINANCE_DB="$DB" PYTHONDONTWRITEBYTECODE=1 timeout 300 "$VPY" -W ignore -B "$KDIR/relink_s1095.py" "$ROOT/finance" "$DB" "$1" "$LOG" 2>&1); }
B=$(run check | tail -1); echo "[1/4] before: $B"
case "$B" in "CHECK done") echo "S1095_SCAN_RELINK: ALREADY DONE - 803 has B-0272, IP009290 has B-0377."; exit 0;; "CHECK as found"*) ;;
  *) echo "!! [1/4] not as expected ($B) - nothing done. Tell Claude."; exit 1;; esac
W=$(run walk); echo "$W" | sed 's/^/      /'
WL=$(echo "$W" | tail -1); CL=$(echo "$W" | grep '^CONTROL' | tail -1)
case "$WL" in "WALK 14/14") echo "[2/4] walk on a copy: $WL . $CL";; *) echo "!! [2/4] walk on a copy not green ($WL) - nothing done. Tell Claude."; exit 1;; esac
case "$CL" in "CONTROL red 0 of 3") echo "!! [2/4] the untouched copy shows no fault - nothing done. Tell Claude."; exit 1;; esac
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
A=$(run apply | tail -1); echo "[3/4] $A"
case "$A" in "APPLIED CHECK done") ;; *) echo "!! [3/4] not as expected - the kit put back what it wrote. Tell Claude."; exit 1;; esac
echo "[4/4] S1095_SCAN_RELINK DONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'): YUVIKA 803 on B-0272 (Rs 1,410), SAISUN IP009290 on B-0377. Undo: bash $KDIR/undo_s1095.sh"
