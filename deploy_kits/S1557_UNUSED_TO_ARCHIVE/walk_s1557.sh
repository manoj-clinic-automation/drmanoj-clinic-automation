#!/bin/bash
# walk_s1557.sh -- S1557 on the 23-Dec bundle's whole tree. Run outside the repository.
set -u; K="$1"; B="$2"; W="$(mktemp -d /tmp/w1557.XXXXXX)"; pass=0; fail=0
ok() { if [ "$1" = 0 ]; then pass=$((pass+1)); echo "  ok  $2"; else fail=$((fail+1)); echo "  RED $2"; fi; }
fresh() { rm -rf "$W/t"; mkdir -p "$W/t/deploy" "$W/t/plan"; cp -a "$B/root" "$W/t/root"; cp -a "$B/etc" "$W/t/etc"; mkdir -p "$W/t/etc/cron.d" "$W/t/ulb"; cp -a "$B/usr/local/bin/." "$W/t/ulb/" 2>/dev/null; cp "$B/crontab.txt" "$W/t/cron"; }
run() { ROOT="$W/t/root" ETC="$W/t/etc" ULB="$W/t/ulb" LOCK="$W/t/deploy/.lock" TMPROOT="$W" CRON_CMD="cat $W/t/cron" PS_CMD="echo bash" \
  HEALTH_CMD="echo 200" PLAN_CMD="echo plan p11 done" bash "$K/install_S1557_UNUSED_TO_ARCHIVE.sh" "$@" 2>&1; }
