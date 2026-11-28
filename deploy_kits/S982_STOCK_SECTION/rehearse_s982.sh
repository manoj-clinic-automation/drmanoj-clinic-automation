#!/bin/bash
# rehearse_s982.sh STEP -- the installer on a MADE-UP root (never /root): one step per call.
#   setup | dry | red4 | red5 | install | again | undo | reinstall | wrongfrom | readpin | lock | corrupt
set -u
K="$(cd "$(dirname "$0")" && pwd)"; R="${RROOT:-$HOME/s982_rehearse}"; SRC="${SRC_ROOT:?the bundle root with finance/}"; DBSRC="${DBSRC:?a db copy}"
env_run() { ROOT="$R/root" LIVE_DB="$R/root/finance/finance.db" LOCK="$R/lock" TMPW="$R/tmp" REPO_KITS="${REPO_KITS:?}" VPY="${VPY:-python3}" APY="${APY:-python3}" \
  SYSTEMCTL="$R/fake_systemctl" HEALTH_CMD="$R/fake_http" DOOR_CMD="$R/fake_http" LOG_CMD="$R/fake_log" NAP=0 "$@"; }
case "$1" in
 setup) rm -rf "$R"; mkdir -p "$R/root/finance/finance_ui" "$R/root/finance/spine" "$R/root/shared" "$R/tmp"
   \cp -p "$SRC"/finance/*.py "$SRC"/finance/*.html "$SRC"/finance/*.json "$SRC"/finance/*.sql "$R/root/finance/" 2>/dev/null
   \cp -p "$SRC"/finance/finance_ui/*.html "$R/root/finance/finance_ui/"; \cp -p "$SRC"/finance/spine/*.py "$R/root/finance/spine/" 2>/dev/null
   \cp -p "$SRC"/shared/*.py "$R/root/shared/" 2>/dev/null; for f in ${OVERLAY:-}; do \cp -p "$f" "$R/root/finance/"; done
   \cp -p "$DBSRC" "$R/root/finance/finance.db"
   printf '#!/bin/bash\necho "systemctl $*" >> %s/calls.log\n' "$R" > "$R/fake_systemctl"; printf '#!/bin/bash\necho 200\n' > "$R/fake_http"; printf '#!/bin/bash\necho ""\n' > "$R/fake_log"
   chmod +x "$R"/fake_*; md5sum "$R/root/finance/day_resync.py" "$R/root/finance/batch_swap.py" | cut -c1-8 | tr '\n' ' '; echo "SETUP ok";;
 dry) env_run env DRY=1 bash "$K/install_S982_STOCK_SECTION.sh" 2>&1 | tail -4;;
 red4) env_run env REHEARSE_RED_AT=4 bash "$K/install_S982_STOCK_SECTION.sh" 2>&1 | tail -6; md5sum "$R/root/finance/day_resync.py" | cut -c1-8; ls "$R/root/finance/" | grep -c "stock_adj.py$";;
 red5) env_run env REHEARSE_RED_AT=5 bash "$K/install_S982_STOCK_SECTION.sh" 2>&1 | tail -6; md5sum "$R/root/finance/darpan_kal.py" | cut -c1-8;;
 install|reinstall) env_run bash "$K/install_S982_STOCK_SECTION.sh" 2>&1 | tail -9;;
 again) env_run bash "$K/install_S982_STOCK_SECTION.sh" 2>&1 | tail -2;;
 undo) env_run bash "$K/undo_s982.sh" 2>&1 | tail -4; ls "$R/root/finance/" | grep -c "^stock_adj.py$";;
 wrongfrom) echo "# changed" >> "$R/root/finance/bank_match.py"; env_run bash "$K/install_S982_STOCK_SECTION.sh" 2>&1 | tail -2;;
 readpin) echo "# moved" >> "$R/root/finance/finance_ingest.py"; env_run bash "$K/install_S982_STOCK_SECTION.sh" 2>&1 | tail -2;;
 lock) mkdir -p "$R/lock"; echo "OTHER" > "$R/lock/owner"; env_run bash "$K/install_S982_STOCK_SECTION.sh" 2>&1 | tail -1; echo "exit=$?"; rm -rf "$R/lock";;
 corrupt) cp -rp "$K" "$R/kitc"; echo x >> "$R/kitc/stock_adj.py"; env_run bash "$R/kitc/install_S982_STOCK_SECTION.sh" 2>&1 | tail -1; rm -rf "$R/kitc";;
esac
