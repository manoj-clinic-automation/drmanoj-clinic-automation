#!/bin/bash
# install_S1783_AMIR_ANYDESK_BILLS.sh . Sanjeevni S830, 01-Jan-2027 (D1789 - D1791, F-2561 - F-2565) -- Amir's bar of steps, each AnyDesk day's bills with their Marg numbers, every report with its steps, the turn of the month.
#  /root/finance: amir_page.py, scan_register.py, new amir_how.py. Restarts clinic-finance. Data step: the owner's trial on Amir's login of this morning is taken out (kept in the audit). A red puts everything back.
set -u
KIT="S1783_AMIR_ANYDESK_BILLS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; PY="${PY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
LIST="amir_how.py:new amir_page.py:bcc1bf01 scan_register.py:5d16c082"      # new: not there before
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
SCR="${TMPW:-/tmp}/s1783_$(date +%Y%m%d_%H%M%S)"; TOOK=0; PLACING=0; T0=$(date +%s); W=53
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
code() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(code /finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; }
fin() { [ "$TOOK" = 1 ] && { rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; }; for x in $LIST; do rm -f "$FIN/.${x%%:*}.s1783"; done; rm -rf "${SCR:?}"; }
trap fin EXIT
stop() { echo "!! $1 - nothing installed"; exit 1; }
back() { PLACING=0; trap '' HUP INT TERM; echo "!! RED after placing ($1) - putting everything back"; FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1783.sh" | sed 's/^/   /'; echo "   finance $(wait200). Send a photo of this screen to Claude."; exit 1; }
trap '[ "$PLACING" = 1 ] && back "interrupted"; exit 1' HUP INT TERM
cd "$KDIR" && md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/4] the kit is not whole"
A=1; for x in $LIST; do f="${x%%:*}"; t="$(to "$f")"; [ -n "$t" ] && [ "$(m5 "to/$f")" = "$t" ] || stop "[1/4] $f is not at its pin"; [ "$(m5 "$FIN/$f")" = "$t" ] || A=0; done
[ "$A" = 1 ] && { echo "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || stop "[1/4] no scratch folder"
if [ "${DRY:-0}" != 1 ]; then for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK" = 1 ] || { echo "!! [1/4] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; fi
echo "[1/4] the kit is whole"
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; [ "$p" = new ] && { [ ! -e "$FIN/$f" ] || stop "[2/4] $FIN/$f is there already. Tell Claude"; continue; }; [ "$(m5 "$FIN/$f" | cut -c1-8)" = "$p" ] || stop "[2/4] $FIN/$f is $(m5 "$FIN/$f" | cut -c1-8), not $p. Tell Claude"; done
[ "$(code /finance/healthz)" = 200 ] || stop "[2/4] finance does not answer 200 before the install"
for v in new old; do mkdir -p "$SCR/$v/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.sql "$FIN"/*.html "$SCR/$v/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$SCR/$v/spine/" 2>/dev/null; done
for x in $LIST; do \cp "to/${x%%:*}" "$SCR/new/"; "$PY" -c "import ast,sys; ast.parse(open(sys.argv[1],encoding='utf-8').read())" "to/${x%%:*}" || stop "[2/4] ${x%%:*} does not read"; done
echo "[2/4] today's files are the ones it was built on"
w() { (cd /tmp && FINANCE_DB="$SCR/none.db" TMPDIR="$SCR" PYTHONPATH="${SHARED:-/root/shared}:${MING:-/root/marg_ingest}" PYTHONPYCACHEPREFIX="$SCR/pc" TZ=Asia/Kolkata timeout 300 "$PY" -W ignore -B "$KDIR/walk_s1783.py" "$SCR/$1" 2>/dev/null); }
N="$(w new)"; echo "$N" | grep -q "^RESULT $W/$W$" || { echo "$N" | grep -E "^FAIL|^RESULT" | cut -c1-220 | head -8; stop "[3/4] the walk is not $W/$W"; }
O="$(w old | grep '^RESULT')"; [ -n "$O" ] && [ "$O" != "RESULT $W/$W" ] || stop "[3/4] the control did not go red"
echo "[3/4] walk $W/$W; the control red ($O)"
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
PLACING=1
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; [ "$p" = new ] && continue; \cp -p "$FIN/$f" "$FIN/$f.bak_S1783_$p" || back "the backup of $f"; done
for f in amir_how.py scan_register.py amir_page.py; do r="$FIN/$f"; [ -e "$r" ] || r="$FIN/amir_page.py"
  { cat "to/$f" > "$FIN/.$f.s1783" && chmod --reference="$r" "$FIN/.$f.s1783" && mv -f "$FIN/.$f.s1783" "$FIN/$f"; } || back "placing $f"; [ "$(m5 "$FIN/$f")" = "$(to "$f")" ] || back "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || back "the restart"
[ "${RED:-}" = 1 ] && back "rehearsal"
[ "$(wait200)" = 200 ] || back "finance does not answer"
for d in /finance/amir /finance/amir/day /finance/amir/visit /finance/purchase/page/check /finance/approvals; do c=$(code "$d"); case "$c" in 200|302|303|401|403) ;; *) back "$d answers $c";; esac; done
sleep "${NAP:-3}"; bad="$(slog | grep -E "amir_day NOT mounted|Traceback" | head -2)"; [ -z "$bad" ] || back "the log: $(echo "$bad" | cut -c1-140)"
PLACING=0
D="$(cd "$FIN" && FINANCE_DB="$LIVE_DB" PYTHONPATH="${SHARED:-/root/shared}" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata "$PY" -W ignore -B amir_page.py fresh 2>&1 | grep '^fresh' | tail -1)"; echo "      ${D:-the trial rows stay: tell Claude}"
echo "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1783.sh"
