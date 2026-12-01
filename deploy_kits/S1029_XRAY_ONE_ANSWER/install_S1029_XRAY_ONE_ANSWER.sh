#!/bin/bash
# =============================================================================
#  install_S1029_XRAY_ONE_ANSWER.sh · kit S1029 (01-Dec-2026, the parent's session 582) · D1187 / the S574 plan's K6 -- ONE ANSWER FOR AN X-RAY WITH NO PHOTO
#  (his "do 4 and 5 first, so that X-ray related work gets completed" 06:47 IST 01-Dec).
#   /root/finance/slip_log.py     97977e29 : one appended block -- Report baaki leaves out an X-ray answered "X-ray nahi hua" on Check karein
#   /root/finance/slip_adjust.py  87cf48d7 : one appended block -- a radd puts an ID on a parchi with none only as digits / a known patient (F-1879)
#   /root/finance/day_check.py    f642e05e : one appended block -- the day check's "ID theek karein": the same test (F-1879)
#  Nothing deleted, nothing answered; no table, no crontab line, no setting.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1029kit && \cp -rp /root/deploy/repo/deploy_kits/S1029_XRAY_ONE_ANSWER /tmp/s1029kit && bash /tmp/s1029kit/install_S1029_XRAY_ONE_ANSWER.sh
#  (DRY=1 before bash: every gate and the walk + control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1029_XRAY_ONE_ANSWER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; DBF="${DBF:-/root/finance/finance.db}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/slip_log.py 97977e298c7518e241d62b9b6e1745bc" "finance/slip_adjust.py 87cf48d7766c88b6273fbf4a6672850c" "finance/day_check.py f642e05e289f44959700270f108ae5da")
WALK_MIN="${WALK_MIN:-17}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1029_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/to/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1029"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1029_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "RESULT "*" GREEN") a=${r#RESULT }; a=${a% GREEN}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$2" ];; *) false;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - the three files are at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for f in to/slip_log.py to/slip_adjust.py to/day_check.py walk_s1029.py make_s1029.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
say "[2/6] the three files at their FROM pins; the kit compiles"
# [3/6] remade from the live bytes = the kit; the walk on copies of the live code + a copy of the database (twice); the control (red)
mkdir -p "$SCR/old" "$SCR/new/finance" "$SCR/oldf/finance" || stop "!! [3/6] cannot make the scratch folders - nothing installed"
for e in "${FILES[@]}"; do \cp -p "$ROOT/${e%% *}" "$SCR/old/" || stop "!! [3/6] could not copy the live files - nothing installed"; done
MK=$(py "$KDIR/make_s1029.py" "$SCR/old" "$KDIR/blocks" "$SCR/remade") || { echo "$MK" | tail -2; stop "!! [3/6] make_s1029.py refused the live file - nothing installed"; }
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/remade/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [3/6] $(basename "$n") remade from the live bytes is not the kit's file - nothing installed"; done
\cp -p "$ROOT"/finance/*.py "$SCR/new/finance/" && \cp -p "$ROOT"/finance/*.py "$SCR/oldf/finance/" && \cp -p "$KDIR"/to/*.py "$SCR/new/finance/" || stop "!! [3/6] could not copy the code - nothing installed"
if [ -n "${DBCOPY_CMD:-}" ]; then $DBCOPY_CMD "$SCR/copy.db"; else (cd /tmp && "$VPY" -B -c "import sqlite3,sys;s=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);d=sqlite3.connect(sys.argv[2]);s.backup(d);d.close();s.close()" "$DBF" "$SCR/copy.db"); fi
[ -s "$SCR/copy.db" ] || stop "!! [3/6] could not copy the database - nothing installed"
chmod 600 "$SCR/copy.db"
W1=$(py "$KDIR/walk_s1029.py" "$SCR/new/finance" "$SCR/copy.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" "$WALK_MIN" || { echo "$W1" | grep -E "^FAIL" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1029.py" "$SCR/new/finance" "$SCR/copy.db"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1029.py" "$SCR/oldf/finance" "$SCR/copy.db"); { walkok "$W0" 1 || ! echo "$W0" | grep -q "^FAIL X03"; } && stop "!! [3/6] the control on the live file did not go red at X03 - nothing installed"
rm -f "$SCR/copy.db"
say "[3/6] remade from the live bytes = the kit; the walk on a copy of the database: $R1, twice (counts only); the control red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1029_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "/finance/checks" "/finance/slips/pending?t=xray" "/finance/slips/discounts" "/finance/clinic/check/mine"; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import slip_log as L, slip_adjust as A, day_check as D; print('S1029 modules ok', callable(L._s1029_xray_pending_before), callable(A._s1029_add_cancel_before), callable(D._s1029_fix_id_before))" 2>&1 | tail -1)
[ "$TK" = "S1029 modules ok True True True" ] || restore "the module does not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1029|records NOT mounted|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] the three files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, the doors answer, the module loads, the log clean"
say "[5/6] nothing else to place (no crontab line, no table, no setting; nothing deleted or answered)."
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1029_<from8> beside each file. Undo: bash $KDIR/undo_s1029.sh"
