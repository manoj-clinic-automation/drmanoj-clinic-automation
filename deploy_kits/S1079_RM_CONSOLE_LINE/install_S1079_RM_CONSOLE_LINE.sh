#!/bin/bash
# =============================================================================
#  install_S1079_RM_CONSOLE_LINE.sh · kit S1079 (02-Dec-2026, the parent's session 601) · his 'GO' 12:40; the Scan App's S597 asked (K4).
#   /root/finance/owner_console.py fe3a608b : ONE line at the foot of his console's 'Scans & papers' section -- the Scan App's own words
#                                             for Repair & maintenance (rm.console_line in /root/assetapp/rm.py, READ only, loaded under
#                                             a private name), opening /scanapp/rm. Information only; the section's chip is not changed.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1079kit && \cp -rp /root/deploy/repo/deploy_kits/S1079_RM_CONSOLE_LINE /tmp/s1079kit && bash /tmp/s1079kit/install_S1079_RM_CONSOLE_LINE.sh
#  (DRY=1 before bash: every gate, the walks and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1079_RM_CONSOLE_LINE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
ASSETS_LIVE="${ASSETS_LIVE:-$ROOT/assetapp/assets.db}"; RM_LIVE="${RM_LIVE:-$ROOT/assetapp/rm.py}"
FILES=("finance/owner_console.py fe3a608b")
WALK_MIN="${WALK_MIN:-10}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1079_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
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
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1079"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" SPINE_DB="${WALK_SPINE:-}" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1079_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $( [ -f "$ROOT/$n" ] && p8 "$ROOT/$n" || echo absent) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Nothing was written to any database by this kit. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1079 walk "*) a=${r#S1079 walk }; a=${a%% *}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(p8 "$ROOT/$n")" = "${fr:0:8}" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for f in owner_console.py walk_s1079.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
[ -s "$ASSETS_LIVE" ] || stop "!! [2/6] the asset database ($ASSETS_LIVE) is not there - nothing installed. Tell Claude."
grep -q "^def console_line(db):" "$RM_LIVE" 2>/dev/null || stop "!! [2/6] the Scan App's $RM_LIVE has no console_line - nothing installed. Tell Claude."
WALK_SPINE=""; [ -s "$LIVE_SPINE" ] && WALK_SPINE="$LIVE_SPINE"
say "[2/6] owner_console.py at its FROM pin; the kit compiles; the Scan App's rm.py $(p8 "$RM_LIVE") has console_line"
# [3/6] the walk on COPIES (the database, the asset database, rm.py) against the live files (twice); the control on the live files (red)
layout "$SCR/new"; layout "$SCR/old"; mkdir -p "$SCR/rm"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
\cp -p "$RM_LIVE" "$SCR/rm/rm.py" || stop "!! [3/6] could not copy rm.py - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
copydb "$ASSETS_LIVE" "$SCR/copyA.db" || stop "!! [3/6] could not take a copy of the asset database - nothing installed"
W1=$(py "$KDIR/walk_s1079.py" "$SCR/new/finance" "$SCR/copyW.db" --from "$SCR/old/finance" --assets "$SCR/copyA.db" --rm "$SCR/rm/rm.py"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^RED|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1079.py" "$SCR/new/finance" "$SCR/copyW.db" --from "$SCR/old/finance" --assets "$SCR/copyA.db" --rm "$SCR/rm/rm.py" | tail -1); [ "$W2" = "$R1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(py "$KDIR/walk_s1079.py" "$SCR/old/finance" "$SCR/copyW.db" --from "$SCR/old/finance" --assets "$SCR/copyA.db" --rm "$SCR/rm/rm.py" --control | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
echo "$W1" | grep -E "^ok " | cut -c1-120
rm -f "$SCR"/copy?.db
say "[3/6] the walk on copies of the live databases: $R1, twice; the control: $W0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1079_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/console /finance/console/api/state; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import sys, owner_console as O; print('S1079 module ok', callable(O.s1079_rm_line), dict(O.ORDER)['papers'] is O.sec_papers, [k for k, f in O.ORDER], 'rm' in sys.modules)" 2>&1 | tail -1)
[ "$TK" = "S1079 module ok True True ['needs', 'month', 'money', 'work', 'att', 'sanj', 'papers', 'system'] False" ] || restore "the module does not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "s1079|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0                                                  # placed and proven: a dropped session from here on puts nothing back
say "[4/6] owner_console.py placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, the doors answer, the module loads, the log clean"
copydb "$LIVE_DB" "$SCR/copyC.db" || say "   (no copy for the console read)"
GX=$(cd "$ROOT/finance" && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" SPINE_DB="$WALK_SPINE" CONSOLE_ASSETS_DB="$ASSETS_LIVE" CONSOLE_RM_PY="$RM_LIVE" timeout 300 "$VPY" -W ignore -B owner_console.py --build --db "$SCR/copyC.db" --out "$SCR/c.json" >/dev/null 2>&1
  "$VPY" -c "
import json; j=json.load(open('$SCR/c.json')); s=(j.get('sections') or j['snapshot']['sections'])['papers']
print('Scans & papers: ' + str(s['chip']) + ' | ' + str(s['word'])); print('   last line: ' + str(s['lines'][-1]['text'])[:150])" 2>&1)
rm -f "$SCR"/copyC.db
say "[5/6] the console built once on a copy with the new file (read only):"; echo "$GX" | head -4
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backup: owner_console.py.bak_S1079_fe3a608b. Undo: bash $KDIR/undo_s1079.sh"
