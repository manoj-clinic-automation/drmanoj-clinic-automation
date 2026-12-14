#!/bin/bash
# =============================================================================
#  install_S1316_SALE_ATTRIBUTION_SETTLE.sh · kit S1316 (14-Dec-2026, Sanjeevni session 687) · AF-42 of the 14-Dec weekly audit, on his decisions
#   07:26-07:31 14-Dec (the parent's S697) and his 'go' 07:38. A pharmacy bill line nobody could name is SETTLED where it is parked: no phone
#   last-4 -> a counter sale; last-4 + given name -> that patient; last-4 of ONE family -> that family (the buyer as a member); several families,
#   ONE visited within 7 days -> that family; else a counter sale marked unsure (for the weekly review). One sale_item booked, the review row
#   kept and resolved -- as a person's 'assign' does; the day panel's Marg total, the label bills and the non-cash rows are unchanged.
#   finance/finance_ingest.py   79ba701f -> TO : the park step settles; s1316_settle_open / s1316_undo / s1316_unsure.
#   [5/6] the DATA STEP: finance.db backed up (finance.db.bak_S1316_<time>), then the lines already parked settled (14-Dec copy: 214 lines,
#   Rs 1,10,758: counter sale 165 . first name 7 . family 22 . family by visit 3 . unsure 17), every day's line_sum re-checked.
#  [3/6] = the walk (17 cases on copies of the live finance.db: the data step, a made-up day through the ingest beside the old file, the switch,
#  the guards, the undo) on the new file and the old one (the control); five mutants, each red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1316_SALE_ATTRIBUTION_SETTLE_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1316kit && \cp -rp /root/deploy/repo/deploy_kits/S1316_SALE_ATTRIBUTION_SETTLE /tmp/s1316kit && : > /root/deploy/S1316_SALE_ATTRIBUTION_SETTLE_install.log && (setsid nohup bash /tmp/s1316kit/install_S1316_SALE_ATTRIBUTION_SETTLE.sh > /root/deploy/S1316_SALE_ATTRIBUTION_SETTLE_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1316_SALE_ATTRIBUTION_SETTLE_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
#  Switch: setting ingest.s1316_settle = 0 (or /root/finance/_off/S1316_OFF) -> parked as before.
#  Undo (the data first, then the file): bash /root/deploy/repo/deploy_kits/S1316_SALE_ATTRIBUTION_SETTLE/undo_s1316.sh
# =============================================================================
KIT="S1316_SALE_ATTRIBUTION_SETTLE"; FILE="finance_ingest.py"; FROM=79ba701f; WALK="walk_s1316.py"; MUTATE="mutate_s1316.py"; MUTANTS="m1_family_first m2_no_cid_guard m3_any_visit m4_no_booking m5_no_switch"; CONTROL_RED_MIN="${CONTROL_RED_MIN:-10}"

set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1316_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.$FILE.s1316"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" LIVE_DB="$LIVE_DB" APY="$APY" NORESTART=1 bash "$KDIR/undo_s1316.sh" 2>&1 | sed 's/^/   /'
  restart || true
  say "   $FILE $( [ "$(m5 "$ROOT/finance/$FILE" | cut -c1-8)" = $FROM ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$1/" 2>/dev/null; [ -d "$ROOT/finance/finance_ui" ] && \cp -rp "$ROOT/finance/finance_ui" "$1/"; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 1200 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/$FILE")" = "$(to_pin "$FILE")" ] || { say "!! [1/6] the kit's $FILE is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ]; then say "$KIT: ALREADY INSTALLED - $FILE at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -s "$ROOT/finance/$FILE" ] || stop "!! [2/6] $ROOT/finance/$FILE is not there - STOP, nothing installed."
[ "$(m5 "$ROOT/finance/$FILE" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $FILE is $(m5 "$ROOT/finance/$FILE" | cut -c1-8), not $FROM - changed after this kit was built. STOP, nothing installed. Tell Claude."
for f in "to/$FILE" "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] $FILE read at its pin; the kit compiles on $APY"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR/to/$FILE" "$SCR/new/"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/w.db" "$SCR/old"); WO=$(pyr "$KDIR/$WALK" "$SCR/old" "$SCR/w.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new file: ${RN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old file fails ${RO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; NMUT=0; mkdir -p "$SCR/mut"; pyr "$KDIR/$MUTATE" "$KDIR/to/$FILE" "$SCR/mut" >/dev/null || stop "!! [3/6] the mutants could not be made - nothing installed"
for m in ${MUTS:-$MUTANTS}; do NMUT=$((NMUT+1)); rm -rf "${SCR:?}/m"; \cp -rp "$SCR/new" "$SCR/m"; \cp -p "$SCR/mut/$m.py" "$SCR/m/$FILE"
  F=$(reds "$(pyr "$KDIR/$WALK" "$SCR/m" "$SCR/w.db" "$SCR/old")"); MR="$MR ${m%%_*}:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/m"; done
[ "$nred" = "$NMUT" ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old file $RO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
\cp -p "$ROOT/finance/$FILE" "$ROOT/finance/$FILE.bak_S1316_$FROM" && [ "$(m5 "$ROOT/finance/$FILE.bak_S1316_$FROM" | cut -c1-8)" = "$FROM" ] || stop "!! [4/6] could not back up $FILE - nothing placed"
STG="$ROOT/finance/.$FILE.s1316"; REF="$ROOT/finance/$FILE"
{ cat "$KDIR/to/$FILE" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$FILE")" ]; } || stop "!! [4/6] could not stage $FILE - nothing placed"
PLACING=1
mv -f "$STG" "$ROOT/finance/$FILE" || restore "the rename of $FILE"; [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ] || restore "the read back of $FILE"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] $FILE placed (backup .bak_S1316_$FROM), read back at its TO pin; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
BK="$ROOT/finance/finance.db.bak_S1316_$STAMP"
copydb "$LIVE_DB" "$BK" || restore "a backup of finance.db before the data step"
DS=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$APY" -W ignore -B -c "
import sqlite3, finance_ingest as F
con = sqlite3.connect('$LIVE_DB', timeout=60)
out, days = F.s1316_settle_open(con)
con.commit()
n = con.execute(\"SELECT COUNT(*) FROM sale_item_review r JOIN day_entry d ON d.id=r.day_entry_id JOIN ingest_batch b ON b.id=r.ingest_batch_id \"
                \"WHERE r.status='open' AND d.unit='medical' AND b.adapter<>'sarvam_ocr' AND COALESCE(r.guess_clinic_id,'')=''\").fetchone()[0]
m = con.execute(\"SELECT COUNT(*) FROM recon_exception WHERE kind='line_sum_vs_day_total' AND status='open' AND unit='medical'\").fetchone()[0]
t = sum(v[1] for v in out.values())
print('DATA %d lines Rs %s settled: %s | days %d | still parked %d | line_sum open %d' % (sum(v[0] for v in out.values()), format(t // 100, ','),
      ' . '.join('%s %d' % (k, v[0]) for k, v in sorted(out.items())), len(days), n, m))
" 2>&1) )
echo "$DS" | grep -q "^DATA" || restore "the data step: $(echo "$DS" | tail -1 | cut -c1-140)"
say "[5/6] $(echo "$DS" | grep '^DATA' | cut -c1-300); backup $BK"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1316.sh"
