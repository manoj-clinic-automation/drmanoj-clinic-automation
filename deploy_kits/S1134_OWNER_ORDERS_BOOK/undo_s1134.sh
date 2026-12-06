#!/bin/bash
# undo_s1134.sh · kit S1134_OWNER_ORDERS_BOOK -- porders.py back from its .bak_S1134_* copy, owner_book.py taken out, 'owner' taken out of
# the setting book.pages (every other page named there is left as it is), then clinic-finance restarted. Refused when a file has changed since.
set -u
KIT="S1134_OWNER_ORDERS_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/porders.py 13552087"); NEWF=("finance/owner_book.py")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
n_back=0; for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && n_back=$((n_back+1)); done
if [ "$n_back" = 1 ] && [ ! -e "$ROOT/${NEWF[0]}" ]; then echo "$KIT: nothing to undo"; exit 0; fi
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is not S1134's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ -f "$ROOT/$n.bak_S1134_$p" ] || { echo "!! $ROOT/$n.bak_S1134_$p is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n.bak_S1134_$p" "$ROOT/$n"; echo "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
for n in "${NEWF[@]}"; do rm -f "$ROOT/$n" && echo "   $n taken out"; done
"$VPY" -c "
import sqlite3,sys
c=sqlite3.connect(sys.argv[1], timeout=30); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
v=','.join(p for p in str((r[0] if r else '') or '').split(',') if p.strip() and p.strip().lower()!='owner')
c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (v,)); c.commit(); print(\"   book.pages now '%s'\" % v)" "$LIVE_DB"
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
