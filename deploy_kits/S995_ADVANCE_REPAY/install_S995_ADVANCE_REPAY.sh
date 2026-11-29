#!/bin/bash
# install_S995_ADVANCE_REPAY.sh -- S995 (the parent, S557, 29-Nov-2026; his words 14:57-15:08: Surendra's 29-Nov advance showed
#   December, not November; "i shd get to fill instalments, how many, same amount or different amounts"; "there is no way for
#   correction entry"; "only narration is sufficient").
#   The Staff Ledger: the New entry form asks HOW an advance is recovered (all from one month / instalments: how many, from which
#   month, the same or his own amounts); an untouched advance gets 'Change repayment' and 'Cancel - wrong entry'; a SPECIAL advance
#   with its narration owes no signed application; the statement's 'Every advance' line says the truth when an advance waits.
#   FILE: /root/staff_ledger.py   0086a952 -> TO  (the parent's). No data is changed by this installer.
#   [1/6] kit sums  [2/6] the FROM  [3/6] on a COPY of the ledger: walk_s995 green on the TO and RED on the live file (the control),
#   the app's own selftest green on the TO, the next close's dry run IDENTICAL on FROM and TO, every page 200  [4/6] backup, swap,
#   read-back  [5/6] restart, the login page 200, the log clean  [6/6] ON.  Any red after [4/6] began: the file put back.
#   DRY=1: [1]-[3].  --undo: the file back (any repayment he changed stays on its advance; the old app reads it as a schedule).
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s995kit && \cp -rp /root/deploy/repo/deploy_kits/S995_ADVANCE_REPAY /tmp/s995kit && bash /tmp/s995kit/install_S995_ADVANCE_REPAY.sh
set -u
KIT="S995_ADVANCE_REPAY"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; LDIR="${LDIR:-$ROOT/staff_ledger}"; SCSV="${SCSV:-$ROOT/staff_master.csv}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; OFFSW="${OFFSW:-/root/deploy/_off/DOCTOR_AUTO_OFF}"
PORT="${PORT:-8043}"; SVC="${SVC:-staff-ledger}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
P="$ROOT/staff_ledger.py"; P_FROM="0086a9525c25044c1c1f6f39bb5b5a93"; P_TO="$(awk '$2=="to/staff_ledger.py"{print $1}' "$KDIR/TO_PINS.md5")"
PBAK="$P.bak_S995_${P_FROM:0:8}"
SCR="$(mktemp -d /tmp/s995_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; OFF_MINE=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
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
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s995"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m5 "$P")" = "$P_FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m5 "$PBAK")" = "$P_FROM" ] && swap_in "$P" "$PBAK" && [ "$(m5 "$P")" = "$P_FROM" ]; then say "   staff_ledger.py back: ${P_FROM:0:8}"; CHANGED=0; return 0; fi
  say "   !! staff_ledger.py NOT back: $(m8 "$P") (backup $(m8 "$PBAK"))"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; "$SYSTEMCTL" restart "$SVC" || true
  say "   $SVC restarted, login page $(wait200 "$PORT" /ledger/login). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$SVC" || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$ROOT/.staff_ledger.py.s995"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 NTFY_URL= TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$VPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  hp="$(m5 "$P")"
  [ "$hp" = "$P_FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$hp" = "$P_TO" ] || stop "!! --undo: staff_ledger ${hp:0:8} is not S995's (a later kit?) - not undoing. Tell Claude."
  [ "$(m5 "$PBAK")" = "$P_FROM" ] || stop "!! --undo: the backup is not the FROM bytes - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { "$SYSTEMCTL" restart "$SVC" || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  "$SYSTEMCTL" restart "$SVC" || true; h1=$(wait200 "$PORT" /ledger/login); release
  [ "$h1" = 200 ] || { say "!! UNDONE but the login page answers $h1 - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($SVC restarted, login page $h1; repayments already changed stay on their advances)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$P_TO" ] && [ "$(m5 "$KDIR/to/staff_ledger.py")" = "$P_TO" ] || stop "!! [1/6] the kit's TO file is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - STOP. Tell Claude."
