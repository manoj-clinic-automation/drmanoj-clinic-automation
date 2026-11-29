#!/bin/bash
# rehearse_s995.sh -- kit S995. The installer on a made-up root (the FROM file, a made-up ledger, python3 with flask):
# dry (the real walks, selftest, live-shape) . red@4 . red@5 . kill@4 . install . again . undo . undo again . reinstall . a wrong FROM.
# Usage: rehearse_s995.sh FROM_STAFF_LEDGER_PY
set -u
K="$(cd "$(dirname "$0")" && pwd)"; SRC="$1"
R="$(mktemp -d /tmp/s995_reh.XXXXXX)"; mkdir -p "$R/staff_ledger" "$R/deploy/_off" "$R/wa/venv/bin"
\cp -p "$SRC" "$R/staff_ledger.py"; ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
printf 'user_id,name,active,base_salary\n1,Alpha,Y,40000\n2,Beta,Y,20000\n' > "$R/staff_master.csv"
python3 -B - "$R" <<'PY'
import sys, os, json, secrets, importlib.util
R = sys.argv[1]; os.environ["LEDGER_DIR"] = R + "/staff_ledger"; os.environ["STAFF_CSV"] = R + "/staff_master.csv"
spec = importlib.util.spec_from_file_location("m", R + "/staff_ledger.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.LEDGER_DIR = os.environ["LEDGER_DIR"]; m.STAFF_CSV = os.environ["STAFF_CSV"]
s = secrets.token_hex(16); u = m.load_users(); u["doc"] = {"pw": m.hash_pw("pw", s), "salt": s, "role": "checker", "staff_link": "", "active": True}; m.save_users(u)
def put(**k):
    b = {"id": secrets.token_hex(6), "ts_entry": "2026-11-01 10:00:00", "maker": "doc", "staff": "Alpha", "category": "ADVANCE_ISSUE",
         "date_from": "2026-08-17", "date_to": "2026-08-17", "days": 0, "amount": 0, "instalment": None, "narration": "", "self_flag": False,
         "direct": True, "status": "APPROVED", "checker": "doc", "ts_decision": "2026-11-01 10:00:00", "contra_of": "", "closed_month": "",
         "interest": False, "against_month": "", "special": False, "schedule": []}
    b.update(k); m.append_ledger(b)
put(category="SALARY_PAID", amount=0, date_from="2026-10", date_to="2026-10", maker="SYSTEM", closed_month="2026-10")
put(amount=15000, instalment=3000, against_month="2026-08", narration="older")
put(amount=9000, instalment=3000, date_from="2026-11-29", date_to="2026-11-29", against_month="2026-11", special=True, narration="ok")
print("seeded", len(m.load_ledger()))
PY
H="$R/h.sh"; printf '#!/bin/bash\necho 200\n' > "$H"; chmod +x "$H"
S="$R/w.sh"; printf '#!/bin/bash\ncase "$1" in old) echo "WALK S995: 2/37, 35 FAIL";; walk) echo "WALK S995: 37/37, 0 FAIL";; self) echo "SELFTEST PASSED";; *) echo "LIVE S995: 5/5, 0 FAIL";; esac\n' > "$S"; chmod +x "$S"
export ROOT="$R" LOCK="$R/deploy/.lock" OFFSW="$R/deploy/_off/DOCTOR_AUTO_OFF" SYSTEMCTL=true HEALTH_CMD="$H" LOG_CMD=true NAP=0
I="$K/install_S995_ADVANCE_REPAY.sh"; P="$R/staff_ledger.py"; ok=0; n=0
t() { n=$((n+1)); if eval "$2"; then ok=$((ok+1)); echo "PASS $1"; else echo "FAIL $1"; echo "$o" | tail -4 | sed "s/^/    | /"; fi; }
m5() { md5sum "$1" | awk '{print $1}'; }
FROM=0086a9525c25044c1c1f6f39bb5b5a93; TO="$(awk '$2=="to/staff_ledger.py"{print $1}' "$K/TO_PINS.md5")"
L0="$(m5 "$R/staff_ledger/ledger.jsonl")"
o="$(DRY=1 bash "$I" 2>&1)"; t "R1 dry (the real walks, selftest, live-shape): green, control red, nothing changed" '[ "$(m5 "$P")" = $FROM ] && echo "$o" | grep -q "DRY ok" && echo "$o" | grep -q "LIVE S995: 5/5, 0 FAIL" && [ "$(m5 "$R/staff_ledger/ledger.jsonl")" = "$L0" ]'
export WALK_CMD="$S"
o="$(FORCE_RED_AT=4 bash "$I" 2>&1)"; t "R2 red at 4: put back, lock and switch released" '[ "$(m5 "$P")" = $FROM ] && echo "$o" | grep -q "back: 0086a952" && [ ! -e "$LOCK" ] && [ ! -e "$OFFSW" ]'
o="$(FORCE_RED_AT=5 bash "$I" 2>&1)"; t "R3 red at 5 (after the restart): put back" '[ "$(m5 "$P")" = $FROM ] && echo "$o" | grep -q "RED" && [ ! -e "$LOCK" ]'
o="$(FORCE_KILL_AT=4 bash "$I" 2>&1)"; t "R4 killed mid-run: put back by the exit trap" '[ "$(m5 "$P")" = $FROM ] && [ ! -e "$LOCK" ]'
o="$(bash "$I" 2>&1)"; t "R5 install: TO in place, backup = FROM, INSTALLED, the ledger untouched" '[ "$(m5 "$P")" = "$TO" ] && [ "$(m5 "$P.bak_S995_0086a952")" = $FROM ] && echo "$o" | grep -q "INSTALLED" && [ ! -e "$LOCK" ] && [ ! -e "$OFFSW" ] && [ "$(m5 "$R/staff_ledger/ledger.jsonl")" = "$L0" ]'
o="$(bash "$I" 2>&1)"; t "R6 again: ALREADY, nothing done" 'echo "$o" | grep -q "ALREADY" && [ "$(m5 "$P")" = "$TO" ]'
o="$(bash "$I" --undo 2>&1)"; t "R7 undo: FROM back" '[ "$(m5 "$P")" = $FROM ] && echo "$o" | grep -q "UNDONE"'
o="$(bash "$I" --undo 2>&1)"; t "R8 undo again: nothing to undo" 'echo "$o" | grep -q "nothing to undo"'
o="$(bash "$I" 2>&1)"; t "R9 reinstall: TO again" '[ "$(m5 "$P")" = "$TO" ] && echo "$o" | grep -q "INSTALLED"'
bash "$I" --undo >/dev/null 2>&1; echo "# changed" >> "$P"
o="$(bash "$I" 2>&1)"; t "R10 a wrong FROM: STOP, nothing installed" 'echo "$o" | grep -q "not 0086a952" && [ "$(tail -1 "$P")" = "# changed" ]'
rm -rf "$R"; echo "REHEARSE S995: $ok/$n"; [ "$ok" = "$n" ]
