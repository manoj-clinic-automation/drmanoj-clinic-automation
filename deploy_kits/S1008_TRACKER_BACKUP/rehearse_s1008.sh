#!/bin/bash
# rehearse_s1008.sh -- kit S1008: the real installer on a MADE-UP root (never the box). The preflight is stood in for by
# fake_preflight_s1008.py (the real one needs the box's key and Drive); code_bundle.py build is the real one, on the made-up ROOT.
#   bash rehearse_s1008.sh <scratch>      last line: REHEARSAL n/n
set -u
K="$(cd "$(dirname "$0")" && pwd)"; S="${1:?scratch}"; rm -rf "$S"; mkdir -p "$S"
P=0; T=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
CSB_FROM=02485a9ea185a03d352840c860186d33; CB_FROM=b5c955f5ca8bf74d00bf4c41c51abfb2
CSB_TO=$(awk '$2=="clinic_state_backup.py"{print $1}' "$K/TO_PINS.md5"); CB_TO=$(awk '$2=="code_bundle.py"{print $1}' "$K/TO_PINS.md5")
fresh() { R="$S/root_$1"; rm -rf "$R"; mkdir -p "$R/root/state_backup" "$R/root/portal" "$R/root/finance" "$R/root/followup_tracker"/{data,uploads,archive/consultation} "$R/root/deploy"
  \cp -p "$K/from/clinic_state_backup.py" "$K/from/code_bundle.py" "$R/root/state_backup/"
  echo "x = 1" > "$R/root/finance/finance_app.py"; printf 'import json\n\ndef load():\n    return {}\n' > "$R/root/portal/clinic_users.py"
  echo '{"a": 1}' > "$R/root/portal/clinic_users.json"
  echo "a,b" > "$R/root/followup_tracker/data/patient_master.csv"; echo "a,b" > "$R/root/followup_tracker/uploads/s.xlsx"
  echo "{}" > "$R/root/followup_tracker/archive/_pickup_state.json"; echo "a,b" > "$R/root/followup_tracker/archive/consultation/d.csv"; }
inst() { (ROOT="$R" SB="$R/root/state_backup" FTR="$R/root/followup_tracker" APY="$(command -v python3)" LOCK="$R/root/deploy/lock" \
  S1008_ANYTIME="${S1008_ANYTIME:-1}" S1008_CONF="$R/root/state_backup/clinic_state_backup.conf" FAKE_SB="$R/root/state_backup" FAKE_FTR="$R/root/followup_tracker" PF_FAKE="$K/fake_preflight_s1008.py" bash "$KK/install_S1008_TRACKER_BACKUP.sh" "$@" 2>&1); }
chk() { T=$((T+1)); if eval "$2"; then P=$((P+1)); echo "  ok   $1"; else echo "  FAIL $1"; echo "$OUT" | tail -6 | sed 's/^/        /'; fi; }
both() { [ "$(m5 "$R/root/state_backup/clinic_state_backup.py")" = "$1" ] && [ "$(m5 "$R/root/state_backup/code_bundle.py")" = "$2" ]; }
KK="$S/kit"; \cp -rp "$K" "$KK"
fresh a
OUT="$(DRY=1 inst)"; chk "R1 dry run: every gate + the walk green, nothing written" 'echo "$OUT" | grep -q "DRY RUN: every gate" && both $CSB_FROM $CB_FROM'
OUT="$(inst)"; chk "R2 install: INSTALLED, both TO, backups beside, the local bundle carries clinic_users.py and not the json" \
  'echo "$OUT" | grep -q "INSTALLED." && both $CSB_TO $CB_TO && [ -f "$R/root/state_backup/clinic_state_backup.py.bak_S1008_02485a9e" ] && tar -xzOf "$R/root/state_backup/code_nightly.tar.gz" MANIFEST.md5 | grep -q "root/portal/clinic_users.py" && ! tar -xzOf "$R/root/state_backup/code_nightly.tar.gz" MANIFEST.md5 | grep -q clinic_users.json'
chk "R3 the preflight showed the three trees" 'echo "$OUT" | grep -c "tree: followup_tracker/" | grep -q 3'
OUT="$(inst)"; chk "R4 again: already installed, nothing done" 'echo "$OUT" | grep -q "already installed" && both $CSB_TO $CB_TO'
STF="$R/root/state_backup/clinic_state_backup.state.json"
printf '{"md5": "x", "sources": ["/root/followup_tracker/archive", "/root/followup_tracker/data", "/root/followup_tracker/uploads", "/root/wa/console.db"]}' > "$STF"
OUT="$(inst --undo)"; chk "R5 undo: both FROM; the state file's three tracker sources taken out, the other kept, a copy beside" \
  'echo "$OUT" | grep -q "UNDONE.*STATE cleaned 3" && both $CSB_FROM $CB_FROM && python3 -c "import json,sys; s=json.load(open(sys.argv[1]))[\"sources\"]; sys.exit(0 if s==[\"/root/wa/console.db\"] else 1)" "$STF" && ls "$STF".bak_S1008_undo_* >/dev/null 2>&1'
