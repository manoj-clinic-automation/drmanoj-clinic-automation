#!/bin/bash
# rehearse_s1364.sh -- kit S1364 on a MADE-UP root (never /root). usage: REH_DIR=<dir> bash rehearse_s1364.sh <tree with assetapp/ (stationery 7087e5ff) shared/> <part>
#   parts: mk . dry . r4 . r5 . inst . again . undo . reinst . drift
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; PART="$2"; R="${REH_DIR:?}"; mkdir -p "$R"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; fi; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"\nexit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1364_STATIONERY_ENVELOPES.sh"; U="$KDIR/undo_s1364.sh"
sig() { md5sum "$R/root/assetapp/stationery.py" | cut -c1-8; }
case "$PART" in
mk) rm -rf "$R/root" "$R/lock"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"*; sig > "$R/s0"; echo "made-up root: $(cat "$R/s0")";;
dry) out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "dry run: green, nothing written";;
r4|r5) n=${PART#r}; out=$(REHEARSE_RED_AT=$n bash "$I" 2>&1); echo "$out" | grep -E "RED after|expected" | head -2; echo "$out" | grep -q "RED after placing" && [ "$(sig)" = "$(cat "$R/s0")" ] && [ ! -d "$R/lock" ]; ok $? "a red at [$n/5]: the file put back, the lock released";;
inst) out=$(bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "INSTALLED" && ls "$R/root/assetapp/"stationery.py.bak_S1364_* >/dev/null && sig > "$R/s1" && [ "$(cat "$R/s1")" != "$(cat "$R/s0")" ]; ok $? "install: placed, the backup kept";;
again) out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "undo: the file as before";;
reinst) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "reinstall: the same result";;
drift) bash "$U" >/dev/null 2>&1; echo "# drift" >> "$R/root/assetapp/stationery.py"; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "changed after this kit was built" && [ ! -d "$R/lock" ]; ok $? "a changed live file: STOP, nothing installed";;
esac
