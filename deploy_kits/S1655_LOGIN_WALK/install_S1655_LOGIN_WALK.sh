#!/bin/bash
# install_S1655_LOGIN_WALK.sh -- S1655 (the parent, S788, 26-Dec-2026; plan D6b, claude/D6B_PAGES_BY_LOGIN_PLAN.md).
#   NEW /root/portal/login_walk.py + login_walk_config.json (calibration: every finding S3 until the parent reads the first runs) and ONE
#   crontab line at 05:45 (# S1655_LOGIN_WALK, with S1624's run mark). Each night every active login's home and the tiles on it are opened
#   AS that login (a 120 s cookie the box signs itself; GET only), and the owner-only pages are tried as every staff login. The findings
#   reach the Doctor card as the check 'logins' through doctor_core's own reconcile() -- doctor_core.py is NOT changed; no other file is
#   changed; no service restarts.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1655 green with the box's own clinic_sso.py and doctor_core.py; the control (a planted
#   gate hole) red  [4/5] place, the crontab line, read back  [5/5] --probe: the owner's home opened once as him through the web server.
#   DRY=1: [1]-[3].   --undo: bash /root/deploy/repo/deploy_kits/S1655_LOGIN_WALK/install_S1655_LOGIN_WALK.sh --undo
set -u
KIT="S1655_LOGIN_WALK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
PORTAL="${PORTAL:-/root/portal}"; FIN="${FIN:-/root/finance}"; PY="${PY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
CRONTAB="${CRONTAB:-crontab}"; F="$PORTAL/login_walk.py"; C="$PORTAL/login_walk_config.json"; TAG="# S1655_LOGIN_WALK"
LINE="45 5 * * * cd $PORTAL && mkdir -p $FIN/logs && TZ=Asia/Kolkata flock -n /tmp/s1655_walk.lock timeout 1800 $PY -B login_walk.py --run >> $FIN/logs/login_walk.log 2>&1 ; $FIN/pulse_mark.sh login_walk.py \$? $TAG"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1655_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; PUT_C=0
TO="$(awk '$2=="login_walk.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
cron_has() { $CRONTAB -l 2>/dev/null | grep -qF "$TAG"; }
cron_out() { $CRONTAB -l 2>/dev/null | grep -vF "$TAG" > "$SCR/cron.new"; $CRONTAB "$SCR/cron.new"; }
put_back() { local ok=0
  if cron_has; then cron_out; cron_has && { say "   !! the crontab line is still there"; ok=1; }; fi
  rm -f "$F"; [ -e "$F" ] && { say "   !! $F is still there"; ok=1; }
  [ "$PUT_C" = 1 ] && rm -f "$C"
  [ "$ok" = 0 ] && { say "   put back: no login walk, no crontab line"; CHANGED=0; }; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" nice -n 10 "$PY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ -e "$F" ] || cron_has || { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1
  put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (no login walk; the config, the learned list and the last report are kept beside it)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/login_walk.py")" = "$TO" ] || stop "!! [1/5] to/login_walk.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$PY" ] || stop "!! [2/5] $PY is not there - STOP. Tell Claude."
for x in "$PORTAL/clinic_sso.py" "$PORTAL/clinic_users.json" "$PORTAL/portal_config.py" "$FIN/doctor_core.py" "$FIN/pulse_mark.sh"; do
  [ -f "$x" ] || stop "!! [2/5] $x is not there - STOP. Nothing changed. Tell Claude."; done
grep -q "^def reconcile(con, check, items" "$FIN/doctor_core.py" && grep -q "^def mark_check(con, check, ok, note" "$FIN/doctor_core.py" \
  || stop "!! [2/5] doctor_core.py has no reconcile()/mark_check() of the shape this kit uses - nothing changed. Tell Claude."
if [ "$(m5 "$F")" = "$TO" ] && cron_has; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ -e "$F" ] && stop "!! [2/5] $F is there and is not this kit's - nothing changed. Tell Claude."
cron_has && stop "!! [2/5] the crontab already has a $TAG line without the file - nothing changed. Tell Claude."
say "   [2/5] the ground: clinic_sso.py $(m5 "$PORTAL/clinic_sso.py" | cut -c1-8) . doctor_core.py $(m5 "$FIN/doctor_core.py" | cut -c1-8) . no walk yet"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/login_walk.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] to/login_walk.py does not compile here - nothing installed"
W="$(py "$KDIR/walk_s1655.py" "$KDIR/to/login_walk.py" "$PORTAL/clinic_sso.py" "$FIN/doctor_core.py")"
WC="$(py "$KDIR/walk_s1655.py" "$KDIR/to/login_walk.py" "$PORTAL/clinic_sso.py" "$FIN/doctor_core.py" --hole)"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/5] walk_s1655 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (a planted gate hole) did not go red - nothing installed"
echo "$WC" | grep -q "^FAIL W04" || stop "!! [3/5] the control went red, but not on the hole (W04) - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) with this box's clinic_sso.py and doctor_core.py; control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red on W04, the hole)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
CHANGED=1
\cp "$KDIR/to/login_walk.py" "$F" && chmod 700 "$F" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] login_walk.py did not read back"
if [ ! -e "$C" ]; then \cp "$KDIR/to/login_walk_config.json" "$C" && chmod 600 "$C" && PUT_C=1 || restore "[4/5] the config did not copy"; fi
$CRONTAB -l > "$SCR/cron.old" 2>/dev/null; mkdir -p "$FIN/pulse"; \cp "$SCR/cron.old" "$FIN/pulse/crontab.bak_S1655" && chmod 600 "$FIN/pulse/crontab.bak_S1655"
{ cat "$SCR/cron.old"; echo "$LINE"; } > "$SCR/cron.new" && $CRONTAB "$SCR/cron.new" || restore "[4/5] the crontab did not take the line"
[ "$($CRONTAB -l | grep -cF "$TAG")" = 1 ] && [ "$(($($CRONTAB -l | wc -l) - $(wc -l < "$SCR/cron.old")))" = 1 ] || restore "[4/5] the crontab did not read back one new line"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
say "   [4/5] placed: $F $(m5 "$F" | cut -c1-8); config $([ "$PUT_C" = 1 ] && echo new || echo kept); crontab +1 line ($TAG, 05:45; backup $FIN/pulse/crontab.bak_S1655)"
P="$(cd "$PORTAL" && WALK_PORTAL_DIR="$PORTAL" WALK_FIN_DIR="$FIN" TZ=Asia/Kolkata timeout 120 "$PY" -B "$F" --probe 2>&1)"
echo "$P" | grep -q "^PROBE ok 200" || restore "[5/5] the probe did not open the owner's home: $(echo "$P" | tail -1 | cut -c1-200)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $(echo "$P" | grep '^PROBE' | tail -1)"
say "   The first walk: 05:45 tomorrow. The Doctor card shows it as 'logins' (calibration: every finding S3 until the parent has read them)."
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
