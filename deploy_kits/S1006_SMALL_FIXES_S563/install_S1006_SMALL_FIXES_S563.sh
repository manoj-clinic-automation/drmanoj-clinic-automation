#!/bin/bash
# install_S1006_SMALL_FIXES_S563.sh -- S1006 (the parent, S563, 30-Nov-2026): FIVE SMALL FIXES, no new page, no new table.
#   (1) a pending chhoot / radd on a VOID slip leaves his Chhoot / Radd manzoori list and the pending sums; the seven that waited for
#       ever are marked 'replaced' (void_pending.py, the ids kept for --undo) and the list's own Hatao now takes them back too;
#   (2) F-1775: the headings "Procedures", "X-ray list", "Procedures & prices"; a save on his X-rays page's Prices tab without
#       JavaScript (and its Add form) comes back to the X-rays page; the month page's X-rays links go to the X-ray list;
#   (3) F-1785: cert_land reads 'VirtualHost' / 'vhRoot' in any case; phone_check waits 420 s for the clinic doctor (was 240);
#   (4) F-1774: the nightly code bundle carries /root/deploy/cert_doctor.py.
#   FILES (the parent's; TO_PINS.md5): /root/finance/slip_log.py 2f8867bd . slip_adjust.py 45bc8be5 . phone_check.py d881a873 . clinic_lists.py f24aea0c .
#   owner_sheets.py 5c6d94f1 . month_read.py d4e5cb02 . /root/wa/cert_land.py 0d7c6942 . /root/state_backup/code_bundle.py 2f474dba.
#   clinic-finance is restarted (seconds). Data: only the void slips' waiting entries (state pending -> replaced). Any hour.
#   [1/6] kit sums  [2/6] the ground (each FROM)  [3/6] make_s1006.py remakes the seven TOs from the live bytes; walk_s1006 green on
#   the live code with the TO laid over it, RED on the live code as it is (the control); live_s1006 on a COPY of the live database
#   and the box's own web-server config (read only)  [4/6] backups, place, read back  [5/6] clinic-finance restarted, healthz 200,
#   the pages answer, the log clean  [6/6] ON.  Any red after [4/6] began: every file put back.  DRY=1: [1]-[3].  --undo: all back.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1006kit && \cp -rp /root/deploy/repo/deploy_kits/S1006_SMALL_FIXES_S563 /tmp/s1006kit && bash /tmp/s1006kit/install_S1006_SMALL_FIXES_S563.sh
set -u
KIT="S1006_SMALL_FIXES_S563"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="slip_log.py slip_adjust.py phone_check.py clinic_lists.py owner_sheets.py month_read.py cert_land.py code_bundle.py"
declare -A FROM=( [slip_log.py]=2f8867bd [slip_adjust.py]=45bc8be5 [phone_check.py]=d881a873 [clinic_lists.py]=f24aea0c [owner_sheets.py]=5c6d94f1
                  [month_read.py]=d4e5cb02 [cert_land.py]=0d7c6942 [code_bundle.py]=2f474dba )
declare -A HOME_OF=( [slip_log.py]="$FD" [slip_adjust.py]="$FD" [phone_check.py]="$FD" [clinic_lists.py]="$FD" [owner_sheets.py]="$FD" [month_read.py]="$FD"
                     [cert_land.py]="$ROOT/wa" [code_bundle.py]="$ROOT/state_backup" )
