#!/bin/bash
# =============================================================================
#  install_S1640_LAB_URINE_LOOKBACK.sh . NK Pathology, session 771, 26-Dec-2026 -- his 06:51-07:02.
#  READ ONLY. Installs nothing, restarts nothing, writes nothing but its own report (/root/deploy/S1640_lookback.txt).
#  Reads lab.db (Labmate's bills on the lab PC, every month held): DTH indoor urine booked on one day and done on a later Lab No.
#  Counts only -- no patient name; an IPD by its last 4.
# =============================================================================
set -u
KIT="S1640_LAB_URINE_LOOKBACK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; OUT="${OUT:-/root/deploy/S1640_lookback.txt}"
cd "$KDIR" || { echo "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { echo "!! [1/2] SUMS.md5 gate failed - kit corrupt, nothing run"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { echo "!! [1/2] KIT_ID.txt names another kit - nothing run"; exit 1; }
[ -e "$LAB/lab.db" ] || { echo "!! [1/2] $LAB/lab.db is not there - nothing run"; exit 1; }
echo "[1/2] kit gates green; READ ONLY -- nothing is installed"
SCR="$(mktemp -d)"; chmod 700 "$SCR"; trap 'rm -rf "$SCR"' EXIT
"$FPY" -B -c "import sqlite3,sys
s=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$LAB/lab.db" "$SCR/lab_copy.db" \
  || { echo "!! [1/2] could not copy lab.db - nothing run"; exit 1; }
(cd /tmp && LAB_DB="$SCR/lab_copy.db" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$FPY" -W ignore -B "$KDIR/urine_lookback_s1640.py" "$SCR/lab_copy.db" "$FIN" 2>&1) | tee "$OUT"
echo "      (read from a copy of lab.db, removed at the end)"
echo "[2/2] $KIT done $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'); the report is kept in $OUT"
