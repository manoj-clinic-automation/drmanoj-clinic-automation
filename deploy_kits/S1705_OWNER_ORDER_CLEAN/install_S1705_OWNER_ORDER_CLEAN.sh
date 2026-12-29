#!/bin/bash
# =============================================================================
#  install_S1705_OWNER_ORDER_CLEAN.sh . kit S1705 (29-Dec-2026, Sanjeevni session 811) . plan v2.1 step 5, file 2 (D1735; S808_KIT_D_PLAN).
#   His order section written clean, from his FINAL mock-up (https://claude.ai/artifact/DhD6ViNUeWZ1c22kX187Kd, "ok" 12:13 29-Dec):
#   NEW order_owner.py -- his section of the Purchase orders page (a table per dealer with Marg stock, the day's road in one line, names to
#   confirm, how it came together folded; a read-only preview while the system order is held) and its doors; order_today.py written once
#   (Darpan's reader and doors, the pushes -- every answer equal to the live file's, proven by the walk); sys_preview.py retired (its page
#   now opens his section); owner_book.py's S1565 mount block out. Darpan's tab, reception and the pushes do not change. No switch flipped.
#  Files of /root/finance: order_today.py owner_book.py order_owner.py (new); sys_preview.py -> _archive_S1705/. No data step. Two minutes.
#  One word from the phone:  publish S1705   (DRY=1 before bash: gates and walks only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1705_OWNER_ORDER_CLEAN/undo_s1705.sh
# =============================================================================
KIT="S1705_OWNER_ORDER_CLEAN"; FILES="order_today.py owner_book.py order_owner.py"; RETIRE="sys_preview.py"
WALK="walk_s1705.py"; EQ="eq_s1705.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-20}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
declare -A FROMS=([order_today.py]=c50b2390 [owner_book.py]=6ec96e26 [order_owner.py]=absent [sys_preview.py]=6862195c)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-$VPY}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1705_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
ARCH="$ROOT/finance/_archive_S1705"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { [ -e "$1" ] && m5 "$1" | cut -c1-8 || echo absent; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
hbody() { if [ -n "${HEALTH_BODY_CMD:-}" ]; then $HEALTH_BODY_CMD "$1" "$2"; else curl -s -m 8 "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1705"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { [ "$(p8 "$ROOT/finance/$1")" = "${FROMS[$1]}" ]; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1705.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES $RETIRE; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$ROOT"/finance/*.sql "$1/" 2>/dev/null
           \cp -p "$ROOT"/finance/finance_ui/*.html "$ROOT"/finance/finance_ui/*.js "$1/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         FINANCE_DB="$3" SPINE_DB="$SCR/nospine.db" nice -n 10 timeout 600 env FIN="$2" DB="$3" OUT="${4:-}" "$APY" -u -W ignore -B "$KDIR/$1" 2>&1); }
reds() { echo "$1" | awk '/ of [0-9]+ green/{print $3-$1}' | tail -1; }
fin() { (cd "$ROOT/finance" && TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -B -W ignore "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done; [ -e "$ROOT/finance/$RETIRE" ] && ALL=0
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - every file at its TO pin, $RETIRE retired."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES $RETIRE; do
  at_from "$f" || stop "!! [2/5] $f is $(p8 "$ROOT/finance/$f"), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
grep -q "order_today.init(app, auth)" "$ROOT/finance/order_flow.py" && grep -q "order_today.OWNER_HTML" "$ROOT/finance/order_flow.py" \
  || stop "!! [2/5] order_flow.py no longer mounts order_today (its S1005 block) - nothing installed. Tell Claude."
for f in $FILES; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/to/$f" || stop "!! [2/5] $f does not compile on $APY - nothing installed"; done
for f in $WALK $EQ; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/5] finance.db is not there - nothing installed. Tell Claude."
say "[2/5] the live files read at their pins; order_flow still mounts order_today; the kit compiles on $APY"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/5] no copy of finance.db - nothing installed"
\cp -p "$SCR/w.db" "$SCR/c.db"
layout "$SCR/ctl"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done; rm -f "$SCR/new/$RETIRE"
say "[3/5] the walks: the real modules on copies (a minute or two; nothing live is touched) ..."
QO=$(pyr "$EQ" "$SCR/ctl" "$SCR/w.db" "$SCR/eq_live.json"); QN=$(pyr "$EQ" "$SCR/new" "$SCR/w.db" "$SCR/eq_kit.json")
[ -s "$SCR/eq_live.json" ] && [ -s "$SCR/eq_kit.json" ] || { echo "$QO $QN" | tail -4 | cut -c1-240; stop "!! [3/5] the equality walk did not finish - nothing installed. Send a photo of this screen to Claude."; }
QD=$(cd /tmp && "$APY" -c "
import json,sys; a=json.load(open(sys.argv[1])); b=json.load(open(sys.argv[2]))
d=[k for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)]; print('EQUAL %d' % len(a) if not d else 'DIFFER ' + ' '.join(d[:8]))" "$SCR/eq_live.json" "$SCR/eq_kit.json")
case "$QD" in EQUAL*) ;; *) stop "!! [3/5] Darpan's side would change: $QD - nothing installed. Send a photo of this screen to Claude.";; esac
WN=$(pyr "$WALK" "$SCR/new" "$SCR/w.db"); WO=$(pyr "$WALK" "$SCR/ctl" "$SCR/c.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error|stopped" | head -8 | cut -c1-240; stop "!! [3/5] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] Darpan's tab, reception, the pushes: every answer of the new order_today equal to the live one ($(echo "$QD" | awk '{print $2}') answers, $(echo "$QN" | grep -o 'day [0-9-]*'));"
say "      his section: $(echo "$WN" | grep ' of [0-9]* green' | awk '{print $1"/"$3}') green; the live files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance $f0 - nothing installed"
mkdir -p "$ARCH" || stop "!! [4/5] could not make $ARCH - nothing placed"
for f in $FILES; do
  if [ "${FROMS[$f]}" != absent ]; then
    \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1705_${FROMS[$f]}" && [ "$(p8 "$ROOT/finance/$f.bak_S1705_${FROMS[$f]}")" = "${FROMS[$f]}" ] || stop "!! [4/5] could not back up $f - nothing placed"
  fi
  STG="$ROOT/finance/.$f.s1705"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$ROOT/finance/order_flow.py" "$STG" 2>/dev/null; chown --reference="$ROOT/finance/order_flow.py" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1705" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
mv -f "$ROOT/finance/$RETIRE" "$ARCH/$RETIRE" || restore "the retirement of $RETIRE"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1705 |S1005 doors not mounted" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/5] order_today.py, owner_book.py, order_owner.py placed (backups .bak_S1705_<old pin>), read back at their TO pins; $RETIRE -> _archive_S1705/; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
RD=$(fin -c "
import order_today, order_owner
print('READ the installed files: %s' % ('order_owner %s, his section %d characters' % (order_owner.VERSION, len(order_today.OWNER_HTML)) if order_today.KIT_FILE == 'S1705_OWNER_ORDER_CLEAN' else 'NOT S1705'))
" | grep '^READ' | tail -1)
echo "$RD" | grep -q "^READ the installed files: order_owner 1.0" || restore "the read in place: $(echo "$RD" | cut -c1-200)"
h=$(hz 8106 /finance/porders/api/today/healthz); case "$h" in 404|000|5*) restore "his section's door answers $h";; esac
h2=$(hz 8106 /finance/porders/flow); case "$h2" in 404|000|5*) restore "/finance/porders/flow answers $h2";; esac
PLACING=0
rm -f "$SCR/w.db" "$SCR/c.db"
say "[5/5] ${RD#READ } . his page and its door answer a visitor with no login ($h2 / $h -- the login gate)"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Your order section on Purchase orders is the new one (a preview while the system order is held). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1705.sh"
