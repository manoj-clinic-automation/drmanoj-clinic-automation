#!/bin/bash
# =============================================================================
#  install_S1033_ORDER_SHEET_CHECK.sh · kit S1033 (01-Dec-2026, Sanjeevni session 585) · D1193 · D1197 (K-B2, mock-up v7 "ok" 06:16 IST)
#  DARPAN'S MARG SHEET CHECKED AGAINST THE RECORD · THE EXTRA ORDER AFTER AN OK · HIS CAME-BY TABLE · F-1889.
#   /root/finance/order_sheetcheck.py NEW      : the check, the extras, the extra order, the owner's section, the doors
#   /root/finance/order_sheet.py      bfc33ae8 : one appended block -- the cards: a held-to-its-day line off; an extra sheet waits; never twice; (e)
#   /root/finance/order_d1053.py      239e0fda : one appended block -- the final: extras join, the system list closes; an extra sheet's duplicates
#   /root/finance/order_today.py      8a5aeb8d : one block before main() -- a closed day; the tick judges and opens old holds; his section + doors
#   /root/finance/order_road.py       b739c780 : one appended block -- a closed day has no road
#   /root/finance/darpan_kal.py       8ae6e0b5 : one appended block -- the tab's `xs`; POST .../api/order/x; the Orthotic card off on a sheet day
#   /root/finance/darpan_kal.html     475afff9 : one script block -- Darpan's screens B (the check) and C (the extra order)
#   /root/finance/porders_s454.py     25d9767d : one line (F-1889) -- his "Who decides the order" card reads the setting, never the day's road
#   finance.db                                 : nothing written by the install (the module writes its four settings' defaults on first use)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1033kit && \cp -rp /root/deploy/repo/deploy_kits/S1033_ORDER_SHEET_CHECK /tmp/s1033kit && bash /tmp/s1033kit/install_S1033_ORDER_SHEET_CHECK.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1033_ORDER_SHEET_CHECK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/order_sheet.py bfc33ae8244d1a66bb35c6de835e3a1b"
       "finance/order_d1053.py 239e0fda6949bbadbda109912b753a31"
       "finance/order_today.py 8a5aeb8d2ead1a187248bee2f29c777e"
       "finance/order_road.py b739c780f32336005743e717d39a0c63"
       "finance/darpan_kal.py 8ae6e0b557a663714100efc0ed6b1ae7"
       "finance/darpan_kal.html 475afff9ec22ebe284da03e7611d47f1"
       "finance/porders_s454.py 25d9767d001112f10583246a828ba2eb"
       "finance/order_sheetcheck.py NEW")
READS=("finance/order_s778.py 34c86e62" "finance/order_rules.py a2162a9b" "finance/order_flow.py 2fa61006" "finance/stock_watch.py 02894900"
       "finance/stock_record.py 14caf248" "finance/order_d1053_msg.py d06f8bc4" "finance/order_track.py c8b1659a" "finance/porders.py 13552087")
WALK_MIN="${WALK_MIN:-40}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1033_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; SETDONE=0  # (no settings written by this kit)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1033"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" SPINE_DB="$SCR/spine.db" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
tool() { (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_NONE=1 timeout 300 "$VPY" -W ignore -B "$KDIR/s1033_tool.py" "$@" 2>&1 | tail -1); }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"
    if [ "$fr" = NEW ]; then rm -f "$f"; else b="$f.bak_S1033_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; fi; done
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $( [ -f "$ROOT/$n" ] && m5 "$ROOT/$n" | cut -c1-8 || echo absent) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK "*) a=${r#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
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
  if [ "$fr" = NEW ]; then [ -e "$ROOT/$n" ] && stop "!! [2/6] $ROOT/$n already exists - this kit makes it new. STOP, nothing installed. Tell Claude."
  else [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in order_sheetcheck.py order_sheet.py order_d1053.py order_today.py order_road.py darpan_kal.py porders_s454.py walk_s1033.py s1033_tool.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$SPINE" ] && [ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) or the spine ($SPINE) is not there - nothing installed. Tell Claude."
say "[2/6] seven files at their FROM pins, order_sheetcheck.py not there yet; the eight files read at their pins; the kit compiles on both pythons"
# [3/6] the walk on a COPY of the live database and spine (twice), and the control (the live files + order_road.py) must go red
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
layout "$SCR/ctl"; \cp -p "$KDIR/order_sheetcheck.py" "$SCR/ctl/finance/order_sheetcheck.py"
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$SPINE" "$SCR/spine.db" || stop "!! [3/6] could not take a copy of the database or the spine - nothing installed"
W1=$(ORDER_PUSH_NONE=1 py "$KDIR/walk_s1033.py" "$SCR/new/finance" "$SCR/old/finance" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(ORDER_PUSH_NONE=1 py "$KDIR/walk_s1033.py" "$SCR/new/finance" "$SCR/old/finance" "$SCR/copyW.db")
[ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(ORDER_PUSH_NONE=1 py "$KDIR/walk_s1033.py" "$SCR/ctl/finance" "$SCR/old/finance" "$SCR/copyW.db")
echo "$W0" | grep -q "^FAIL W01 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live files ($(echo "$W0" | tail -1))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$fr" = NEW ] && continue; b="$ROOT/$n.bak_S1033_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
REF="$ROOT/finance/order_today.py"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$REF" "$S" 2>/dev/null; chown --reference="$REF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/porders/api/today/healthz /finance/porders/flow /finance/darpan/kal/api/healthz /finance/darpan/kal/api/order; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import order_sheetcheck as C, order_today as OT, order_d1053 as D, order_sheet as S, darpan_kal as K, order_road as R, porders_s454 as P
print('S1033 modules ok', C.KIT, C.VERSION, OT.S1033_OWNER_PATCHED, hasattr(S, '_s1033_entries_before'), hasattr(D, '_s1033_make_final_before'), hasattr(K, '_s1033_payload_before'), hasattr(R, '_s1033_mode_before'), 'S1033 (F-1889)' in open('porders_s454.py').read())" 2>&1 | tail -1)
  [ "$TK" = "S1033 modules ok S1033_ORDER_SHEET_CHECK 1.3 True True True True True True" ] || restore "the modules do not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1033 .*failed|No module named .order_sheetcheck|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] eight files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance $c1, the doors answer, the modules load on both pythons, the log clean"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && SPINE_DB="$SPINE" PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_NONE=1 timeout 300 "$VPY" -W ignore -B "$KDIR/s1033_tool.py" shape "$SCR/copyS.db" 2>&1 | tail -1)
case "$SH" in "S1033 shape: on True "*) ;; *) restore "the live shape ($SH)";; esac
rm -f "$SCR/copyS.db"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] $SH  (on a copy)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1033_*. Undo: bash /root/deploy/repo/deploy_kits/S1033_ORDER_SHEET_CHECK/undo_s1033.sh"
