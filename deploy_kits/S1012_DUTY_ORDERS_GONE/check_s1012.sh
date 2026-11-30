#!/bin/bash
# check_s1012.sh -- S1012_DUTY_ORDERS_GONE (F-1686). READ-ONLY. YOU NEED NOT RUN THIS: the change is one file of the repository
# (claude_code_briefs/DUTY_MAP.json v25 -> v26) and the server takes it at its own half-hourly pull (S822). This only says, on the
# server, whether the live map is v26 and whether the two duties equal the order page's own truth on a COPY of today's database.
#   bash /root/deploy/repo/deploy_kits/S1012_DUTY_ORDERS_GONE/check_s1012.sh
set -u
K="$(cd "$(dirname "$0")" && pwd)"; MAP="${MAP:-/root/deploy/repo/claude_code_briefs/DUTY_MAP.json}"; FD="${FD:-/root/finance}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; DB="${DB:-$FD/finance.db}"
TO="$(awk '$2=="DUTY_MAP_v26.json"{print $1}' "$K/TO_PINS.md5")"; FROM="$(awk '$2=="DUTY_MAP_v25.json"{print $1}' "$K/TO_PINS.md5")"
h="$(md5sum "$MAP" | awk '{print $1}')"
if [ "$h" = "$TO" ]; then echo "   the live duty map is v26 (S1012)"; elif [ "$h" = "$FROM" ]; then echo "   the live duty map is still v25 (the pull has not run yet)"; else echo "   the live duty map is ${h:0:8} (neither v25 nor v26 -- a later change)"; fi
SCR="$(mktemp -d /tmp/s1012chk.XXXXXX)"; trap 'rm -rf "$SCR"' EXIT
"$VPY" -c 'import sqlite3,sys
s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$DB" "$SCR/copy.db" || { echo "   could not copy the database"; exit 1; }
mkdir -p "$SCR/fin" && \cp -p "$FD"/*.py "$SCR/fin/"
(cd "$SCR" && TZ=Asia/Kolkata PYTHONDONTWRITEBYTECODE=1 "$VPY" -B "$K/walk_s1012.py" "$SCR/fin" "$SCR/copy.db" "$MAP" "$SCR/fin" 2>&1 | tail -8)
