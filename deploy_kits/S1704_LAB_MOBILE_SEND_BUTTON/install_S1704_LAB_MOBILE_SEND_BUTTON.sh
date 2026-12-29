#!/bin/bash
# =============================================================================
#  install_S1704_LAB_MOBILE_SEND_BUTTON.sh . NK Pathology, session 810, 29-Dec-2026 -- the lab mobile's WhatsApp macro.
#  Since 25-Dec evening WhatsApp's send button carries another name (its hold-to-schedule feature): the macro's click on exactly
#  'Send' found nothing, every message stayed typed in WhatsApp and was still reported sent. The click now finds the button by a
#  pattern (Send / Send, ... / Send message / भेजें / भेजिए / भेजे -- never 'Send money' or the message itself); the wait before it 6 -> 8 s;
#  the macro is called 'NK WhatsApp v2'.  /root/finance/lab_msg_macro.json a02af6ac -> TO_PINS. Read by the setup page on each download:
#  no restart. The lab mobile takes it by its set-up code (the old macro stops by itself: a new code makes a new key).
#  Proof: walk_s1704 (37 checks; its control, the old file, red).
# =============================================================================
set -u
KIT="S1704_LAB_MOBILE_SEND_BUTTON"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; FPY="${FPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
F="lab_msg_macro.json"; FROM=a02af6ac; TOOK_LOCK=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
trap 'rm -f "$FIN/.$F.s1704"; release_lock; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null' EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { say "!! RED after placing ($1) - putting it back"; bash "$KDIR/undo_s1704.sh" 2>&1 | sed 's/^/   /'; say "   Send a photo of this screen to Claude."; release_lock; exit 1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/4] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/4] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/$F")" = "$(to_of $F)" ] || { say "!! [1/4] the kit's $F is not at its TO pin - nothing installed"; exit 1; }
[ "$(m5 "$FIN/$F")" = "$(to_of $F)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
if [ "${DRY:-0}" = 1 ]; then say "[1/4] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/4] another build holds the lock $LOCK - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/4] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/4] $FIN/$F is $(m5 "$FIN/$F" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/$F")" = "$(m5 "$FIN/$F")" ] || stop "!! [2/4] the kit's was/$F is not the live file - nothing installed"
s0=$(door /finance/api/lab/msg/setup); [ "$s0" = 200 ] || stop "!! [2/4] the set-up page answers $s0 before the install - nothing installed"
say "[2/4] $F at $FROM; the set-up page $s0"
W=$(cd /tmp && PYTHONDONTWRITEBYTECODE=1 "$FPY" -B "$KDIR/walk_s1704.py" "$KDIR/to/$F" "$FIN/$F" 2>&1)
R=$(echo "$W" | grep "^WALK" | tail -1); C=$(echo "$W" | grep "^CONTROL" | tail -1)
[ "$R" = "WALK 37/37" ] || { echo "$W" | grep "^RED" | head -8; stop "!! [3/4] the walk: $R - nothing installed"; }
[ "$C" = "CONTROL red" ] || stop "!! [3/4] the walk's control (the live file) did not go red: $C - it proves nothing, nothing installed"
say "[3/4] the new macro: $R; its control (the live file) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
b="$FIN/$F.bak_S1704_$FROM"; cp -p "$FIN/$F" "$b" && chmod 600 "$b" || stop "!! [4/4] the backup failed - nothing installed"
tmp="$FIN/.$F.s1704"
{ cat "$KDIR/to/$F" > "$tmp" && chmod --reference="$FIN/$F" "$tmp" && chown --reference="$FIN/$F" "$tmp" && mv -f "$tmp" "$FIN/$F"; } || restore "placing $F"
[ "$(m5 "$FIN/$F")" = "$(to_of $F)" ] || restore "the read back of $F"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/4]"
s1=$(door /finance/api/lab/msg/setup); [ "$s1" = 200 ] || restore "the set-up page answers $s1 after placing"
say "[4/4] $F placed (backup .bak_S1704_$FROM), read back; the set-up page $s1; no restart needed"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1704.sh"
