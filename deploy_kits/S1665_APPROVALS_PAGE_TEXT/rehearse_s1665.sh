#!/bin/bash
# rehearse_s1665.sh -- the installer on a MADE-UP root (a stand-in finance_app.py that carries the anchor, the real once_save.py beside it,
# a made-up finance_ui page, systemctl/health/journal stand-ins). Nothing live. Run: bash rehearse_s1665.sh [python3]   Last line: RESULT rehearse_s1665 n/m.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; PY="${1:-python3}"; ONCE_SRC="${ONCE_SRC:-/root/finance/once_save.py}"
R="$(mktemp -d /tmp/r1665.XXXXXX)"; n=0; m=0
ok() { m=$((m+1)); if [ "$1" = 0 ]; then n=$((n+1)); echo "PASS $2"; else echo "FAIL $2 -- $3"; fi; }
mk() { rm -rf "$R/fd"; mkdir -p "$R/fd/finance_ui" "$R/lock"
  cat > "$R/fd/finance_app.py" <<'PY'
import os
from flask import Flask, send_file
app = Flask("standin"); UI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "finance_ui")
@app.route("/finance/approvals")
def page_approvals():
    return send_file(os.path.join(UI_DIR, "finance_approvals.html"))
PY
  cp "$ONCE_SRC" "$R/fd/once_save.py"; echo '<html><body><script>fetch("/finance/sanjeevni/api/day-entry")</script></body></html>' > "$R/fd/finance_ui/finance_approvals.html"
  FROM="$(md5sum "$R/fd/finance_app.py" | cut -c1-8)"; }
cat > "$R/health" <<'SH'
#!/bin/bash
[ -f "$HEALTH_FILE" ] && cat "$HEALTH_FILE" || echo 200
SH
cat > "$R/log" <<'SH'
#!/bin/bash
[ -f "$LOG_FILE" ] && cat "$LOG_FILE" || true
SH
chmod +x "$R/health" "$R/log"
run() { FD="$R/fd" SPY="$PY" LOCK="$R/lock/.l" SYSTEMCTL=true HEALTH_CMD="$R/health" LOG_CMD="$R/log" HEALTH_FILE="$R/h" LOG_FILE="$R/l" NAP=0 TMPROOT="$R" FROM="$FROM" bash "$KDIR/install_S1665_APPROVALS_PAGE_TEXT.sh" "$@" 2>&1; }
m8() { md5sum "$1" | cut -c1-8; }
mk; o="$(DRY=1 run)"; ok $? "dry: nothing changed" "$o"; [ "$(m8 "$R/fd/finance_app.py")" = "$FROM" ]; ok $? "dry: the file untouched" ""
o="$(run)"; ok $? "install" "$o"; "$PY" -B "$KDIR/patch_s1665.py" --check "$R/fd/finance_app.py"; ok $? "install: the file carries the change" ""
[ "$(m8 "$R/fd/finance_app.py.bak_S1665_$FROM")" = "$FROM" ]; ok $? "install: the backup is the old file" ""
o="$(run)"; echo "$o" | grep -q ALREADY; ok $? "again: ALREADY, nothing to do" "$o"
o="$(run --undo)"; ok $? "undo" "$o"; [ "$(m8 "$R/fd/finance_app.py")" = "$FROM" ]; ok $? "undo: the old file back" ""
o="$(run --undo)"; echo "$o" | grep -q "not installed"; ok $? "undo twice: nothing to undo" "$o"
o="$(FORCE_RED_AT=4 run)"; r=$?; [ $r != 0 ] && [ "$(m8 "$R/fd/finance_app.py")" = "$FROM" ]; ok $? "red at 4: put back" "$o"
o="$(FORCE_RED_AT=5 run)"; r=$?; [ $r != 0 ] && [ "$(m8 "$R/fd/finance_app.py")" = "$FROM" ]; ok $? "red at 5: put back" "$o"
o="$(FORCE_KILL_AT=4 run)"; [ "$(m8 "$R/fd/finance_app.py")" = "$FROM" ]; ok $? "killed at 4: put back by the exit trap" "$o"
echo 503 > "$R/h"; o="$(run)"; r=$?; [ $r != 0 ] && [ "$(m8 "$R/fd/finance_app.py")" = "$FROM" ]; ok $? "health 503 after the restart: put back" "$o"; rm -f "$R/h"
printf 'x\nTraceback (most recent call last):\n' > "$R/l"; o="$(run)"; r=$?; [ $r != 0 ] && [ "$(m8 "$R/fd/finance_app.py")" = "$FROM" ]; ok $? "a Traceback in the log: put back" "$o"; rm -f "$R/l"
mk; echo "# drifted" >> "$R/fd/finance_app.py"; o="$(FROM=deadbeef run)"; r=$?; echo "$o" | grep -q "changed after this kit"; ok $? "drift: refused, nothing changed" "$o"
mk; sed -i 's/finance_approvals.html/finance_approvals2.html/' "$R/fd/finance_app.py"; FROM="$(m8 "$R/fd/finance_app.py")"; o="$(run)"; r=$?; [ $r != 0 ] && echo "$o" | grep -q "anchor"; ok $? "no anchor in the file: refused" "$o"
mk; cp -r "$KDIR" "$R/kit"; echo "# x" >> "$R/kit/walk_s1665.py"; o="$(FD="$R/fd" SPY="$PY" LOCK="$R/lock/.l" SYSTEMCTL=true HEALTH_CMD="$R/health" LOG_CMD="$R/log" NAP=0 TMPROOT="$R" FROM="$FROM" bash "$R/kit/install_S1665_APPROVALS_PAGE_TEXT.sh" 2>&1)"; echo "$o" | grep -q "SUMS.md5 gate"; ok $? "corrupt kit: SUMS gate stops it" "$o"
mk; rm "$R/fd/once_save.py"; o="$(run)"; echo "$o" | grep -q "once_save.py is not there"; ok $? "no once_save.py: refused" "$o"
[ -d "$R/lock/.l" ]; ok $(( ! $? )) "no lock left behind" ""
rm -rf "$R"; echo "RESULT rehearse_s1665 $n/$m"; [ "$n" = "$m" ]
