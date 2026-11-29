#!/bin/bash
# install_S996_STAFF_ADVANCE_VIEW.sh -- S996 (the parent, S559, 29-Nov-2026; D1143, his words 14:43-15:57: "to see how much
#   allowance is left in the month, quickly"; absents, late minutes, overtime, fines and allowances in rupees; "50 percent
#   limit to be removed from here"; "overtime is paid").
#   THE STAFF-ADVANCE VIEW: https://attendance.dr-manoj.in/register/salary/advances (owner only, read only):
#   left to give now per staff, the month's money lines, running advances; 'Give now' opens the ledger's New entry filled.
#   FILES (the parent's):  NEW /root/staff_register/advance_view.py
#                          /root/staff_register/staff_register.py 2ddeef43 -> TO (one route, one desk button)
#                          /root/staff_ledger.py                  3a712d08 -> TO (New entry filled from a link, a nav link)
#   salary_policy.py and att_month_report.py are NOT touched. No data is changed by this installer.
#   [1/6] kit sums  [2/6] the FROMs, both pythons compile  [3/6] walk_s996 green on the TO and RED on the live files (the
#   control); both apps' own selftests; live_s996 READ ONLY on the real data: the newest locked month's view = the salary
#   engine's net and the locked sheet, the running month draws, nothing written  [4/6] backups, place, read back
#   [5/6] both services restarted, health 200, the new page asks for a login, logs clean  [6/6] ON.
#   Any red after [4/6] began: every file put back.   DRY=1: [1]-[3] only.   --undo: the files back.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s996kit && \cp -rp /root/deploy/repo/deploy_kits/S996_STAFF_ADVANCE_VIEW /tmp/s996kit && bash /tmp/s996kit/install_S996_STAFF_ADVANCE_VIEW.sh
set -u
KIT="S996_STAFF_ADVANCE_VIEW"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
RDIR="$ROOT/staff_register"; LDIR="${LDIR:-$ROOT/staff_ledger}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; OFFSW="${OFFSW:-/root/deploy/_off/DOCTOR_AUTO_OFF}"
RSVC="${RSVC:-staff-register}"; RPORT="${RPORT:-8044}"; LSVC="${LSVC:-staff-ledger}"; LPORT="${LPORT:-8043}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
A="$RDIR/advance_view.py"; R="$RDIR/staff_register.py"; G="$ROOT/staff_ledger.py"
R_FROM="2ddeef432fd5f6a0ab37070615007766"; G_FROM="3a712d08c7deb30c0f170abc4b328a38"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
A_TO="$(pin to/staff_register/advance_view.py)"; R_TO="$(pin to/staff_register/staff_register.py)"; G_TO="$(pin to/staff_ledger.py)"
RBAK="$R.bak_S996_${R_FROM:0:8}"; GBAK="$G.bak_S996_${G_FROM:0:8}"; AOFF="$A.off_S996"
SCR="$(mktemp -d /tmp/s996_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; OFF_MINE=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hget() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$1" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hget "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$OFF_MINE" = 1 ] && rm -f "$OFFSW"; OFF_MINE=0; [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"
  if [ ! -e "$OFFSW" ]; then mkdir -p "$(dirname "$OFFSW")" && echo "$KIT $(date '+%F %T')" > "$OFFSW" && OFF_MINE=1; fi; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s996"; \cp "$2" "$t" && { [ -f "$1" ] && chmod --reference="$1" "$t" && chown --reference="$1" "$t" || chmod --reference="$R" "$t"; } && mv -f "$t" "$1"; }
put_back() { local bad=0
  if [ "$(m5 "$R")" != "$R_FROM" ]; then { [ "$(m5 "$RBAK")" = "$R_FROM" ] && swap_in "$R" "$RBAK" && [ "$(m5 "$R")" = "$R_FROM" ]; } \
      && say "   staff_register.py back: ${R_FROM:0:8}" || { say "   !! staff_register.py NOT back: $(m8 "$R")"; bad=1; }; fi
  if [ "$(m5 "$G")" != "$G_FROM" ]; then { [ "$(m5 "$GBAK")" = "$G_FROM" ] && swap_in "$G" "$GBAK" && [ "$(m5 "$G")" = "$G_FROM" ]; } \
      && say "   staff_ledger.py back: ${G_FROM:0:8}" || { say "   !! staff_ledger.py NOT back: $(m8 "$G")"; bad=1; }; fi
  if [ -f "$A" ]; then mv -f "$A" "$AOFF" && say "   advance_view.py taken out (kept as $(basename "$AOFF"))" || { say "   !! advance_view.py still in place"; bad=1; }; fi
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart_both() { "$SYSTEMCTL" restart "$RSVC" || true; "$SYSTEMCTL" restart "$LSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart_both
  say "   restarted: register health $(wait200 "$RPORT" /register/health), ledger login $(wait200 "$LPORT" /ledger/login). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart_both; fi
  release; rm -rf "${SCR:?}"; rm -f "$RDIR/.staff_register.py.s996" "$RDIR/.advance_view.py.s996" "$ROOT/.staff_ledger.py.s996"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 NTFY_URL= TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$VPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m5 "$R")" = "$R_FROM" ] && [ "$(m5 "$G")" = "$G_FROM" ] && [ ! -f "$A" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for p in "$R:$R_TO:$R_FROM" "$G:$G_TO:$G_FROM"; do f="${p%%:*}"; rest="${p#*:}"; to="${rest%%:*}"; fr="${rest#*:}"
    h="$(m5 "$f")"; [ "$h" = "$to" ] || [ "$h" = "$fr" ] || stop "!! --undo: $(basename "$f") ${h:0:8} is not S996's (a later kit?) - not undoing. Tell Claude."; done
  [ "$(m5 "$RBAK")" = "$R_FROM" ] && [ "$(m5 "$GBAK")" = "$G_FROM" ] || stop "!! --undo: a backup is not the FROM bytes - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restart_both; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restart_both; h1=$(wait200 "$RPORT" /register/health); h2=$(wait200 "$LPORT" /ledger/login); release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] || { say "!! UNDONE but health $h1 / login $h2 - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (both files back, the view taken out, both services restarted, health 200)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$A_TO" ] && [ -n "$R_TO" ] && [ -n "$G_TO" ] || stop "!! [1/6] TO_PINS.md5 incomplete - nothing installed"
[ "$(m5 to/staff_register/advance_view.py)" = "$A_TO" ] && [ "$(m5 to/staff_register/staff_register.py)" = "$R_TO" ] \
  && [ "$(m5 to/staff_ledger.py)" = "$G_TO" ] || stop "!! [1/6] a TO file is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - STOP. Tell Claude."
[ "$(m5 "$A")" = "$A_TO" ] && [ "$(m5 "$R")" = "$R_TO" ] && [ "$(m5 "$G")" = "$G_TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m5 "$R")" = "$R_FROM" ] || stop "!! [2/6] $R is $(m8 "$R"), not ${R_FROM:0:8} - STOP. Tell Claude."
[ "$(m5 "$G")" = "$G_FROM" ] || stop "!! [2/6] $G is $(m8 "$G"), not ${G_FROM:0:8} - STOP. Tell Claude."
[ -e "$A" ] && stop "!! [2/6] $A already exists ($(m8 "$A")) - STOP. Tell Claude."
[ -f "$RDIR/salary_policy.py" ] && [ -f "$LDIR/ledger.jsonl" ] || stop "!! [2/6] the salary engine or the ledger is missing - STOP. Tell Claude."
for p in "$VPY" "$APY"; do [ -x "$p" ] || continue; for f in to/staff_register/advance_view.py to/staff_register/staff_register.py to/staff_ledger.py; do
  (cd "$SCR" && "$p" -c 'import py_compile,sys; py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$KDIR/$f") \
    || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
say "   [2/6] the ground: staff_register ${R_FROM:0:8} . staff_ledger ${G_FROM:0:8} . advance_view absent; the files compile"
mkdir -p "$SCR/live/staff_register" "$SCR/st" && \cp -p "$R" "$SCR/live/staff_register/staff_register.py" && \cp -p "$G" "$SCR/live/staff_ledger.py" \
  && \cp "$KDIR/to/staff_register/staff_register.py" "$SCR/st/sr.py" && \cp "$KDIR/to/staff_ledger.py" "$SCR/st/sl.py" \
  || stop "!! [3/6] could not lay out the walks - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD walk)"; WR="$($WALK_CMD old)"; ST1="$($WALK_CMD sr)"; ST2="$($WALK_CMD sl)"; LV="$($WALK_CMD live)"; else
  W="$(py "$KDIR/walk_s996.py" "$KDIR/to")"
  WR="$(py "$KDIR/walk_s996.py" "$SCR/live")"
  ST1="$(cd "$SCR/st" && SR_DB_PATH="$SCR/st/t.db" py "$SCR/st/sr.py" --selftest | grep -c '^SELFTEST OK')"
  ST2="$(mkdir -p "$SCR/st/L" && LEDGER_DIR="$SCR/st/L" STAFF_CSV="$SCR/st/L/none.csv" py "$SCR/st/sl.py" --selftest | tail -1)"
  LV="$(py "$KDIR/live_s996.py" "$KDIR/to/staff_register/advance_view.py" "$RDIR")"; fi
echo "$W" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W" | grep FAIL | head -6; stop "!! [3/6] walk_s996 is not all green on the new files - nothing installed. Send a photo to Claude."; }
echo "$WR" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/6] the control (walk_s996 on the live files) did not go red - nothing installed"
[ "$ST1" = 1 ] || stop "!! [3/6] the Staff Register's own selftest failed on the new file - nothing installed. Send a photo to Claude."
echo "$ST2" | grep -q "SELFTEST PASSED" || { echo "$ST2" | tail -2; stop "!! [3/6] the ledger's own selftest failed on the new file - nothing installed. Send a photo to Claude."; }
echo "$LV" | tail -1 | grep -q ", 0 FAIL$" || { echo "$LV" | grep -E "FAIL|^     " | head -10; stop "!! [3/6] the read-only check on the real data is not green - nothing installed. Send a photo to Claude."; }
say "   [3/6] $(echo "$W" | tail -1); control red ($(echo "$WR" | tail -1 | sed 's/^WALK S996: //')); both selftests passed; $(echo "$LV" | tail -1)"
echo "$LV" | grep -E "^     " | sed 's/^/        /'
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
h0=$(hget "$RPORT" /register/health); g0=$(hget "$LPORT" /ledger/login)
[ "$h0" = 200 ] && [ "$g0" = 200 ] || stop "!! [4/6] before the install: register health $h0, ledger login $g0 - nothing installed"
\cp -p "$R" "$RBAK" && chmod 600 "$RBAK" && [ "$(m5 "$RBAK")" = "$R_FROM" ] || stop "!! [4/6] the register backup did not read back - nothing placed"
\cp -p "$G" "$GBAK" && chmod 600 "$GBAK" && [ "$(m5 "$GBAK")" = "$G_FROM" ] || stop "!! [4/6] the ledger backup did not read back - nothing placed"
CHANGED=1
swap_in "$A" "$KDIR/to/staff_register/advance_view.py" && [ "$(m5 "$A")" = "$A_TO" ] || restore "[4/6] advance_view.py did not read back"
swap_in "$R" "$KDIR/to/staff_register/staff_register.py" && [ "$(m5 "$R")" = "$R_TO" ] || restore "[4/6] staff_register.py did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
swap_in "$G" "$KDIR/to/staff_ledger.py" && [ "$(m5 "$G")" = "$G_TO" ] || restore "[4/6] staff_ledger.py did not read back"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: advance_view $(m8 "$A") . staff_register $(m8 "$R") . staff_ledger $(m8 "$G") (backups kept)"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$RSVC" || restore "the register service did not restart"
"$SYSTEMCTL" restart "$LSVC" || restore "the ledger service did not restart"
c1=$(wait200 "$RPORT" /register/health); [ "$c1" = 200 ] || restore "the register's health answers $c1 after the restart"
c2=$(wait200 "$LPORT" /ledger/login); [ "$c2" = 200 ] || restore "the ledger's login page answers $c2 after the restart"
c3=$(hget "$RPORT" /register/salary/advances); case "$c3" in 301|302|303) ;; *) restore "the new page answers $c3 without a login (expected a redirect to the login)";; esac
sleep "${NAP:-3}"
bad=$( { flog "$RSVC"; flog "$LSVC"; } | grep -E "Traceback|SyntaxError" | head -3)
[ -z "$bad" ] || restore "a log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] both restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): register health $c1 . ledger login $c2 . the new page asks for a login ($c3) . logs clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: https://attendance.dr-manoj.in/register/salary/advances (a 'Staff advances' button on the salary desk; 'Advances view' in the ledger)."
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S996_STAFF_ADVANCE_VIEW.sh --undo"