[ "$(m5 "$P")" = "$P_TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m5 "$P")" = "$P_FROM" ] || stop "!! [2/6] $P is $(m8 "$P"), not ${P_FROM:0:8} - STOP. Tell Claude."
[ -f "$LDIR/ledger.jsonl" ] || stop "!! [2/6] $LDIR/ledger.jsonl is missing - STOP. Tell Claude."
say "   [2/6] the ground: staff_ledger ${P_FROM:0:8}"
mkdir -p "$SCR/led" "$SCR/st" && \cp -rp "$LDIR"/. "$SCR/led/" && chmod -R go-rwx "$SCR/led" \
  && \cp -p "$P" "$SCR/live_staff_ledger.py" && \cp "$KDIR/to/staff_ledger.py" "$SCR/new_staff_ledger.py" \
  || stop "!! [3/6] could not lay out the walks - nothing installed"
(cd "$SCR" && "$VPY" -c 'import py_compile,sys; py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new_staff_ledger.py") \
  || stop "!! [3/6] the file does not compile - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD walk)"; WR="$($WALK_CMD old)"; ST="$($WALK_CMD self)"; LV="$($WALK_CMD live)"; else
  W="$(py "$KDIR/walk_s995.py" "$SCR/new_staff_ledger.py")"
  WR="$(py "$KDIR/walk_s995.py" "$SCR/live_staff_ledger.py")"
  ST="$(cd "$SCR/st" && LEDGER_DIR="$SCR/st" STAFF_CSV="$SCR/st/none.csv" py "$SCR/new_staff_ledger.py" --selftest | tail -1)"
  LV="$(py "$KDIR/live_s995.py" "$SCR/live_staff_ledger.py" "$SCR/new_staff_ledger.py" "$SCR/led" "$SCSV")"; fi
rm -rf "$SCR/led"
echo "$W" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W" | grep FAIL | head -6; stop "!! [3/6] walk_s995 is not all green on the new file - nothing installed. Send a photo to Claude."; }
echo "$WR" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/6] the control (walk_s995 on the live file) did not go red - nothing installed"
echo "$ST" | grep -q "SELFTEST PASSED" || { echo "$ST" | tail -3; stop "!! [3/6] the ledger's own selftest failed on the new file - nothing installed. Send a photo to Claude."; }
echo "$LV" | tail -1 | grep -q ", 0 FAIL$" || { echo "$LV" | grep -E "FAIL|close|pages|open" | head -6; stop "!! [3/6] the live-shape check on the ledger copy is not green - nothing installed. Send a photo to Claude."; }
say "   [3/6] $(echo "$W" | tail -1); control red ($(echo "$WR" | tail -1 | sed 's/^WALK S995: //')); selftest passed; $(echo "$LV" | tail -1)"
echo "$LV" | grep -E "^     " | sed 's/^/        /'
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
h0=$(hget "$PORT" /ledger/login); [ "$h0" = 200 ] || stop "!! [4/6] the ledger's login page answers $h0 before the install - nothing installed"
\cp -p "$P" "$PBAK" && chmod 600 "$PBAK" && [ "$(m5 "$PBAK")" = "$P_FROM" ] || stop "!! [4/6] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$P" "$KDIR/to/staff_ledger.py" && [ "$(m5 "$P")" = "$P_TO" ] || restore "[4/6] staff_ledger.py did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: staff_ledger $(m8 "$P") (backup $(m8 "$PBAK"))"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$SVC" || restore "the ledger service did not restart"
c1=$(wait200 "$PORT" /ledger/login); [ "$c1" = 200 ] || restore "the login page answers $c1 after the restart"
sleep "${NAP:-3}"
bad=$(flog "$SVC" | grep -E "Traceback|SyntaxError" | head -3)
[ -z "$bad" ] || restore "the ledger log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), login page $c1, the log clean (the pages drew at [3/6])"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: New entry asks how an advance is recovered; Change repayment + Cancel on untouched advances; narration enough for SPECIAL."
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S995_ADVANCE_REPAY.sh --undo"
