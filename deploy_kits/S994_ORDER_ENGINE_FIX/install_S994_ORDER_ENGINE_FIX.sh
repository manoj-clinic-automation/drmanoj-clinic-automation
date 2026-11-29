#!/bin/bash
# =============================================================================
#  install_S994_ORDER_ENGINE_FIX.sh · kit S994 (29-Nov-2026, Sanjeevni session 556) · F-1795 · F-1796 · F-1797
#  WHY THE SYSTEM'S ORDER LIST CARRIED ~30 MEDICINES A DAY THAT DARPAN NEVER ORDERS -- four fixes in the engine, each behind a setting:
#   F1 no short-supplied line is added again by the engine (the 13-Nov ruling: it waits in the old-line step) -- order.engine_carry
#   F2 the large-sale floor only when the large sale came twice; a line in stock whose final quantity is far past its need is 'optional'
#      (out of the list and the total) -- order.floor_repeat_days, order.optional_cover_days, order.optional_sell_days
#   (F5, the design's pace change, was DROPPED by the proof: it cut steady sellers Darpan did order)
#   F3 an item asked of the doctor / stopped / no longer in Marg held off the list -- order.engine_hidden
#   order.s994=0 puts every one back as before (one switch). No screen changes; no database change (the settings rows come by
#   order_rules.ensure() at the next list, as every earlier setting did).
#   /root/finance/order_rules.py  21e7cbee : one line in plan() (the carry switch) + the S994 block before the file's last lines
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s994kit && \cp -rp /root/deploy/repo/deploy_kits/S994_ORDER_ENGINE_FIX /tmp/s994kit && bash /tmp/s994kit/install_S994_ORDER_ENGINE_FIX.sh
#  (DRY=1 before bash: every gate, the walk and the live-shape check on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S994_ORDER_ENGINE_FIX"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/order_rules.py 21e7cbee2041fd3aea0024f49a7d7f7a")
READS=("finance/order_s778.py" "finance/purchase_app.py" "finance/stock_figure.py" "finance/stock_watch.py" "finance/spine/spine_read.py")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s994_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for e in "${FILES[@]}"; do n="${e%% *}"; rm -f "$ROOT/$(dirname "$n")/.$(basename "$n").s994"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB=/nonexistent/s994_assets.db timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S994_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$LIVE_DB" "$1" >/dev/null; [ -s "$1" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK S994: "*) a=${r#WALK S994: }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 28 ];; *) false;; esac; }
liveok() { case "$(echo "$1" | tail -1)" in "S994 ok=1 same=1 "*) true;; *) false;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - order_rules.py is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do [ -f "$ROOT/$r" ] || stop "!! [2/6] $ROOT/$r is missing - STOP, nothing installed. Tell Claude."; done
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] the spine $LIVE_SPINE is missing - STOP, nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
say "[2/6] order_rules.py at its FROM pin; the kit compiles on both pythons"
# [3/6] the walk (made-up figures) on the new file twice, the control red on the live file; the live-shape check on a copy of today's database
for side in new old; do mkdir -p "$SCR/$side/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$SCR/$side/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$SCR/$side/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$SCR/$side/spine/" 2>/dev/null; done
for e in "${FILES[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/new/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
W1=$(py "$KDIR/walk_s994.py" --app "$SCR/new"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s994.py" --app "$SCR/new"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s994.py" --app "$SCR/old")
echo "$W0" | grep -q "^FAIL E1 " || stop "!! [3/6] the control on the live file did not go red ($(echo "$W0" | tail -1)) - nothing installed"
copydb "$SCR/copyL0.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
L0=$(py "$KDIR/live_s994.py" "$SCR/old" "$SCR/new" "$SCR/copyL0.db" "$LIVE_SPINE")
liveok "$L0" || stop "!! [3/6] the live-shape check: $(echo "$L0" | tail -1 | cut -c1-300) - nothing installed"
rm -f "$SCR"/copy*.db
say "[3/6] the walk: $R1, twice; the control red on the live file; live shape on today's copy: $(echo "$L0" | tail -1 | cut -c1-300)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the live-shape check green; NOTHING written"; exit 0; fi
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S994_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$ROOT/$(dirname "$n")/.$(basename "$n").s994"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$ROOT/$(dirname "$n")/.$(basename "$n").s994" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "restart $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/porders/api/day /finance/porders/api/rules/state; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "order_rules\.py|S994|not mounted|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the file placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance healthz $c1, the doors answer, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
# [5/6] the live-shape check with the INSTALLED file (the old one from its backup layout), a fresh copy
copydb "$SCR/copyL1.db" || restore "a fresh copy of the database"
L1=$(py "$KDIR/live_s994.py" "$SCR/old" "$ROOT/finance" "$SCR/copyL1.db" "$LIVE_SPINE"); liveok "$L1" || restore "the live-shape check on the installed file: $(echo "$L1" | tail -1 | cut -c1-200)"
rm -f "$SCR"/copy*.db
say "[5/6] the installed file, live shape over a fresh copy: $(echo "$L1" | tail -1 | cut -c1-300)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backup: order_rules.py.bak_S994_21e7cbee. Switch off: order.s994=0. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s994.sh"
