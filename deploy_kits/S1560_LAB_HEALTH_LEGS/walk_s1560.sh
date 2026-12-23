#!/bin/bash
# walk_s1560.sh -- S1560 on a made-up /root/finance with the 23-Dec bundle's freshness.py and legs. Run outside the repository.
set -u; K="$1"; B="$2"; W="$(mktemp -d /tmp/w1560.XXXXXX)"; pass=0; fail=0
ok() { if [ "$1" = 0 ]; then pass=$((pass+1)); echo "  ok  $2"; else fail=$((fail+1)); echo "  RED $2"; fi; }
fresh() { rm -rf "$W/t"; mkdir -p "$W/t/fin" "$W/t/lab" "$W/t/deploy"; cp "$B/root/finance/freshness.py" "$B/root/finance/freshness_legs.json" "$W/t/fin/"
  printf 'LEGS_FILE=%s\nSTATE_FILE=%s\nJSON_OUT=%s\nHTML_OUT=%s\nSUMMARY_FILE=%s\n' "$W/t/fin/freshness_legs.json" "$W/t/fin/st.json" "$W/t/fin/freshness.json" "$W/t/fin/f.html" "$W/t/fin/s.log" > "$W/t/fin/freshness.conf"
  printf 'import sys,runpy\nimport importlib.util as u\ns=u.spec_from_file_location("fr","%s");m=u.module_from_spec(s);s.loader.exec_module(m)\nm.CONF_PATH="%s"\nsys.exit(m.main(["x"]+sys.argv[1:]))\n' "$W/t/fin/freshness.py" "$W/t/fin/freshness.conf" > "$W/t/fin/fr_wrap.py"; }
run() { FD="$W/t/fin" SPY="$(command -v python3)" LOCK="$W/t/deploy/.lock" TMPROOT="$W" FRESH="$W/t/fin/fr_wrap.py" PLAN_CMD="echo plan p13 done" bash "$K/install_S1560_LAB_HEALTH_LEGS.sh" "$@" 2>&1; }
F="$W/t/fin/freshness_legs.json"
fresh; o="$(run)"; echo "$o" | tail -2 | sed 's/^/     /'; echo "$o" | grep -q INSTALLED; ok $? "install"
[ "$(md5sum "$F" | cut -c1-8)" = d774446c ]; ok $? "the file is S1560's"
echo "$o" | grep -q "DTH laptop heartbeat NEVER" && echo "$o" | grep -q "lab journey tick NEVER"; ok $? "both legs on the page (NEVER: no files on this made-up root)"
run | grep -q "ALREADY"; ok $? "again: ALREADY"
run --undo | grep -q UNDONE && [ "$(md5sum "$F" | cut -c1-8)" = 1af9d5a5 ]; ok $? "undo: the old file back"
run --undo | grep -q "nothing to undo"; ok $? "undo again: nothing"
fresh; echo " " >> "$F"; run | grep -q "\[2/5\] freshness_legs.json is"; ok $? "control: the live file changed -> stop"
fresh; o="$(FORCE_RED_AT=4 run)"; echo "$o" | grep -q "forced red" && [ "$(md5sum "$F" | cut -c1-8)" = 1af9d5a5 ]; ok $? "forced red at [4/5]: back"
fresh; o="$(FORCE_RED_AT=5 run)"; echo "$o" | grep -q "forced red" && [ "$(md5sum "$F" | cut -c1-8)" = 1af9d5a5 ]; ok $? "forced red at [5/5]: back"
fresh; printf 'raise SystemExit(11)\n' > "$W/t/fin/fr_wrap.py"; o="$(run)"; echo "$o" | grep -q "RED (\[4/5\] freshness.py list" && [ "$(md5sum "$F" | cut -c1-8)" = 1af9d5a5 ]; ok $? "control: the health check cannot read the legs -> back"
fresh; cp -a "$K" "$W/kk"; echo x >> "$W/kk/freshness_legs.json"; ( FD="$W/t/fin" LOCK="$W/t/deploy/.lock" TMPROOT="$W" bash "$W/kk/install_S1560_LAB_HEALTH_LEGS.sh" ) | grep -q "\[1/5\] SUMS"; ok $? "control: a corrupt kit -> stop"
fresh; DRY=1 run | grep -q "DRY ok" && [ "$(md5sum "$F" | cut -c1-8)" = 1af9d5a5 ]; ok $? "DRY: nothing changed"
[ -z "$(ls -A "$W/t/deploy")" ]; ok $? "the lock released"
rm -rf "$W"; echo "WALK $pass green, $fail red"; [ $fail = 0 ]
