#!/bin/bash
# =============================================================================
#  install_S1314_AUDIT_ALARMS.sh · kit S1314 (session S697, the parent, 14-Dec-2026)
#
#  One line on the VPS:
#    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1314_AUDIT_ALARMS/install_S1314_AUDIT_ALARMS.sh
#  DRY=1 before bash: says what it would do, changes nothing.   --undo at the end: puts back only what is this kit's.
#
#  THE OWNER, 07:3x IST 14-Dec: "Yes, build now" -- the weekly audit's three alarms (AUDIT_RUN_2026-12-14_slice1):
#    AF-47  a freshness leg for the online-booking watcher (red after 2 h without a good run)
#    AF-19  a freshness leg for patient WhatsApps arriving (red after 30 h without one) -- through a read-only view
#           msgs_inbound in /root/wa/wa_inbox/inbox.db
#    AF-16  one information line BACKUP COPIES in the 08:00 health mail (nightly files vs this month's keep-forever copy)
#  freshness.py itself is NOT changed (its legs file is its configuration). No service is restarted.
# =============================================================================
set -u
KIT="S1314_AUDIT_ALARMS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
PY="${PY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FRESH="${S1314_FRESH:-/root/finance/freshness.py}"
FRESH_JSON="${S1314_FRESH_JSON:-/root/finance/freshness.json}"
export S1314_LEGS_TO="1af9d5a5" S1314_HEALTH_TO="4500a538"
DRY="${DRY:-0}"
UNDO=""; [ "${1:-}" = "--undo" ] && UNDO="--undo"
HAVE_LOCK=0
on_exit() { [ "$HAVE_LOCK" = 1 ] && rm -rf "$LOCK"; }
trap on_exit EXIT
stop() { echo "!! STOPPED: $1"; echo "   Send a photo of this screen to Claude."; exit 1; }
echo "== $KIT ==$( [ "$DRY" = 1 ] && echo ' (DRY: nothing will be changed)')$( [ -n "$UNDO" ] && echo ' (UNDO)')"

echo "[1/5] the kit"
cd "$KDIR" || stop "kit folder not found"
md5sum -c SUMS.md5 --quiet >/dev/null 2>&1 || stop "the kit's files do not match SUMS.md5 -- nothing was changed"
[ -x "$PY" ] || PY=/usr/bin/python3
if [ "$DRY" != 1 ]; then
  [ -d "$(dirname "$LOCK")" ] || stop "the folder $(dirname "$LOCK") is missing -- nothing was changed"
  mkdir "$LOCK" 2>/dev/null || stop "another install is running (lock $LOCK). Wait 5 minutes and run the line again -- nothing was changed"
  HAVE_LOCK=1
fi
PYTHONPYCACHEPREFIX=/tmp/s1314_pyc "$PY" -m py_compile apply_s1314.py || stop "apply_s1314.py does not compile -- nothing was changed"
rm -rf /tmp/s1314_pyc
echo "      ok"

echo "[2/5] the changes"
DRY="$DRY" "$PY" -B apply_s1314.py all $UNDO
rc=$?
[ "$rc" = 0 ] || stop "a part was refused (the line above says which and why)"

if [ "$DRY" = 1 ] || [ -n "$UNDO" ]; then
  echo "== $KIT $( [ -n "$UNDO" ] && echo UNDONE || echo DRY DONE ) =="
  exit 0
fi

echo "[3/5] the freshness check reads the two new legs"
"$PY" -B "$FRESH" check >/dev/null 2>&1
"$PY" -B - "$FRESH_JSON" <<'PYEOF'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception as e:
    print("      (the freshness record could not be read: %s)" % str(e)[:80]); sys.exit(0)
want = ("online booking watcher", "WhatsApp from patients arriving")
for l in d.get("legs", []):
    if l.get("name") in want:
        print("      %s: %s (last %s)" % (l.get("name"), l.get("verdict"), l.get("age_words", "?")))
PYEOF

echo "[4/5] the 08:00 mail's new line (shown here, nothing sent)"
"$PY" -B - <<'PYEOF'
import os, sys
sys.path.insert(0, os.path.dirname(os.environ.get("S1314_HEALTH", "/root/wa/clinic_health_report.py")))
try:
    import clinic_health_report as h
    print("      BACKUP COPIES ............ " + h.backup_gap_line())
except Exception as e:
    print("!! the health report could not be loaded: %s" % str(e)[:120]); sys.exit(1)
PYEOF
[ $? = 0 ] || { DRY=0 "$PY" -B apply_s1314.py health --undo; stop "the health report did not load -- its file was put back"; }

echo "[5/5] done"
echo "== $KIT INSTALLED =="
