#!/bin/sh
# pulse_mark.sh -- kit S1624_JOB_PULSE (the parent, S776, 25-Dec-2026). The run mark every clinic cron line ends with:
#     <the job> ; /root/finance/pulse_mark.sh <key> $?
# writes /root/finance/pulse/<key> = "<end epoch> <exit code> <last good end epoch> <failures in a row>" (one line, replaced whole).
# It never fails, never prints, and changes nothing else; the job before it has already finished. Read by job_marks.py (the doctor's
# check 'jobs'). Off: /root/finance/_off/S1624_PULSE_OFF (no mark is written; the jobs run as ever).
{
  D="${PULSE_DIR:-/root/finance/pulse}"
  [ -e "${PULSE_OFF:-/root/finance/_off/S1624_PULSE_OFF}" ] && exit 0
  k="$1"; rc="${2:-0}"
  case "$k" in ''|.*|*[!A-Za-z0-9._-]*) exit 0;; esac
  case "$rc" in ''|*[!0-9]*) rc=255;; esac
  [ -d "$D" ] || exit 0
  now=$(date +%s); ok=0; n=0
  if [ -r "$D/$k" ]; then read -r _t _r ok n < "$D/$k"; fi
  case "$ok" in ''|*[!0-9]*) ok=0;; esac
  case "$n" in ''|*[!0-9]*) n=0;; esac
  if [ "$rc" = 0 ]; then ok=$now; n=0; else n=$((n + 1)); fi
  printf '%s %s %s %s\n' "$now" "$rc" "$ok" "$n" > "$D/.$k.$$" && mv -f "$D/.$k.$$" "$D/$k"
} >/dev/null 2>&1
exit 0
