#!/bin/bash
# undo_s1127.sh · kit S1127_DARPAN_TAB_BOOK -- darpan_kal.py / .html back from their .bak_S1127_* copies, darpan_book.py taken out, book.pages back
# to what it was before the install (logs/s1127_book_pages_was.txt), then clinic-finance restarted. Refused when a file has changed since.
set -u
KIT="S1127_DARPAN_TAB_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/darpan_kal.py 3b3744f7" "finance/darpan_kal.html 89cae82f"); NEWF=("finance/darpan_book.py")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
n_back=0; for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && n_back=$((n_back+1)); done
if [ "$n_back" = 2 ] && [ ! -e "$ROOT/${NEWF[0]}" ]; then echo "$KIT: nothing to undo"; exit 0; fi
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is not S1127's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ -f "$ROOT/$n.bak_S1127_$p" ] || { echo "!! $ROOT/$n.bak_S1127_$p is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n.bak_S1127_$p" "$ROOT/$n"; echo "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
for n in "${NEWF[@]}"; do rm -f "$ROOT/$n" && echo "   $n taken out"; done
WAS="$(cat "$ROOT/finance/logs/s1127_book_pages_was.txt" 2>/dev/null || echo '')"
"$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=30); c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (sys.argv[2],)); c.commit()" "$LIVE_DB" "$WAS" && echo "   book.pages back to '$WAS'"
"${SYSTEMCTL:-systemctl}" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
