#!/bin/bash
# =============================================================================
#  install_S1219_STATEMENT_PAYMENT_PLACES.sh · kit S1219 (11-Dec-2026, Scan App session 675) · his words 20:48-20:53 11-Dec (D1363),
#   'build in a fresh session' 20:53, 'Do 1219 here' 22:43. /root/assetapp/supplier_statement.py a65baa9a (S1218) -> S1219:
#   (1) F-2109 the statement's payment IS the paper's payment -- written by the sorting desk's own Save (paid by Dr MK: My expense,
#   a bill, its 'Paid?') or its record_payment (paid by the Clinic); stmt_pay keeps only a pointer; (2) D1363 his own view: each
#   line's place, Replaced = R&M, Added = new, four totals; (3) F-2111 '+ another machine' asks the place; (4) F-2110 no second
#   battery place for a machine named UPS; (5) the supplier's ledger /statements/supplier/<sid>, linked (vendor page re-bound).
#   Data step (once, guarded): the Medical PC to Sanjeevni, LAB UPS SMALL 2026 to NK Pathology, the extra UPS place retired,
#   B-0432's payment made the paper's own (filed once under Dr MK).
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1219kit && \cp -rp /root/deploy/repo/deploy_kits/S1219_STATEMENT_PAYMENT_PLACES /tmp/s1219kit && bash /tmp/s1219kit/install_S1219_STATEMENT_PAYMENT_PLACES.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1219_STATEMENT_PAYMENT_PLACES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; FDB="${FDB:-$ROOT/finance/finance.db}"
FILES=("assetapp/supplier_statement.py a65baa9a")
READS=("assetapp/asset_register.py de3707e7" "assetapp/sorting_desk.py fda55ebe" "assetapp/asset_machine.py 542e2649"
       "assetapp/batteries.py bb082b4c" "assetapp/stationery.py 460d3792" "assetapp/scanapp_home.py f88c1fec")
WALK_N="${WALK_N:-28}"
CTL_N="${CTL_N:-25}"
LIVE_ANY="${LIVE_ANY:-}"                                              # the rehearsal only: its made-up database has no statement
# the earlier kits' walks on the new files: name · walk · its exact last line · the ids red by design
#   S1218: A4 the place word now follows 'replaced' . N1 '+ another machine' now asks the place (F-2111) . P2 the payment box now
#   shows the account . C1 T5 T6 the counts after N1 (one more line to allot). H1: the home has a 7th tile (since S1218).
OTHERS=("S1218 S1218_SUPPLIER_STATEMENT/walk_s1218_app.py WALK:_34_green,_6_red A4,N1,P2,C1,T5,T6"
        "S1217 S1217_PHARM_SCANS_IST/walk_s1217_app.py WALK:_16_green,_1_red H1"
        "S1216 S1216_SCANAPP_HOME/walk_s1216_app.py WALK:_15_green,_1_red H1"
        "S1213 S1213_RM_TOP_BLOCK/walk_s1213_app.py WALK:_15_green,_0_red -")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1219_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1219"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1219_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: scan app $(wait200 "$A_PORT" /healthz). The database was not changed by the step that went red. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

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
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(p8 "$ROOT/$n")" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
mkdir -p "$SCR/from" "$SCR/rebuilt" && \cp -p "$ROOT/assetapp/supplier_statement.py" "$ROOT/assetapp/scanapp_home.py" "$SCR/from/" \
  && apy "$KDIR/make_s1219.py" "$SCR/from/supplier_statement.py" "$SCR/rebuilt/supplier_statement.py" "$KDIR/s1219_block.py" >/dev/null \
  || stop "!! [2/6] the rebuild from the box's own file failed - nothing installed"
