#!/bin/bash
# rehearse_s1090.sh -- the installer on a MADE-UP root (never /root): a copy of the bundle's /root/finance (+ spine/) with S1089's three files,
# a database copy, a spine copy and a stand-in crontab (a file). Steps, one per call: dry . red4 . red5 . install (+ again) . undo (+ again)
# . later (undo refused after a later change) . from (a file not at its FROM pin refused) . sum.
# usage: bash rehearse_s1090.sh BUNDLE_ROOT S1089_KIT DB_COPY SPINE_COPY STEP
set -u; KD="$(cd "$(dirname "$0")" && pwd)"; BR="$1"; K89="$2"; DBC="$3"; SPC="$4"; STEP="$5"
T="${TMPDIR:-/tmp}/r1090"; LOGF="${TMPDIR:-/tmp}/r1090.log"; CT="${TMPDIR:-/tmp}/r1090_crontab"; CF="${TMPDIR:-/tmp}/r1090_cron.txt"
printf '#!/bin/sh\nif [ "$1" = "-l" ]; then cat "%s" 2>/dev/null; else cat > "%s"; fi\n' "$CF" "$CF" > "$CT"; chmod +x "$CT"
chk() { if eval "$2"; then echo "ok   $1" | tee -a "$LOGF"; else echo "RED  $1" | tee -a "$LOGF"; fi; }
mk() { rm -rf "$T"; mkdir -p "$T/root/finance" "$T/root/shared"; cp -rp "$BR/root/finance/." "$T/root/finance/"; cp -p "$BR"/root/shared/*.py "$T/root/shared/" 2>/dev/null
  cp -p "$K89"/stock_record.py "$K89"/item_ledger.py "$K89"/data_doctor.py "$T/root/finance/"; rm -f "$T/root/finance/order_book.py"
  cp "$DBC" "$T/root/finance/finance.db"; mkdir -p "$T/root/finance/spine"; cp "$SPC" "$T/root/finance/spine/spine.db"
  printf '# m h dom mon dow command\n20 0 * * * cd /root/finance && python3 -B data_doctor.py run # S1085_DATA_DOCTOR\n' > "$CF"; }
export ROOT="$T/root" LOCK="$T/lock" VPY="${VPY:-python3}" CRONTAB="$CT" TMPW="${TMPDIR:-/tmp}"
I="$KD/install_S1090_ORDER_BOOK_SHADOW.sh"; U="$KD/undo_s1090.sh"
dd() { md5sum "$ROOT/finance/data_doctor.py" | cut -c1-32; }
from_ok() { [ "$(dd)" = "$(awk '$2=="finance/data_doctor.py"{print $1}' "$KD/FROM_PINS.md5")" ] && [ ! -f "$ROOT/finance/order_book.py" ] && [ "$(grep -c S1090_ORDER_BOOK "$CF")" = 0 ]; }
to_ok() { [ "$(dd)" = "$(awk '$2=="finance/data_doctor.py"{print $1}' "$KD/TO_PINS.md5")" ] && [ -f "$ROOT/finance/order_book.py" ] && [ "$(grep -c S1090_ORDER_BOOK "$CF")" = 2 ]; }
rows() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute('SELECT COUNT(*) FROM order_book_line').fetchone()[0])" "$ROOT/finance/finance.db" 2>/dev/null || echo 0; }
case "$STEP" in
dry)  : > "$LOGF"; mk; o=$(DRY=1 bash "$I" 2>&1); echo "$o" | grep "\[3/6\]" | cut -c1-200; chk "R1 DRY=1: every gate green, nothing written" '[[ "$o" == *"DRY RUN: every gate"* ]] && from_ok && [ ! -e "$LOCK" ] && [ "$(rows)" = 0 ]';;
red4) mk; o=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "R2 a forced red at [4/6]: data_doctor back, order_book set aside, the crontab as it was" '[[ "$o" == *"putting it back"* ]] && from_ok && [ ! -e "$LOCK" ]';;
red5) mk; o=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "R3 a forced red at [5/6] (after the first live build): everything back" '[[ "$o" == *"putting it back"* ]] && from_ok';;
install) mk; o=$(bash "$I" 2>&1); echo "$o" | grep -E "\[5/6\]|line 36|I-8|\[6/6\]" | cut -c1-200; chk "R4 install: INSTALLED, both files at TO, two crontab lines, the book built" '[[ "$o" == *"S1090_ORDER_BOOK_SHADOW INSTALLED"* ]] && to_ok && [ "$(rows)" -gt 100 ]'
  o=$(bash "$I" 2>&1); chk "R5 again: ALREADY INSTALLED" '[[ "$o" == *"ALREADY INSTALLED"* ]]';;
undo) o=$(bash "$U" 2>&1); echo "$o" | tail -1 | cut -c1-200; chk "R6 undo: data_doctor S1089's again, order_book set aside, no crontab line" '[[ "$o" == *"UNDONE"* ]] && from_ok'
  o=$(bash "$U" 2>&1); chk "R7 undo again: nothing to undo" '[[ "$o" == *"nothing to undo"* ]]';;
later) mk; bash "$I" >/dev/null 2>&1; echo "# a later kit" >> "$ROOT/finance/order_book.py"; o=$(bash "$U" 2>&1); chk "R8 undo refused after a later change" '[[ "$o" == *"a later change"* ]]';;
from) mk; echo "# someone's" >> "$ROOT/finance/data_doctor.py"; o=$(bash "$I" 2>&1); chk "R9 data_doctor not at its FROM pin: STOP at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"changed after this kit"* ]] && [ ! -f "$ROOT/finance/order_book.py" ] && [ ! -e "$LOCK" ]';;
sum) g=$(grep -c "^ok" "$LOGF"); n=$(grep -c "^ok\|^RED" "$LOGF"); rm -rf "$T" "$CT" "$CF"; echo "S1090 rehearsal $g/$n";;
esac
