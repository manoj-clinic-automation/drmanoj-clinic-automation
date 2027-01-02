#!/bin/bash
# install_S1810_LIVE_SALE.sh . Sanjeevni S830, 02-Jan-2027 (D1786, D1787, D1793) -- the live-sale page from the bills as they are printed.
#  /root/finance: live_sale.py, live_sale_read.py (new), marg_door.py (one more note, one more mount).  /root/portal/portal.py: one tile on his home.
#  Restarts clinic-finance and clinic-portal. No data step (its own table is made at the first bill). A red puts everything back.
set -u
KIT="S1810_LIVE_SALE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; PY="${PY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; NEW="live_sale.py live_sale_read.py"
LIST="marg_door.py:8dd615da"; PF=ddbb9cc0; PORT="${PORT:-/root/portal}"; WAD="${WAD:-/root/wa}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"
SCR="${TMPW:-/tmp}/s1810_$(date +%Y%m%d_%H%M%S)"; TOOK=0; PLACING=0; T0=$(date +%s); W=21
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
pcode() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8099$1"; fi; }
pwait() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(pcode /portal/health); [ "$h" = 200 ] && break; done; echo "$h"; }
code() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(code /finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; }
fin() { [ "$TOOK" = 1 ] && { rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; }; for x in $LIST $NEW; do rm -f "$FIN/.${x%%:*}.s1810"; done; rm -f "$PORT/.portal.py.s1810"; rm -rf "${SCR:?}"; }
trap fin EXIT
stop() { echo "!! $1 - nothing installed"; exit 1; }
back() { PLACING=0; trap '' HUP INT TERM; echo "!! RED after placing ($1) - putting everything back"; FIN="$FIN" LIST="$LIST" PORT="$PORT" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" PSVC="$PSVC" bash "$KDIR/undo_s1810.sh" | sed 's/^/   /'; echo "   finance $(wait200), portal $(pwait). Send a photo of this screen to Claude."; exit 1; }
trap '[ "$PLACING" = 1 ] && back "interrupted"; exit 1' HUP INT TERM
cd "$KDIR" && md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/4] the kit is not whole"
A=1; for x in $LIST $NEW; do f="${x%%:*}"; t="$(to "$f")"; [ -n "$t" ] && [ "$(m5 "to/$f")" = "$t" ] || stop "[1/4] $f is not at its pin"; [ "$(m5 "$FIN/$f")" = "$t" ] || A=0; done
[ "$(m5 to/portal.py)" = "$(to portal.py)" ] || stop "[1/4] portal.py is not at its pin"; [ "$(m5 "$PORT/portal.py")" = "$(to portal.py)" ] || A=0
[ "$A" = 1 ] && { echo "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || stop "[1/4] no scratch folder"
if [ "${DRY:-0}" != 1 ]; then for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK" = 1 ] || { echo "!! [1/4] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; fi
echo "[1/4] the kit is whole"
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; [ "$(m5 "$FIN/$f" | cut -c1-8)" = "$p" ] || stop "[2/4] $FIN/$f is $(m5 "$FIN/$f" | cut -c1-8), not $p. Tell Claude"; done
[ "$(m5 "$PORT/portal.py" | cut -c1-8)" = "$PF" ] || stop "[2/4] $PORT/portal.py is $(m5 "$PORT/portal.py" | cut -c1-8), not $PF. Tell Claude"
for f in $NEW; do [ ! -e "$FIN/$f" ] || stop "[2/4] $FIN/$f is there already. Tell Claude"; done
OCR="${OCR_PY:-/root/xray_ocr/venv/bin/python3}"; E="$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pc" timeout 120 "$OCR" -W ignore -B "$KDIR/to/live_sale_read.py" "$KDIR/band_sample.png" 2>/dev/null | tail -1)"
case "$E" in *'"bill_no": "A000123"'*SAMPLE*) echo "      this server's reader reads the sample bill";; *) stop "[2/4] this server's reader did not read the sample bill (${E:0:80})";; esac
[ "$(pcode /portal/health)" = 200 ] || stop "[2/4] the portal does not answer 200 before the install"
[ "$(code /finance/healthz)" = 200 ] || stop "[2/4] finance does not answer 200 before the install"
for v in new old; do mkdir -p "$SCR/$v"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.sql "$FIN"/*.html "$SCR/$v/" 2>/dev/null; mkdir -p "$SCR/$v/spine"; \cp -p "$FIN"/spine/*.py "$SCR/$v/spine/" 2>/dev/null; done
for x in $LIST $NEW; do \cp "to/${x%%:*}" "$SCR/new/"; done
"$PY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d)" "$LIVE_DB" "$SCR/new.db" 2>/dev/null; [ -s "$SCR/new.db" ] || stop "[2/4] no copy of finance.db"
\cp "$SCR/new.db" "$SCR/old.db"
for v in new old; do mkdir -p "$SCR/d_$v"; mv "$SCR/$v.db" "$SCR/d_$v/finance.db"; done
w() { (cd /tmp && FINANCE_DB="$SCR/d_$1/finance.db" TMPDIR="$SCR" PYTHONPATH="${SHARED:-/root/shared}:${MING:-/root/marg_ingest}" PYTHONPYCACHEPREFIX="$SCR/pc" TZ=Asia/Kolkata timeout 600 "$PY" -W ignore -B "$KDIR/walk_s1810.py" --fin "$SCR/$1" --ingest "${MING:-/root/marg_ingest}" --db "$SCR/d_$1/finance.db" 2>&1); }
N="$(w new)"; echo "$N" | grep -q "^RESULT $W/$W$" || { echo "$N" | grep -E "^FAIL|^Traceback|^RESULT" | cut -c1-220 | head -8; stop "[3/4] the walk is not $W/$W"; }
O="$(w old | grep '^RESULT')"; [ -n "$O" ] && [ "$O" != "RESULT $W/$W" ] || stop "[3/4] the control did not go red"
for r in pnew pref; do mkdir -p "$SCR/$r/portal" "$SCR/$r/wa"; \cp -p "$PORT"/*.py "$PORT"/*.html "$PORT"/*.js "$PORT/tile_grants.json" "$SCR/$r/portal/" 2>/dev/null; \cp -p "$WAD"/*.py "$SCR/$r/wa/" 2>/dev/null; rm -f "$SCR/$r/portal/portal_config.py" "$SCR/$r/portal/clinic_users.json" "$SCR/$r/portal/signin_log.db"; done
\cp to/portal.py "$SCR/pnew/portal/"
pw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pc" TZ=Asia/Kolkata timeout 600 "$VPY" -B -W ignore "$KDIR/walk_s1810p.py" "$SCR/$1" "$SCR/pref" "$SCR/w_$1" 2>&1); }
P="$(pw pnew)"; echo "$P" | grep -q "^RESULT S1810P 8/8$" || { echo "$P" | grep -E "FAIL|HALF|Error" | cut -c1-220 | head -6; stop "[3/4] the portal's walk is not 8/8"; }
Q="$(pw pref | grep '^RESULT')"; [ -n "$Q" ] && [ "$Q" != "RESULT S1810P 8/8" ] || stop "[3/4] the portal's control did not go red"
echo "[3/4] the home: 8/8, every other login's home as today (control $Q)"
echo "[3/4] walk $W/$W on a copy of today's database; the control red ($O)"
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
PLACING=1
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; \cp -p "$FIN/$f" "$FIN/$f.bak_S1810_$p" || back "the backup of $f"; done
for f in live_sale_read.py live_sale.py marg_door.py; do r="$FIN/$f"; [ -e "$r" ] || r="$FIN/marg_door.py"
  { cat "to/$f" > "$FIN/.$f.s1810" && chmod --reference="$r" "$FIN/.$f.s1810" && mv -f "$FIN/.$f.s1810" "$FIN/$f"; } || back "placing $f"; [ "$(m5 "$FIN/$f")" = "$(to "$f")" ] || back "the read back of $f"; done
\cp -p "$PORT/portal.py" "$PORT/portal.py.bak_S1810_$PF" || back "the backup of portal.py"
{ cat to/portal.py > "$PORT/.portal.py.s1810" && chmod --reference="$PORT/portal.py" "$PORT/.portal.py.s1810" && chown --reference="$PORT/portal.py" "$PORT/.portal.py.s1810" && mv -f "$PORT/.portal.py.s1810" "$PORT/portal.py"; } || back "placing portal.py"; [ "$(m5 "$PORT/portal.py")" = "$(to portal.py)" ] || back "the read back of portal.py"
T0=$(date +%s); { "$SYSTEMCTL" restart "$SVC" && "$SYSTEMCTL" restart "$PSVC"; } || back "the restart"
[ "${RED:-}" = 1 ] && back "rehearsal"
[ "$(wait200)" = 200 ] || back "finance does not answer"
[ "$(pwait)" = 200 ] || back "the portal does not answer"
h=$(pcode /portal); [ -n "${DOOR_CMD:-}" ] || case "$h" in 200|404|000|5*) back "/portal answers $h to a visitor";; esac
for d in /finance/live-sale /finance/live-sale/api/healthz /finance/anydesk /finance/api/marg-file; do c=$(code "$d"); case "$c" in 200|302|401|403) ;; *) back "$d answers $c";; esac; done
sleep "${NAP:-3}"; bad="$(slog | grep -E "live_sale not mounted|anydesk_book not mounted|portal S1767|Traceback" | head -2)"; [ -z "$bad" ] || back "the log: $(echo "$bad" | cut -c1-140)"
PLACING=0
echo "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1810.sh"
