#!/bin/bash
# rehearse_s1262.sh -- kit S1262 on a MADE-UP root (never /root), with a made-up cron table. usage:
#   REH_DIR=<dir> bash rehearse_s1262.sh <tree with assetapp/ shared/> <the door reception_phone_queue.py> <part>
#   parts: mk · dry · r4 · r5 · inst · again · undo · reinst
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; DOORSRC="$2"; PART="$3"; R="${REH_DIR:?}"; mkdir -p "$R"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; fi; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"\nexit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
printf '#!/bin/bash\nif [ "$1" = -l ]; then cat "$CRONFILE"; else cp "$1" "$CRONFILE"; fi\n' > "$R/fcron"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" CRONTAB_CMD="$R/fcron" CRONFILE="$R/cron.txt"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" FINANCE_RENEWALS_STATE="$R/st.json" SHARED_LIB_DIR="$R/root/shared"
I="$KDIR/install_S1262_NAMIT_INSURANCE_WA.sh"; U="$KDIR/undo_s1262.sh"
sig() { echo "$(md5sum "$R/root/assetapp/renewals_one.py" | cut -c1-8) $(grep -c S1262 "$R/cron.txt") $(md5sum "$R/cron.txt" | cut -c1-8)"; }
case "$PART" in
mk) rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"*
  cp "$DOORSRC" "$R/root/finance/reception_phone_queue.py"; printf '45 2 * * * true # S890_RENEWALS_STATE\n' > "$R/cron.txt"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" CLINIC_PORTAL_DIR=/nonexistent python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3, renewals_one as RO
d = sqlite3.connect(a.DB_PATH); d.row_factory = sqlite3.Row
d.execute(\"INSERT OR IGNORE INTO rm_vehicle(vkey, name, model, last4, words, active) VALUES('scooty','Scooty','Honda Aviator','0001','\\\\b(scooty|aviator)\\\\b',1)\")
d.execute(\"INSERT OR IGNORE INTO rm_vehicle(vkey, name, model, last4, words, active) VALUES('bike','Bike','TVS Star City','0002','\\\\b(bike|tvs)\\\\b',1)\")
RO.add_item(d, 'Scooty Insurance', 'Vehicle', '2099-06-01'); d.commit()" >/dev/null 2>&1); sig > "$R/s0"; echo "made-up root: $(cat "$R/s0")";;
dry) out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "dry run: green, nothing written";;
r4|r5) out=$(REHEARSE_RED_AT=${PART:1} bash "$I" 2>&1); echo "$out" | grep -E "RED after|cron table|expected" | head -3; echo "$out" | grep -q "RED after placing" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "a red at [${PART:1}/6]: the file and the cron table put back";;
inst) out=$(bash "$I" 2>&1); echo "$out" | tail -8; echo "$out" | grep -q "INSTALLED" && ls "$R/root/assetapp/"renewals_one.py.bak_S1262_* >/dev/null && [ "$(grep -c S1262 "$R/cron.txt")" = 1 ] && grep -q S890 "$R/cron.txt" && sig > "$R/s1"; ok $? "install: placed, the cron line added once (others kept), backup kept";;
again) out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "ALREADY INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "again: already installed";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "undo: the file and the cron table as before";;
reinst) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "reinstall: the same result";;
esac
