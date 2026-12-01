#!/bin/bash
# check_s1053.sh -- S1053_DUTY_XRAY_ONLY. READ-ONLY. YOU NEED NOT RUN THIS. It says whether the live duty map on the server is v28.
#   bash /root/deploy/repo/deploy_kits/S1053_DUTY_XRAY_ONLY/check_s1053.sh
K="$(cd "$(dirname "$0")" && pwd)"; MAP="${MAP:-/root/deploy/repo/claude_code_briefs/DUTY_MAP.json}"
h="$(md5sum "$MAP" | awk '{print $1}')"
if [ "$h" = "$(md5sum "$K/DUTY_MAP_v28.json" | awk '{print $1}')" ]; then echo "   the live duty map is v28 (S1053)"
elif [ "$h" = "$(md5sum "$K/DUTY_MAP_v27.json" | awk '{print $1}')" ]; then echo "   the live duty map is still v27 (the pull has not run yet)"
else echo "   the live duty map is ${h:0:8} (neither v27 nor v28 -- a later change)"; fi
