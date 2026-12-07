#!/bin/bash
# install_S1145_MORNING_ENTRIES.sh -- S1145 (the parent, S641, 07-Dec-2026; the S638 plan s1, mock-up v6 FINAL, his 'Okay' 19:03 06-Dec).
#   The staff's SUBAH KI ENTRY card (reception's and Shavez's own lines, green only on the real entry or a 'kal kuch nahi hua' tap)
#   and his 7-morning strip. NOT a gate: Aaj ka kaam is untouched in what it shows. assets.db read only.
#   FILES (the parent's): /root/finance/aaj_kaam.py cd232b1c -> TO (one block appended: the mount) . NEW /root/finance/morning_entry.py.
#   DATA: settings morning.on = on, morning.from = today (IST); tables morning_answer + morning_mark made at the first tap / read.
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1145.py remakes the TO from the live bytes; walk_s1145 green on a copy of the live
#   database, RED on the live code (the control)  [4/6] backup, place, read back  [5/6] restart, healthz, the doors, the log
#   [6/6] ON (the two settings). Any red after [4/6] began: the files put back. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1145_MORNING_ENTRIES/install_S1145_MORNING_ENTRIES.sh --undo
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1145kit && \cp -rp /root/deploy/repo/deploy_kits/S1145_MORNING_ENTRIES /tmp/s1145kit && bash /tmp/s1145kit/install_S1145_MORNING_ENTRIES.sh
set -u
KIT="S1145_MORNING_ENTRIES"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
F="aaj_kaam.py"; FROM8="cd232b1c"; N="morning_entry.py"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1145_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
LIVE="$FD/$F"; BAK="$FD/$F.bak_S1145_$FROM8"; NEW="$FD/$N"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
BADRE='/aaj_kaam\.py", line|/morning_entry\.py", line|morning_entry NOT mounted|aaj_kaam NOT mounted'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1145"
  \cp "$2" "$t" && { [ -f "$1" ] && chmod --reference="$1" "$t" && chown --reference="$1" "$t" || chmod --reference="$LIVE" "$t"; } && mv -f "$t" "$1"; }
