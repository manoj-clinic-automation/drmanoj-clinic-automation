#!/bin/bash
# =============================================================================
#  install_S997_ORDER_LIST_STORE.sh · kit S997 (29-Nov-2026, Sanjeevni session 558) · S558_KB_DESIGN K-B1 · F-1804 · F-1805
#  THE SYSTEM'S MEDICINE ORDER KEPT WHOLE (engine + store; NO screen; nothing staff see changes) -- everything behind order.s997 (1):
#   1 S994's optional lines kept in a new table order_optional (never in order_proposal, never in a total); every order_proposal row
#     keeps S994's shape; an all-optional supplier gets NO row; the re-make treats it as S644 treats a supplier no longer in the plan
#   2 s997_tick / s997_set_qty / s997_remove / s997_add + table order_proposal_edit; refused once the row is sent / merged / pakka, and
#     for the last line of a row; busy-safe; every edit re-applied inside the re-make's own write transaction
#   3 goes once: a line whose medicine is an open old line (read only) is stamped old_also; the quantity is raised ONLY on
#     order.source = system; on marg_sheet (live) nothing but the stamp; any fault: no guard today
#   4 F-1805 order_track.carry_pass: on order.source = system only, a short Marg's open order carries still gets its carry row.
#     On marg_sheet (live) carry_pass is unchanged.
#   order.s997=0 puts every one back as S994 left it. The two tables arrive by order_rules.ensure() at the next list (CREATE IF NOT EXISTS).
#   /root/finance/order_rules.py  c7e335f3 : the S997 block before the file's last lines
#   /root/finance/order_track.py  aa39daf7 : _s997_system() + one line in carry_pass and one in carries_plan
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s997kit && \cp -rp /root/deploy/repo/deploy_kits/S997_ORDER_LIST_STORE /tmp/s997kit && bash /tmp/s997kit/install_S997_ORDER_LIST_STORE.sh
#  (DRY=1 before bash: every gate, the walk and the live-shape check on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S997_ORDER_LIST_STORE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
LDAY="${LDAY:-$(TZ=Asia/Kolkata date +%F)}"            # live_s997 runs on the next order day on or after it (the engine's own rule)
FILES=("finance/order_rules.py c7e335f36f2f682ea6638831df29b964" "finance/order_track.py aa39daf7dac0c02f1a9099ce00bf09ab")
READS=("finance/order_s778.py" "finance/order_d1053.py" "finance/order_sheet.py" "finance/purchase_app.py" "finance/porders_s454.py" "finance/spine/spine_read.py")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s997_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
putback() { local t; t="$(dirname "$2")/.$(basename "$2").s997r"; \cp -p "$1" "$t" && mv -f "$t" "$2"; }   # atomic: a temp in the same folder, then mv
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for e in "${FILES[@]}"; do n="${e%% *}"; rm -f "$ROOT/$(dirname "$n")/.$(basename "$n").s997" "$ROOT/$(dirname "$n")/.$(basename "$n").s997r"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB=/nonexistent/s997_assets.db timeout 1500 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S997_${fr:0:8}"; [ -f "$b" ] && putback "$b" "$f"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$LIVE_DB" "$1" >/dev/null; [ -s "$1" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK S997: "*) a=${r#WALK S997: }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 50 ];; *) false;; esac; }
liveok() { case "$(echo "$1" | tail -1)" in "S997 ok=1 same_off=1 "*) true;; *) false;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - order_rules.py and order_track.py are at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do [ -f "$ROOT/$r" ] || stop "!! [2/6] $ROOT/$r is missing - STOP, nothing installed. Tell Claude."; done
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] the spine $LIVE_SPINE is missing - STOP, nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
say "[2/6] order_rules.py and order_track.py at their FROM pins; the kit compiles on both pythons"
# [3/6] the walk (made-up figures) on the new files twice, the control red on the live files; the live-shape check on a copy of today's database
for side in new old; do mkdir -p "$SCR/$side/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$SCR/$side/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$SCR/$side/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$SCR/$side/spine/" 2>/dev/null; done
for e in "${FILES[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/new/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
W1=$(py "$KDIR/walk_s997.py" --app "$SCR/new" --dump "$SCR/walk_new.json"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s997.py" --app "$SCR/new"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s997.py" --app "$SCR/old" --dump "$SCR/walk_old.json")
echo "$W0" | grep -q "^FAIL B1 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
X0=$(py "$KDIR/walk_s997.py" --compare "$SCR/walk_old.json" "$SCR/walk_new.json"); RX=$(echo "$X0" | tail -1)
case "$RX" in "COMPARE S997: 6/6") ;; *) echo "$X0" | grep -E "^FAIL" | head -3 | cut -c1-200; stop "!! [3/6] the same calls on the live and the new files differ where they should not: $RX - nothing installed";; esac
[ "${REHEARSE_RED_AT:-}" = 3 ] && stop "!! [3/6] rehearsal: a forced red at [3/6] - nothing installed"
copydb "$SCR/copyL0.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
L0=$(py "$KDIR/live_s997.py" "$SCR/old" "$SCR/new" "$SCR/copyL0.db" "$LIVE_SPINE" "$LDAY")
liveok "$L0" || { echo "$L0" | tail -12 | cut -c1-300; stop "!! [3/6] the live-shape check: $(echo "$L0" | tail -1 | cut -c1-300) - nothing installed"; }
rm -f "$SCR"/copy*.db
say "[3/6] the walk: $R1, twice; the control red on the live files ($(echo "$W0" | tail -1)); the same calls differ only where meant ($RX); live shape on today's copy:"
echo "$L0" | tail -12 | cut -c1-300
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the live-shape check green; NOTHING written"; exit 0; fi
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S997_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$ROOT/$(dirname "$n")/.$(basename "$n").s997"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$ROOT/$(dirname "$n")/.$(basename "$n").s997" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "restart $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/porders/api/day /finance/porders/api/rules/state; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "order_rules\.py|order_track\.py|S997|not mounted|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance healthz $c1, the doors answer, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
# [5/6] the live-shape check with the INSTALLED files (the old ones from their backup layout), a fresh copy
copydb "$SCR/copyL1.db" || restore "a fresh copy of the database"
L1=$(py "$KDIR/live_s997.py" "$SCR/old" "$ROOT/finance" "$SCR/copyL1.db" "$LIVE_SPINE" "$LDAY"); liveok "$L1" || restore "the live-shape check on the installed files: $(echo "$L1" | tail -1 | cut -c1-200)"
rm -f "$SCR"/copy*.db
say "[5/6] the installed files, live shape over a fresh copy: $(echo "$L1" | tail -1 | cut -c1-300)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: order_rules.py.bak_S997_c7e335f3, order_track.py.bak_S997_aa39daf7. Switch off: order.s997=0. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s997.sh"
