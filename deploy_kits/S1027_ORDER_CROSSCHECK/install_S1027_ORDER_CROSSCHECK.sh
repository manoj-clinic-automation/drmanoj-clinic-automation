#!/bin/bash
# =============================================================================
#  install_S1027_ORDER_CROSSCHECK.sh · kit S1027 (01-Dec-2026, Sanjeevni session 583) · D1193 · D1194 (K-B1, mock-up v7 "ok" 06:16 IST)
#  DARPAN WORKS ON THE SYSTEM'S ORDER AND HIS OK SENDS IT (a day with no Marg sheet of that day).
#   /root/finance/order_road.py      NEW      : the day's road (order_day_road), the OK, the undo, the screens' state
#   /root/finance/order_sheet.py     c2d599d3 : one appended block -- source() answers 'darpan' for a day Darpan OK'd
#   /root/finance/order_d1053.py     9d65cf0a : one appended block -- live / sheet_now on that day; the lock and reception's banner
#   /root/finance/order_today.py     34a09f4e : one block before main() -- make final on such a day = the OK; undo; the pushes per person
#   /root/finance/darpan_kal.py      9c0941a9 : one appended block -- the tab's `road`; the Orthotic card off by setting (F-1875)
#   /root/finance/darpan_kal.html    fa6743d3 : one script block -- Darpan's screen A (phone and PC)
#   /root/finance/order_rules.py     f7ed7113 : the main guard moved last (S1024's plan() now runs in the cron too); the Hub's "Order not sent" kept out on a road day
#   finance.db                                : sysorder.push_to + darpan, ready_at 09:30, remind_at 13:00, road_on 1, ortho_card 0 (kept for undo)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1027kit && \cp -rp /root/deploy/repo/deploy_kits/S1027_ORDER_CROSSCHECK /tmp/s1027kit && bash /tmp/s1027kit/install_S1027_ORDER_CROSSCHECK.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1027_ORDER_CROSSCHECK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/order_sheet.py c2d599d3a4e9c2db7e98fdc41c3502b0"
       "finance/order_d1053.py 9d65cf0a5b511349cc80b7e9009d7920"
       "finance/order_today.py 34a09f4e9a23f26d902c5c283cec58da"
       "finance/darpan_kal.py 9c0941a9c408be1123e2f433c6596332"
       "finance/darpan_kal.html fa6743d342de162c1cbd31662c3c63f1"
       "finance/order_rules.py f7ed71134644d49f84f1cc3ad86dde2d"
       "finance/order_road.py NEW")
READS=("finance/porders_s454.py 25d9767d" "finance/order_s778.py 34c86e62" "finance/order_flow.py 2fa61006"
       "finance/order_d1053_msg.py d06f8bc4" "finance/order_track.py c8b1659a" "finance/porders.py 13552087")
WALK_MIN="${WALK_MIN:-26}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1027_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; SETDONE=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1027"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" SPINE_DB="$SCR/spine.db" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
tool() { (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_NONE=1 timeout 300 "$VPY" -W ignore -B "$KDIR/s1027_tool.py" "$@" 2>&1 | tail -1); }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ "$SETDONE" = 1 ] && say "   $(tool unset "$LIVE_DB")"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"
    if [ "$fr" = NEW ]; then rm -f "$f"; else b="$f.bak_S1027_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; fi; done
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
for p in "$APY" "$VPY"; do for f in order_road.py order_sheet.py order_d1053.py order_today.py darpan_kal.py order_rules.py walk_s1027.py s1027_tool.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$SPINE" ] && [ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) or the spine ($SPINE) is not there - nothing installed. Tell Claude."
say "[2/6] six files at their FROM pins, order_road.py not there yet; the six files read at their pins; the kit compiles on both pythons"
# [3/6] the walk on a COPY of the live database and spine (twice), and the control (the live files + order_road.py) must go red
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
layout "$SCR/ctl"; \cp -p "$KDIR/order_road.py" "$SCR/ctl/finance/order_road.py"
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$SPINE" "$SCR/spine.db" || stop "!! [3/6] could not take a copy of the database or the spine - nothing installed"
W1=$(ORDER_PUSH_STUB="$SCR/push_stub.jsonl" py "$KDIR/walk_s1027.py" "$SCR/new/finance" "$SCR/old/finance" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(ORDER_PUSH_STUB="$SCR/push_stub.jsonl" py "$KDIR/walk_s1027.py" "$SCR/new/finance" "$SCR/old/finance" "$SCR/copyW.db")
[ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(ORDER_PUSH_STUB="$SCR/push_stub0.jsonl" py "$KDIR/walk_s1027.py" "$SCR/ctl/finance" "$SCR/old/finance" "$SCR/copyW.db")
echo "$W0" | grep -q "^FAIL W2 " && echo "$W0" | grep -q "^FAIL W10 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live files ($(echo "$W0" | tail -1))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$fr" = NEW ] && continue; b="$ROOT/$n.bak_S1027_${fr:0:8}"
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
import order_road as R, order_today as OT, order_d1053 as D, order_sheet as S, darpan_kal as K, order_rules as O
print('S1027 modules ok', R.KIT, R.VERSION, OT.S1027_OWNER_PATCHED, hasattr(S, '_s1027_source_before'), hasattr(D, '_s1027_live_before'), hasattr(K, '_s1027_payload_before'), hasattr(O, '_s1027_needs_you_before'), hasattr(O, 'KIT_S1024'))" 2>&1 | tail -1)
  [ "$TK" = "S1027 modules ok S1027_ORDER_CROSSCHECK 1.1 True True True True True True" ] || restore "the modules do not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1027 .*failed|S1027 owner page anchor|No module named .order_road|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] seven files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance $c1, the doors answer, the modules load on both pythons, the log clean"
SETDONE=1; ST=$(tool set "$LIVE_DB")
case "$ST" in "S1027 settings set: "*|"S1027 settings there: "*) ;; *) restore "the settings ($ST)";; esac
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && SPINE_DB="$SPINE" PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_NONE=1 timeout 300 "$VPY" -W ignore -B "$KDIR/s1027_tool.py" shape "$SCR/copyS.db" 2>&1 | tail -1)
case "$SH" in "S1027 shape "*) ;; *) restore "the live shape ($SH)";; esac
rm -f "$SCR/copyS.db"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] $ST"
say "      $SH  (on a copy)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1027_*. Undo: bash $KDIR/undo_s1027.sh"
