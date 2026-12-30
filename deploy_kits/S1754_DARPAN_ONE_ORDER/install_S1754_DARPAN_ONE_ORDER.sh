#!/bin/bash
# install_S1754_DARPAN_ONE_ORDER.sh . Sanjeevni S830, 30-Dec-2026 (D1770, D1773, D1774) -- Darpan's one order list, the questions, "no order today".
#  /root/finance: NEW order_one.py; order_road.py, order_today.py, order_d1053.py, order_day_watch.py, order_owner.py, darpan_kal.py, darpan_kal.html. Restarts
#  clinic-finance. Then the data step: 30-Dec-2026 recorded as a day with no order (his 20:41). A red after placing puts everything back.
set -u
KIT="S1754_DARPAN_ONE_ORDER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; PY="${PY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; NEW="order_one.py"
LIST="order_road.py:1f0d4b96 order_today.py:5a989fde order_d1053.py:c90e85d9 order_day_watch.py:ac5fedba order_owner.py:d04f2e43 darpan_kal.py:82c674c4 darpan_kal.html:45c35a59"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
SCR="${TMPW:-/tmp}/s1754_$(date +%Y%m%d_%H%M%S)"; TOOK=0; PLACING=0; T0=$(date +%s); W=23
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
code() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(code /finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; }
fin() { [ "$TOOK" = 1 ] && { rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; }; for x in $LIST $NEW; do rm -f "$FIN/.${x%%:*}.s1754"; done; rm -rf "${SCR:?}"; }
trap fin EXIT
stop() { echo "!! $1 - nothing installed"; exit 1; }
back() { PLACING=0; trap '' HUP INT TERM; echo "!! RED after placing ($1) - putting everything back"; FIN="$FIN" LIST="$LIST" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1754.sh" | sed 's/^/   /'; echo "   finance $(wait200). Send a photo of this screen to Claude."; exit 1; }
trap '[ "$PLACING" = 1 ] && back "interrupted"; exit 1' HUP INT TERM
cd "$KDIR" && md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/4] the kit is not whole"
A=1; for x in $LIST $NEW; do f="${x%%:*}"; t="$(to "$f")"; [ -n "$t" ] && [ "$(m5 "to/$f")" = "$t" ] || stop "[1/4] $f is not at its pin"; [ "$(m5 "$FIN/$f")" = "$t" ] || A=0; done
[ "$A" = 1 ] && { echo "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || stop "[1/4] no scratch folder"
if [ "${DRY:-0}" != 1 ]; then for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK" = 1 ] || { echo "!! [1/4] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; fi
echo "[1/4] the kit is whole"
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; [ "$(m5 "$FIN/$f" | cut -c1-8)" = "$p" ] || stop "[2/4] $FIN/$f is $(m5 "$FIN/$f" | cut -c1-8), not $p. Tell Claude"; done
[ -e "$FIN/$NEW" ] && stop "[2/4] $FIN/$NEW is already there. Tell Claude"
[ "$(code /finance/healthz)" = 200 ] || stop "[2/4] finance does not answer 200 before the install"
for v in new old; do mkdir -p "$SCR/$v"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.sql "$FIN"/*.html "$SCR/$v/" 2>/dev/null; done
for x in $LIST $NEW; do \cp "to/${x%%:*}" "$SCR/new/"; done
"$PY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d)" "$LIVE_DB" "$SCR/new.db" 2>/dev/null; [ -s "$SCR/new.db" ] || stop "[2/4] no copy of finance.db"
\cp "$SCR/new.db" "$SCR/old.db"
w() { (cd /tmp && FINANCE_DB="$SCR/$1.db" TMPDIR="$SCR" PYTHONPATH="${SHARED:-/root/shared}:${MING:-/root/marg_ingest}" PYTHONPYCACHEPREFIX="$SCR/pc" ORDER_PUSH_STUB="$SCR/push" TZ=Asia/Kolkata timeout 600 "$PY" -W ignore -B "$KDIR/walk_s1754.py" --fin "$SCR/$1" --db "$SCR/$1.db" 2>&1); }
N="$(w new)"; echo "$N" | grep -q "^RESULT $W/$W$" || { echo "$N" | grep -E "^FAIL|^Traceback|^RESULT" | cut -c1-220 | head -8; stop "[3/4] the walk is not $W/$W"; }
O="$(w old | grep '^RESULT')"; [ -n "$O" ] && [ "$O" != "RESULT $W/$W" ] || stop "[3/4] the control did not go red"
echo "[3/4] walk $W/$W on a copy of today's database; the control red ($O)"
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
PLACING=1
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; \cp -p "$FIN/$f" "$FIN/$f.bak_S1754_$p" || back "the backup of $f"; done
for f in $NEW order_road.py order_today.py order_d1053.py order_day_watch.py order_owner.py darpan_kal.py darpan_kal.html; do r="$FIN/$f"; [ -e "$r" ] || r="$FIN/order_road.py"
  { cat "to/$f" > "$FIN/.$f.s1754" && chmod --reference="$r" "$FIN/.$f.s1754" && mv -f "$FIN/.$f.s1754" "$FIN/$f"; } || back "placing $f"; [ "$(m5 "$FIN/$f")" = "$(to "$f")" ] || back "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || back "the restart"
[ "${RED:-}" = 1 ] && back "rehearsal"
[ "$(wait200)" = 200 ] || back "finance does not answer"
for d in /finance/darpan/kal /finance/darpan/kal/api/order/one /finance/porders/flow /finance/mine; do c=$(code "$d"); case "$c" in 200|302|401|403) ;; *) back "$d answers $c";; esac; done
sleep "${NAP:-3}"; bad="$(slog | grep -E "order_one not mounted|S1754 .*Error|Traceback" | head -2)"; [ -z "$bad" ] || back "the log: $(echo "$bad" | cut -c1-140)"
D="$(cd "$FIN" && FINANCE_DB="$LIVE_DB" PYTHONPATH="${SHARED:-/root/shared}" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata "$PY" -W ignore -B order_one.py skip-day 2026-12-30 manoj 2>&1 | grep '^skip-day' | tail -1)"
PLACING=0; echo "      ${D:-the 30-Dec data step did not answer: tell Claude}"
echo "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1754.sh"