[ "$(m5 "$SCR/rebuilt/supplier_statement.py")" = "$(to_of assetapp/supplier_statement.py)" ] || stop "!! [2/6] the rebuild of supplier_statement.py on the box differs from the kit's - nothing installed"
PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/supplier_statement.py" || stop "!! [2/6] supplier_statement.py does not compile on $APY - nothing installed"
say "[2/6] supplier_statement.py at its FROM pin, rebuilt on the box = the kit's; asset_register / sorting_desk / asset_machine / batteries / stationery / scanapp_home at their pins"
lay() { mkdir -p "$SCR/to" "$SCR/k3app" || return 1
  \cp -p "$KDIR/supplier_statement.py" "$ROOT/assetapp/scanapp_home.py" "$SCR/to/" || return 1
  for f in "$ROOT"/assetapp/*.py "$ROOT"/assetapp/*.js "$ROOT"/assetapp/*.json; do if [ -f "$f" ]; then \cp -p "$f" "$SCR/k3app/" || return 1; fi; done
  \cp -p "$KDIR/supplier_statement.py" "$SCR/k3app/" || return 1; }
lay || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1219_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1219_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1219_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
[ "$W0" = "CONTROL: $CTL_N went red as they must" ] || stop "!! [3/6] the control on the live file: $W0 - nothing installed"
OK_OTHERS=""
for o in "${OTHERS[@]}"; do set -- $o; nm="$1"; wk="$2"; want="${3//_/ }"; reds="$4"
  out=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/k3app"); got=$(echo "$out" | grep -E '^WALK' | tail -1)
  rid=$(echo "$out" | awk '/^RED /{print $2}' | paste -sd, -); [ -n "$rid" ] || rid="-"
  [ "$got" = "$want" ] && [ "$rid" = "$reds" ] || stop "!! [3/6] $nm's own walk on the new file: $got (red: $rid; expected $want, red $reds) - nothing installed"
  OK_OTHERS="$OK_OTHERS $nm ok$([ "$reds" = - ] || echo " ($reds by design)") ."; done
L1=$(apy "$KDIR/live_s1219.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" --fin "$FDB" $LIVE_ANY)
LL=$(echo "$L1" | tail -1)
case "$LL" in "LIVE: "*) ;; *) echo "$L1" | sed 's/^/      /' | tail -12; stop "!! [3/6] the live shape: $LL - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live file: $W0"
say "      the earlier kits' walks on the new file:$OK_OTHERS"
echo "$L1" | grep -E '^  (data|statement|ledger)' | cut -c1-230 | sed 's/^/      /'
say "      the live shape (a copy of the live database, the data step run on the COPY): ${LL#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1219_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1219_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import sys, stationery, scanapp_home as h, supplier_statement as s; print('loads:', h.VERSION, h.FIX, s.VERSION, s.VERSION_S1219)" 2>&1 | tail -1)
case "$EN" in "loads: S1216 S1217 S1218 S1219") ;; *) restore "the files do not load: $EN";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1216|S1217|S1218|S1219" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
PLACING=0
say "[4/6] supplier_statement.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && { PLACING=1; restore "rehearsal: a forced red at [5/6]"; }
PLACING=1
D1=$(cd /tmp && ASSETS_DB="$ADB" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -u -W ignore -B "$KDIR/data_s1219.py" --app "$ROOT/assetapp" 2>/dev/null)
DL=$(echo "$D1" | tail -1)
case "$DL" in "DATA: "*) ;; *) restore "the data step: $DL";; esac
D2=$(cd /tmp && ASSETS_DB="$ADB" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -u -W ignore -B "$KDIR/data_s1219.py" --app "$ROOT/assetapp" --dry 2>/dev/null | tail -1)
case "$D2" in "DATA: 0 change(s)"*) ;; *) restore "the data step a second time would change something: $D2";; esac
PLACING=0
say "[5/6] the data step (once, under one write lock; a second run changes nothing):"
echo "$D1" | grep '^  ' | sed 's/^/      /'
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). What your pages show now:"
say "      the statement -- paid on the paper itself ('Paid 04-12-2026 — nothing due'), filed once under My expense — Dr MK; each line's place;"
say "      'Where the money went' (your view only). The paper B-0432 shows the payment on its own page and on the sorting desk."
say "      https://followup.dr-manoj.in/scanapp/statements  .  https://followup.dr-manoj.in/scanapp/computers"
say "      Backup: supplier_statement.py.bak_S1219_a65baa9a; the database $(basename "$DBB"). Undo: bash $KDIR/undo_s1219.sh"
