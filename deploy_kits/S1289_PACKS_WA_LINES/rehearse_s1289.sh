#!/bin/bash
# rehearse_s1289.sh -- S1289_PACKS_WA_LINES: the installer rehearsed on a MADE-UP root (no clinic file, no service, no crontab touched).
# usage: rehearse_s1289.sh <kit dir> <live packs.py> <live packs.html> <door.py> <scratch>   STAGE=1|2|3 a third at a time (0 = all)
set -u
KIT="$1"; PPY="$2"; PHT="$3"; DOOR="$4"; S="$5"; STAGE="${STAGE:-0}"
if [ "$STAGE" = 0 ] || [ "$STAGE" = 1 ]; then
rm -rf "$S"; mkdir -p "$S/root/finance/_off" "$S/root/deploy" "$S/bin" "$S/tmp"
\cp -p "$PPY" "$PHT" "$DOOR" "$S/root/finance/"
python3 - "$S/root/finance/finance.db" <<'EOF'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1])
c.executescript("""CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);
INSERT INTO setting (key, value, note) VALUES ('supplier_msg.local_kinds', 'renewal,tax,licence', 'kept note');""")
c.commit(); c.close()
EOF
cat > "$S/bin/systemctl" <<EOF
#!/bin/bash
echo "systemctl \$*" >> "$S/systemctl.log"; exit 0
EOF
cat > "$S/bin/crontab" <<EOF
#!/bin/bash
F="$S/crontab.txt"; [ -f "\$F" ] || printf '0 10 * * * echo gst # S1103_GST_REMIND\n' > "\$F"
if [ "\$1" = "-l" ]; then cat "\$F"; else cat "\$1" > "\$F"; fi
EOF
printf '#!/bin/bash\necho 200\n' > "$S/bin/health"; printf '#!/bin/bash\necho 302\n' > "$S/bin/doorcmd"; printf '#!/bin/bash\ntrue\n' > "$S/bin/logcmd"
chmod +x "$S/bin/"*
fi
export ROOT="$S/root" LOCK="$S/root/deploy/.lock" SYSTEMCTL="$S/bin/systemctl" CRONTAB="$S/bin/crontab" HEALTH_CMD="$S/bin/health" DOOR_CMD="$S/bin/doorcmd" LOG_CMD="$S/bin/logcmd" \
       SPY="$(command -v python3)" TMPROOT="$S/tmp" NAP=0 PY_TIMEOUT=900
INST="$KIT/install_S1289_PACKS_WA_LINES.sh"
m8() { md5sum "$1" 2>/dev/null | cut -c1-8; }
state() { echo "   state: py $(m8 "$ROOT/finance/packs.py") html $(m8 "$ROOT/finance/packs.html") cron $(grep -c S1289_PACK_WA "$S/crontab.txt" 2>/dev/null | head -1)"
  python3 -B "$KIT/data_s1289.py" --check "$ROOT/finance/finance.db" | sed 's/^/   db: /'
  python3 -c "import sqlite3,sys;print('   note kept:', sqlite3.connect(sys.argv[1]).execute(\"SELECT note FROM setting WHERE key='supplier_msg.local_kinds'\").fetchone())" "$ROOT/finance/finance.db"; }
run() { echo "== $1"; shift; "$@" 2>&1 | sed 's/^/   /' | tail -${TAILN:-6}; echo "   exit ${PIPESTATUS[0]}"; state; }
if [ "$STAGE" = 0 ] || [ "$STAGE" = 1 ]; then
TAILN=3 run "dry" env DRY=1 bash "$INST"
run "install" bash "$INST"
TAILN=2 run "again (ALREADY)" bash "$INST"
TAILN=6 run "undo" bash "$INST" --undo
fi
if [ "$STAGE" = 0 ] || [ "$STAGE" = 2 ]; then
TAILN=3 run "install again" bash "$INST"
TAILN=2 run "undo again" bash "$INST" --undo
TAILN=2 run "undo when not installed" bash "$INST" --undo
TAILN=8 run "red at [6/7] (forced)" env FORCE_RED_AT=6 bash "$INST"
fi
if [ "$STAGE" = 0 ] || [ "$STAGE" = 3 ]; then
TAILN=8 run "red at [5/7] (forced)" env FORCE_RED_AT=5 bash "$INST"
cp "$ROOT/finance/packs.py" "$S/p.keep"; echo "# drift" >> "$ROOT/finance/packs.py"
TAILN=1 run "drift (packs.py changed after the kit was built)" bash "$INST"
cp "$S/p.keep" "$ROOT/finance/packs.py"
mkdir -p "$S/wrong"; cp -rp "$KIT/." "$S/wrong/"; echo "x" >> "$S/wrong/README.md"
TAILN=1 run "a corrupt kit folder (SUMS)" bash "$S/wrong/install_S1289_PACKS_WA_LINES.sh"
TAILN=2 run "install (final)" bash "$INST"
fi
echo "== systemctl calls: $(wc -l < "$S/systemctl.log" 2>/dev/null) . crontab now: $(sed 's/^/ | /' "$S/crontab.txt" | cut -c1-90 | tr '\n' ' ')"
