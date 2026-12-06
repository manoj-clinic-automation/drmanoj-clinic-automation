#!/bin/bash
# =============================================================================
#  install_S1118_LAST_READERS.sh · kit S1118 (06-Dec-2026, Sanjeevni session 625) · S617_BUILD_SEQUENCE SJ-3, the last readers · A-D218
#   finance/item_ledger.py     0b33b254 -> TO : the bill panel pairs the paper's lines with Marg's by the one reader's word
#   finance/marg_billwatch.py  9edda626 -> TO : the paper panel the same
#   finance/scan_ask.py        13787e07 -> TO : the staff scan question's candidate bills the same
#  Each passes provisional_s781's own _s1112_same (bill_name.verdict) to pair_lines, as the Purchase bills page does since S1112.
#  The switch order.reader_pair ('0' = the old name rule) covers these too. provisional_s781.py is not changed.
#  [3/6] = the walk + control on copies, then the live version's pairs and this kit's on the real data side by side; a change the
#  reader's word does not explain stops the install. PYTHONHASHSEED=0 on both sides (F-2014).
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1118kit && \cp -rp /root/deploy/repo/deploy_kits/S1118_LAST_READERS /tmp/s1118kit && bash /tmp/s1118kit/install_S1118_LAST_READERS.sh
#  (DRY=1 before bash: every gate, the walk, the control and the side by side on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1118_LAST_READERS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_ASSETS="${LIVE_ASSETS:-$ROOT/assetapp/assets.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/item_ledger.py 0b33b254" "finance/marg_billwatch.py 9edda626" "finance/scan_ask.py 13787e07")
READS=("finance/provisional_s781.py bf3f051b" "finance/bill_name.py 18328d8c" "finance/item_name.py b4a486cf")
WALK_MIN="${WALK_MIN:-4}"; CONTROL_MIN="${CONTROL_MIN:-3}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1118_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1118"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1118_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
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
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 2400 "$VPY" -u -W ignore -B "$KDIR/walk_s1118.py" "$1" "$SCR/copyW.db" "$SCR/spineW.db" "$SCR/assetsW.db" "$SCR/dump_$2.json" ${3:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - the three files are at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/item_ledger.py to/marg_billwatch.py to/scan_ask.py walk_s1118.py compare_s1118.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -s "$LIVE_ASSETS" ] && [ -s "$LIVE_SPINE" ] || stop "!! [2/6] the database, the asset app's database or the spine is not there - nothing installed. Tell Claude."
say "[2/6] the three files at their FROM pins; provisional_s781 / bill_name / item_name at the pins read; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for f in item_ledger.py marg_billwatch.py scan_ask.py; do \cp -p "$KDIR/to/$f" "$SCR/new/finance/$f" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$LIVE_ASSETS" "$SCR/assetsW.db" && copydb "$LIVE_SPINE" "$SCR/spineW.db" || stop "!! [3/6] could not take copies of the databases - nothing installed"
W0=$(walk "$SCR/old/finance" old --control); R0=$(echo "$W0" | tail -1)
case "$R0" in "CONTROL: "*" went red as they must") a=${R0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || { echo "$W0" | tail -6 | cut -c1-220; stop "!! [3/6] the control: $R0 - nothing installed"; };;
  *) echo "$W0" | tail -4 | cut -c1-220; stop "!! [3/6] the control on the live files: $R0 - nothing installed";; esac
W1=$(walk "$SCR/new/finance" new); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1118 walk "*) a=${R1#S1118 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $R0"
echo "$W0" | grep "dump:" | sed 's/dump:/live version dump:/'; echo "$W1" | grep "dump:" | sed 's/dump:/this kit dump:    /'
CMP=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 timeout 900 "$VPY" -W ignore -B "$KDIR/compare_s1118.py" "$SCR/dump_old.json" "$SCR/dump_new.json" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/spineW.db" 2>&1)
echo "$CMP" | grep -v "^COMPARE" | cut -c1-200
echo "$CMP" | tail -1 | grep -q "^COMPARE CLEAN" || stop "!! [3/6] the side by side on the real data: $(echo "$CMP" | tail -1) - nothing installed. Send a photo of this screen to Claude."
rm -f "$SCR"/copyW.db "$SCR"/assetsW.db "$SCR"/spineW.db
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the side by side green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1118_$p" && [ "$(m5 "$ROOT/$n.bak_S1118_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ROOT/$n" "$S" 2>/dev/null; chown --reference="$ROOT/$n" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/sanjeevni/ledger/api/healthz" "8106 /finance/sanjeevni/marg-watch/api/healthz" "8106 /finance/purchase/page/scans" "8106 /finance/porders/flow"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import item_ledger as IL, marg_billwatch as MB, scan_ask as SA
print('S1118 modules ok', all(hasattr(m, '_s1118_same') for m in (IL, MB, SA)))" 2>&1 | tail -1)
  [ "$TK" = "S1118 modules ok True" ] || restore "the modules do not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] the three files placed (backups .bak_S1118_*) and read back; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the modules load on both pythons; the log clean"
say "[5/6] the switch: order.reader_pair (unset = on; '0' = the old name rule everywhere, no undo needed)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1118.sh"
