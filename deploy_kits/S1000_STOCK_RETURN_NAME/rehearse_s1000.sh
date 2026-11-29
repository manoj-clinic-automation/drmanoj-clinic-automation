#!/bin/bash
# rehearse_s1000.sh STEP -- the installer on a MADE-UP root (never /root): one step per call.
#   setup | dry | red4 | red5 | red6 | install | again | undo | reinstall | wrongfrom | readpin | lock | corrupt | nostok | race | kal | undolock
set -u
K="$(cd "$(dirname "$0")" && pwd)"; R="${RROOT:-$HOME/s1000_rehearse}"; SRC="${SRC_ROOT:?the bundle root with finance/}"; DBSRC="${DBSRC:?a db copy}"
env_run() { ROOT="$R/root" LIVE_DB="$R/root/finance/finance.db" LOCK="$R/lock" TMPW="$R/tmp" REPO_KITS="${REPO_KITS:?}" VPY="${VPY:-python3}" APY="${APY:-python3}" \
  SYSTEMCTL="$R/fake_systemctl" HEALTH_CMD="$R/fake_http" DOOR_CMD="$R/fake_http" LOG_CMD="$R/fake_log" NAP=0 "$@"; }
dbq() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute(sys.argv[2]).fetchone()[0])" "$R/root/finance/finance.db" "$1"; }
state() { echo "files $(md5sum "$R/root/finance/stock_adj.py" "$R/root/finance/day_resync.py" | cut -c1-8 | tr '\n' ' ')· stock credit notes $(dbq "SELECT COUNT(*) FROM cash_adjustment WHERE reason LIKE 'STOCK credit note CN00313:%'") · s1000 audit $(dbq "SELECT COUNT(*) FROM audit_log WHERE action LIKE 's1000_resync%'")"; }
case "$1" in
 setup) rm -rf "$R"; mkdir -p "$R/root/finance/finance_ui" "$R/root/finance/spine" "$R/root/shared" "$R/tmp"
   \cp -p "$SRC"/finance/*.py "$SRC"/finance/*.html "$SRC"/finance/*.json "$SRC"/finance/*.sql "$R/root/finance/" 2>/dev/null
   \cp -p "$SRC"/finance/finance_ui/*.html "$R/root/finance/finance_ui/"; \cp -p "$SRC"/finance/spine/*.py "$SRC"/finance/spine/*.json "$R/root/finance/spine/" 2>/dev/null
   [ -n "${SPINE_SRC:-}" ] && \cp -p "$SPINE_SRC" "$R/root/finance/spine/spine.db"
   \cp -p "$SRC"/shared/*.py "$R/root/shared/" 2>/dev/null
   \cp -p "$DBSRC" "$R/root/finance/finance.db"
   printf '#!/bin/bash\necho "systemctl $*" >> %s/calls.log\n' "$R" > "$R/fake_systemctl"; printf '#!/bin/bash\necho 200\n' > "$R/fake_http"; printf '#!/bin/bash\necho ""\n' > "$R/fake_log"
   chmod +x "$R"/fake_*; state; echo "SETUP ok";;
 dry) env_run env DRY=1 bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -4; state;;
 red4|red5|red6) env_run env REHEARSE_RED_AT=${1#red} bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -9; state;;
 install|reinstall) env_run bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -9; state;;
 again) env_run bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -2; state;;
 undo) env_run bash "$K/undo_s1000.sh" 2>&1 | tail -9; state;;
 wrongfrom) echo "# changed" >> "$R/root/finance/returns_kinds.py"; env_run bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -2; state;;
 readpin) echo "# moved" >> "$R/root/finance/bank_match.py"; env_run bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -2; state;;
 lock) mkdir -p "$R/lock"; echo "OTHER" > "$R/lock/owner"; env_run bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -1; echo "exit=$?"; rm -rf "$R/lock";;
 nostok) python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"UPDATE setting SET value='STOCK, STK' WHERE key='noncash.stock_names'\"); c.commit()" "$R/root/finance/finance.db"
   env_run bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -1; state;;
 race) env_run env REHEARSE_CRON=1 bash "$K/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | grep -E "rehearsal|ADDED|RESYNC|DONE|!!" | cut -c1-300; state
   echo "darpan 28-Nov $(dbq "SELECT 'expected '||expected_p||' diff '||diff_p||' owed_open '||(SELECT COUNT(*) FROM darpan_kal_owed WHERE business_date='2026-11-28' AND status='open') FROM darpan_kal_day WHERE business_date='2026-11-28'")";;
 kal) echo "darpan 28-Nov $(dbq "SELECT 'expected '||expected_p||' diff '||diff_p||' owed_open '||(SELECT COUNT(*) FROM darpan_kal_owed WHERE business_date='2026-11-28' AND status='open') FROM darpan_kal_day WHERE business_date='2026-11-28'")";;
 undolock) mkdir -p "$R/lock"; echo "OTHER" > "$R/lock/owner"; env_run bash "$K/undo_s1000.sh" 2>&1 | tail -1; rm -rf "$R/lock"; state;;
 corrupt) cp -rp "$K" "$R/kitc"; echo x >> "$R/kitc/stock_adj.py"; env_run bash "$R/kitc/install_S1000_STOCK_RETURN_NAME.sh" 2>&1 | tail -1; rm -rf "$R/kitc";;
esac
