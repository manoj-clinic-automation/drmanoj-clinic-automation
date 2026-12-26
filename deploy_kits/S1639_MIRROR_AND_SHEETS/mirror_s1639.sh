#!/bin/bash
# mirror_s1639.sh -- part of S1639_MIRROR_AND_SHEETS (the parent, S781). The health mirror's 02:30 line fails with "rclone is not
# installed": the cron job cannot find rclone. This finds it (or puts it back with apt), links it into /usr/bin where cron's PATH looks,
# checks the existing Drive sign-in (the 'healthmirror' remote) WITHOUT printing it, and starts the 02:30 line once in the background.
# Never prints a token, a path inside the sign-in, or any record. No health-systems file is changed.
#   bash mirror_s1639.sh            do it     |   bash mirror_s1639.sh --undo   take away the link it made (apt's rclone stays)
set -u
MADE="${MIRROR_MADE:-/root/finance/pulse/.s1639_rclone_link}"
CONF="${RCLONE_CONF:-/root/.config/rclone/rclone.conf}"
CT="${CRONTAB_CMD:-crontab -l}"
LINK="${RCLONE_LINK:-/usr/bin/rclone}"
APT="${APT_CMD:-apt-get}"; CPATH="${CRON_PATH:-/usr/bin:/bin}"; CANDS="${RCLONE_CANDIDATES:-/usr/local/bin/rclone /snap/bin/rclone /root/bin/rclone /root/.local/bin/rclone /opt/rclone/rclone}"
say() { echo "   mirror: $*"; }
if [ "${1:-}" = "--undo" ]; then
  if [ -f "$MADE" ] && [ -L "$LINK" ]; then rm -f "$LINK" "$MADE"; say "the link $LINK taken away"; else say "nothing of S1639's to take away"; fi; exit 0; fi
found=""
p="$(PATH="$CPATH" command -v rclone 2>/dev/null)"; [ -n "$p" ] && found="$p"
if [ -z "$found" ]; then for c in $CANDS $(ls -d /opt/rclone*/rclone /root/rclone*/rclone 2>/dev/null); do
  [ -x "$c" ] && { found="$c"; break; }; done; fi
if [ -z "$found" ] && [ "${MIRROR_DRY:-0}" = 1 ]; then say "DRY: rclone is not on this box; would install it with $APT"; exit 0; fi
if [ -z "$found" ]; then
  say "rclone is not on this box - putting it back with $APT (the signed Ubuntu package)"
  DEBIAN_FRONTEND=noninteractive timeout 300 $APT install -y rclone >/dev/null 2>&1 || { say "!! $APT could not install rclone - the mirror stays off; tell Claude"; exit 3; }
  found="$(PATH="$CPATH" command -v rclone 2>/dev/null)"; [ -n "$found" ] || { say "!! rclone installed but not found - tell Claude"; exit 3; }
fi
if [ "$found" != "$LINK" ] && [ ! -e "$LINK" ] && [ "${MIRROR_DRY:-0}" = 1 ]; then say "DRY: would link $LINK -> $found"; exit 0; fi
if [ "$found" != "$LINK" ] && [ ! -e "$LINK" ]; then ln -s "$found" "$LINK" && echo "$found" > "$MADE" && say "linked $LINK -> $found (cron's PATH sees it now)"; fi
v="$("$LINK" version 2>/dev/null | head -1)"; say "rclone: ${v:-unknown version} at $found"
if [ ! -f "$CONF" ] || ! grep -q '^\[healthmirror\]' "$CONF" 2>/dev/null; then
  say "!! the Drive sign-in for the mirror (remote 'healthmirror') is not on this box - it needs your one Google sign-in; tell Claude"; exit 4; fi
err="$(timeout 90 "$LINK" lsd healthmirror: --max-depth 1 2>&1 >/dev/null | grep -iE 'error|fail|invalid|unauthor|token' | head -1 | sed -E 's/[A-Za-z0-9_\-]{24,}/#/g' | cut -c1-160)"
if [ -n "$err" ]; then say "!! the Drive sign-in did not answer: $err"; say "   that needs your one Google sign-in; tell Claude"; exit 5; fi
say "the Drive sign-in answers"
line="$($CT 2>/dev/null | grep -E '^[^#].*health_mirror\.py' | head -1)"
[ -n "$line" ] || { say "!! no health_mirror line in the crontab - tell Claude"; exit 6; }
cmd="$(echo "$line" | sed -E 's/^[[:space:]]*([^[:space:]]+[[:space:]]+){5}//; s/[[:space:]]+#[^"]*$//')"
[ "${MIRROR_DRY:-0}" = 1 ] && { say "DRY: would start: ${cmd:0:120}"; exit 0; }
( cd / && setsid nohup /bin/sh -c "$cmd" >/dev/null 2>&1 & )
say "started the 02:30 line once in the background (its own log and run mark; the Doctor card shows the result within 15 minutes)"
exit 0