setting() { (cd "$SCR" && "$APY" -B - "$LIVE_DB" "$1" "$2" <<'EOF'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
c.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, note=excluded.note",
          (sys.argv[2], sys.argv[3], "S1145: the staff's morning entries card (install / undo)"))
c.commit()
print(c.execute("SELECT value FROM setting WHERE key=?", (sys.argv[2],)).fetchone()[0])
EOF
); }
put_back() { local ok=0
  if [ "$(m8 "$LIVE")" != "$FROM8" ]; then
    if [ "$(m8 "$BAK")" = "$FROM8" ] && swap_in "$LIVE" "$BAK" && [ "$(m8 "$LIVE")" = "$FROM8" ]; then say "   $F back: $FROM8"; else say "   !! $F NOT back: $(m8 "$LIVE")"; ok=1; fi; fi
  if [ -f "$NEW" ]; then mv -f "$NEW" "$FD/.$N.off_S1145" && say "   $N taken out (kept as .$N.off_S1145)" || { say "   !! $N NOT taken out"; ok=1; }; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.$F.s1145" "$FD/.$N.s1145"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($2,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { mkdir -p "$1/finance"; \cp -p "$FD"/*.py "$FD"/*.html "$FD"/*.json "$1/finance/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LIVE")"; [ "${h:0:8}" = "$FROM8" ] && [ ! -f "$NEW" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "${h:0:8}" = "$FROM8" ] || [ "$h" = "$(pin "to/$F")" ] || stop "!! --undo: $F ${h:0:8} is not S1145's (a later change?) - not undoing. Tell Claude."
  [ "${h:0:8}" = "$FROM8" ] || [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! --undo: the backup of $F is not its FROM - not undoing. Tell Claude."
  [ ! -f "$NEW" ] || [ "$(m5 "$NEW")" = "$(pin "to/$N")" ] || stop "!! --undo: $N $(m8 "$NEW") is not S1145's (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FIN_PORT" /finance/healthz)"; sleep "${NAP:-3}"
  bad=$(flog | grep -E "$BADRE" | head -1); FINISHED=1
  [ "$h1" = 200 ] && [ -z "$bad" ] || { release; say "!! --undo: the files are back but finance $h1 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  setting morning.on off >/dev/null 2>&1; release
  say "$KIT: UNDONE (finance restarted, healthz $h1, the log clean; morning.on off; its tables kept)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for x in "$F" "$N"; do [ -n "$(pin "to/$x")" ] && [ "$(m5 "to/$x")" = "$(pin "to/$x")" ] || stop "!! [1/6] the kit's $x is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$APY" ] || stop "!! [2/6] $APY is not there - STOP. Tell Claude."
[ -f "$LIVE_DB" ] || stop "!! [2/6] the database is missing - STOP. Tell Claude."
[ "$(m5 "$LIVE")" = "$(pin "to/$F")" ] && [ "$(m5 "$NEW")" = "$(pin "to/$N")" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
h="$(m8 "$LIVE")"; [ "$h" = "$FROM8" ] || stop "!! [2/6] $LIVE is $h, not $FROM8 - it changed after this kit was built: STOP. Tell Claude."
[ -f "$NEW" ] && stop "!! [2/6] $NEW is already there ($(m8 "$NEW")) - not this kit's ground: STOP. Tell Claude."
say "   [2/6] the ground: $F $FROM8 . $N absent"
py "$APY" "$KDIR/make_s1145.py" "$LIVE" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1145.py refused the live file - nothing installed"; }
for x in "$F" "$N"; do [ "$(m5 "$SCR/remade/$x")" = "$(pin "to/$x")" ] || stop "!! [3/6] $x remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new"; lay "$SCR/old"
[ -f "$SCR/old/finance/$F" ] || stop "!! [3/6] could not lay out the walk - nothing installed"
\cp "$KDIR/to/$F" "$KDIR/to/$N" "$SCR/new/finance/"
for x in "$F" "$N"; do (cd "$SCR" && "$APY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/finance/$x") || stop "!! [3/6] $x does not compile - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$APY" "$KDIR/walk_s1145.py" "$SCR/new/finance" "$LIVE_DB")"
  WC="$(py "$APY" "$KDIR/walk_s1145.py" "$SCR/old/finance" "$LIVE_DB" --control)"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1145 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TO remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hz "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
\cp -p "$LIVE" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! [4/6] the backup of $F did not read back - nothing placed"
CHANGED=1
swap_in "$NEW" "$KDIR/to/$N" && [ "$(m5 "$NEW")" = "$(pin "to/$N")" ] || restore "[4/6] $N did not read back"
swap_in "$LIVE" "$KDIR/to/$F" && [ "$(m5 "$LIVE")" = "$(pin "to/$F")" ] || restore "[4/6] $F did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: $F $(m8 "$LIVE") . $N $(m8 "$NEW") (backup kept: $BAK)"
T0="$(date +%s)"; restart || restore "the restart of $FSVC"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/subah /finance/subah/strip /finance/subah/api/card /finance/aaj /finance/aaj/api/list; do
  d=$(door "$FIN_PORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -E "$BADRE" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
flog | grep -q "morning_entry mounted S1145" || restore "the finance log does not say 'morning_entry mounted S1145'"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . the card, his strip and Aaj ka kaam answer (login-gated) . the log clean"
FINISHED=1; CHANGED=0
d0="$(TZ=Asia/Kolkata date +%F)"
s1="$(setting morning.from "$d0")"; s2="$(setting morning.on on)"
release
[ "$s1" = "$d0" ] && [ "$s2" = "on" ] || say "   !! [6/6] the settings did not read back ($s1 / $s2) - the card stays OFF. Tell Claude."
say "   [6/6] ON from $s1: https://followup.dr-manoj.in/finance/subah -- staff cards; your strip https://followup.dr-manoj.in/finance/subah/strip"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1145_MORNING_ENTRIES.sh --undo"
