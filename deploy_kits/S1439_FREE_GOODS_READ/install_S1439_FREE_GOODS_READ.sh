#!/bin/bash
# =============================================================================
#  install_S1439_FREE_GOODS_READ.sh . kit S1439 (17-Dec-2026, Sanjeevni session 718) . his 15:39 on the Purchase bills page
#   The scan reads the free goods (the bill prompt says where they are printed; a second short look when a line's free goods were left blank);
#   the page says "25 + 5 free", calls a misread line "scan unclear" and not Marg's fault, and opens the paper full size on the PC.
#   After the install the same look is taken over the medicine bills since 1-Nov already read: five known bills first, the rest behind.
#  Files: /root/assetapp/claude_reader.py (the Scan App's, PLANNED on the board) . claude_free_pass.py (new) . /root/finance/bill_lines.py .
#  provisional_s781.py. Plan V2's kit 6 files are not touched.
#  One word from the phone:  publish S1439      (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1439_FREE_GOODS_READ/undo_s1439.sh
# =============================================================================
KIT="S1439_FREE_GOODS_READ"; FILES="assetapp/claude_reader.py assetapp/claude_free_pass.py finance/bill_lines.py finance/provisional_s781.py"; WALK="walk_s1439.py"; MUTATE="mutate_s1439.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-14}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; ASPY="${ASPY:-/usr/bin/python3}"
declare -A FROMS=([assetapp/claude_reader.py]=fea4045f [assetapp/claude_free_pass.py]=absent [finance/bill_lines.py]=0d705151 [finance/provisional_s781.py]=f1a8742a)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-$VPY}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"; LIVE_ASSETS="${LIVE_ASSETS:-$ROOT/assetapp/assets.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(assetapp clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1439_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/$(dirname "$f")/.$(basename "$f").s1439"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1439.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/$f" ] && back=0; else [ "$(m5 "$ROOT/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || back=0; fi; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$ROOT"/finance/*.sql "$1/" 2>/dev/null; [ -d "$ROOT/finance/finance_ui" ] && \cp -rp "$ROOT/finance/finance_ui" "$1/"; rm -rf "$1/_off" "$1/_cache"
  mkdir -p "$1/spine"; \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$1/spine/" 2>/dev/null; ln -s "$SCR/spine.db" "$1/spine/spine.db"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" OWNER_NOTICE_STUB="$SCR/notice_stub.txt" ASSETS_DB="$SCR/assets.db" WALK_KEEP="$SCR/keep" timeout 1200 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - all four files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/$f" ] && stop "!! [2/6] $ROOT/$f is already there (this kit makes it new) - STOP, nothing installed. Tell Claude."; continue; fi
  [ -s "$ROOT/$f" ] || stop "!! [2/6] $ROOT/$f is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [2/6] $f is $(m5 "$ROOT/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in to/assetapp/claude_reader.py to/assetapp/claude_free_pass.py to/finance/bill_lines.py to/finance/provisional_s781.py "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] spine.db is not there - nothing installed. Tell Claude."
say "[2/6] the live files read at their pins; the kit compiles on $APY"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
copydb "$LIVE_SPINE" "$SCR/spine.db" || stop "!! [3/6] no copy of spine.db - nothing installed"
copydb "$LIVE_ASSETS" "$SCR/assets.db" || stop "!! [3/6] no copy of assets.db - nothing installed"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR"/to/finance/*.py "$SCR/new/"; mkdir -p "$SCR/anew" "$SCR/aold"; \cp -p "$KDIR"/to/assetapp/*.py "$SCR/anew/"; \cp -p "$ROOT/assetapp/claude_reader.py" "$SCR/aold/"; mv "$SCR/old" "$SCR/ctl"; mkdir -p "$SCR/keep"
say "[3/6] the walk is running on copies (about a minute; nothing is touched yet) ..."
WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/w.db" "$SCR/assets.db" "$SCR/spine.db" "$SCR/anew"); WO=$(pyr "$KDIR/$WALK" "$SCR/ctl" "$SCR/w.db" "$SCR/assets.db" "$SCR/spine.db" "$SCR/aold")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
rm -f "$SCR/assets.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); a0=$(hz 8030 /healthz); [ "$f0$a0" = 200200 ] || stop "!! [4/6] before the install finance $f0, scan app $a0 - nothing installed"
for f in $FILES; do
  if [ "${FROMS[$f]}" != absent ]; then \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1439_${FROMS[$f]}" && [ "$(m5 "$ROOT/$f.bak_S1439_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"; REF="$ROOT/$f"; else REF="$ROOT/assetapp/claude_reader.py"; fi
  STG="$ROOT/$(dirname "$f")/.$(basename "$f").s1439"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/$(dirname "$f")/.$(basename "$f").s1439" "$ROOT/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
a1=$(wait200 8030 /healthz); [ "$a1" = 200 ] || restore "the scan app answers $a1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the four files placed (backups .bak_S1439_*), read back at their TO pins; assetapp and clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1, scan app $a1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest:$ROOT/assetapp" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B -c "
import bill_lines as B, provisional_s781 as P, claude_reader as R, claude_free_pass as F
print('LOADED', callable(B.paper_qty), P.DOUBTS[0]=='free_doubt', 'FREE GOODS on a medicine bill' in R.PHARMACY_PROMPT)" 2>&1) )
echo "$LR" | grep -q "^LOADED True True True" || restore "the placed modules do not load: $(echo "$LR" | tail -1 | cut -c1-120)"
PLACING=0; rm -f "$SCR/w.db"
say "[5/6] reading five known bills again (about a minute) ..."
FP="$ROOT/assetapp/claude_free_pass.py"
ap() { (cd "$ROOT/assetapp" && ASSETS_DB="$LIVE_ASSETS" TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 400 "$ASPY" -W ignore -B "$FP" "$@" 2>&1); }
O=$(ap --ids 439,454,430,357,441); n=0
for w in "scan 439: .*-> 25+5$" "scan 454: .*-> 25+5$" "scan 430: .*-> 9+0, 0+1, 10+0$" "scan 357: .*-> 10+5, 20+0$" "scan 441: .*-> 20+10$"; do echo "$O" | grep -qE "$(echo "$w" | sed 's/+/[+]/g')" && n=$((n+1)); done
echo "$O" | grep "^scan" | sed 's/^/      /' | cut -c1-120
say "[5/6] free goods read right on $n of the 5 bills checked by eye$( [ "$n" = 5 ] || echo ' -- send this screen to Claude')"
if [ "${NOPASS:-0}" != 1 ]; then (cd "$ROOT/assetapp" && ASSETS_DB="$LIVE_ASSETS" TZ=Asia/Kolkata setsid nohup "$ASPY" -W ignore -B "$FP" --since 2026-11-01 >> "$ROOT/assetapp/claude_free_pass.log" 2>&1 < /dev/null &); say "      the other medicine bills since 1-Nov are being read behind, about ten minutes (log: $ROOT/assetapp/claude_free_pass.log)"; fi
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1439.sh"
