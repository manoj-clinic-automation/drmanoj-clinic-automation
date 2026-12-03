#!/bin/bash
# rehearse_s1086.sh -- kit S1086_ONE_ITEM_LIST: the installer and the undo on a MADE-UP root (fake crontab, systemctl, doors, walk and live
# steps) -- proves every gate, the put-back at [4/6] and [5/6], the stop on a changed file, the lock, the re-run and the undo.
#   bash rehearse_s1086.sh LIVE_FINANCE_DIR SMALL_DB      (LIVE_FINANCE_DIR: a copy of /root/finance's files; SMALL_DB: any finance.db copy)
set -u
K="$(cd "$(dirname "$0")" && pwd)"; SRC="$1"; SDB="$2"; W="$(mktemp -d)"; PASS=0; N=0
chk() { N=$((N+1)); if eval "$2"; then PASS=$((PASS+1)); echo "OK  R$N $1"; else echo "RED R$N $1"; fi; }
mkroot() { rm -rf "$W/root"; mkdir -p "$W/root/finance/spine/readings" "$W/root/shared" "$W/root/deploy"
  \cp -p "$SRC"/*.py "$W/root/finance/" 2>/dev/null; \cp -p "$SRC"/spine/*.py "$SRC"/spine/*.json "$W/root/finance/spine/" 2>/dev/null
  rm -f "$W/root/finance/rename_auto.py"; \cp -p "$SDB" "$W/root/finance/finance.db"; echo x > "$W/root/finance/spine/spine.db"
  printf '0 1 * * * true # OTHER\n' > "$W/cron"; }
cat > "$W/fcron" <<E
#!/bin/bash
if [ "\$1" = -l ]; then cat "$W/cron"; else cat > "$W/cron"; fi
E
cat > "$W/walk" <<'E'
#!/bin/bash
for a in "$@"; do [ "$a" = --control ] && { echo "CONTROL: ghost / double rows 8 went red as they must"; exit 0; }; done
echo "CHANGE join:  A -> B"; echo "S1086 walk 18/18"
E
cat > "$W/live" <<E
#!/bin/bash
case "\$1" in join) echo "S1086 rename_auto 03-Dec 08:00 IST: run · joined 3 ids [1, 2, 3]";; rebuild) exit 0;;
  doctor) [ -e "$W/ghost" ] && echo '2026-12-03 08:00 S1085 doctor: run 9 . red 2 . amber 0 . {"GHOST_ROW": 2}' || echo '2026-12-03 08:00 S1085 doctor: run 9 . red 11 . amber 0 . {"FALSE_CARRY": 11}';; esac
E
printf '#!/bin/bash\necho 200\n' > "$W/hz"; printf '#!/bin/bash\necho 302\n' > "$W/door"; printf '#!/bin/bash\ntrue\n' > "$W/true"
chmod +x "$W"/fcron "$W"/walk "$W"/live "$W"/hz "$W"/door "$W"/true
run() { (ROOT="$W/root" LOCK="$W/lock" CRONTAB="$W/fcron" SYSTEMCTL="$W/true" HEALTH_CMD="$W/hz" DOOR_CMD="$W/door" LOG_CMD="$W/true" WALK_CMD="$W/walk" \
  LIVE_CMD="$W/live" NAP=0 TMPW="$W" VPY="${VPY:-python3}" "$@" bash "$K/install_S1086_ONE_ITEM_LIST.sh" 2>&1); }
at_to() { for f in rename_auto.py stock_record.py item_ledger.py data_doctor.py; do [ "$(md5sum "$W/root/finance/$f" | cut -d' ' -f1)" = "$(md5sum "$K/$f" | cut -d' ' -f1)" ] || return 1; done
  [ "$(md5sum "$W/root/finance/spine/spine_build.py" | cut -d' ' -f1)" = "$(md5sum "$K/spine_build.py" | cut -d' ' -f1)" ]; }
at_from() { [ ! -e "$W/root/finance/rename_auto.py" ] && [ "$(md5sum "$W/root/finance/stock_record.py" | cut -c1-8)" = eecd6dbb ] && [ "$(md5sum "$W/root/finance/item_ledger.py" | cut -c1-8)" = 4a485ccd ] \
  && [ "$(md5sum "$W/root/finance/data_doctor.py" | cut -c1-8)" = 7a1caae8 ] && [ "$(md5sum "$W/root/finance/spine/spine_build.py" | cut -c1-8)" = e981723d ]; }
ncron() { grep -c "S1086_RENAME_AUTO" "$W/cron"; }
mkroot; O=$(run env DRY=1); chk "DRY run: green, nothing written" 'echo "$O" | grep -q "DRY RUN: every gate" && at_from && [ "$(ncron)" = 0 ]'
mkroot; O=$(run env REHEARSE_RED_AT=4); chk "a red at [4/6] puts every file and the crontab back" 'echo "$O" | grep -q "RED after placing" && at_from && [ "$(ncron)" = 0 ] && [ ! -d "$W/lock" ]'
mkroot; O=$(run env REHEARSE_RED_AT=5); chk "a red at [5/6] puts every file and the crontab back" 'echo "$O" | grep -q "RED after placing" && at_from && [ "$(ncron)" = 0 ]'
mkroot; touch "$W/ghost"; O=$(run env); rm -f "$W/ghost"; chk "the nightly check still finding a ghost row puts it all back" 'echo "$O" | grep -q "still finds GHOST_ROW" && at_from && [ "$(ncron)" = 0 ]'
mkroot; echo "# changed" >> "$W/root/finance/item_ledger.py"; O=$(run env); chk "a file changed since the kit was built: STOP, nothing placed" 'echo "$O" | grep -q "changed after this kit was built" && [ ! -e "$W/root/finance/rename_auto.py" ] && [ "$(ncron)" = 0 ]'
mkroot; mkdir "$W/lock"; O=$(run env); rmdir "$W/lock"; chk "another build's lock: nothing installed" 'echo "$O" | grep -q "another build holds the lock" && at_from'
mkroot; O=$(run env); chk "the install: INSTALLED, files at TO, one crontab line" 'echo "$O" | grep -q "S1086_ONE_ITEM_LIST INSTALLED" && at_to && [ "$(ncron)" = 1 ] && [ ! -d "$W/lock" ]'
O=$(run env); chk "a second run: ALREADY INSTALLED" 'echo "$O" | grep -q "ALREADY INSTALLED"'
O=$(ROOT="$W/root" CRONTAB="$W/fcron" SYSTEMCTL="$W/true" VPY="${VPY:-python3}" bash "$K/undo_s1086.sh" 2>&1)
chk "the undo: files back, rename_auto gone, no crontab line" 'echo "$O" | grep -q "S1086 UNDONE" && at_from && [ "$(ncron)" = 0 ] && grep -q OTHER "$W/cron"'
rm -rf "$W"
echo "S1086 rehearsal $PASS/$N"
