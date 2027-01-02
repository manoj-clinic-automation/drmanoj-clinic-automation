#!/bin/bash
# install_S1796_ONE_DAY_REPORT.sh . Sanjeevni S830, 02-Jan-2027 (F-2575) -- the stock of record reads a purchase report of one day ("AS ON d").
#  /root/finance/spine: marg_read.py, spine_build.py, spine_evidence.py, selftest_spine.py. Restarts clinic-finance; then runs the spine once.
#  The database is only read. A red puts everything back.
set -u
KIT="S1796_ONE_DAY_REPORT"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; SP="$FIN/spine"; PY="${PY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
LIST="marg_read.py:55efcbf7 spine_build.py:e6997c97 spine_evidence.py:0fcf6c64 selftest_spine.py:a05229e1"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; SPLOCK="${SPLOCK:-/tmp/spine.lock}"; EVARGS="${EVARGS:-}"
SCR="${TMPW:-/tmp}/s1796_$(date +%Y%m%d_%H%M%S)"; TOOK=0; PLACING=0; W=80
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
code() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(code /finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; }
fin() { [ "$TOOK" = 1 ] && { rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; }; for x in $LIST; do rm -f "$SP/.${x%%:*}.s1796"; done; rm -rf "${SCR:?}"; }
trap fin EXIT
stop() { echo "!! $1 - nothing installed"; exit 1; }
back() { PLACING=0; trap '' HUP INT TERM; echo "!! RED after placing ($1) - putting everything back"; FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1796.sh" | sed 's/^/   /'; echo "   finance $(wait200). Send a photo of this screen to Claude."; exit 1; }
trap '[ "$PLACING" = 1 ] && back "interrupted"; exit 1' HUP INT TERM
cd "$KDIR" && md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/4] the kit is not whole"
A=1; for x in $LIST; do f="${x%%:*}"; t="$(to "$f")"; [ -n "$t" ] && [ "$(m5 "to/$f")" = "$t" ] || stop "[1/4] $f is not at its pin"; [ "$(m5 "$SP/$f")" = "$t" ] || A=0; done
[ "$A" = 1 ] && { echo "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || stop "[1/4] no scratch folder"
if [ "${DRY:-0}" != 1 ]; then for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK" = 1 ] || { echo "!! [1/4] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; fi
echo "[1/4] the kit is whole"
for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; [ "$(m5 "$SP/$f" | cut -c1-8)" = "$p" ] || stop "[2/4] $SP/$f is $(m5 "$SP/$f" | cut -c1-8), not $p. Another chat changed it. Tell Claude"; done
[ "$(code /finance/healthz)" = 200 ] || stop "[2/4] finance does not answer 200 before the install"
for v in new old; do mkdir -p "$SCR/$v/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.sql "$SCR/$v/" 2>/dev/null; \cp -p "$SP"/*.py "$SP"/*.json "$SCR/$v/spine/" 2>/dev/null; done
\cp to/*.py "$SCR/new/spine/"; \cp to/selftest_spine.py "$SCR/old/spine/"
echo "[2/4] today's files are the ones it was built on"
self() { (cd "$SCR/$1/spine" && FINANCE_DB="$SCR/copy.db" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pc_$1" TZ=Asia/Kolkata timeout 300 "$PY" -W ignore -B selftest_spine.py 2>&1 | grep '^SELFTEST' | tail -1); }
"$PY" -c "import sqlite3,sys; a=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b); b.close()" "$LIVE_DB" "$SCR/copy.db" || stop "[3/4] no copy of the database"
N="$(self new)"; [ "$N" = "SELFTEST OK  $W checks" ] || stop "[3/4] the selftest: $N"
O="$(self old)"; case "$O" in *FAILED*"S1796"*) ;; *) stop "[3/4] the control did not go red: $O";; esac
echo "[3/4] selftest $W/$W; the control red"
\cp -rp "$SP/readings" "$SCR/readings"
T="$(cd "$SCR/new/spine" && TZ=Asia/Kolkata "$PY" -W ignore -B spine_evidence.py $EVARGS --out "$SCR/readings" 2>&1 | tail -1)"; echo "      ${T#spine_evidence }" | cut -c1-170
R="$(cd "$SCR/new/spine" && TZ=Asia/Kolkata "$PY" -W ignore -B spine_build.py --readings "$SCR/readings" --out "$SCR/new/spine/spine.db" --finance-db "$SCR/copy.db" 2>&1)"
echo "$R" | grep -q "^SPINE BUILT AND SWAPPED" || { echo "$R" | grep -E "FAIL|Error" | cut -c1-300 | head -6; stop "[3/4] the spine does not build on today's reports"; }
echo "      on a copy of today's reports the spine builds"
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: nothing written"; exit 0; }
run() { ( flock -w 300 9 || exit 9; cd "$SP" && "$PY" -B spine_evidence.py $EVARGS && { "$PY" -B "$FIN/item_name.py" join; "$PY" -B spine_build.py --readings readings --out spine.db --finance-db "$LIVE_DB" && "$PY" -B "$FIN/item_name.py" flags; } ) 9>"$SPLOCK" >> "$SP/spine.log" 2>&1; }
T0="$(TZ=Asia/Kolkata date +%Y-%m-%dT%H:%M:%S)"
( flock -w 300 9 || exit 9
  for x in $LIST; do f="${x%%:*}"; p="${x##*:}"; \cp -p "$SP/$f" "$SP/$f.bak_S1796_$p" || exit 1; done ) 9>"$SPLOCK" || stop "[4/4] the spine is busy, or no backup"
PLACING=1
for x in $LIST; do f="${x%%:*}"; r="$SP/$f"; { cat "to/$f" > "$SP/.$f.s1796" && chmod --reference="$r" "$SP/.$f.s1796" && mv -f "$SP/.$f.s1796" "$r"; } || back "placing $f"; [ "$(m5 "$r")" = "$(to "$f")" ] || back "the read back of $f"; done
"$SYSTEMCTL" restart "$SVC" || back "the restart"
[ "${RED:-}" = 1 ] && back "rehearsal"
[ "$(wait200)" = 200 ] || back "finance does not answer"
run || back "the spine's own run"
"$PY" -c "import json,sys; s=json.load(open(sys.argv[1])); ok=s['passed'] and s['last_success_iso'][:19]>=sys.argv[2]; print('      '+s['status'][:150]); sys.exit(0 if ok else 1)" "$SP/spine_state.json" "$T0" || back "the spine did not build"
PLACING=0
echo "[4/4] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1796.sh"
