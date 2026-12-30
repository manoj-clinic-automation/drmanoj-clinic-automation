#!/bin/bash
# undo_s1747.sh -- S1747_LEAVING_OR_STAYING back out: six files from their backups, stay_ask.py moved aside, both services restarted. The table `stay` in phone_desk.db stays, read by nothing then.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in portal/phone_desk.py:41aaaa46 portal/phone_alert.py:c247441d portal/phone_rec.py:465788dd portal/presence.py:6bc7138c finance/cover.py:4e4a1344 finance/reception_home.py:4fb44387; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1747_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
[ -e "$ROOT/portal/stay_ask.py" ] && mv -f "$ROOT/portal/stay_ask.py" "$ROOT/portal/stay_ask.py.undone_S1747" && echo "portal/stay_ask.py moved aside"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && $SYSTEMCTL restart clinic-portal && echo "clinic-finance and clinic-portal restarted"; }
