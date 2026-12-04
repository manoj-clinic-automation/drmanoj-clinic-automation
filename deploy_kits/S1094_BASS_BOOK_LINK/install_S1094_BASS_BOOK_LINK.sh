#!/bin/bash
# install_S1094_BASS_BOOK_LINK.sh -- kit S1094 (04-Dec-2026, Sanjeevni S612). The owner 14:20 IST: Bass Pharma's number, saved in the phone book
# at 13:21 on the row "BASS PHARMA DISTRIBUTORS", did not reach row 7 -- Marg calls the firm "BASS PHARMA DISTRIBUTORS PVT LTD" (and "... PVT"),
# and nothing linked the names. Two link rows (purchase_vendor_alias, the S263 table), database only; no code, no restart.
# One line:
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1094kit && \cp -rp /root/deploy/repo/deploy_kits/S1094_BASS_BOOK_LINK /tmp/s1094kit && bash /tmp/s1094kit/install_S1094_BASS_BOOK_LINK.sh
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; VPY="${VPY:-/root/wa/venv/bin/python3}"; ROOT="${ROOT:-/root}"; DB="${LIVE_DB:-$ROOT/finance/finance.db}"
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 || { echo "!! [1/3] SUMS.md5 gate failed - nothing done"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "S1094_BASS_BOOK_LINK" ] || { echo "!! [1/3] KIT_ID names another kit - nothing done"; exit 1; }
[ -s "$DB" ] || { echo "!! [1/3] no database at $DB - nothing done"; exit 1; }
run() { (cd /tmp && FINANCE_DB="$DB" PYTHONDONTWRITEBYTECODE=1 timeout 120 "$VPY" -W ignore -B "$KDIR/link_s1094.py" "$ROOT/finance" "$DB" "$1" 2>&1 | tail -1); }
B=$(run check); echo "[1/3] before: $B"
case "$B" in "CHECK found 2 of 2"*) echo "S1094_BASS_BOOK_LINK: ALREADY DONE - both Marg names reach the number."; exit 0;; "CHECK"*"register row there") ;;
  *) echo "!! [1/3] not as expected ($B) - nothing done. Tell Claude."; exit 1;; esac
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
A=$(run apply); echo "[2/3] $A"
case "$A" in "APPLIED found 2 of 2 . links 2") ;; *) U=$(run undo); echo "!! [2/3] not as expected - put back: $U. Tell Claude."; exit 1;; esac
echo "[3/3] S1094_BASS_BOOK_LINK DONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'): Bass Pharma's Marg names now reach the phone book's number. Undo: bash $KDIR/undo_s1094.sh"
