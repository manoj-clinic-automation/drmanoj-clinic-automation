#!/bin/bash
# rehearse_s1280.sh -- S1280_INCOME_TAX_PAGE: the installer rehearsed on a MADE-UP root (no clinic file, no service, no crontab touched).
# usage: rehearse_s1280.sh <kit dir> <live finance_app.py> <live portal dir (portal.py a423c409 + tile_grants v56 + the portal's modules)> <live wa dir> <scratch>
# Stubs: systemctl (logs), crontab (a file), the health and door answers, the service log. The venv python = the system python here.
# Runs: dry . install . again (ALREADY) . undo . install . undo . red at [6/7] . red at [4/7] . drift (a FROM changed) . a wrong kit folder.
# STAGE=1|2|3 runs a third at a time (the device shell's three-minute limit); unset = all at once.
set -u
KIT="$1"; FA="$2"; PDL="$3"; WDL="$4"; S="$5"; STAGE="${STAGE:-0}"
if [ "$STAGE" = 0 ] || [ "$STAGE" = 1 ]; then
rm -rf "$S"; mkdir -p "$S/root/finance/_off" "$S/root/portal" "$S/root/wa" "$S/root/deploy" "$S/bin" "$S/tmp"
\cp -p "$FA" "$S/root/finance/finance_app.py"
\cp -p "$PDL"/*.py "$PDL"/*.html "$PDL"/*.js "$PDL/tile_grants.json" "$S/root/portal/" 2>/dev/null
\cp -p "$WDL"/*.py "$S/root/wa/" 2>/dev/null; mkdir -p "$S/root/wa/casepack"
\cp -p "$KIT/../S1261_RECEPTION_PHONE_LOCAL_DOOR/to/reception_phone_queue.py" "$S/root/finance/" 2>/dev/null || \cp -p "${DOOR:?}" "$S/root/finance/"
printf 'def _conf_url():\n    return ""\n' > "$S/root/finance/reports_watch.py"
python3 - "$S/root/finance/finance.db" <<'EOF'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1])
c.executescript("""CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);
CREATE TABLE supplier_msg ( id INTEGER PRIMARY KEY, month TEXT NOT NULL, vendor_norm TEXT NOT NULL, vendor TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'neft', ref INTEGER, channel TEXT NOT NULL DEFAULT 'whatsapp', to_number TEXT, body TEXT NOT NULL, status TEXT NOT NULL CHECK (status IN ('queued','sent','failed','skipped')), queued_at TEXT NOT NULL, sent_at TEXT, sent_by TEXT, attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT);
CREATE TABLE purchase_audit (id INTEGER PRIMARY KEY, at TEXT, who TEXT, action TEXT, ref TEXT, detail TEXT);
INSERT INTO setting (key, value) VALUES ('supplier_msg.local_kinds', 'renewal,licence');""")
c.commit(); c.close()
EOF
cat > "$S/bin/systemctl" <<EOF
#!/bin/bash
echo "systemctl \$*" >> "$S/systemctl.log"; exit 0
EOF
cat > "$S/bin/crontab" <<EOF
#!/bin/bash
F="$S/crontab.txt"; [ -f "\$F" ] || printf '0 3 * * * echo nightly # OTHER\n' > "\$F"
if [ "\$1" = "-l" ]; then cat "\$F"; else cat "\$1" > "\$F"; fi
EOF
cat > "$S/bin/health" <<'EOF'
#!/bin/bash
echo 200
EOF
cat > "$S/bin/doorcmd" <<'EOF'
#!/bin/bash
echo 302
EOF
cat > "$S/bin/logcmd" <<'EOF'
#!/bin/bash
true
EOF
chmod +x "$S/bin/"*
fi
export ROOT="$S/root" LOCK="$S/root/deploy/.lock" SYSTEMCTL="$S/bin/systemctl" CRONTAB="$S/bin/crontab" HEALTH_CMD="$S/bin/health" DOOR_CMD="$S/bin/doorcmd" LOG_CMD="$S/bin/logcmd" \
       SPY="$(command -v python3)" VPY="$(command -v python3)" TMPROOT="$S/tmp" NAP=0 PY_TIMEOUT=900
INST="$KIT/install_S1280_INCOME_TAX_PAGE.sh"
m8() { md5sum "$1" 2>/dev/null | cut -c1-8; }
state() { echo "   state: fa $(m8 "$ROOT/finance/finance_app.py") it $( [ -f "$ROOT/finance/income_tax.py" ] && m8 "$ROOT/finance/income_tax.py" || echo none ) po $(m8 "$ROOT/portal/portal.py") tg $(m8 "$ROOT/portal/tile_grants.json") cron $(grep -c S1280_TAX_DAILY "$S/crontab.txt" 2>/dev/null | head -1) aside $( [ -f "$ROOT/finance/income_tax.py.set_aside_S1280" ] && echo yes || echo no )"; python3 -B "$KIT/data_s1280.py" --check "$ROOT/finance/finance.db" | sed 's/^/   db: /'; }
run() { echo "== $1"; shift; "$@" 2>&1 | sed 's/^/   /' | tail -${TAILN:-6}; echo "   exit ${PIPESTATUS[0]}"; state; }
if [ "$STAGE" = 0 ] || [ "$STAGE" = 1 ]; then
TAILN=4 run "dry" env DRY=1 bash "$INST"
run "install" bash "$INST"
run "again (ALREADY)" bash "$INST"
TAILN=8 run "undo" bash "$INST" --undo
fi
if [ "$STAGE" = 0 ] || [ "$STAGE" = 2 ]; then
run "install again" bash "$INST"
TAILN=8 run "undo again" bash "$INST" --undo
TAILN=10 run "red at [6/7] (forced)" env FORCE_RED_AT=6 bash "$INST"
fi
if [ "$STAGE" = 0 ] || [ "$STAGE" = 3 ]; then
TAILN=10 run "red at [4/7] (forced)" env FORCE_RED_AT=4 bash "$INST"
cp "$ROOT/finance/finance_app.py" "$S/fa.keep"; echo "# drift" >> "$ROOT/finance/finance_app.py"
TAILN=2 run "drift (finance_app.py changed after the kit was built)" bash "$INST"
cp "$S/fa.keep" "$ROOT/finance/finance_app.py"
mkdir -p "$S/wrong"; cp -rp "$KIT/." "$S/wrong/"; echo "x" >> "$S/wrong/README.md"
TAILN=1 run "a corrupt kit folder (SUMS)" bash "$S/wrong/install_S1280_INCOME_TAX_PAGE.sh"
run "install (final)" bash "$INST"
fi
echo "== systemctl calls: $(wc -l < "$S/systemctl.log") . crontab now: $(cat "$S/crontab.txt" | sed 's/^/ | /' | tr '\n' ' ')"
