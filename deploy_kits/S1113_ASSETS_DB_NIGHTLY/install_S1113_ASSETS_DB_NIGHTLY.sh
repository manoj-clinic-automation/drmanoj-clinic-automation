#!/bin/bash
# =============================================================================
#  install_S1113_ASSETS_DB_NIGHTLY.sh · kit S1113 (06-Dec-2026, the Scan App chat's session 623) · plan S616 v1.3 K4 (F-1974) --
#  THE SCAN APP'S DATABASE, ALONE, IN THE NIGHTLY.
#   /root/state_backup/assetapp_backup.py   b816504c : nine exact edits -- on a good night the integrity-checked copy of assets.db is
#        also written gzipped (no clock in its bytes) as /root/backups/assets_nightly.db.gz, read back, and shipped to its own Drive
#        slot (made from the owner's account, 06-Dec) only when it changed, md5 read back; any trouble there is a warning, never the night.
#  No service restarts: the 02:30 job (# S286_ASSETAPP_BACKUP) runs the file. One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1113kit && \cp -rp /root/deploy/repo/deploy_kits/S1113_ASSETS_DB_NIGHTLY /tmp/s1113kit && bash /tmp/s1113kit/install_S1113_ASSETS_DB_NIGHTLY.sh
#  (DRY=1 before bash: every gate and the walks; NOTHING written.)
# =============================================================================
set -u
KIT="S1113_ASSETS_DB_NIGHTLY"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
N="state_backup/assetapp_backup.py"; FR="b816504c"; F="$ROOT/$N"; TOOK=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk -v f="$N" '$2==f{print $1}' "$KDIR/TO_PINS.md5")"
rel() { [ "$TOOK" = 1 ] && { rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }; return 0; }
trap 'rel; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null' EXIT
stop() { echo "$1"; rel; exit 1; }
vp() { (cd /tmp && PYTHONDONTWRITEBYTECODE=1 timeout 300 "$VPY" -B -W ignore "$@" 2>&1); }
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 || { echo "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { echo "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/assetapp_backup.py")" = "$TO" ] || { echo "!! [1/6] the kit's file is not at its TO pin - nothing installed"; exit 1; }
[ "$(m5 "$F")" = "$TO" ] && { echo "$KIT: ALREADY INSTALLED - the file is at the new version."; exit 0; }
if [ "${DRY:-0}" = 1 ]; then echo "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK=1; echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; echo "[1/6] kit gates green; the build lock taken by $KIT"
else echo "!! [1/6] another build holds the lock $LOCK - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$F" | cut -c1-8)" = "$FR" ] || stop "!! [2/6] $F is $(m5 "$F" | cut -c1-8), expected $FR - changed after this kit was built. STOP, nothing installed. Tell Claude."
vp -m py_compile "$KDIR/assetapp_backup.py" >/dev/null || stop "!! [2/6] the kit's file does not compile on $VPY - nothing installed"
echo "[2/6] the file at its FROM pin; the kit's file compiles on the job's python"
W1=$(vp "$KDIR/walk_s1113.py" "$KDIR/assetapp_backup.py" | tail -1); [ "$W1" = "WALK: 10 green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(vp "$KDIR/walk_s1113.py" "$KDIR/assetapp_backup.py" | tail -1); [ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(vp "$KDIR/walk_s1113.py" "$F" --expect-red | tail -1); case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live file: $W0 - nothing installed";; esac
ST=$(vp "$KDIR/assetapp_backup.py" --selftest | tail -1); [ "$ST" = "SELFTEST PASSED" ] || stop "!! [3/6] the file's own selftest: $ST - nothing installed"
echo "[3/6] the walk $W1, twice; the control on the live file: $W0; the file's own selftest passed"
[ "${DRY:-0}" = 1 ] && { echo "-- DRY RUN: every gate, the walks and the selftest green; NOTHING written"; exit 0; }
B="$F.bak_S1113_$FR"; { \cp -p "$F" "$B" && [ "$(m5 "$B" | cut -c1-8)" = "$FR" ]; } || stop "!! [4/6] could not write the backup - nothing placed"
S="$ROOT/state_backup/.assetapp_backup.py.s1113"
{ cat "$KDIR/assetapp_backup.py" > "$S" && chmod --reference="$F" "$S" 2>/dev/null; chown --reference="$F" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$TO" ]; } || { rm -f "$S"; stop "!! [4/6] could not stage the file - nothing placed"; }
mv -f "$S" "$F" && [ "$(m5 "$F")" = "$TO" ] || { \cp -p "$B" "$F"; stop "!! [4/6] the file did not read back - the old one put back ($(m5 "$F" | cut -c1-8)). Tell Claude."; }
echo "[4/6] the file placed and read back $(m5 "$F" | cut -c1-8); no service restarted (the 02:30 job runs it)"
DS=$(cd /tmp && "$VPY" -B -W ignore - "$F" <<'PYEOF' 2>&1 | grep '^S1113 ' | tail -1
import importlib.util, sys
sp = importlib.util.spec_from_file_location("ab", sys.argv[1]); ab = importlib.util.module_from_spec(sp); sp.loader.exec_module(ab)
try:
    d, fid = ab.real_drive()
    names = [f["name"] for f in d.list(fid)]
    print("S1113 Drive: the slot %s is %s to the backup's account" % (ab.DB_SLOT, "VISIBLE" if ab.DB_SLOT in names else "NOT visible"))
except Exception as e:
    print("S1113 Drive: not read (%s) -- the night will say" % type(e).__name__)
PYEOF
)
echo "[5/6] ${DS:-S1113 Drive: not read -- the night will say} (read only)"
echo "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backup: $B. Undo: bash $KDIR/undo_s1113.sh"
echo "      First proof: tonight's 02:30 line in /root/backups/assetapp_backup.log ends 'db copy shipped ... md5 verified'."
