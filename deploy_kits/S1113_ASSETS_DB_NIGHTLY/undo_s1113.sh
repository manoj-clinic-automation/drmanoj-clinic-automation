#!/bin/bash
# undo_s1113.sh · kit S1113_ASSETS_DB_NIGHTLY -- assetapp_backup.py back from its .bak_S1113_b816504c. Refused after a later change.
# The copies already made (/root/backups/assets_nightly.db.gz, the Drive slot) are left as they are: harmless, no reader depends on them.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; F="$ROOT/state_backup/assetapp_backup.py"; B="$F.bak_S1113_b816504c"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk '$2=="state_backup/assetapp_backup.py"{print $1}' "$KDIR/TO_PINS.md5")"
[ "$(m5 "$F")" = "$TO" ] || { echo "!! $F is $(m5 "$F" | cut -c1-8), not S1113's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
[ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = "b816504c" ] || { echo "!! the backup is missing - STOP, nothing undone. Tell Claude."; exit 1; }
\cp -p "$B" "$F.u1113" && mv -f "$F.u1113" "$F" || { echo "!! could not put the file back - send a photo of this screen to Claude."; exit 1; }
echo "S1113_ASSETS_DB_NIGHTLY: UNDONE ($F $(m5 "$F" | cut -c1-8), expected b816504c)"
