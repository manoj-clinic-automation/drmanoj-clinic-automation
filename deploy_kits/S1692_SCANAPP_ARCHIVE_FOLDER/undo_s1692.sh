#!/bin/bash
# undo_s1692.sh · kit S1692 · the seven files moved back from /root/assetapp/_archive_S1692/ to /root/assetapp/, the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; ARC="$AD/_archive_S1692"; n=0
for f in asset_register_BACKUP_S158_pre_sso.py patch_assetapp_prefix_s222.py patch_pharma_lane_s219.py patch_lane_sizeprior_s219.py delete_test_assets.py diag_sarvam.py inspect_assets.py; do
  if [ -f "$ARC/$f" ] && [ ! -e "$AD/$f" ]; then mv "$ARC/$f" "$AD/$f" && n=$((n+1)); fi
done
rmdir "$ARC" 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1692 UNDONE: $n file(s) moved back to $AD; the scan app restarted"
