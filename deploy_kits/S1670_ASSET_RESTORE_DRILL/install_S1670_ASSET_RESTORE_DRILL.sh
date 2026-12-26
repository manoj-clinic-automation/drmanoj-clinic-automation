#!/bin/bash
# install_S1670_ASSET_RESTORE_DRILL.sh -- S1670 (the parent, S792, 26-Dec-2026; D11_SCANAPP_REVIEW D, D1702).
#   NEW /root/state_backup/verify_restore_assets.py (TO_PINS): the asset archive's Sunday restore drill, on verify_restore_code.py's
#   pattern -- the newest assetapp_nightly.tar.gz from Drive to the work dir, its md5, the tar read member by member, assets.db's
#   PRAGMA integrity_check, its counts against the live assets.db (read only), DRILL PASS/FAIL, the work dir cleaned.
#   + one crontab line, Sundays 02:40, with the pulse mark (# S1670_ASSET_DRILL). assetapp_backup.py is read only (not touched).
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1670 green, a tree without the drill red  [4/6] the file placed, the crontab line
#   added (the crontab backed up first)  [5/6] the drill's preflight (--dry)  [6/6] ONE REAL DRILL now (the proof).
#   Any red after [4/6]: the file and the line taken away.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1670_ASSET_RESTORE_DRILL/install_S1670_ASSET_RESTORE_DRILL.sh --undo
set -u
KIT="S1670_ASSET_RESTORE_DRILL"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SB="${SB:-$ROOT/state_backup}"; SPY="${SPY:-$ROOT/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"; BK="${BK:-/root/deploy}"
F="$SB/verify_restore_assets.py"; MARK="# S1670_ASSET_DRILL"
LINE="40 2 * * 0 /root/wa/venv/bin/python3 -B /root/state_backup/verify_restore_assets.py >> /root/state_backup/verify_restore_assets.log 2>&1 ; /root/finance/pulse_mark.sh verify_restore_assets.py \$? $MARK"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1670_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -qF "$MARK"; }
cron_out() { "$CRONTAB" -l 2>/dev/null | grep -vF "$MARK" | "$CRONTAB" -; }
take_away() { local okk=0
  if cron_has; then cron_out; cron_has && { say "   !! the crontab line is still there"; okk=1; } || say "   the crontab line taken away"; fi
  if [ -f "$F" ]; then mv -f "$F" "$F.undone_S1670" && say "   verify_restore_assets.py moved aside (.undone_S1670)" || okk=1; fi
  [ "$okk" = 0 ] && CHANGED=0; return $okk; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - taking it away"; take_away; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - taking it away"; take_away; fi
  release; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && env -u ROOT TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 timeout "${PY_TIMEOUT:-1800}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  { cron_has || [ -f "$F" ]; } || { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; "$CRONTAB" -l > "$BK/crontab_before_S1670_undo_$(date +%Y%m%d_%H%M%S).txt" 2>/dev/null
  take_away || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (the Sunday line and the drill taken away; assetapp_backup.py was never touched)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ "$(m5 to/verify_restore_assets.py)" = "$(pin verify_restore_assets.py)" ] || stop "!! [1/6] to/verify_restore_assets.py is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
if [ "$(m5 "$F")" = "$(pin verify_restore_assets.py)" ] && cron_has; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ -f "$F" ] && stop "!! [2/6] $F is already there and is not this kit's ($(m5 "$F" | cut -c1-8)). Nothing changed. Tell Claude."
cron_has && stop "!! [2/6] the crontab already carries '$MARK' without the drill. Nothing changed. Tell Claude."
[ -f "$ROOT/finance/drive_backup.conf" ] || [ -n "${WALK_CMD:-}" ] || stop "!! [2/6] /root/finance/drive_backup.conf is not there - the drill reads the backup's conf. Nothing changed."
say "   [2/6] the ground: no drill yet, no Sunday line yet"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/verify_restore_assets.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] the drill does not compile here - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$KDIR/walk_s1670.py" "$KDIR/to")"; WC="$(py "$KDIR/walk_s1670.py" "$SB")"; fi
allgreen "$W" || { echo "$W" | grep FAIL | head -5 | cut -c1-200; stop "!! [3/6] walk_s1670 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the live tree, without the drill) did not go red - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1); control red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
"$CRONTAB" -l > "$BK/crontab_before_S1670_$(date +%Y%m%d_%H%M%S).txt" 2>/dev/null || stop "!! [4/6] the crontab could not be backed up - nothing changed"
CHANGED=1
\cp "$KDIR/to/verify_restore_assets.py" "$F.s1670" && chmod 750 "$F.s1670" && mv -f "$F.s1670" "$F" && [ "$(m5 "$F")" = "$(pin verify_restore_assets.py)" ] || restore "[4/6] the drill did not read back"
{ "$CRONTAB" -l 2>/dev/null; echo "$LINE"; } | "$CRONTAB" - || restore "[4/6] the crontab line could not be added"
[ "$("$CRONTAB" -l 2>/dev/null | grep -cF "$MARK")" = 1 ] || restore "[4/6] the crontab line did not read back once"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed: verify_restore_assets.py $(m5 "$F" | cut -c1-8) . crontab: Sundays 02:40 $MARK"
if [ -n "${WALK_CMD:-}" ]; then P="PREFLIGHT OK (rehearsal)"; else P="$(py "$F" --dry | tail -2)"; fi
echo "$P" | grep -q "PREFLIGHT OK" || restore "[5/6] the drill's preflight: $(echo "$P" | tail -1 | cut -c1-160)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] preflight: the conf, the key, the folder and the slot are there"
if [ -n "${DRILL_CMD:-}" ]; then R="$($DRILL_CMD)"; else R="$(py "$F" | tee -a "$SB/verify_restore_assets.log")"; fi
echo "$R" | grep -q "DRILL PASS" || restore "[6/6] the first drill: $(echo "$R" | grep -E 'DRILL|FATAL' | tail -1 | cut -c1-200)"
FINISHED=1; CHANGED=0; release
echo "$R" | grep -E "^\[.*\] [1-5] ·|DRILL PASS|WARNING" | cut -c1-200 | sed 's/^/   [6\/6] /'
say "$KIT: INSTALLED. The drill runs every Sunday 02:40; the Doctor's 'jobs' check reads its mark. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
