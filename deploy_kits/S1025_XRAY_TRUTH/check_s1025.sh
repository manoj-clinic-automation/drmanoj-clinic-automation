#!/bin/bash
# check_s1025.sh -- S1025_XRAY_TRUTH. READ-ONLY. YOU NEED NOT RUN THIS. It says, on the server: whether the live duty map is v27, whether
# xray_day_state is fresh and what it holds (counts only), and whether the crontab line is there.
#   bash /root/deploy/repo/deploy_kits/S1025_XRAY_TRUTH/check_s1025.sh
set -u
K="$(cd "$(dirname "$0")" && pwd)"; MAP="${MAP:-/root/deploy/repo/claude_code_briefs/DUTY_MAP.json}"; DB="${DB:-/root/finance/finance.db}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; CRONTAB="${CRONTAB:-crontab}"
h="$(md5sum "$MAP" | awk '{print $1}')"
if [ "$h" = "$(md5sum "$K/DUTY_MAP_v27.json" | awk '{print $1}')" ]; then echo "   the live duty map is v27 (S1025)"
elif [ "$h" = "$(md5sum "$K/DUTY_MAP_v26.json" | awk '{print $1}')" ]; then echo "   the live duty map is still v26 (the pull has not run yet)"
else echo "   the live duty map is ${h:0:8} (neither v26 nor v27 -- a later change)"; fi
echo "   crontab line # S1025_XRAY_MATCH: $("$CRONTAB" -l 2>/dev/null | grep -c -F '# S1025_XRAY_MATCH')"
(cd /tmp && "$VPY" -B -c 'import sqlite3, sys
c = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True)
if not c.execute("SELECT 1 FROM sqlite_master WHERE name=?", ("xray_day_state",)).fetchone():
    print("   xray_day_state: not there yet (the installer writes it)"); sys.exit(0)
at = c.execute("SELECT MAX(at) FROM xray_day_state").fetchone()[0]
age = c.execute("SELECT CAST((julianday(datetime(?, ?)) - julianday(?)) * 1440 AS INTEGER)", ("now", "localtime", at or "2000-01-01")).fetchone()[0]
n = dict(c.execute("SELECT state, COUNT(*) FROM xray_day_state GROUP BY state").fetchall())
print("   xray_day_state written %s (%s minutes ago; fresh = under 30): %s" % (at, age, " ".join("%s %d" % kv for kv in sorted(n.items()))))' "$DB")
