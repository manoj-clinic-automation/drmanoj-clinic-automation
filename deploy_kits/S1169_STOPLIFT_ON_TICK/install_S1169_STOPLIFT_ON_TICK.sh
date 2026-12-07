#!/bin/bash
# =============================================================================
#  install_S1169_STOPLIFT_ON_TICK.sh · kit S1169 (07-Dec-2026, Sanjeevni session 649) · F-2057
#   finance/order_s778.py 1af64e87 -> TO : one block before __main__ -- S1164's "Stop lifted" message is QUEUED as an owner_notice row
#                                         (key stoplift:<row>) for the five-minute tick (the road his daily messages take: recorded,
#                                         retried) instead of being sent straight from the lift with no record. + resend_s1169.
#  owner_notice.py is NOT changed (its table only).
#  [3/6] = the walk on copies of the live data (the scene: S1164's), the control on the live files. PYTHONHASHSEED=0.
#  [5/6] = what S1164's own record says about the two 11:41 messages, then the lifts of the last day with no row queued ONCE.
#  [6/6] = waits for the tick (up to 7 minutes) and prints how each went.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1169kit && \cp -rp /root/deploy/repo/deploy_kits/S1169_STOPLIFT_ON_TICK /tmp/s1169kit && bash /tmp/s1169kit/install_S1169_STOPLIFT_ON_TICK.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1169_STOPLIFT_ON_TICK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/order_s778.py 1af64e87")
NEWF=()
READS=("finance/owner_notice.py 117b04fc" "finance/order_sheet.py b3c00c87")
WALK_MIN="${WALK_MIN:-10}"; CONTROL_MIN="${CONTROL_MIN:-6}"; WAIT_TICK="${WAIT_TICK:-420}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1169_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1169"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1169_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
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
alltop() { for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata SPINE_DB="$SPINE" timeout 900 "$VPY" -u -W ignore -B "$KDIR/walk_s1169.py" "$1" "$2" "$SCR/copyW.db" ${3:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - order_s778.py is at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/order_s778.py walk_s1169.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
say "[2/6] order_s778.py at its FROM pin; owner_notice.py and order_sheet.py at the pins read; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
\cp -p "$KDIR/to/order_s778.py" "$SCR/new/finance/order_s778.py" || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not copy the database - nothing installed"
W0=$(walk "$SCR/old/finance" "$SCR/old/finance" --control); R0=$(echo "$W0" | tail -1)
case "$R0" in "CONTROL: "*" went red as they must"*) a=${R0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || { echo "$W0" | tail -6 | cut -c1-220; stop "!! [3/6] the control: $R0 - nothing installed"; };;
  *) echo "$W0" | tail -4 | cut -c1-220; stop "!! [3/6] the control on the live files: $R0 - nothing installed";; esac
W1=$(walk "$SCR/new/finance" "$SCR/old/finance"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1169 walk "*) a=${R1#S1169 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^FAIL" | head -8 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $R0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1169_$p" && [ "$(m5 "$ROOT/$n.bak_S1169_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/$n"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders/s454/order" "8106 /finance/porders/flow" "8106 /finance/porders/s454/abnahi"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import order_s778 as S
print('S1169 modules ok', S.KIT_S1169, callable(S.resend_s1169), S._s1164_tell.__module__)" 2>&1 | tail -1)
[ "$TK" = "S1169 modules ok S1169_STOPLIFT_ON_TICK True order_s778" ] || restore "the module does not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] order_s778.py placed (backup .bak_S1169_1af64e87) and read back; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the module loads; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
AF=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -W ignore -B -c "
import json, re, sqlite3, order_s778 as S
con = sqlite3.connect('$LIVE_DB', timeout=30)
def clean(s): return re.sub(r'https?://\S+', '<link>', re.sub(r'\d{10}', '##########', str(s)))[:140]
items = {str(r[0]): r[1] for r in con.execute('SELECT id, item FROM order_s778_na')}
lifts = [str(r[0]) for r in con.execute(\"SELECT ref FROM purchase_audit WHERE action='s1164_lift' ORDER BY id\")]
told = {}
for ref, det in con.execute(\"SELECT ref, detail FROM purchase_audit WHERE action='s1164_told' ORDER BY id\"):
    try: d = json.loads(det or '{}')
    except Exception: d = {}
    told[str(ref)] = 'sent=%s how=%s' % (d.get('sent'), clean(d.get('how')))
for ref in lifts:
    print('S1169 S1164 lifted %s (row %s): %s' % (items.get(ref, '?'), ref, told.get(ref, 'NO record of a message (never called, or its record rolled back)')))
if not lifts: print('S1169 S1164 lifted nothing so far')
got = S.resend_s1169(con, note=' (Sent again: the first message, at the lift, did not reach you.)')
print('S1169 queued for the tick: %s' % (', '.join('%s (stoplift:%d)' % (it, i) for i, it in got) or 'none'))
open('$SCR/keys.txt', 'w').write('\n'.join('stoplift:%d' % i for i, _it in got))
" 2>&1 | grep -E "^S1169 |Error|Traceback" | head -12)
echo "$AF" | grep -q "^S1169 queued for the tick" || restore "the data step: $(echo "$AF" | tail -2 | tr '\n' ' ' | cut -c1-200)"
echo "$AF" | sed 's/^S1169 /[5\/6] /'
TICK() { (cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True)
keys = [k for k in open(sys.argv[2]).read().split() if k]
rows = [c.execute('SELECT key, title, sent_at, how FROM owner_notice WHERE key=?', (k,)).fetchone() for k in keys]
print('ALL' if rows and all(r and r[2] for r in rows) else 'WAIT')
for r in rows:
    if r: print('   %s -- %s' % (r[1], ('sent %s IST by %s' % (r[2], str(r[3])[:80])) if r[2] else 'waiting for the tick'))" "$LIVE_DB" "$SCR/keys.txt" 2>/dev/null); }
if [ -s "$SCR/keys.txt" ]; then
  waited=0; ST=$(TICK)
  while [ "$(echo "$ST" | head -1)" != "ALL" ] && [ "$waited" -lt "$WAIT_TICK" ]; do sleep 20; waited=$((waited+20)); ST=$(TICK); done
  say "[6/6] the tick (every 5 minutes):"; echo "$ST" | tail -n +2
fi
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1169.sh"
