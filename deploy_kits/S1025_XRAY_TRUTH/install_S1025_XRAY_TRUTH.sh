#!/bin/bash
# =============================================================================
#  install_S1025_XRAY_TRUTH.sh · kit S1025 (30-Nov-2026, the parent's session 580) · D1182 K1 + K2 + K3 + the K4 carry (D1188)
#  THE X-RAY TRUTH -- one "filed" rule for every X-ray screen, nothing stuck inside, digits-only clinic IDs on the X-ray / blood forms.
#   /root/finance/xray_match.py        NEW      : the one rule (a photo -3 .. +14 days, nearest first, one photo one day; on its way;
#                                                 stuck) + --refresh for the duty map's table xray_day_state
#   /root/finance/records.py           b335b03b : xray_items asks it; a fault is a red item; the one re-plan and the stuck item
#   /root/finance/check_screens.py     45b5269d : the date strip, the no-slip list, S836's pairs ask it; blood 'in' over 14 days
#   /root/finance/slip_log.py          ad871a14 : Report baaki asks it; digits-only clinic ID on the X-ray slip and the blood forms
#   /root/finance/clinic_lists.py      d9f0d29b : the X-ray list's photo link is the matched photo
#   /root/finance/xray_photo_nudge.py  20823798 : the 3 pm / 6 pm count asks it
#   /root/finance/xray_noslip.py       b5f2c2c8 : the Parchi desk's card A asks it
#   /root/finance/freshness_legs.json  21dd3539 : + the health leg "x-ray match table" (S1013's TO + 1 leg)
#   + one crontab line (# S1025_XRAY_MATCH): xray_match.py --refresh every 10 minutes 07:00-22:50 IST
#   FIRST, before any gate: the empty table xray_day_state (xray_match.STATE_DDL), so a duty map v27 the box's own pull brought reads
#   it (empty = stale = the old two-day rule). It is kept on a red, on restore and on undo.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1025kit && \cp -rp /root/deploy/repo/deploy_kits/S1025_XRAY_TRUTH /tmp/s1025kit && bash /tmp/s1025kit/install_S1025_XRAY_TRUTH.sh
#  (DRY=1 before bash: every gate, the walks and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1025_XRAY_TRUTH"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/records.py b335b03bf49c0c5f53e993151ee7c07f"
       "finance/check_screens.py 45b5269d671b0166998774a1c7f44d4a"
       "finance/slip_log.py ad871a1428add01aac9dbf9c2033814a"
       "finance/clinic_lists.py d9f0d29bfe002ead0886571daa749f09"
       "finance/xray_photo_nudge.py 20823798612f88d1ab388a929e98058c"
       "finance/xray_noslip.py b5f2c2c88915ca931f46f5708127ab58"
       "finance/freshness_legs.json 21dd35391e51e514022605664d41c5ee")
