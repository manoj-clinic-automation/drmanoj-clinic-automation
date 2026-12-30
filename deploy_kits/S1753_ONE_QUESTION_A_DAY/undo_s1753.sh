#!/bin/bash
# undo_s1753.sh -- S1753_ONE_QUESTION_A_DAY back out: both files as S1747 left them, clinic-portal restarted. Nothing else was written.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in portal/stay_ask.py:7546003b portal/phone_rec.py:746409d1; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1753_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-portal && echo "clinic-portal restarted"; }
