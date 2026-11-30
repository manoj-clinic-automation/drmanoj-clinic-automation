#!/bin/bash
# =============================================================================
#  install_S1017_RETURNS_PICKED.sh · kit S1017 (30-Nov-2026, Sanjeevni session 572) · D1167 (his "Yes" 16:50 IST) -- PURCHASE RETURNS,
#  PART 2: the signed slip scanned = picked up; Amir's card; Marg's purchase return claimed; the credit roads; the month rule B; F-1843.
#   /root/finance/purchase_return.py   5357922d : v1.1 -- the sweep (scans read, READ ONLY), picked / in Marg / credit, his choices, the
#                                                 reception line "Credit note maangiye", the signed slip's door, F-1843 a + c
#   /root/finance/scan_register.py     f1c09a41 : an appended block -- a slip's S740 row in its own words; rule B on the two hold counts
#   /root/finance/amir_day.py          1a12d412 : an appended block -- the sweep before his day; his card names the slip
#   /root/finance/purchase_app.py      4d6caf98 : an appended block -- the awaited credit on the dealer's line of the payment sheet
#   /root/finance/voucher_scan.py      9c5ff7ef : one line -- a return slip is no Marg voucher
#   /root/assetapp/claude_reader.py    12c9d6c8 : (the Scan App's, PLANNED v2768) an appended block -- the reader knows the return slip
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1017kit && \cp -rp /root/deploy/repo/deploy_kits/S1017_RETURNS_PICKED /tmp/s1017kit && bash /tmp/s1017kit/install_S1017_RETURNS_PICKED.sh
#  (DRY=1 before bash: every gate, the walks and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1017_RETURNS_PICKED"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/purchase_return.py 5357922d"
       "finance/scan_register.py f1c09a41"
       "finance/amir_day.py 1a12d412"
       "finance/purchase_app.py 4d6caf98"
       "finance/voucher_scan.py 9c5ff7ef"
       "assetapp/claude_reader.py 12c9d6c8")
READS=("finance/order_flow.py 2fa61006" "finance/porders.py 13552087" "assetapp/asset_register.py 9cd00d72")
WALK_MIN="${WALK_MIN:-38}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1017_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1017"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$APY" -u -W ignore -B "$@" 2>&1); }
restart() { "$SYSTEMCTL" restart "$FSVC" && "$SYSTEMCTL" restart "$ASVC"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1017_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz), scan app $(wait200 "$A_PORT" /healthz). The new columns of preturn may stay (the old files never read them). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1017 walk "*) a=${r#S1017 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine" "$d/assetapp"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; \cp -p "$ROOT"/assetapp/*.py "$d/assetapp/" 2>/dev/null; }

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
for f in purchase_return.py scan_register.py amir_day.py purchase_app.py voucher_scan.py walk_s1017.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/claude_reader.py" || stop "!! [2/6] claude_reader.py does not compile on $APY - nothing installed"
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
say "[2/6] the six files at their FROM pins; order_flow / porders / asset_register at their pins; the kit compiles"
# [3/6] the walk on a COPY of the live database (twice), the control on the live files (red), the Scan App's S973 walk with the new reader
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1017.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/new/assetapp"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1017.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/new/assetapp"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1017.py" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/old/assetapp" --control)
echo "$W0" | grep -q "^FAIL A0 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
W14=$(py "$REPO/deploy_kits/S1014_RETURNS_DESK/walk_s1014.py" "$SCR/new/finance" "$SCR/copyW.db" | tail -1)
case "$W14" in "S1014 walk "*/*) a=${W14#S1014 walk }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] part 1's walk on the new files: $W14 - nothing installed";; *) stop "!! [3/6] part 1's walk on the new files: $W14 - nothing installed";; esac
mkdir -p "$SCR/ato" && \cp -p "$KDIR/claude_reader.py" "$ROOT/assetapp/asset_register.py" "$SCR/ato/"
A1=$(apy "$REPO/deploy_kits/S973_VOUCHER_SCANS/walk_s973_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/ato" | tail -1)
case "$A1" in "WALK: "*" green, 0 red") ;; *) stop "!! [3/6] the Scan App's S973 walk with the new reader: $A1 - nothing installed";; esac
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live files; part 1's walk $W14; the Scan App's S973 walk $A1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz); a0=$(hz "$A_PORT" /healthz)
[ "$f0" = 200 ] && [ "$a0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 / scan app $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1017_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "the restart of $FSVC / $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
# the finance gate answers 302 to every path not signed in (F-1688): a door is judged only by 404 / 000 / 5xx (F-1841)
for u in /finance/porders/api/preturn/healthz /finance/porders/api/preturn /finance/porders/preturn/R-0001/slip /finance/porders/preturn/R-0001/scan /finance/porders /finance/amir /finance/purchase/page/pay /finance/purchase/page/check; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import purchase_return as R, scan_register as S, amir_day as A, purchase_app as P, voucher_scan as V; print('S1017 modules ok', R.VERSION, S.S1017_READY, A.KIT_S1017, P.KIT_S1017)" 2>&1 | tail -1)
[ "$TK" = "S1017 modules ok 1.1 True S1017_RETURNS_PICKED S1017_RETURNS_PICKED" ] || restore "the modules do not load ($TK)"
TR=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 60 "$APY" -W ignore -B -c "import claude_reader as C; print('S1017 reader', C.S973_READY, C.S1017_READY)" 2>&1 | tail -1)
[ "$TR" = "S1017 reader True True" ] || restore "the reader does not know the return slip ($TR)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1017 sweep failed|S1017 S740 model failed|amir_day S1017|purchase_app S1017|scan_register S1017|S1014 doors not mounted|S1014 state failed|S1014 owner section|S1014 reception fold|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] six files placed and read back; $FSVC + $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1 / $c2, the doors answer, the modules load, the reader knows the slip, the logs clean"
say "[5/6] nothing else to place (no crontab line; part 2's columns of preturn and the settings preturn.month_rule = B, preturn.credit_days = 30 come at the first request)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1017_*. Undo: bash $KDIR/undo_s1017.sh"
