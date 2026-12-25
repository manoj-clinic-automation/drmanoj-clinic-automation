#!/bin/bash
# =============================================================================
#  install_S1603_ORDER_RULES_CLEAN.sh . kit S1603 (25-Dec-2026, Sanjeevni session 769) . plan v2.1 step 5, file 1 = S760_RESTART_PLAN kit C.
#   /root/finance/order_rules.py WRITTEN ONCE: the 37 kits' layers each defined one time (no function defined over itself, no _before_
#   chain but the K-C shadow's one hook). Gains: one medicine under several Marg packs is ordered as ONE line on the pack bought now
#   (med_names.families -- stock, on the way and sales summed in tablets; a retired pack is never on the list); "on the way" is the order
#   book's alone (order.on_order_days / in_transit_days / engine_source retired). The system order stays held (D1240) -- nothing reaches
#   a staff screen. Setting order.families ('0' = each pack on its own, exactly as before).
#  REFUSES until step 4 is closed: three clean nights in a row from 25-Dec (ORDER_AGREE, FALSE_CARRY, MATCH_AGREE red 0).
#  File of /root/finance: order_rules.py. No data step. About five minutes (the walk runs old beside new on copies).
#  One word from the phone:  publish S1603   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1603_ORDER_RULES_CLEAN/undo_s1603.sh
# =============================================================================
KIT="S1603_ORDER_RULES_CLEAN"; FILES="order_rules.py"
WALK="walk_s1603.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-6}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
declare -A FROMS=([order_rules.py]=1371589b)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-$VPY}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1603_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1603"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { [ "$(m5 "$ROOT/finance/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1603.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/spine"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$1/" 2>/dev/null
           \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         SPINE_DB="$SCR/spine.db" nice -n 10 timeout 2400 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }
fin() { (cd "$ROOT/finance" && TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -B -W ignore "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - every file at its TO pin."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  at_from "$f" || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in to/order_rules.py "$WALK" probe.py cmp.py mut.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] the spine ($LIVE_SPINE) is not there - nothing installed. Tell Claude."
# plan v2.1 rule 0.1: step 5 is never built on a step that is not closed -- step 4 closes on three clean nights in a row from 25-Dec
S4=$(cd /tmp && "$APY" -B -c "
import sqlite3, sys, datetime as dt
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True)
runs = c.execute(\"SELECT MAX(id), substr(at,1,10) d FROM doctor_run WHERE substr(at,1,10)>='2026-12-25' GROUP BY d ORDER BY d DESC LIMIT 3\").fetchall()
bad = []
for rid, day in runs:
    n = c.execute(\"SELECT COUNT(*) FROM doctor_finding WHERE run_id=? AND sev='red' AND code IN ('ORDER_AGREE','FALSE_CARRY','MATCH_AGREE')\", (rid,)).fetchone()[0]
    if n:
        bad.append('%s: %d red' % (day, n))
days = sorted(d for _r, d in runs)
row = len(days) == 3 and all((dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days == 1 for a, b in zip(days, days[1:]))
print('STEP4 %s nights %s%s' % ('CLOSED' if (row and not bad) else 'OPEN', ','.join(days) or '-', (' . ' + '; '.join(bad)) if bad else ''))
" "$LIVE_DB" 2>&1 | grep '^STEP4' | tail -1)
case "$S4" in "STEP4 CLOSED"*) ;; *) [ "${STEP4_DONE:-0}" = 1 ] || stop "!! [2/6] step 4 is not closed yet (${S4:-no reading}): kit C waits for three clean nights in a row from 25-Dec. Nothing installed; run it again the morning after the third.";; esac
say "[2/6] the live file reads at its pin; the kit compiles on $APY; ${S4:-step 4 (forced)}"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
copydb "$LIVE_SPINE" "$SCR/spine.db" || stop "!! [3/6] no copy of the spine - nothing installed"
layout "$SCR/ctl"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done
say "[3/6] the walk: old beside new on copies of today's data (about four minutes; nothing is touched yet) ..."
WN=$(WALK_PROBES="${WALK_PROBES:-1}" pyr "$KDIR/$WALK" "$SCR/new" "$SCR/ctl" "$SCR/w.db"); WO=$(WALK_PROBES=0 pyr "$KDIR/$WALK" "$SCR/ctl" "$SCR/ctl" "$SCR/w.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-240; stop "!! [3/6] the walk on the new file: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old file fails ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old file $RO red (the control)"
echo "$WN" | grep -E "^ok  P[123] " | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in $FILES; do
  \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1603_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1603_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"
  STG="$ROOT/finance/.$f.s1603"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$ROOT/finance/$f" "$STG" 2>/dev/null; chown --reference="$ROOT/finance/$f" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1603" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] order_rules.py placed (backup .bak_S1603_1371589b), read back at its TO pin; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
d1=$(hz 8106 /finance/porders)
case "$d1" in 404|000|5*) restore "the purchase orders page answers $d1";; esac
copydb "$LIVE_DB" "$SCR/r.db" || restore "no copy of finance.db for the read in place"
RD=$(fin -c "
import sqlite3, order_rules as OR, med_names as MN
c = sqlite3.connect('$SCR/r.db', timeout=30); c.row_factory = sqlite3.Row
d = OR.plan(c)
ls = [l for v in d['vendors'].values() for l in v['lines']]
F = MN.families(c)
ret = sorted({l['item'] for l in ls if F.get(MN.nm(l['item'])) and MN.nm(F[MN.nm(l['item'])]['current']) != MN.nm(l['item'])})
fam = ['%s (%s)' % (l['item'], ', '.join(l['pack_family'])) for l in ls if l.get('pack_family')]
print('READ the plan in place: engine %s . %d suppliers . %d lines . family lines %d%s . retired packs on the list %d%s' % (d.get('engine'),
      len(d['vendors']), len(ls), len(fam), (' (' + '; '.join(fam)[:160] + ')') if fam else '', len(ret), (' ' + ', '.join(ret)) if ret else ''))
" | grep '^READ' | tail -1)
echo "$RD" | grep -q "^READ the plan in place: engine spine .* retired packs on the list 0$" || restore "the read in place: $(echo "$RD" | cut -c1-200)"
ST=$(cd "$ROOT/finance" && FINANCE_DB="$SCR/r.db" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata "$VPY" -B -W ignore "$ROOT/finance/order_rules.py" status 2>&1 | tail -1)
echo "$ST" | grep -q '"day"' || restore "the cron's own run (order_rules.py status): $(echo "$ST" | cut -c1-160)"
PLACING=0
rm -f "$SCR/w.db" "$SCR/r.db" "$SCR/spine.db"
say "[5/6] ${RD#READ } . the cron's own run answers . the purchase orders page answers $d1 to a visitor with no login"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The cron runs it at its next tick, the K-C shadow at 09:12. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1603.sh"
