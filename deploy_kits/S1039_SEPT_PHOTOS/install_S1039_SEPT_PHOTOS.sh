#!/bin/bash
# =============================================================================
#  install_S1039_SEPT_PHOTOS.sh · kit S1039 (01-Dec-2026, the parent's session 587) · his word 11:11 IST: "Close them"
#  The X-ray photos parked in the X-ray check folder with no matching clinic ID from before 01-Oct (6 photos on 20 and 25 Sep in the
#  01-Dec copy -- his "three" are the screen's groups) are closed as "old, not chased": s1039_sept.py --apply writes the answer
#  every list honours, with S1039's own words; the photos stay in Drive. No code, no service restart. Audit (server only):
#  /root/finance/logs/xray_sept_S1039.json. Undo: bash <kit>/undo_s1039.sh
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1039kit && \cp -rp /root/deploy/repo/deploy_kits/S1039_SEPT_PHOTOS /tmp/s1039kit && bash /tmp/s1039kit/install_S1039_SEPT_PHOTOS.sh
# =============================================================================
set -u
KIT="S1039_SEPT_PHOTOS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"; ROOT="${ROOT:-/root}"; DBF="${DBF:-/root/finance/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; AUD="${S1039_AUDIT:-/root/finance/logs/xray_sept_S1039.json}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1039_inst_$STAMP"; TOOK=0
say() { echo "$@"; }
rel() { [ "$TOOK" = 1 ] && { rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }; return 0; }
trap 'rel; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null' EXIT
stop() { say "$1"; rel; exit 1; }
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/4] SUMS.md5 gate failed - kit corrupt, nothing done"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/4] KIT_ID.txt names another kit"; exit 1; }
mkdir -p "$SCR/fin" && chmod 700 "$SCR" || exit 1
mkdir "$LOCK" 2>/dev/null || { say "!! [1/4] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null)) - nothing done. Run it again in five minutes."; exit 3; }
TOOK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"
D0=$(cd /tmp && FINANCE_DB="$DBF" timeout 120 "$VPY" -B "$KDIR/s1039_sept.py" --dry 2>&1 | tail -1)
case "$D0" in "S1039 DRY: open parked photos before 2026-10-01 0 "*) say "$KIT: ALREADY DONE - nothing open before 01-Oct ($D0)"; rel; exit 0;; "S1039 DRY:"*) ;; *) stop "!! [1/4] the dry look failed: $D0";; esac
say "[1/4] kit gates green; the lock taken; now: $D0"
\cp -p "$ROOT"/finance/*.py "$SCR/fin/" || stop "!! [2/4] could not copy the finance code"
(cd /tmp && "$VPY" -B -c "import sqlite3,sys;s=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);d=sqlite3.connect(sys.argv[2]);s.backup(d);d.close();s.close()" "$DBF" "$SCR/copy.db") && chmod 600 "$SCR/copy.db" || stop "!! [2/4] could not copy the database"
W=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -W ignore -B "$KDIR/walk_s1039.py" "$SCR/fin" "$SCR/copy.db" "$KDIR/s1039_sept.py" "$SCR/st" 2>&1 | grep -E "^(PASS|FAIL|RESULT)")
rm -f "$SCR/copy.db"
[ "$(echo "$W" | tail -1)" = "RESULT 7/7 GREEN" ] || { echo "$W" | grep FAIL | head -3; stop "!! [2/4] the walk on a copy: $(echo "$W" | tail -1) - nothing done"; }
say "[2/4] the walk on a copy of the database through the real X-ray check list: RESULT 7/7 GREEN (the control: photos to close found)"
A=$(cd /tmp && FINANCE_DB="$DBF" S1039_AUDIT="$AUD" timeout 120 "$VPY" -B "$KDIR/s1039_sept.py" --apply 2>&1 | tail -1)
case "$A" in "S1039 APPLIED:"*) ;; *) stop "!! [3/4] $A";; esac
D1=$(cd /tmp && FINANCE_DB="$DBF" timeout 120 "$VPY" -B "$KDIR/s1039_sept.py" --dry 2>&1 | tail -1)
case "$D1" in "S1039 DRY: open parked photos before 2026-10-01 0 "*) ;; *)
  U=$(cd /tmp && FINANCE_DB="$DBF" S1039_AUDIT="$AUD" timeout 120 "$VPY" -B "$KDIR/s1039_sept.py" --undo 2>&1 | tail -1)
  stop "!! [3/4] after applying: $D1 -- put back ($U). Send a photo of this screen to Claude.";; esac
say "[3/4] $A; now: $D1"
say "[4/4] $KIT DONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Audit: $AUD. Undo: bash $KDIR/undo_s1039.sh"
