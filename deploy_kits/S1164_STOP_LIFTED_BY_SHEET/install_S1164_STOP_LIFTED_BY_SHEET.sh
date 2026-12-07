#!/bin/bash
# =============================================================================
#  install_S1164_STOP_LIFTED_BY_SHEET.sh · kit S1164 (07-Dec-2026, Sanjeevni session 646, Fable) · S617_BUILD_SEQUENCE row 10 (K4c), SJ-7 kit 2
#   finance/order_s778.py 34c86e62 -> TO : one block before __main__ -- a medicine under his "Stop it everywhere" that Darpan puts on a NEWER
#                                        Marg sheet line is lifted through the Undo door (na_answer 'undo', who sheet:<line>), goes on the
#                                        cards, one push to him; an 'asked' row is never lifted. At the cards' read and in the cron pass.
#   finance/owner_book.py  e88e7826 -> TO : one appended block -- his Purchase orders page's "For your information" names each lift, 7 days.
#  His "ok build" 11:27 IST 07-Dec (CHEXID D and LINVIZ 600 taken off Monday's order without a word).
#  [3/6] = the walk on copies of the real data, the live version beside this kit, and the control on the live file. PYTHONHASHSEED=0.
#  [5/6] = the first live pass: lift_by_sheet on the live database -- what it lifts is printed (and pushed to him, as built); then the cards.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1164kit && \cp -rp /root/deploy/repo/deploy_kits/S1164_STOP_LIFTED_BY_SHEET /tmp/s1164kit && bash /tmp/s1164kit/install_S1164_STOP_LIFTED_BY_SHEET.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1164_STOP_LIFTED_BY_SHEET"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/order_s778.py 34c86e62" "finance/owner_book.py e88e7826")
NEWF=()
READS=("finance/order_sheet.py b3c00c87" "finance/porders_s454.py d9f1c9bb" "finance/owner_notice.py 117b04fc")
WALK_MIN="${WALK_MIN:-10}"; CONTROL_MIN="${CONTROL_MIN:-6}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1164_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1164"; }
on_exit() { for r in "${FILES[@]}" "${NEWF[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1164_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  for n in "${NEWF[@]}"; do rm -f "$ROOT/$n"; done
  restart || true
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }
alltop() { for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata SPINE_DB="$SPINE" timeout 900 "$VPY" -u -W ignore -B "$KDIR/walk_s1164.py" "$1" "$2" "$SCR/copyW.db" ${3:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - both files are at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/order_s778.py to/owner_book.py walk_s1164.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
say "[2/6] order_s778.py and owner_book.py at their FROM pins; order_sheet, porders_s454 and owner_notice at the pins read; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for f in order_s778.py owner_book.py; do \cp -p "$KDIR/to/$f" "$SCR/new/finance/$f" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W0=$(walk "$SCR/old/finance" "$SCR/old/finance" --control); R0=$(echo "$W0" | tail -1)
case "$R0" in "CONTROL: "*" went red as they must"*) a=${R0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || { echo "$W0" | tail -6 | cut -c1-220; stop "!! [3/6] the control: $R0 - nothing installed"; };;
  *) echo "$W0" | tail -4 | cut -c1-220; stop "!! [3/6] the control on the live files: $R0 - nothing installed";; esac
W1=$(walk "$SCR/new/finance" "$SCR/old/finance"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1164 walk "*) a=${R1#S1164 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^FAIL" | head -8 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $R0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1164_$p" && [ "$(m5 "$ROOT/$n.bak_S1164_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/finance/order_s778.py"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for r in "${NEWF[@]}" "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders/s454/order" "8106 /finance/porders/flow" "8106 /finance/porders/s454/abnahi"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import order_s778 as S, owner_book as OB
print('S1164 modules ok', S.KIT_S1164, OB.KIT_S1164, callable(S.lift_by_sheet), callable(S.lifted_recent))" 2>&1 | tail -1)
[ "$TK" = "S1164 modules ok S1164_STOP_LIFTED_BY_SHEET S1164_STOP_LIFTED_BY_SHEET True True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] order_s778.py and owner_book.py placed (backups .bak_S1164_*) and read back; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the modules load; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
AF=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -W ignore -B -c "
import sqlite3, order_sheet as OS, porders_s454, order_s778 as S
con = sqlite3.connect('$LIVE_DB', timeout=30); con.row_factory = sqlite3.Row
got = S.lift_by_sheet(con)                                     # the first live pass: lifts (commits) and tells him, as built
cards = OS.entries(con); con.rollback()
print('lifted now: %s' % (' | '.join('%s (row %d, sheet line %d)' % (it, rid, lid) for rid, it, lid in got) if got else 'none -- no stopped medicine on a newer Marg sheet line'))
print('the cards now: %d dealers, %d medicines' % (len(cards), sum(len(e['lines']) for e in cards)))" 2>&1 | tail -2)
case "$AF" in "lifted now: "*) ;; *) restore "the first live pass: $AF";; esac
say "[5/6] $AF"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1164.sh"
