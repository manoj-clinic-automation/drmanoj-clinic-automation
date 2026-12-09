#!/bin/bash
# undo_s1205.sh -- the server half: lab_door.py back from its S1205 backup (fcd4d5e6); clinic-finance restarted
# (NORESTART=1 skips it). The lab PC half is undone by a signed job that puts C:\ClinicLabAgent\lab_agent.py.prev back
# as lab_agent.py.new and config.json.bak_S1205 back as config.json (the agent's own update road).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_door.py.bak_S1205_fcd4d5e6"; [ -s "$B" ] && \cp -p "$B" "$FIN/lab_door.py" && echo "lab_door.py put back (fcd4d5e6)"
if [ "${NORESTART:-0}" != 1 ]; then "$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"; fi
echo "undo done"
