#!/bin/bash
# install_S1755_EOD_ON_HIS_HOME.sh . Sanjeevni S830, 30-Dec-2026 -- the evening sheet on Darpan's own home page.
#  THE PARENT'S /root/finance/darpan_home.py ce9daaaf -> TO. Restarts clinic-finance. A red after placing puts it back.
set -u
KIT="S1755_EOD_ON_HIS_HOME"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; PY="${PY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; F="darpan_home.py"; FROM="ce9daaaf"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
SCR="${TMPW:-/tmp}/s1755_$(date +%Y%m%d_%H%M%S)"; TOOK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk -v f="$F" '$2==f{print $1}' "$KDIR/TO_PINS.md5")"
code() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(code /finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; }
rel() { [ "$TOOK" = 1 ] && { rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }; }
fin() { rel; rm -f "$FIN/.$F.s1755"; rm -rf "${SCR:?}"; }
trap fin EXIT
stop() { echo "!! $1 - nothing installed"; exit 1; }
back() { PLACING=0; trap '' HUP INT TERM; echo "!! RED after placing ($1) - putting it back"; FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1755.sh" | sed 's/^/   /'; echo "   finance $(wait200). Send a photo of this screen to Claude."; exit 1; }
trap '[ "$PLACING" = 1 ] && back "interrupted"; exit 1' HUP INT TERM
cd "$KDIR" && md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/4] the kit is not whole"
[ -n "$TO" ] && [ "$(m5 "to/$F")" = "$TO" ] || stop "[1/4] $F is not at its pin"
[ "$(m5 "$FIN/$F")" = "$TO" ] && { echo "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || stop "[1/4] no scratch folder"
if [ "${DRY:-0}" != 1 ]; then for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK" = 1 ] || { echo "!! [1/4] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; fi
echo "[1/4] the kit is whole"
[ "$(m5 "$FIN/$F" | cut -c1-8)" = "$FROM" ] || stop "[2/4] $FIN/$F is $(m5 "$FIN/$F" | cut -c1-8), not $FROM. Tell Claude"
[ -s "$FIN/darpan_eod.py" ] || stop "[2/4] darpan_eod.py is not there"
[ "$(code /finance/healthz)" = 200 ] || stop "[2/4] finance does not answer 200 before the install"
for v in new old; do mkdir -p "$SCR/$v"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.sql "$FIN"/*.html "$SCR/$v/" 2>/dev/null; done
\cp -p "to/$F" "$SCR/new/$F"
"$PY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d)" "$LIVE_DB" "$SCR/a.db" 2>/dev/null; [ -s "$SCR/a.db" ] || stop "[2/4] no copy of finance.db"
\cp "$SCR/a.db" "$SCR/b.db"
w() { (cd /tmp && PYTHONPATH="${SHARED:-/root/shared}:${MING:-/root/marg_ingest}" PYTHONPYCACHEPREFIX="$SCR/pc" TZ=Asia/Kolkata timeout 300 "$PY" -W ignore -B "$KDIR/walk_s1755.py" --fin "$1" --db "$2" 2>&1); }
N="$(w "$SCR/new" "$SCR/a.db")"; echo "$N" | grep -q "^RESULT 9/9$" || { echo "$N" | grep -E "^FAIL|Error" | head -6; stop "[3/4] the walk is not 9/9"; }
O="$(w "$SCR/old" "$SCR/b.db" | grep '^RESULT')"; [ -n "$O" ] && [ "$O" != "RESULT 9/9" ] || stop "[3/4] the control did not go red"
echo "[3/4] walk 9/9 on a copy of today's database; the control red ($O)"
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
PLACING=1; B="$FIN/$F.bak_S1755_$FROM"; \cp -p "$FIN/$F" "$B" || back "the backup"
{ cat "to/$F" > "$FIN/.$F.s1755" && chmod --reference="$B" "$FIN/.$F.s1755" && mv -f "$FIN/.$F.s1755" "$FIN/$F"; } || back "placing"
[ "$(m5 "$FIN/$F")" = "$TO" ] || back "the read back"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || back "the restart"
[ "${RED:-}" = 1 ] && back "rehearsal"
[ "$(wait200)" = 200 ] || back "finance does not answer"
for d in /finance/mine /finance/mine/api /finance/darpan/eod; do x=$(code "$d"); case "$x" in 200|302|401|403) ;; *) back "$d answers $x";; esac; done
sleep "${NAP:-3}"; bad="$(slog | grep -E "S1476 eod|darpan_home.*not|Traceback" | head -2)"; [ -z "$bad" ] || back "the log: $(echo "$bad" | cut -c1-140)"
PLACING=0; echo "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1755.sh"
