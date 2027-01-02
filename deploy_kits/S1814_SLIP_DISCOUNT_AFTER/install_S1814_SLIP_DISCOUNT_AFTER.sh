#!/bin/bash
# =============================================================================
#  install_S1814_SLIP_DISCOUNT_AFTER.sh . kit S1814 (2-Jan-2027, the parent session 831, D1799) . the owner's 14:54 and 15:13
#   finance/slip_discount.py NEW              : a discount on a slip already saved, by him or Shavez; above Shavez's limit his OK, on the slip desk
#   finance/parchi_desk.py   559a0773 -> TO   : the Discount button in "Correct", the row's words, the "To settle" box
#   No table, no setting, no crontab line. One restart: clinic-finance. About two minutes.
#   (DRY=1 before bash: everything on copies, NOTHING written.)
# =============================================================================
set -u
KIT="S1814_SLIP_DISCOUNT_AFTER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"; ROOT="${ROOT:-/root}"; FD="$ROOT/finance"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; PORT="${PORT:-8106}"; SVC="clinic-finance"
SCR="$(mktemp -d "${TMPW:-/tmp}/s1814.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; PLACING=0
P0=559a0773; ALLF="slip_discount.py parchi_desk.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
unlock() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
trap 'unlock; rm -rf "${SCR:?}"; for f in $ALLF; do rm -f "$FD/.$f.s1814"; done' EXIT
stop() { say "!! $1 - nothing installed. Send a photo of this screen to Claude."; exit 1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$PORT$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
back() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"; ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" bash "$KDIR/undo_s1814.sh" 2>&1 | sed 's/^/   /'; say "   Send a photo of this screen to Claude."; exit 1; }
sig() { [ "$PLACING" = 1 ] && back "the session was interrupted"; say "!! interrupted - nothing placed"; exit 1; }
trap sig HUP INT TERM
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/5] the kit is corrupt (SUMS.md5)"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "[1/5] KIT_ID.txt names another kit"
ALL=1; for f in $ALLF; do [ -n "$(to $f)" ] && [ "$(m5 "to/$f")" = "$(to $f)" ] || stop "[1/5] to/$f is not at its pin"; [ "$(m5 "$FD/$f")" = "$(to $f)" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK=1; echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken"
else say "!! [1/5] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; fi
h="$(m5 "$FD/parchi_desk.py" | cut -c1-8)"; [ "$h" = "$P0" ] || stop "[2/5] $FD/parchi_desk.py is ${h:-absent}, not $P0: changed after this kit was built"
[ -e "$FD/slip_discount.py" ] && stop "[2/5] $FD/slip_discount.py is already there"
for f in to/*.py walk_s1814.py mutate_s1814.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "[2/5] $f does not compile"; done
[ -s "$LIVE_DB" ] || stop "[2/5] finance.db is not there"
say "[2/5] the live file read at its pin; the kit compiles"
"$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" "$LIVE_DB" "$SCR/base.db" 2>/dev/null; [ -s "$SCR/base.db" ] || stop "[3/5] no copy of finance.db"
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$FD"/*.sql "$1/" 2>/dev/null; \cp -p "$FD"/finance_ui/* "$1/finance_ui/" 2>/dev/null; \cp -p "$FD"/spine/*.py "$FD"/spine/*.json "$1/spine/" 2>/dev/null; }
layout "$SCR/old"; layout "$SCR/new"; \cp to/*.py "$SCR/new/"
w() { rm -f "$SCR"/w.db*; \cp "$SCR/base.db" "$SCR/w.db"; (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc_$(basename "$1")" PYTHONHASHSEED=0 TZ=Asia/Kolkata FINANCE_DB="$SCR/w.db" FIN="$1" DB="$SCR/w.db" \
      USERS_FILE="$ROOT/portal/clinic_users.json" nice -n 10 timeout 600 "$VPY" -B -W ignore "$KDIR/walk_s1814.py" 2>&1); }
N="$(w "$SCR/new")"; echo "$N" | grep -qxF "40 of 40 green" || { echo "$N" | grep -E "^RED|Error|green$" | tail -8 | cut -c1-230; stop "[3/5] the walk is not green"; }
O="$(w "$SCR/old" | grep -c '^RED')"; [ "${O:-0}" -ge 35 ] || stop "[3/5] the control: today's files are red on only ${O:-0}"
MR=""; for m in m1 m2 m3 m4 m5 m6 m7 m8; do \cp "to/slip_discount.py" "$SCR/new/"; "$VPY" "$KDIR/mutate_s1814.py" "$SCR/new" $m >/dev/null || stop "[3/5] mutant $m could not be made"
  n="$(w "$SCR/new" | grep -c '^RED')"; [ "${n:-0}" -ge 1 ] || stop "[3/5] the control: mutant $m is not red"; MR="$MR $m:$n"; done
say "[3/5] the walk 40/40 on a copy of today's database; today's files $O red (the control); mutants$MR red"
[ "${DRY:-0}" = 1 ] && { say "-- DRY RUN: nothing written"; exit 0; }
PLACING=1
b="$FD/parchi_desk.py.bak_S1814_$P0"; \cp -p "$FD/parchi_desk.py" "$b" && [ "$(m5 "$b" | cut -c1-8)" = "$P0" ] || back "the backup"
for f in $ALLF; do cat "to/$f" > "$FD/.$f.s1814" && chmod --reference="$FD/parchi_desk.py" "$FD/.$f.s1814"; chown --reference="$FD/parchi_desk.py" "$FD/.$f.s1814" 2>/dev/null; [ "$(m5 "$FD/.$f.s1814")" = "$(to $f)" ] || back "staging $f"; done
for f in $ALLF; do mv -f "$FD/.$f.s1814" "$FD/$f" && [ "$(m5 "$FD/$f")" = "$(to $f)" ] || back "placing $f"; done
[ "${RED:-}" = 4 ] && back "rehearsal at 4"
say "[4/5] two files placed and read back (backup .bak_S1814_$P0)"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$SVC"; h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h="$(hz /finance/healthz)"; [ "$h" = 200 ] && break; done
[ "$h" = 200 ] || back "finance after the restart: $h"
sleep "${NAP:-3}"; B="$(slog | grep -E "Traceback|(slip_discount|slip_balance|parchi_desk|desk_money|slip_correct) NOT mounted" | head -1 | cut -c1-140)"; [ -z "$B" ] || back "the service log: $B"
for p in /finance/slips/desk /finance/slips/desk/api/state; do h="$(hz $p)"; case "$h" in 404|000|5*) back "$p answers $h";; esac; done
[ "${RED:-}" = 5 ] && back "rehearsal at 5"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1814.sh"
