#!/bin/bash
# install_S999_REGISTER_REFUND.sh -- S999 (the parent, S561, 29-Nov-2026; D1109 screen 2 of the six, his "ok" 13:42 28-Nov, FINAL):
#   THE REGISTER'S OWN REFUND LINE. The register is entered as written in the book -- what was taken, and "Cash wapas diye" on its
#   own line; the desk's refunds of the day are shown beside it as one question ("Haan, Rs X likha hai" / "Register mein nahi
#   hai"); a difference between the two is ONE card for Shavez on the day check. The match runs gross minus refunds on both sides;
#   the refund comes off the cash in the drawer, UPI as received. Closes F-1813: the day check and the evening check name S998's
#   rows (an OPD consultation's discount / part refund, item_id NULL; a part refund on an X-ray / procedure line, refund_t cash).
#   A day saved before this kit (net) is read exactly as before.
#   FILES (the parent's): /root/finance/clinic_register.py 42a81900 . day_check.py baca5f66 . evening_check.py 9b1e1c8b .
#   clinic_money.py 76a05410 (TO_PINS.md5). Two columns are ADDED to clinic_register_day on first use (refund_cash_p,
#   refund_line; default 0 -- every existing day stays net). clinic-finance is restarted (seconds). No data is changed.
#   [1/6] kit sums  [2/6] the ground (each FROM)  [3/6] make_s999.py remakes the four TOs from the live bytes; walk_s999 green on
#   the live code with the TO laid over it, RED on the live code as it is (the control) -- both on a COPY of the live database
#   (made-up slips on future days, counts only); shape_s999: every register day before 29-Nov read the same by FROM and TO
#   [4/6] backups, place, read back  [5/6] clinic-finance restarted, healthz 200, the register answers, the log clean  [6/6] ON.
#   Any red after [4/6] began: every file put back.  DRY=1: [1]-[3] only.  --undo: the four files back (the columns stay, unread).
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s999kit && \cp -rp /root/deploy/repo/deploy_kits/S999_REGISTER_REFUND /tmp/s999kit && bash /tmp/s999kit/install_S999_REGISTER_REFUND.sh
set -u
KIT="S999_REGISTER_REFUND"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="clinic_register.py day_check.py evening_check.py clinic_money.py"
declare -A FROM=( [clinic_register.py]=42a81900 [day_check.py]=baca5f66 [evening_check.py]=9b1e1c8b [clinic_money.py]=76a05410 )
SCR="$(mktemp -d /tmp/s999_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$FD/$1.bak_S999_${FROM[$1]}"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s999"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$FD/$f" "$(bak "$f")" && [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$FD/$f")"; bad=1; fi; done
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$FD/.$f.s999"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for f in $FILES; do [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] || all_from=0; done
  [ "$all_from" = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for f in $FILES; do h="$(m5 "$FD/$f")"; [ "$h" = "$(pin "to/$f")" ] || [ "${h:0:8}" = "${FROM[$f]}" ] \
      || stop "!! --undo: $f ${h:0:8} is not S999's (a later change?) - not undoing. Tell Claude."
    [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: $FSVC did not restart - tell Claude"; exit 1; }
  h="$(wait200)"; sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -1); FINISHED=1; release
  [ "$h" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance healthz $h ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  nd=$("$APY" -c "import sqlite3,sys;c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);cols=[r[1] for r in c.execute('PRAGMA table_info(clinic_register_day)')];print(c.execute('SELECT COUNT(*) FROM clinic_register_day WHERE refund_line=1 AND refund_cash_p>0').fetchone()[0] if 'refund_line' in cols else 0)" "$LIVE_DB" 2>/dev/null || echo "?")
  say "$KIT: UNDONE ($FSVC restarted, finance healthz $h, the log clean). $nd day(s) were saved with a refund on the line: the old code reads their cells as taken (gross) and does not take the refund off - tell Claude if that is not 0."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
for x in "$APY" "$VPY"; do [ -x "$x" ] || stop "!! [2/6] $x is not there - STOP. Tell Claude."; done
[ -f "$LIVE_DB" ] && [ -f "$FD/slip_adjust.py" ] && [ -f "$FD/desk_money.py" ] || stop "!! [2/6] the database or S998's desk is missing - STOP. Tell Claude."
all_to=1; for f in $FILES; do [ "$(m5 "$FD/$f")" = "$(pin "to/$f")" ] || all_to=0; done
[ "$all_to" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$FD/$f")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $FD/$f is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: clinic_register ${FROM[clinic_register.py]} . day_check ${FROM[day_check.py]} . evening_check ${FROM[evening_check.py]} . clinic_money ${FROM[clinic_money.py]}"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/remade" "$SCR/fromset" "$SCR/db"
\cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD"/*.py "$SCR/old/" || stop "!! [3/6] could not lay out the walk - nothing installed"
for f in $FILES; do \cp -p "$FD/$f" "$SCR/fromset/$f"; done
py "$APY" "$KDIR/make_s999.py" "$SCR/fromset" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s999.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
for f in $FILES; do \cp "$KDIR/to/$f" "$SCR/new/$f"; done
for x in "$APY" "$VPY"; do for f in $FILES; do (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/$f") || stop "!! [3/6] $f does not compile under $x - nothing installed"; done; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; SH="$($WALK_CMD shape)"; else
  W="$(py "$VPY" "$KDIR/walk_s999.py" "$SCR/new" "$LIVE_DB" new "$SCR/db")"
  WC="$(py "$VPY" "$KDIR/walk_s999.py" "$SCR/old" "$LIVE_DB" old "$SCR/db")"
  py "$VPY" "$KDIR/shape_s999.py" "$SCR/old" "$LIVE_DB" "$SCR/db/from.json" >/dev/null
  py "$VPY" "$KDIR/shape_s999.py" "$SCR/new" "$LIVE_DB" "$SCR/db/to.json" >/dev/null
  SH="$(py "$APY" "$KDIR/shape_cmp_s999.py" "$SCR/db/from.json" "$SCR/db/to.json")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s999 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
echo "$SH" | grep -q "^SHAPE999 PASS" || { echo "$SH" | tail -3; stop "!! [3/6] the real days are not read the same - nothing installed. Send a photo to Claude."; }
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes; $(echo "$SH" | grep '^SHAPE999' | cut -c1-150)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for f in $FILES; do \cp -p "$FD/$f" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in $FILES; do swap_in "$FD/$f" "$KDIR/to/$f" && [ "$(m5 "$FD/$f")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"
  [ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: clinic_register $(m8 "$FD/clinic_register.py") . day_check $(m8 "$FD/day_check.py") . evening_check $(m8 "$FD/evening_check.py") . clinic_money $(m8 "$FD/clinic_money.py") (backups kept)"
T0="$(date +%s)"; restart || restore "$FSVC did not restart"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/clinic/register/list); case "$d1" in 404|000|5*) restore "the register answers $d1";; esac
d2=$(door /finance/clinic/match); case "$d2" in 404|000|5*) restore "the morning match answers $d2";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . the register $d1 . the match $d2 (login-gated) . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: the 'Cash wapas diye' line on the register, from the next day entered (https://followup.dr-manoj.in/finance/clinic/register)"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S999_REGISTER_REFUND.sh --undo"
