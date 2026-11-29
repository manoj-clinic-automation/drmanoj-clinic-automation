#!/bin/bash
# rehearse_s996.sh -- the device VM only: the installer on a made-up /root (real walks; the live check replaced by the
# real-engine made-up month, realshape_s996). Usage: bash rehearse_s996.sh BUNDLE_ROOT
set -u
K="$(cd "$(dirname "$0")" && pwd)"; BR="$(cd "$1" && pwd)"; W="$(mktemp -d /tmp/r996.XXXXXX)"; PASS=0; N=0
ok() { N=$((N+1)); if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else echo "FAIL $2"; fi; }
mk() { rm -rf "$W/root"; mkdir -p "$W/root/staff_register" "$W/root/staff_ledger" "$W/root/wa/venv/bin" "$W/deploy/_off"
  \cp -p "$K/from/staff_register/staff_register.py" "$W/root/staff_register/"; \cp -p "$BR/staff_register/salary_policy.py" "$W/root/staff_register/"
  \cp -p "$K/from/staff_ledger.py" "$W/root/"; echo '{}' > "$W/root/staff_ledger/ledger.jsonl"; ln -sf "$(command -v python3)" "$W/root/wa/venv/bin/python3"; }
cat > "$W/h.sh" <<'EOF'
#!/bin/bash
case "$2" in /register/salary/advances) [ -f "$ROOTX/staff_register/advance_view.py" ] && echo 302 || echo 404;; *) echo 200;; esac
EOF
cat > "$W/w.sh" <<EOF
#!/bin/bash
case "\$1" in
 walk) TZ=Asia/Kolkata python3 -B "$K/walk_s996.py" "$K/to" | tail -1;;
 old)  mkdir -p "$W/lv/staff_register"; cp "$K/from/staff_register/staff_register.py" "$W/lv/staff_register/"; cp "$K/from/staff_ledger.py" "$W/lv/"
       TZ=Asia/Kolkata python3 -B "$K/walk_s996.py" "$W/lv" | tail -1;;
 sr)   echo 1;;
 sl)   echo "SELFTEST PASSED -- the rehearsal (the real selftests ran in the build)";;
 live) TZ=Asia/Kolkata python3 -B "$K/realshape_s996.py" "$BR" "$K/to/staff_register" "$K/to/staff_ledger.py" | tail -1 | sed 's/REALSHAPE/LIVE/';;
esac
EOF
chmod +x "$W/h.sh" "$W/w.sh"
run() { (cd "$K" && ROOTX="$W/root" ROOT="$W/root" LOCK="$W/deploy/.lock" OFFSW="$W/deploy/_off/X" SYSTEMCTL=true HEALTH_CMD="$W/h.sh" \
        LOG_CMD=true WALK_CMD="$W/w.sh" NAP=0 "$@" bash "$K/install_S996_STAFF_ADVANCE_VIEW.sh" ${ARG:-} 2>&1); }
st() { echo "$(md5sum "$W/root/staff_register/staff_register.py" | cut -c1-8) $(md5sum "$W/root/staff_ledger.py" | cut -c1-8) $([ -f "$W/root/staff_register/advance_view.py" ] && echo AV || echo noAV)"; }
FROMST="2ddeef43 3a712d08 noAV"; TOST="$(awk '$2=="to/staff_register/staff_register.py"{print substr($1,1,8)}' "$K/TO_PINS.md5") $(awk '$2=="to/staff_ledger.py"{print substr($1,1,8)}' "$K/TO_PINS.md5") AV"
mk; o=$(run env DRY=1); echo "$o" | grep -q "DRY ok" && [ "$(st)" = "$FROMST" ]; ok $? "dry: every gate, nothing changed"
mk; o=$(run env FORCE_RED_AT=4); echo "$o" | grep -q "forced red" && [ "$(st)" = "$FROMST" ] && [ ! -d "$W/deploy/.lock" ]; ok $? "red@4: all put back, lock released"
mk; o=$(run env FORCE_RED_AT=5); echo "$o" | grep -q "forced red" && [ "$(st)" = "$FROMST" ]; ok $? "red@5: all put back"
mk; o=$(run env FORCE_KILL_AT=4); [ "$(st)" = "$FROMST" ] && [ ! -d "$W/deploy/.lock" ]; ok $? "killed at 4: all put back by the exit trap"
mk; o=$(run env); echo "$o" | grep -q "INSTALLED" && [ "$(st)" = "$TOST" ]; ok $? "install: three files at TO"
o=$(run env); echo "$o" | grep -q "ALREADY in place"; ok $? "again: nothing to do"
o=$(ARG=--undo run env); echo "$o" | grep -q "UNDONE" && [ "$(st)" = "$FROMST" ] && [ -f "$W/root/staff_register/advance_view.py.off_S996" ]; ok $? "undo: both back, the view taken out"
o=$(ARG=--undo run env); echo "$o" | grep -q "not installed"; ok $? "undo again: nothing to undo"
rm -f "$W/root/staff_register/advance_view.py.off_S996"; o=$(run env); echo "$o" | grep -q "INSTALLED" && [ "$(st)" = "$TOST" ]; ok $? "reinstall after undo"
mk; echo "# drift" >> "$W/root/staff_ledger.py"; o=$(run env); echo "$o" | grep -q "STOP" && [ "$(md5sum "$W/root/staff_register/staff_register.py" | cut -c1-8)" = "2ddeef43" ]; ok $? "wrong FROM: stopped, nothing placed"
rm -rf "$W"; echo "REHEARSE S996: $PASS/$N"
