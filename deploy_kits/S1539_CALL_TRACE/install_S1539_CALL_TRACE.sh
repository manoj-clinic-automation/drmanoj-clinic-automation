#!/bin/bash
# install_S1539_CALL_TRACE.sh -- S1539 (the parent, S754, 22-Dec-2026; his 09:12: 'the log has to be somewhere ... first confirm whether she called from reception mobile portal or not').
#   READS the server's own logs of the calls placed since 21-Dec. No program changed, nothing restarted. The one store written: phone_rec.db (the recordings are taken from 21-Dec; the trace's lines).
#   --undo: the start back, the lines gone.
set -u
KIT="S1539_CALL_TRACE"; KDIR="$(cd "$(dirname "$0")" && pwd)"; export ROOT="${ROOT:-/root}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; export PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata
stop() { echo "$1"; exit 1; }
cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! the kit is not whole - nothing done"
[ -f "${PHONE_REC_DB:-$ROOT/portal/phone_rec.db}" ] || stop "!! phone_rec.db is not there - nothing done. Tell Claude."
if [ "${1:-}" = "--undo" ]; then "$SPY" -W ignore -B keep_s1539.py undo || stop "!! --undo failed - tell Claude"; exit 0; fi
"$SPY" -W ignore -B keep_s1539.py start 2026-12-21 || stop "!! the store did not take it - tell Claude"
echo "   waiting for the phone (up to three minutes)"
"$SPY" -W ignore -B keep_s1539.py wait || stop "!! the store could not be read - tell Claude"
timeout 400 "$SPY" -W ignore -B keep_s1539.py keep 2>/dev/null || stop "!! the trace did not finish - tell Claude"
echo "$KIT: DONE. Nothing to photograph: Claude reads it himself. Tell him it is done."
