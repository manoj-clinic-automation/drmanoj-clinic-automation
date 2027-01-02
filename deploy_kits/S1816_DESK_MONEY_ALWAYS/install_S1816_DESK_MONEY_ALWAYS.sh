#!/bin/bash
# =============================================================================
#  install_S1816_DESK_MONEY_ALWAYS.sh . kit S1816 (2-Jan-2027, the parent session 831, D1801) . the owner's 17:24
#   finance/desk_place.py    204698a8 -> TO   : his opening of the plain slip desk lands on his Slip desk, where the money strip is
#   finance/parchi_desk.py   0867d1d2 -> TO   : the Correct card on the Fold ends above the way-back button
#   No table, no setting, no crontab line. One restart: clinic-finance. About two minutes.
#   (DRY=1 before bash: everything on copies, NOTHING written.)
# =============================================================================
set -u
KIT="S1816_DESK_MONEY_ALWAYS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"; ROOT="${ROOT:-/root}"; FD="$ROOT/finance"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; PORT="${PORT:-8106}"; SVC="clinic-finance"
SCR="$(mktemp -d "${TMPW:-/tmp}/s1816.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; PLACING=0
ALLF="desk_place.py parchi_desk.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
from() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/FROM_PINS.md5"; }
to() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
unlock() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
trap 'unlock; rm -rf "${SCR:?}"; for f in $ALLF; do rm -f "$FD/.$f.s1816"; done' EXIT
stop() { say "!! $1 - nothing installed. Send a photo of this screen to Claude."; exit 1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$PORT$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
back() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"; ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" bash "$KDIR/undo_s1816.sh" 2>&1 | sed 's/^/   /'; say "   Send a photo of this screen to Claude."; exit 1; }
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
for f in $ALLF; do h="$(m5 "$FD/$f" | cut -c1-8)"; [ -n "$h" ] && [ "$h" = "$(from $f)" ] || stop "[2/5] $FD/$f is ${h:-absent}, not $(from $f): changed after this kit was built"; done
for f in to/*.py walk_s1816.py mutate_s1816.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "[2/5] $f does not compile"; done
[ -s "$LIVE_DB" ] || stop "[2/5] finance.db is not there"
say "[2/5] the live files read at their pins; the kit compiles"
"$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" "$LIVE_DB" "$SCR/base.db" 2>/dev/null; [ -s "$SCR/base.db" ] || stop "[3/5] no copy of finance.db"
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$FD"/*.sql "$1/" 2>/dev/null; \cp -p "$FD"/finance_ui/* "$1/finance_ui/" 2>/dev/null; \cp -p "$FD"/spine/*.py "$FD"/spine/*.json "$1/spine/" 2>/dev/null; }
layout "$SCR/old"; layout "$SCR/new"; \cp to/*.py "$SCR/new/"
w() { rm -f "$SCR"/w.db*; \cp "$SCR/base.db" "$SCR/w.db"; (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc_$(basename "$1")" PYTHONHASHSEED=0 TZ=Asia/Kolkata FINANCE_DB="$SCR/w.db" FIN="$1" DB="$SCR/w.db" \
      USERS_FILE="$ROOT/portal/clinic_users.json" nice -n 10 timeout 600 "$VPY" -B -W ignore "$KDIR/walk_s1816.py" 2>&1); }
N="$(w "$SCR/new")"; echo "$N" | grep -qxF "15 of 15 green" || { echo "$N" | grep -E "^RED|Error|green$" | tail -8 | cut -c1-230; stop "[3/5] the walk is not green"; }
O="$(w "$SCR/old" | grep -c '^RED')"; [ "${O:-0}" -ge 6 ] || stop "[3/5] the control: today's files are red on only ${O:-0}"
MR=""; for m in m1 m2 m3 m4 m5; do \cp to/*.py "$SCR/new/"; "$VPY" "$KDIR/mutate_s1816.py" "$SCR/new" $m >/dev/null || stop "[3/5] mutant $m could not be made"
  n="$(w "$SCR/new" | grep -c '^RED')"; [ "${n:-0}" -ge 1 ] || stop "[3/5] the control: mutant $m is not red"; MR="$MR $m:$n"; done
say "[3/5] the walk 15/15 on a copy of today's database; today's files $O red (the control); mutants$MR red"
[ "${DRY:-0}" = 1 ] && { say "-- DRY RUN: nothing written"; exit 0; }
PLACING=1
for f in $ALLF; do p="$(from $f)"; b="$FD/$f.bak_S1816_$p"; \cp -p "$FD/$f" "$b" && [ "$(m5 "$b" | cut -c1-8)" = "$p" ] || back "the backup of $f"; done
for f in $ALLF; do cat "to/$f" > "$FD/.$f.s1816" && chmod --reference="$FD/parchi_desk.py" "$FD/.$f.s1816"; chown --reference="$FD/parchi_desk.py" "$FD/.$f.s1816" 2>/dev/null; [ "$(m5 "$FD/.$f.s1816")" = "$(to $f)" ] || back "staging $f"; done
for f in $ALLF; do mv -f "$FD/.$f.s1816" "$FD/$f" && [ "$(m5 "$FD/$f")" = "$(to $f)" ] || back "placing $f"; done
[ "${RED:-}" = 4 ] && back "rehearsal at 4"
say "[4/5] two files placed and read back (backups .bak_S1816_*)"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$SVC"; h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h="$(hz /finance/healthz)"; [ "$h" = 200 ] && break; done
[ "$h" = 200 ] || back "finance after the restart: $h"
sleep "${NAP:-3}"; B="$(slog | grep -E "Traceback|(desk_place|slip_discount|slip_balance|parchi_desk|desk_money|slip_correct) NOT mounted" | head -1 | cut -c1-140)"; [ -z "$B" ] || back "the service log: $B"
for p in /finance/slips/desk /finance/slips/desk/api/state; do h="$(hz $p)"; case "$h" in 404|000|5*) back "$p answers $h";; esac; done
[ "${RED:-}" = 5 ] && back "rehearsal at 5"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1816.sh"
