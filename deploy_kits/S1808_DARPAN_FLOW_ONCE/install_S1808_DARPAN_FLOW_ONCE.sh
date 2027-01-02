#!/bin/bash
# install_S1808_DARPAN_FLOW_ONCE.sh . Sanjeevni S830, 02-Jan-2027 (plan v2.1 step 5) -- Darpan's page (darpan_kal.py) and the purchase flow (order_flow.py), every function written once.
#  /root/finance: darpan_kal.py, order_flow.py. Restarts clinic-finance. No data step. A red puts everything back.
set -u
KIT="S1808_DARPAN_FLOW_ONCE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; PY="${PY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
LIST="darpan_kal.py:ad371e50 order_flow.py:943f0289"; ASSETS="${ASSETS:-/root/assetapp/assets.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
SCR="${TMPW:-/tmp}/s1808_$(date +%Y%m%d_%H%M%S)"; TOOK=0; PLACING=0; T0=$(date +%s); W=16
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
code() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(code /finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; }
fin() { [ "$TOOK" = 1 ] && { rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; }; for x in $LIST; do rm -f "$FIN/.${x%%:*}.s1808"; done; rm -rf "${SCR:?}"; }
trap fin EXIT
stop() { echo "!! $1 - nothing installed"; exit 1; }
back() { PLACING=0; trap '' HUP INT TERM; echo "!! RED after placing ($1) - putting everything back"; FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1808.sh" | sed 's/^/   /'; echo "   finance $(wait200). Send a photo of this screen to Claude."; exit 1; }
trap '[ "$PLACING" = 1 ] && back "interrupted"; exit 1' HUP INT TERM
cd "$KDIR" && md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/4] the kit is not whole"
A=1; for x in $LIST; do f="${x%%:*}"; t="$(to "$f")"; [ -n "$t" ] && [ "$(m5 "to/$f")" = "$t" ] || stop "[1/4] $f is not at its pin"; [ "$(m5 "$FIN/$f")" = "$t" ] || A=0; done
[ "$A" = 1 ] && { echo "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || stop "[1/4] no scratch folder"
if [ "${DRY:-0}" != 1 ]; then for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK" = 1 ] || { echo "!! [1/4] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; fi
echo "[1/4] the kit is whole"
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; [ "$(m5 "$FIN/$f" | cut -c1-8)" = "$p" ] || stop "[2/4] $FIN/$f is $(m5 "$FIN/$f" | cut -c1-8), not $p. Tell Claude"; done
[ "$(code /finance/healthz)" = 200 ] || stop "[2/4] finance does not answer 200 before the install"
for v in new old; do mkdir -p "$SCR/$v/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.sql "$FIN"/*.html "$SCR/$v/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$FIN"/spine/spine.db "$SCR/$v/spine/" 2>/dev/null; done
for x in $LIST; do \cp "to/${x%%:*}" "$SCR/new/"; "$PY" -c "import ast,sys; ast.parse(open(sys.argv[1],encoding='utf-8').read())" "to/${x%%:*}" || stop "[2/4] ${x%%:*} does not read"; done
echo "[2/4] today's files are the ones it was built on"
w() { (cd /tmp && FINANCE_DB="$SCR/none.db" TMPDIR="$SCR" PYTHONPATH="${SHARED:-/root/shared}:${MING:-/root/marg_ingest}" PYTHONPYCACHEPREFIX="$SCR/pc" TZ=Asia/Kolkata timeout 300 "$PY" -W ignore -B "$KDIR/walk_s1808.py" "$SCR/$1" 2>/dev/null); }
N="$(w new)"; echo "$N" | grep -q "^RESULT $W/$W$" || { echo "$N" | grep -E "^FAIL|^RESULT" | cut -c1-220 | head -8; stop "[3/4] the walk is not $W/$W"; }
O="$(w old | grep '^RESULT')"; [ -n "$O" ] && [ "$O" != "RESULT $W/$W" ] || stop "[3/4] the control did not go red"
echo "[3/4] walk $W/$W; the control red ($O)"
"$PY" -c "
import sqlite3,sys
def c(a,b):
    x=sqlite3.connect('file:%s?mode=ro'%a,uri=True); y=sqlite3.connect(b); x.backup(y); y.close(); x.close()
c(sys.argv[1],sys.argv[3]+'/new/finance.db'); c(sys.argv[2],sys.argv[3]+'/as.db')" "$LIVE_DB" "$ASSETS" "$SCR" && \cp "$SCR/new/finance.db" "$SCR/old/finance.db" || stop "[3/4] no copy of the databases"
CLOCK="$(TZ=Asia/Kolkata date +%Y-%m-%dT%H:%M:00)"
side() { (cd /tmp && TMPDIR="$SCR" PYTHONPATH="${SHARED:-/root/shared}:${MING:-/root/marg_ingest}" PYTHONPYCACHEPREFIX="$SCR/pc_$1" TZ=Asia/Kolkata timeout 600 "$PY" -W ignore -B "$KDIR/side_by_side.py" "$SCR/$1" "$SCR/as.db" "$SCR/$1.json" "$CLOCK" live >/dev/null 2>&1); }
echo "      every page of today, old and new side by side (one to three minutes) ..."
side old & side new; wait
S="$("$PY" -B "$KDIR/side_same.py" "$SCR/old.json" "$SCR/new.json" 2>&1 | tail -1)"; case "$S" in "SAME "*"not:"*|"SAME 0"*) stop "[3/4] $S";; "SAME "*) echo "      $S answers and tables on copies of the live databases";; *) stop "[3/4] the side by side did not run";; esac
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
PLACING=1
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; \cp -p "$FIN/$f" "$FIN/$f.bak_S1808_$p" || back "the backup of $f"; done
for f in darpan_kal.py order_flow.py; do r="$FIN/$f"
  { cat "to/$f" > "$FIN/.$f.s1808" && chmod --reference="$r" "$FIN/.$f.s1808" && mv -f "$FIN/.$f.s1808" "$FIN/$f"; } || back "placing $f"; [ "$(m5 "$FIN/$f")" = "$(to "$f")" ] || back "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || back "the restart"
[ "${RED:-}" = 1 ] && back "rehearsal"
[ "$(wait200)" = 200 ] || back "finance does not answer"
for d in /finance/darpan/kal /finance/darpan/kal/api/day /finance/darpan/kal/api/order /finance/darpan/kal/card /finance/porders /finance/porders/s454/order /finance/porders/s454/billkaam /finance/porders/s454/late /finance/porders/s454/scan /finance/porders/flow /finance/purchase/page/hub /finance/purchase/page/check /finance/purchase/page/scans /finance/stockcheck/ /finance/approvals; do c=$(code "$d"); case "$c" in 200|302|303|401|403) ;; *) back "$d answers $c";; esac; done
sleep "${NAP:-3}"; bad="$(slog | grep -E "darpan_kal NOT mounted|darpan_eod not mounted|sanjeevni_(day|approvals) not mounted|order_one not mounted|porders_s454 NOT mounted|porders NOT mounted|S1060 nav skipped|S939 order_s778 wraps|S940 wraps failed|Traceback" | head -2)"; [ -z "$bad" ] || back "the log: $(echo "$bad" | cut -c1-140)"
PLACING=0
echo "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1808.sh"
