#!/bin/bash
# =============================================================================
#  install_S1052_RETURN_SLIP_FILED.sh · kit S1052 (01-Dec-2026, Sanjeevni session 589) · his "GO" 19:27 IST -- THE SIGNED RETURN SLIP IS
#  FILED AS A RETURN SLIP, NOT A DEALER'S BILL.
#   /root/assetapp/asset_register.py  9cd00d72 : (the Scan App's, PLANNED board v2958, D646) an appended block -- S973's heal also files
#                                                a pharmacy-lane reading of type RETURN with an R-number as 'Stock voucher'; at start, the
#                                                slips already scanned (R-0001 of 01-Dec, scan B-0369)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1052kit && \cp -rp /root/deploy/repo/deploy_kits/S1052_RETURN_SLIP_FILED /tmp/s1052kit && bash /tmp/s1052kit/install_S1052_RETURN_SLIP_FILED.sh
#  (DRY=1 before bash: every gate, the walks and the control; NOTHING written.)
# =============================================================================
set -u
KIT="S1052_RETURN_SLIP_FILED"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/asset_register.py 9cd00d72")
READS=("assetapp/claude_reader.py 4a66ee35" "finance/purchase_return.py 16064305")
WALK_N="${WALK_N:-14}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1052_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1052"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1052_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: scan app $(wait200 "$A_PORT" /healthz). A slip the new file filed before the red stays 'Stock voucher' (the returns desk reads both). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { apy "$KDIR/walk_s1052_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --finance "$ROOT/finance" --files "$1" "${@:2}"; }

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
PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/asset_register.py" || stop "!! [2/6] asset_register.py does not compile on $APY - nothing installed"
say "[2/6] asset_register.py at its FROM pin; claude_reader / purchase_return at their pins; the kit compiles"
# [3/6] the walk on the REAL scan app (a made-up database it makes itself) -- twice; the control on the live file (red); S973's own walk
mkdir -p "$SCR/to" "$SCR/from" && \cp -p "$KDIR/asset_register.py" "$ROOT/assetapp/claude_reader.py" "$SCR/to/" && \cp -p "$ROOT/assetapp/asset_register.py" "$ROOT/assetapp/claude_reader.py" "$SCR/from/" \
  || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(walk "$SCR/to" | tail -1); [ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(walk "$SCR/to" | tail -1); [ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(walk "$SCR/from" --expect-red | tail -1); case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live file: $W0 - nothing installed";; esac
A1=$(apy "$REPO/deploy_kits/S973_VOUCHER_SCANS/walk_s973_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
case "$A1" in "WALK: 26 green, 0 red") ;; *) stop "!! [3/6] S973's own walk on the new file: $A1 - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live file: $W0; S973's walk $A1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1052_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | grep -iE "S1052 start heal failed|NOT mounted|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] asset_register.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
# [5/6] the live slips, READ ONLY (counts only): filed as return slips, and any still on the lane as a bill
LS=$(apy -c "
import json, re, sqlite3, sys
try:
    d = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=10)
    f = d.execute(\"SELECT COUNT(*) FROM bills WHERE lane='pharmacy' AND kind='Stock voucher' AND bill_no LIKE 'R-%'\").fetchone()[0]
    s = 0
    for (x,) in d.execute(\"SELECT c.data FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND b.lane='pharmacy' AND b.kind='Pharmacy' AND COALESCE(b.status,'')<>'rejected' AND COALESCE(b.vendor,'')='' AND c.data LIKE '%RETURN%'\"):
        j = json.loads(x or '{}')
        if j.get('doc_kind') == 'stock_voucher' and str(j.get('voucher_type') or '').upper() == 'RETURN' and re.fullmatch(r'R-?0*[1-9]\d{0,5}', re.sub(r'[\s/.]', '', str(j.get('bill_no') or '').upper())):
            s += 1
    print('slips filed %d . still as bills %d' % (f, s))
except Exception as e:
    print('the live database not read here (%s)' % type(e).__name__)
" "$ADB" | tail -1)
say "[5/6] the live return slips: $LS"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backup: asset_register.py.bak_S1052_9cd00d72. Undo: bash $KDIR/undo_s1052.sh"
