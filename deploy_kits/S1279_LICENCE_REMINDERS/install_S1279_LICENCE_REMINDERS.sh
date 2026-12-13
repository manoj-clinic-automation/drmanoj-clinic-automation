#!/bin/bash
# =============================================================================
#  install_S1279_LICENCE_REMINDERS.sh · kit S1279 (13-Dec-2026, Scan App session 689) · his word 19:53 IST and 'Daily right after the
#   3rd'. One appended block in /root/assetapp/licences.py 4616e064 (a licence's reminder pattern: standard / fire = 30.23.16 days then
#   daily / weekly; a vendor WhatsApp from the reception phone at 1 month (and 7 days) before; table lic_plan), a NEW
#   /root/assetapp/licence_wa.py (the hourly run) and one cron line (# S1279_LICENCE_WA, 09:28-20:28 IST, the ALL_OFF guard).
#   Data step heal_s1279 (once, guarded): fire refills, Nagar Nigam due 30 June weekly from 1 May, PI Dr Bhawna -> Namit 1m+7d,
#   PI Dr Manoj -> Rakesh (HICL) 1m (his number to be added on the Vendors page), the paramedic line renamed. Restart.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1279kit && \cp -rp /root/deploy/repo/deploy_kits/S1279_LICENCE_REMINDERS /tmp/s1279kit && bash /tmp/s1279kit/install_S1279_LICENCE_REMINDERS.sh
#  (DRY=1 before bash: every gate, the walks and the control; NOTHING written.)
# =============================================================================
set -u
KIT="S1279_LICENCE_REMINDERS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRON="${CRONTAB_CMD:-crontab}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; FDB="${FDB:-$ROOT/finance/finance.db}"
FILES=("assetapp/licences.py 4616e064")
NEWF=("assetapp/licence_wa.py")
READS=("assetapp/scanapp_home.py 5351b445" "assetapp/asset_register.py de3707e7" "assetapp/sorting_desk.py fda55ebe" "assetapp/renewals_one.py a5bc512f" "finance/reception_phone_queue.py a37f3e6d")
TAG="# S1279_LICENCE_WA"
LINE="28 9-20 * * * [ -e /root/finance/_off/ALL_OFF ] || (cd /root/assetapp && TZ=Asia/Kolkata flock -n /tmp/s1279_wa.lock /usr/bin/python3 -B licence_wa.py --run /root/assetapp/assets.db >> /root/assetapp/licence_wa.log 2>&1) $TAG"
WALK_N="${WALK_N:-23}"
CTL_N="${CTL_N:-22}"
LIVE_ANY="${LIVE_ANY:-}"                                              # the rehearsal only: its made-up database has no owner login
# the earlier kits' walks: each must say the SAME on the box's files today and on the new files (name . walk)
OTHERS=("S1229 S1229_LICENCES_ONE_LIST/walk_s1229_app.py" "S1246 S1246_GOTO_YOURS_ONLY/walk_s1246_app.py" "S1265 S1265_LICENCES_UPLOAD_BOX/walk_s1265_app.py" "S1270 S1270_DUE_DOOR/walk_s1270.py" "S1273 S1273_LICENCE_PAPER_SETS/walk_s1273_app.py")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1279_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; PLACED=0; CRONSET=0
CRONB="$ROOT/deploy/crontab_before_S1279_$STAMP.txt"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1279"; }
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
on_exit() { for e in "${FILES[@]}" "${NEWF[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1279_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  for n in "${NEWF[@]}"; do [ -f "$ROOT/$n" ] && mv -f "$ROOT/$n" "$ROOT/$n.off_S1279_$STAMP"; done
  [ "$CRONSET" = 1 ] && [ -s "$CRONB" ] && $CRON "$CRONB" && say "   the cron table put back ($(cronn) S1279 lines)"
  "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  for n in "${NEWF[@]}"; do say "   $n $([ -f "$ROOT/$n" ] && echo 'STILL THERE' || echo 'taken out')"; done
  say "   restarted: scan app $(wait200 "$A_PORT" /healthz). The data step is one transaction: it changed nothing if it went red. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi
  if [ "$PLACED" = 1 ]; then say "!! interrupted after placing - licences.py, licence_wa.py and the cron line ARE in place; the data step may not have run: tell Claude (undo: bash $KDIR/undo_s1279.sh)"; else say "!! interrupted - nothing placed"; fi
  release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "${NEWF[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
data_step() { cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B -c "
import sqlite3, sys
sys.path.insert(0, '.')
import renewals_one as R, licences as L
L.RN = R
db = sqlite3.connect(sys.argv[1], timeout=60)
db.row_factory = sqlite3.Row
L.s1279_ensure(db)
notes = []
out = L.heal_s1279(db, notes=notes)
for x in notes:
    print('      NOTE ' + x)
for x in out:
    print('      ' + x)
print('DONE %d' % len(out))" "$ADB" 2>&1; }
if [ "$ALL" = 1 ] && [ "$(cronn)" = 1 ]; then
  if [ "${DRY:-0}" = 1 ]; then say "$KIT: ALREADY INSTALLED (dry run)"; exit 0; fi
  mkdir -p "$SCR" && chmod 700 "$SCR" && mkdir "$LOCK" 2>/dev/null || { say "$KIT: ALREADY INSTALLED - every file is at the new version, the cron line there (the data step not re-checked: the lock is held)."; exit 0; }
  TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; D5=$(data_step)
  case "$(echo "$D5" | tail -1)" in "DONE 0") say "$KIT: ALREADY INSTALLED - every file is at the new version, the cron line there, the data step done.";;
    DONE*) say "$KIT: ALREADY INSTALLED - the files were in place; the data step had not finished and is now done:"; echo "$D5" | sed '$d';;
    *) say "!! $KIT: the files are in place but the data step failed: $(echo "$D5" | tail -1 | cut -c1-120). Tell Claude.";; esac
  exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(p8 "$ROOT/$n")" = "${fr:0:8}" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for n in "${NEWF[@]}"; do [ -e "$ROOT/$n" ] && stop "!! [2/6] $ROOT/$n is already there (not this kit's) - STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(p8 "$ROOT/$n")" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
mkdir -p "$SCR/from" "$SCR/rebuilt" && for e in "${FILES[@]}"; do \cp -p "$ROOT/${e%% *}" "$SCR/from/"; done \
  && apy "$KDIR/make_s1279.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/rebuilt/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [2/6] the rebuild of $(basename "$n") on the box differs from the kit's - nothing installed"; done
for e in "${FILES[@]}" "${NEWF[@]}"; do n="${e%% *}"
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/6] $(basename "$n") does not compile on $APY - nothing installed"; done
[ "$(cronn)" = 0 ] || stop "!! [2/6] a cron line '$TAG' is already there - STOP, nothing installed. Tell Claude."
say "[2/6] licences.py at its FROM pin, rebuilt on the box = the kit's; licence_wa.py new; scanapp_home / asset_register / sorting_desk / renewals_one / reception_phone_queue at their pins"
lay() { mkdir -p "$SCR/to" "$SCR/k3old" "$SCR/k3new" || return 1
  for e in "${FILES[@]}" "${NEWF[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/to/" || return 1; done
  for f in "$ROOT"/assetapp/*.py "$ROOT"/assetapp/*.js "$ROOT"/assetapp/*.json; do if [ -f "$f" ]; then \cp -p "$f" "$SCR/k3old/" && \cp -p "$f" "$SCR/k3new/" || return 1; fi; done
  for e in "${FILES[@]}" "${NEWF[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/k3new/" || return 1; done; }
lay || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1279_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1279_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1279_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
[ "$W0" = "CONTROL: $CTL_N went red as they must" ] || stop "!! [3/6] the control on the live file: $W0 - nothing installed"
OK_OTHERS=""
for o in "${OTHERS[@]}"; do set -- $o; nm="$1"; wk="$2"
  [ -f "$REPO/deploy_kits/$wk" ] || stop "!! [3/6] $nm's walk is not in the repository - nothing installed"
  a=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3old" --shared "$ROOT/shared" --files "$SCR/k3old")
  b=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3new" --shared "$ROOT/shared" --files "$SCR/k3new")
  ga="$(echo "$a" | grep -E '^WALK' | tail -1) red $(echo "$a" | awk '/^RED /{print $2}' | paste -sd, -)"
  gb="$(echo "$b" | grep -E '^WALK' | tail -1) red $(echo "$b" | awk '/^RED /{print $2}' | paste -sd, -)"
  [ -n "$(echo "$a" | grep -E '^WALK')" ] && [ "$ga" = "$gb" ] || stop "!! [3/6] $nm's own walk differs: today '$ga', with the new files '$gb' - nothing installed"
  OK_OTHERS="$OK_OTHERS $nm same ($(echo "$ga" | sed 's/WALK: //')) ."; done
L1=$(apy "$KDIR/live_s1279.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" --fin "$FDB" $LIVE_ANY)
LL=$(echo "$L1" | tail -1)
case "$LL" in "LIVE: "*) ;; *) echo "$L1" | sed 's/^/      /' | tail -16; stop "!! [3/6] the live shape: $LL - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live files: $W0"
say "      the earlier kits' walks, today and with the new files:$OK_OTHERS"
echo "$L1" | grep -E '^  (data|mail|vendor|wa)' | cut -c1-230 | sed 's/^/      /'
say "      the live shape (a copy of the live database, read only): ${LL#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1279_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1279_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
REF="$ROOT/assetapp/asset_register.py"
for e in "${FILES[@]}" "${NEWF[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"; [ -f "$f" ] || f="$REF"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
$CRON -l > "$CRONB" 2>/dev/null; [ -s "$CRONB" ] || stop "!! [4/6] could not keep the cron table as it is - nothing placed"
PLACING=1
for e in "${NEWF[@]}" "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
{ grep -vF "$TAG" "$CRONB"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && CRONSET=1 && [ "$(cronn)" = 1 ] || restore "the cron line"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import sys, stationery, scanapp_home as h, licences as c; print('loads:', h.VERSION, c.VERSION, c.S1265, c.S1273, c.S1279)" 2>&1 | tail -1)
case "$EN" in "loads: S1216 S1229 S1265 S1273 S1279") ;; *) restore "the files do not load: $EN";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1273|S1279" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
PLACING=0; PLACED=1
say "[4/6] licences.py and licence_wa.py placed and read back; the cron line added (the table as it was kept in $CRONB); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && { PLACING=1; restore "rehearsal: a forced red at [5/6]"; }
D5=$(data_step)
case "$(echo "$D5" | tail -1)" in DONE*) ;; *) restore "the data step: $(echo "$D5" | tail -1 | cut -c1-120)";; esac
say "[5/6] the data step ($(echo "$D5" | tail -1 | sed 's/DONE //') lines; a second run changes nothing):"
echo "$D5" | sed '$d'
echo "$D5" | grep -q "NOTE " && say "   !! a licence was not found once (the NOTE above) - left for its page; tell Claude. The rest is installed."
WC=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B "$ROOT/assetapp/licence_wa.py" --check "$ADB" 2>&1)
echo "$WC" | sed 's/^/      /' | cut -c1-200
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Each licence's page shows 'How you are reminded' and the vendor WhatsApp."
say "      Rakesh (HICL) is on the Vendors page without a number: add it there and his message starts. https://followup.dr-manoj.in/scanapp/licences"
say "      Backups: licences.py.bak_S1279_4616e064, the cron table ($CRONB) and the database (assets.db.bak_S1279_$STAMP). Undo: bash $KDIR/undo_s1279.sh"
