#!/bin/bash
# rehearse_s1495.sh -- the installer on a MADE-UP root (never /root), three made-up months of punches, one of them locked.
#   PYB=<python 3.9 with flask> bash rehearse_s1495.sh <the unpacked code bundle's root/> <scratch dir> [<dir with the pending S1486 homes>]
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; T="$1"; R="$2/r"; ALT="${3:-}"; rm -rf "${R:?}"; mkdir -p "$R/root/deploy" "$R/root/finance"
cp -r "$T/staff_register" "$R/root/"; rm -f "$R/root/staff_register/"{*.db,secret_key,loan_pages.json}; cp "$T"/att_month_report.py "$T"/att_core.py "$T"/att_scenario.py "$T"/staff_ledger.py "$R/root/"
for f in reception_home.py shavez_home.py darpan_home.py staff_home.py aaj_kaam.html owner_console.html; do cp "$T/finance/$f" "$R/root/finance/"; done
[ -z "$ALT" ] || cp "$ALT/reception_home.py" "$ALT/shavez_home.py" "$R/root/finance/"
printf '#!/bin/bash\necho "$@" >> "%s/sys.log"\nexit 0\n' "$R" > "$R/fsys"; printf '#!/bin/bash\necho ${HZ:-200}\n' > "$R/fhz"; printf '#!/bin/bash\necho "${SAY:-}"\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/root/deploy/lock" NAP=0 TMPROOT="$R" SPY="$PYB"
export LEDGER_DIR="$ROOT/staff_ledger" STAFF_CSV="$ROOT/staff_master.csv" ATT_DIR="$ROOT" ATT_BASE="$ROOT" SR_PUNCH_CSV="$ROOT/punches.csv" SR_STAFF_MASTER="$ROOT/staff_master.csv" SR_ATT_DIR="$ROOT" CLINIC_PORTAL_DIR="$ROOT/no" NTFY_URL=""
(cd "$ROOT" && PYTHONDONTWRITEBYTECODE=1 "$PYB" -W ignore - <<'P'
import csv, datetime, json, os, sys
R = os.environ["ROOT"]; t = datetime.date.today()
names = ["Asha", "Ravi", "Darpan"]
w = csv.writer(open(R + "/staff_master.csv", "w", newline="")); w.writerow("user_id name department base_salary allowed_offs wd_start wd_end sun_start sun_end active timing_note sunday_group minutes_exempt".split())
[w.writerow([i + 1, n, "X", 12000, 2, "09:00", "20:00", "09:00", "14:00", "Y", "", "", "N"]) for i, n in enumerate(names)]; del w
with open(R + "/punches.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["user_id", "datetime"]); d = t - datetime.timedelta(days=125)
    while d <= t:
        for i in range(3):
            if (d.toordinal() + i) % 11: w.writerow([i + 1, "%s 09:03:00" % d]); w.writerow([i + 1, "%s 20:02:00" % d])
        d += datetime.timedelta(days=1)
open(R + "/att_config.py", "w").write("STAFF_MASTER=%r\nPUNCH_CSV=%r\nGRACE_MIN=10\nEARLY_THRESHOLD_MIN=30\nEXCLUDE_IDS=set()\nFLAG_LATE_ON_SUNDAY=False\n" % (R + "/staff_master.csv", R + "/punches.csv"))
os.makedirs(R + "/staff_ledger"); cur = t.strftime("%Y-%m"); y, m = t.year, t.month; prev = "%04d-%02d" % ((y - 1, 12) if m == 1 else (y, m - 1))
open(R + "/staff_ledger/ledger.jsonl", "w").write(json.dumps({"id": "a1", "ts_entry": prev + "-02 10:00:00", "maker": "manoj", "staff": "Ravi", "category": "ADVANCE_ISSUE", "date_from": prev + "-02", "date_to": prev + "-02", "days": 0, "amount": 4000, "instalment": 2000, "narration": "", "status": "APPROVED", "checker": "manoj", "ts_decision": "x", "contra_of": "", "closed_month": prev, "interest": False, "against_month": prev, "special": False, "schedule": [], "direct": True, "self_flag": False}) + "\n")
sys.path[:0] = [R + "/staff_register", R]; import staff_register as M, salary_policy as P
M.init_db(); c = M.get_db()
for i, n in enumerate(names): c.execute("INSERT INTO staff(staff_id,name,join_date,base_salary,allowed_offs,minutes_exempt,cover_eligible,outstation_eligible,active) VALUES(?,?,?,12000,2,0,0,0,1)", (i + 1, n, "2026-01-01"))
os.environ["ATT_REGISTER_DB"] = M.DB_PATH; res = P.compute(prev)
c.execute("INSERT INTO locked_run(ym,total_payout,report_html,locked_by,locked_ts,status) VALUES(?,?,?,'manoj','2026-12-05 10:00:00','locked')", (prev, round(sum(s["net"] for s in res["staff"])), P.sheets34_html(res, approved=True))); c.commit()
P
) >/dev/null 2>"$R/seed.err" || { tail -3 "$R/seed.err"; exit 1; }
rm -rf "$ROOT/staff_register/__pycache__" "$ROOT/__pycache__"
I="$KDIR/install_S1495_SALARY_MONTH_FLOW.sh"; FN="$ROOT/finance"
F="$ROOT/staff_register/staff_register.py $ROOT/staff_ledger.py $FN/reception_home.py $FN/shavez_home.py $FN/darpan_home.py $FN/staff_home.py $FN/aaj_kaam.html $FN/owner_console.html"
data() { cat "$ROOT/staff_ledger/ledger.jsonl" "$ROOT/staff_register/staff_register.db" | md5sum; }
sig() { { cat $F; ls "$ROOT/staff_register"/{salary_month,no_punch}.py 2>/dev/null | wc -l; } | md5sum | cut -c1-8; }
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; echo "$out" | tail -4; fi; }
S0=$(sig); D0="$(data)"
out=$(DRY=1 bash "$I" 2>&1); echo "$out" | sed 's/^/   | /'; echo "$out" | grep -q "DRY ok" && [ "$(sig)" = "$S0" ]; ok $? "dry: green, nothing written"
for n in 4 5; do out=$(FORCE_RED_AT=$n bash "$I" 2>&1); echo "$out" | grep -q "RED (\[$n/5\]" && [ "$(sig)" = "$S0" ] && [ ! -d "$LOCK" ]; ok $? "a red at [$n/5]: the files back, the two new ones gone, the lock released"; done
out=$(HZ=502 bash "$I" 2>&1); echo "$out" | grep -q "after the restart: register 502" && [ "$(sig)" = "$S0" ]; ok $? "a service that does not answer: put back"
out=$(SAY="no_punch not installed: x" bash "$I" 2>&1); echo "$out" | grep -q "the service log" && [ "$(sig)" = "$S0" ]; ok $? "a module that does not load: put back"
out=$(bash "$I" 2>&1); echo "$out" | sed 's/^/   | /'; echo "$out" | grep -q "INSTALLED" && S1=$(sig) && [ "$S1" != "$S0" ] && [ ! -d "$LOCK" ] && [ "$(stat -c %a "$ROOT/staff_register/staff_register.py")" = 644 ]; ok $? "install: placed, the file modes as they were"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY in place"; ok $? "again: already in place"
out="data"; [ "$(data)" = "$D0" ]; ok $? "the ledger and the register's database were not touched by any of it"
out=$(bash "$I" --undo 2>&1); echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$S0" ] && [ "$(stat -c %a "$ROOT/staff_register/staff_register.py")" = 644 ]; ok $? "undo: the files as before"
out=$(bash "$I" --undo 2>&1); echo "$out" | grep -q "nothing to undo"; ok $? "undo again: nothing to undo"
for f in $F; do cp -p "$f" "$f.keep"; echo "# drift" >> "$f"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed since" && [ ! -d "$LOCK" ]; ok $? "a changed $(basename "$f"): STOP"; mv -f "$f.keep" "$f"; done