NEWF="finance/xray_match.py"
TAG="# S1025_XRAY_MATCH"
XSTATE="$ROOT/finance/xray_match.state.json"
CLINE="*/10 7-22 * * * cd $ROOT/finance && FINANCE_DB=$LIVE_DB XM_STATE=$XSTATE $VPY -B $ROOT/finance/xray_match.py --refresh >> $ROOT/finance/xray_match.log 2>&1 $TAG"
WALK_MIN="${WALK_MIN:-48}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1025_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_CHANGED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1025"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
on_exit() { for e in "${FILES[@]}" "$NEWF x"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1025_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1025_$STAMP"
  if [ "$CRON_CHANGED" = 1 ]; then "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"; fi
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   $NEWF taken out; restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1025 walk "*) a=${r#S1025 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d"; \cp -p "$ROOT"/finance/*.py "$d/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null; }

legs() { (cd /tmp && PYTHONDONTWRITEBYTECODE=1 timeout 60 "$VPY" -B -c 'import sys
sys.path.insert(0, sys.argv[1])
import freshness as F
L = F.load_legs(sys.argv[2], {})
bad = [l["name"] for l in L if l.get("bad")]
print(("LEGS BAD %s" % bad) if bad else ("LEGS OK %d" % len(L)))' "$ROOT/finance" "$1" 2>&1 | tail -1); }

# [0/6] FIRST, before any gate (SHOULD 5): the empty table, so the duty map's X-ray line never reads UNREAD. Not on a dry run.
if [ "${DRY:-0}" != 1 ] && [ -s "$LIVE_DB" ] && [ -f "$KDIR/xray_match.py" ]; then
  XP=$(awk '$2=="finance/xray_match.py"{print $1}' "$KDIR/TO_PINS.md5" 2>/dev/null)
  [ -n "$XP" ] && [ "$(m5 "$KDIR/xray_match.py")" = "$XP" ] || { say "!! [0/6] the kit's xray_match.py is not at its TO pin - nothing done, nothing installed"; exit 1; }
  TB=$(cd /tmp && PYTHONDONTWRITEBYTECODE=1 timeout 60 "$VPY" -B -c 'import sqlite3, sys, importlib.util as u
sp = u.spec_from_file_location("xm_s1025_ddl", sys.argv[2]); m = u.module_from_spec(sp); sp.loader.exec_module(m)
c = sqlite3.connect(sys.argv[1], timeout=30); c.execute(m.STATE_DDL); c.commit()
print("there (%d rows)" % c.execute("SELECT COUNT(*) FROM xray_day_state").fetchone()[0]); c.close()' "$LIVE_DB" "$KDIR/xray_match.py" 2>&1 | tail -1)
  say "[0/6] the duty map's table xray_day_state: $TB (empty reads as stale: the old two-day rule)"
fi
cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ] && [ "$(cron_n)" = 1 ] && cron_has; then say "$KIT: ALREADY INSTALLED - every file is at the new version and the crontab line is there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -e "$ROOT/$NEWF" ] && [ "$(m5 "$ROOT/$NEWF")" != "$(to_of "$NEWF")" ] && stop "!! [2/6] $ROOT/$NEWF is already there and is not this kit's - STOP, nothing installed. Tell Claude."
for f in records.py check_screens.py slip_log.py clinic_lists.py xray_photo_nudge.py xray_noslip.py xray_match.py walk_s1025.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
LF=$(legs "$ROOT/finance/freshness_legs.json"); LT=$(legs "$KDIR/freshness_legs.json")
[ "$LT" = "LEGS OK $(( ${LF#LEGS OK } + 1 ))" ] || stop "!! [2/6] the live freshness.py does not read the new legs file as one more leg ($LF -> $LT) - nothing installed"
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
case "$(cron_n)" in 0|1) ;; *) stop "!! [2/6] the crontab carries $TAG more than once - nothing installed. Tell Claude.";; esac
say "[2/6] the seven files at their FROM pins, xray_match.py new; the kit compiles; the legs file reads ($LT); the crontab read"
# [3/6] the walk on a COPY of the live database (twice), the control on the live files (red), the earlier kits' walks on the new set
MAPW="$REPO/claude_code_briefs/DUTY_MAP.json"
[ "$(m5 "$MAPW")" = "$(m5 "$KDIR/DUTY_MAP_v27.json")" ] || MAPW="$KDIR/DUTY_MAP_v27.json"
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$(basename "$n")" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
rm -f "$SCR/old/xray_match.py"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1025.py" "$SCR/new" "$SCR/copyW.db" --map "$MAPW" --seed "$ROOT/finance" --legs "$KDIR/freshness_legs.json"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1025.py" "$SCR/new" "$SCR/copyW.db" --map "$MAPW" --seed "$ROOT/finance" --legs "$KDIR/freshness_legs.json"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1025.py" "$SCR/old" "$SCR/copyW.db" --control --map "$KDIR/DUTY_MAP_v26.json" --seed "$ROOT/finance" --legs "$ROOT/finance/freshness_legs.json"); walkok "$W0" && stop "!! [3/6] the control on the live files did not go red - nothing installed"
PRIOR=""
if [ -f "$REPO/deploy_kits/S1022_CHECK_KAREIN_BAR/walk_s1022.py" ]; then
  W22=$(py "$REPO/deploy_kits/S1022_CHECK_KAREIN_BAR/walk_s1022.py" "$KDIR/check_screens.py" | tail -1)
  [ "$W22" = "RESULT 29/29 GREEN" ] || stop "!! [3/6] S1022's walk on the new check_screens: $W22 - nothing installed"; PRIOR="S1022 $W22"; fi
if [ -f "$REPO/deploy_kits/S1023_BLOOD_REPORT_RULES/walk_s1023.py" ]; then
  W23=$(py "$REPO/deploy_kits/S1023_BLOOD_REPORT_RULES/walk_s1023.py" "$SCR/new" "$SCR/copyW.db" | tail -1)
  [ "$W23" = "S1023 walk 29/29" ] || stop "!! [3/6] S1023's walk on the new set: $W23 - nothing installed"; PRIOR="$PRIOR; $W23"; fi
if [ -f "$REPO/deploy_kits/S1002_XRAY_NO_SLIP/walk_s1002.py" ]; then
  mkdir -p "$SCR/w02"; W02=$(py "$REPO/deploy_kits/S1002_XRAY_NO_SLIP/walk_s1002.py" "$SCR/new" "$SCR/copyW.db" new "$SCR/w02" | tail -1)
  [ "$W02" = "RESULT new 34/34" ] || stop "!! [3/6] S1002's walk on the new set: $W02 - nothing installed"; PRIOR="$PRIOR; S1002 $W02"; fi
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live files; earlier kits' walks: ${PRIOR:-(not in the repository)}"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1025_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"; ref="$f"; [ -e "$ref" ] || ref="$ROOT/finance/records.py"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
# the finance gate answers 302 to every path not signed in (F-1688): a door is judged only by 404 / 000 / 5xx (F-1841)
for u in /finance/checks /finance/checks/api/mine /finance/checks/api/bar /finance/slips/pending /finance/slips /finance/slips/desk /finance/records/xray-check; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import xray_match as X, records as R, check_screens as C, slip_log as S, clinic_lists as L, xray_noslip as N, xray_photo_nudge as Z
print('S1025 modules ok', X.VERSION, X.AFTER_DAYS, R.S1025_RED_KINDS[0], S.S1025_ID_MSG[:9], N.VERSION, Z.VERSION, C.LAB_WEEK)" 2>&1 | tail -1)
[ "$TK" = "S1025 modules ok S1025 1 14 xray_stuck Clinic ID S1025 1 S1025 1 14" ] || restore "the modules do not load ($TK)"
[ "$(legs "$ROOT/finance/freshness_legs.json")" = "$LT" ] || restore "the placed legs file does not read ($LT expected)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "could not be built|records NOT mounted|slip_log NOT|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] seven files placed and xray_match.py added, all read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, the doors answer, the modules load, the log clean"
# [5/6] the duty map's table, first written now; then the crontab line (idempotent: this kit's tag removed, its one line added)
RF=$(cd /tmp && FINANCE_DB="$LIVE_DB" XM_STATE="$XSTATE" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B "$ROOT/$NEWF" --refresh 2>&1 | tail -1)
case "$RF" in *"S1025 xray_day_state: "*) ;; *) restore "the first xray_day_state refresh: $(echo "$RF" | cut -c1-120)";; esac
grep -q '"watch_from_iso": "20' "$XSTATE" 2>/dev/null || restore "the refresh did not write its state file for the health leg"
DN=$(cd /tmp && FINANCE_DB="$LIVE_DB" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B "$ROOT/finance/xray_photo_nudge.py" --dry 2>&1 | tail -1)
case "$DN" in DRY*) ;; *) restore "the nudge's dry run: $(echo "$DN" | cut -c1-120)";; esac
{ grep -v -F -- "$TAG" "$SCR/crontab.before"; echo "$CLINE"; } > "$SCR/crontab.want"
[ "$(grep -v -F -- "$TAG" "$SCR/crontab.before" | wc -l)" = "$(grep -v -F -- "$TAG" "$SCR/crontab.want" | wc -l)" ] || restore "the new crontab would lose a line"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red at [6/6]"
say "[5/6] xray_day_state written ($(echo "$RF" | sed 's/.*xray_day_state: //')); the nudge: ${DN:0:90}; the crontab line $TAG in (every 10 min 07:00-22:50)"
PLACING=0
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1025_*; the crontab before: kept in this run only. Undo: bash $KDIR/undo_s1025.sh"