cnt_live() { n=0; while read -r h p; do [ -f "$W/t/root${p#/root}" ] && n=$((n+1)); done < "$K/MOVE_LIST.md5"; echo $n; }
cnt_arc() { n=0; while read -r h p; do f="$W/t/root/_archive/S1557${p#/root}"; [ -f "$f" ] && [ "$(md5sum "$f"|cut -c1-32)" = "$h" ] && n=$((n+1)); done < "$K/MOVE_LIST.md5"; echo $n; }
fresh; o="$(run)"; echo "$o" | tail -3 | sed 's/^/     /'; echo "$o" | grep -q "INSTALLED" ; ok $? "install on the live tree"
[ "$(cnt_live)" = 0 ] && [ "$(cnt_arc)" = 35 ]; ok $? "35 gone from their places, 35 whole in the archive"
for k in RUN_AT_TIME.py NEGATIVE_CONTROL.py portal/portal_setup.py portal/ring_setup.py portal/ring_agents_build.py staff_ledger.py finance/finance_app.py assetapp/asset_register_BACKUP_S158_pre_sso.py finance/spine/selftest_spine.py; do [ -f "$W/t/root/$k" ] || { ok 1 "kept $k"; continue; }; done; ok 0 "kept: the 5 tools, the live ledger, finance_app, the Scan App's and Sanjeevni's"
[ -f "$W/t/root/_archive/S1557/MOVED_S1557.md5" ]; ok $? "the archive carries its list"
run | grep -q "ALREADY in place"; ok $? "again: ALREADY"
o="$(run --undo)"; echo "$o" | grep -q UNDONE && [ "$(cnt_live)" = 35 ]; ok $? "undo: 35 back"
run --undo | grep -q "nothing to undo"; ok $? "undo again: nothing"
run | grep -q INSTALLED; ok $? "re-install after undo"
# controls that must go red (nothing moved)
fresh; echo "*/5 * * * * /root/wa/venv/bin/python3 /root/wa/waba_diag.py" >> "$W/t/cron"; o="$(run)"; echo "$o" | grep -q "\[3/5\] something" && [ "$(cnt_live)" = 35 ]; ok $? "control: a cron line naming one -> stop, nothing moved"
fresh; echo "import clinic_upi_report" >> "$W/t/root/finance/day_check.py"; run | grep -q "\[3/5\] something" && [ "$(cnt_live)" = 35 ]; ok $? "control: a live script importing one -> stop"
fresh; echo "x = '/root/wa/staff_ledger.py'" >> "$W/t/root/finance/day_check.py"; run | grep -q "\[3/5\] something" && [ "$(cnt_live)" = 35 ]; ok $? "control: a path to the stray ledger -> stop"
fresh; mkdir -p "$W/t/etc/systemd/system"; printf '[Service]\nExecStart=/usr/bin/python3 /root/prune_backups.py\n' > "$W/t/etc/systemd/system/x.service"; run | grep -q "\[3/5\] something"; ok $? "control: a service naming one -> stop"
fresh; ( cd "$W/t"; ROOT="$W/t/root" ETC="$W/t/etc" ULB="$W/t/ulb" LOCK="$W/t/deploy/.lock" TMPROOT="$W" CRON_CMD="cat $W/t/cron" PS_CMD="echo python3 /root/wa/peek_media.py" HEALTH_CMD="echo 200" PLAN_CMD="echo p" bash "$K/install_S1557_UNUSED_TO_ARCHIVE.sh" ) | grep -q "\[3/5\] something"; ok $? "control: one running -> stop"
fresh; echo "# edited" >> "$W/t/root/wa/peek_media.py"; run | grep -q "\[2/5\] wa/peek_media.py is"; ok $? "control: a changed file -> stop"
fresh; mkdir -p "$W/t/root/_archive/S1557/wa"; mv "$W/t/root/wa/peek_media.py" "$W/t/root/_archive/S1557/wa/"; run | grep -q "a half run"; ok $? "control: a half run -> stop"
fresh; o="$(FORCE_RED_AT=4 run)"; echo "$o" | grep -q "forced red" && [ "$(cnt_live)" = 35 ]; ok $? "forced red at [4/5]: all back"
fresh; o="$(FORCE_RED_AT=5 run)"; echo "$o" | grep -q "forced red" && [ "$(cnt_live)" = 35 ]; ok $? "forced red at [5/5]: all back"
fresh; o="$(HEALTH_CMD="echo 502" ROOT="$W/t/root" ETC="$W/t/etc" ULB="$W/t/ulb" LOCK="$W/t/deploy/.lock" TMPROOT="$W" CRON_CMD="cat $W/t/cron" PS_CMD="echo bash" PLAN_CMD="echo p" bash "$K/install_S1557_UNUSED_TO_ARCHIVE.sh")"; echo "$o" | grep -q "RED (\[5/5\] health" && [ "$(cnt_live)" = 35 ]; ok $? "health red: all back"
fresh; cp -a "$K" "$W/kk"; echo x >> "$W/kk/MOVE_LIST.md5"; ( K2="$W/kk"; ROOT="$W/t/root" LOCK="$W/t/deploy/.lock" TMPROOT="$W" bash "$K2/install_S1557_UNUSED_TO_ARCHIVE.sh" ) | grep -q "\[1/5\] SUMS"; ok $? "control: a corrupt kit -> stop"
fresh; mkdir -p "$W/t/root/_retired/S243/finance"; echo "import finance_identity" > "$W/t/root/_retired/S243/finance/x.py"; echo "# patch_portal_vaapsi_tile" > "$W/t/root/portal/patch_portal_users_entry_s222.py"; echo "import anomaly_baseline" > "$W/t/root/portal/portal_BACKUP_S999.py"; o="$(run)"; echo "$o" | grep -q "INSTALLED" && echo "$o" | grep -q "2 mention(s)"; ok $? "the box's screen of 06:54: _retired, an old patcher, a backup copy -> not users, installs"
fresh; echo "import finance_identity" > "$W/t/root/finance/patch_live.py"; run | grep -q "\[3/5\] something"; ok $? "control: a live file named patch_ without a session mark -> still stops"
fresh; DRY=1 run | grep -q "DRY ok" && [ "$(cnt_live)" = 35 ]; ok $? "DRY: nothing moved"
[ -z "$(ls -A "$W/t/deploy")" ]; ok $? "the lock released"
rm -rf "$W"; echo "WALK $pass green, $fail red"; [ $fail = 0 ]
