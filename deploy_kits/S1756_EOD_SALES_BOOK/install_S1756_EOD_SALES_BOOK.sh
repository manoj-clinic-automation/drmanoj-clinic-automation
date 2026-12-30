#!/bin/bash
# install_S1756_EOD_SALES_BOOK.sh . Sanjeevni S830, 30-Dec-2026 (D1775) -- the evening sheet reads Marg's CONSOLIDATED SALES BOOK, the report Darpan exports.
#  /root/marg_ingest/{signatures.json, marg_take.py, marg_ingest.py} + NEW marg_sale_book.py; /root/finance/darpan_eod.py. Restarts clinic-finance.
#  A red after placing puts everything back. The medical PC's reader (pc/marg_txt.py) goes by Drive AFTER this, by the assistant.
set -u
KIT="S1756_EOD_SALES_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; PY="${PY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
LIST="marg_ingest/signatures.json:19eb5f91 marg_ingest/marg_take.py:3aa1208b marg_ingest/marg_ingest.py:09cd260a finance/darpan_eod.py:a704431d"; NEW="marg_ingest/marg_sale_book.py"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; MLOCK="${MLOCK:-/tmp/marg_ingest.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
SCR="${TMPW:-/tmp}/s1756_$(date +%Y%m%d_%H%M%S)"; TOOK=0; PLACING=0; HM=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
code() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(code /finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; }
relm() { [ "$HM" = 1 ] && { flock -u 9; exec 9>&-; HM=0; }; }
fin() { relm; [ "$TOOK" = 1 ] && { rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; }; for x in $LIST $NEW; do f="${x%%:*}"; rm -f "$(dirname "$ROOT/$f")/.$(basename "$f").s1756"; done; rm -rf "${SCR:?}"; }
trap fin EXIT
stop() { echo "!! $1 - nothing installed"; exit 1; }
back() { PLACING=0; trap '' HUP INT TERM; relm; echo "!! RED after placing ($1) - putting everything back"; ROOT="$ROOT" LIST="$LIST" MLOCK="$MLOCK" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1756.sh" | sed 's/^/   /'; echo "   finance $(wait200). Send a photo of this screen to Claude."; exit 1; }
trap '[ "$PLACING" = 1 ] && back "interrupted"; exit 1' HUP INT TERM
cd "$KDIR" && md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/4] the kit is not whole"
A=1; for x in $LIST $NEW; do f="${x%%:*}"; t="$(to "$f")"; [ -n "$t" ] && [ "$(m5 "to/$(basename "$f")")" = "$t" ] || stop "[1/4] $f is not at its pin"; [ "$(m5 "$ROOT/$f")" = "$t" ] || A=0; done
[ "$A" = 1 ] && { echo "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || stop "[1/4] no scratch folder"
if [ "${DRY:-0}" != 1 ]; then for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK" = 1 ] || { echo "!! [1/4] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; fi
echo "[1/4] the kit is whole"
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; [ "$(m5 "$ROOT/$f" | cut -c1-8)" = "$p" ] || stop "[2/4] $ROOT/$f is $(m5 "$ROOT/$f" | cut -c1-8), not $p. Tell Claude"; done
[ -e "$ROOT/$NEW" ] && stop "[2/4] $ROOT/$NEW is already there. Tell Claude"
[ "$(code /finance/healthz)" = 200 ] || stop "[2/4] finance does not answer 200 before the install"
for v in new old; do mkdir -p "$SCR/m_$v" "$SCR/f_$v"; \cp -rp "$ROOT"/marg_ingest/*.py "$ROOT"/marg_ingest/*.json "$ROOT/marg_ingest/lib" "$SCR/m_$v/" 2>/dev/null; [ -d "$ROOT/marg_ingest/xlrd" ] && \cp -rp "$ROOT/marg_ingest/xlrd" "$SCR/m_$v/"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$ROOT"/finance/*.html "$SCR/f_$v/" 2>/dev/null; done
for x in $LIST $NEW; do f="${x%%:*}"; b="$(basename "$f")"; case "$f" in finance/*) \cp "to/$b" "$SCR/f_new/$b";; *) \cp "to/$b" "$SCR/m_new/$b";; esac; done
"$PY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d)" "$LIVE_DB" "$SCR/new.db" 2>/dev/null; [ -s "$SCR/new.db" ] || stop "[2/4] no copy of finance.db"
\cp "$SCR/new.db" "$SCR/old.db"
w() { (cd /tmp && TMPDIR="$SCR" PYTHONPATH="${SHARED:-/root/shared}" PYTHONPYCACHEPREFIX="$SCR/pc" TZ=Asia/Kolkata timeout 400 "$PY" -W ignore -B "$KDIR/walk_s1756.py" --ming "$SCR/m_$1" --fin "$SCR/f_$1" --db "$SCR/$1.db" --kit "$KDIR" 2>&1); }
N="$(w new)"; echo "$N" | grep -q "^RESULT 14/14$" || { echo "$N" | grep -E "^FAIL|Error" | cut -c1-200 | head -8; stop "[3/4] the walk is not 14/14"; }
O="$(w old | grep '^RESULT')"; [ -n "$O" ] && [ "$O" != "RESULT 14/14" ] || stop "[3/4] the control did not go red"
echo "[3/4] walk 14/14 on a copy of today's database ($(echo "$N" | grep 'real days compared' | sed 's/^ *//')); the control red ($O)"
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
exec 9>>"$MLOCK"; flock -w "${MWAIT:-150}" 9 && HM=1 || stop "[4/4] the collector's lock is not free; run it again in a minute"
PLACING=1
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1756_$p" || back "the backup of $f"; done
for f in $NEW marg_ingest/marg_ingest.py marg_ingest/marg_take.py marg_ingest/signatures.json finance/darpan_eod.py; do s="$(dirname "$ROOT/$f")/.$(basename "$f").s1756"; r="$ROOT/$f"; [ -e "$r" ] || r="$ROOT/marg_ingest/marg_take.py"
  { cat "to/$(basename "$f")" > "$s" && chmod --reference="$r" "$s" && mv -f "$s" "$ROOT/$f"; } || back "placing $f"; [ "$(m5 "$ROOT/$f")" = "$(to "$f")" ] || back "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || back "the restart"
relm
[ "${RED:-}" = 1 ] && back "rehearsal"
[ "$(wait200)" = 200 ] || back "finance does not answer"
for d in /finance/darpan/eod /finance/darpan/eod/api/day /finance/mine; do c=$(code "$d"); case "$c" in 200|302|401|403) ;; *) back "$d answers $c";; esac; done
sleep "${NAP:-3}"; bad="$(slog | grep -E "darpan_eod not mounted|Traceback" | head -2)"; [ -z "$bad" ] || back "the log: $(echo "$bad" | cut -c1-140)"
PLACING=0; echo "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1756.sh"