IDS="$FD/s1006_void_ids.txt"
SCR="$(mktemp -d /tmp/s1006_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
at() { echo "${HOME_OF[$1]}/$1"; }
bak() { echo "${HOME_OF[$1]}/$1.bak_S1006_${FROM[$1]}"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1006"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$(at "$f")")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(at "$f")" "$(bak "$f")" && [ "$(m8 "$(at "$f")")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(at "$f")")"; bad=1; fi; done
  o=$(py "$APY" "$KDIR/void_pending.py" --undo "$LIVE_DB" "$IDS") && say "   the void slips' entries put back ($o)" \
    || { say "   !! the void slips' entries NOT put back: $o"; bad=1; }
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "${HOME_OF[$f]}/.$f.s1006"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for f in $FILES; do [ "$(m8 "$(at "$f")")" = "${FROM[$f]}" ] || all_from=0; done
  mk="$(py "$APY" "$KDIR/void_pending.py" --marked "$LIVE_DB" 2>/dev/null | tail -1)"
  [ "$all_from" = 1 ] && [ "${mk:-0}" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for f in $FILES; do h="$(m5 "$(at "$f")")"; [ "$h" = "$(pin "to/$f")" ] || [ "${h:0:8}" = "${FROM[$f]}" ] \
      || stop "!! --undo: $f ${h:0:8} is not S1006's (a later change?) - not undoing. Tell Claude."
    [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: $FSVC did not restart - tell Claude"; exit 1; }
  h="$(wait200)"; sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -1); FINISHED=1; release
  [ "$h" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance healthz $h ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC restarted, finance healthz $h, the log clean)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
for x in "$APY" "$VPY"; do [ -x "$x" ] || stop "!! [2/6] $x is not there - STOP. Tell Claude."; done
[ -f "$LIVE_DB" ] && [ -f "$FD/slip_log.py" ] || stop "!! [2/6] the database or the slips are missing - STOP. Tell Claude."
all_to=1; for f in $FILES; do [ "$(m5 "$(at "$f")")" = "$(pin "to/$f")" ] || all_to=0; done
[ "$all_to" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$(at "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(at "$f") is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: $(for f in $FILES; do printf '%s %s . ' "${f%.py}" "${FROM[$f]}"; done)"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/remade" "$SCR/fromset"
\cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD"/*.py "$SCR/old/" || stop "!! [3/6] could not lay out the walk - nothing installed"
for f in $FILES; do \cp -p "$(at "$f")" "$SCR/fromset/$f" && \cp -p "$(at "$f")" "$SCR/old/$f" || stop "!! [3/6] could not read $f - nothing installed"; done
py "$APY" "$KDIR/make_s1006.py" "$SCR/fromset" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1006.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
for f in $FILES; do \cp "$KDIR/to/$f" "$SCR/new/$f"; done
for x in "$APY" "$VPY"; do for f in $FILES; do (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/$f") || stop "!! [3/6] $f does not compile under $x - nothing installed"; done; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; LV="$($WALK_CMD live)"; else
  W="$(py "$VPY" "$KDIR/walk_s1006.py" "$SCR/new")"
  WC="$(py "$VPY" "$KDIR/walk_s1006.py" "$SCR/old")"
  LV="$(py "$VPY" "$KDIR/live_s1006.py" "$SCR/new" "$LIVE_DB" "$SCR")"; fi
echo "$W" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1006 is not all green here - nothing installed. Send a photo to Claude."; }
echo "$WC" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
echo "$LV" | tail -1 | grep -q ", 0 FAIL$" || { echo "$LV" | grep -E "FAIL|LIVE1006|Error" | head -6; stop "!! [3/6] the check on a copy of the live data is not green - nothing installed. Send a photo to Claude."; }
say "   [3/6] $(echo "$W" | tail -1); control red ($(echo "$WC" | tail -1 | cut -c1-60)); TOs remade from the live bytes; $(echo "$LV" | grep '^LIVE1006 ' | head -1); $(echo "$LV" | grep '^LIVE1006-cert' | head -1)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for f in $FILES; do \cp -p "$(at "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in $FILES; do swap_in "$(at "$f")" "$KDIR/to/$f" && [ "$(m5 "$(at "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"
  [ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$; done
VP=$(py "$APY" "$KDIR/void_pending.py" --apply "$LIVE_DB" "$IDS") && [ -f "$IDS" ] || restore "[4/6] the void slips' waiting entries could not be closed: $VP"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: $(for f in $FILES; do printf '%s %s . ' "${f%.py}" "$(m8 "$(at "$f")")"; done)(backups kept); $VP (ids kept in $IDS)"
T0="$(date +%s)"; restart || restore "$FSVC did not restart"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for p in /finance/slips/discounts /finance/clinic/sheets /finance/slips/lists/proc /finance/slips/xray /finance/slips/revenue; do
  d=$(door "$p"); case "$d" in 404|000|5*) restore "$p answers $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . five pages answer (login-gated) . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: his Chhoot / Radd manzoori list without the void slips' entries; the headings; cert_land, phone_check, the nightly bundle"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S1006_SMALL_FIXES_S563.sh --undo"