OUT="$(inst)"; chk "R6 reinstall after undo" 'echo "$OUT" | grep -q "INSTALLED." && both $CSB_TO $CB_TO'
fresh b
OUT="$(REHEARSE_RED_AT=4 inst)"; chk "R7 a forced red at [4/6]: both back to FROM, the lock released" 'echo "$OUT" | grep -q "RED" && both $CSB_FROM $CB_FROM && [ ! -d "$R/root/deploy/lock" ]'
OUT="$(REHEARSE_RED_AT=5 inst)"; chk "R8 a forced red at [5/6]: both back to FROM" 'echo "$OUT" | grep -q "RED" && both $CSB_FROM $CB_FROM'
fresh c; echo "# changed" >> "$R/root/state_backup/code_bundle.py"
OUT="$(inst)"; chk "R9 a live file not the FROM: STOP, nothing changed" 'echo "$OUT" | grep -q "changed after this kit was built" && [ "$(m5 "$R/root/state_backup/clinic_state_backup.py")" = $CSB_FROM ]'
fresh d; mkdir -p "$R/root/deploy/lock"
OUT="$(inst)"; chk "R10 the build lock held by another: STOP, nothing changed" 'echo "$OUT" | grep -q "another build holds" && both $CSB_FROM $CB_FROM'
fresh e; rm -rf "$R/root/followup_tracker/uploads"
OUT="$(inst)"; chk "R11 a tracker folder missing: STOP, nothing changed" 'echo "$OUT" | grep -q "is not on the box" && both $CSB_FROM $CB_FROM'
fresh f; printf 'import json\nAPI_KEY = "%s"\n' "Zq8xT2pLm9Rv4KsW7nBy3HcD" > "$R/root/portal/clinic_users.py"
OUT="$(inst)"; chk "R12 a secret literal in clinic_users.py: STOP at [2/6], nothing changed" 'echo "$OUT" | grep -q "secret-shaped literal" && both $CSB_FROM $CB_FROM'
fresh f2; printf 'DEFAULT_PIN = "1234"\n' > "$R/root/portal/clinic_users.py"
OUT="$(inst)"; chk "R16 a short default PIN in clinic_users.py (the content scan would pass it): STOP at [2/6]" 'echo "$OUT" | grep -q "secret-shaped literal" && both $CSB_FROM $CB_FROM'
fresh f3; printf 'H = "%s"\n' "0123456789abcdef0123456789abcdef" > "$R/root/portal/clinic_users.py"
OUT="$(inst)"; chk "R17 a 32-hex literal in clinic_users.py: STOP at [2/6]" 'echo "$OUT" | grep -q "secret-shaped literal" && both $CSB_FROM $CB_FROM'
fresh f4; \cp -p "$K/from/clinic_state_backup.py" "$R/root/state_backup/clinic_state_backup.py.bak_S1008_02485a9e"; echo "# half" > "$R/root/state_backup/code_bundle.py.bak_S1008_b5c955f5"
\cp -p "$K/clinic_state_backup.py" "$R/root/state_backup/clinic_state_backup.py"; \cp -p "$K/code_bundle.py" "$R/root/state_backup/code_bundle.py"
OUT="$(inst --undo)"; chk "R18 undo with a damaged code_bundle backup: the state backup back, code_bundle.py left at TO (never the bad copy), said PARTLY" 'echo "$OUT" | grep -q "is not the old code_bundle.py" && echo "$OUT" | grep -q "PARTLY UNDONE" && both $CSB_FROM $CB_TO'
fresh g; KK="$S/kit_bad"; \cp -rp "$K" "$KK"; echo "# x" >> "$KK/code_bundle.py"
OUT="$(inst)"; chk "R13 a tampered kit: refused at [1/6], nothing changed" 'echo "$OUT" | grep -q "SUMS.md5 gate failed" && both $CSB_FROM $CB_FROM'
KK="$S/kit"; fresh h; \cp -p "$K/clinic_state_backup.py" "$R/root/state_backup/clinic_state_backup.py"
OUT="$(inst)"; chk "R14 half-installed (state backup already TO): completes the other, INSTALLED" 'echo "$OUT" | grep -q "INSTALLED." && both $CSB_TO $CB_TO'
OUT="$(inst --undo)"; chk "R15 undo of the half-installed: code_bundle back, the state backup left at TO (no backup of it to go back to), said PARTLY" 'echo "$OUT" | grep -q "PARTLY UNDONE" && both $CSB_TO $CB_FROM'
fresh u; \cp -p "$K/from/clinic_state_backup.py" "$R/root/state_backup/clinic_state_backup.py.bak_S1008_02485a9e"; \cp -p "$K/clinic_state_backup.py" "$R/root/state_backup/clinic_state_backup.py"
HM="$(TZ=Asia/Kolkata date +%H%M)"; OUT="$(S1008_ANYTIME=0 inst --undo)"
if [ "$HM" -ge 0130 ] && [ "$HM" -lt 0230 ]; then chk "R19 undo in the night window: refused" 'echo "$OUT" | grep -q "after 02:30"'
else chk "R19 undo outside the night window: allowed" 'echo "$OUT" | grep -q "UNDONE"'; fi
echo "REHEARSAL $P/$T"
