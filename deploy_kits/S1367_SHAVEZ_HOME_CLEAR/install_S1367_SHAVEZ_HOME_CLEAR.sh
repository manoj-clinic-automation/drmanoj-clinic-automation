#!/bin/bash
# install_S1367_SHAVEZ_HOME_CLEAR.sh -- S1367 (the parent, S712, 15-Dec-2026; his 16:01): Shavez's home cleared of its faults.
#   FILE /root/finance/shavez_home.py a317fc54 (S1355) -> TO. DATA one Scan App setting (portal_bar.who + the manager login); Shavez's stock counting switched on (his 16:17). clinic-finance restarted.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1367_SHAVEZ_HOME_CLEAR/install_S1367_SHAVEZ_HOME_CLEAR.sh --undo
set -u
KIT="S1367_SHAVEZ_HOME_CLEAR"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; ADB="${ADB:-$ROOT/assetapp/assets.db}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
OLD="a317fc54"; L="$FD/shavez_home.py"; B="$L.bak_S1367_$OLD"; SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1367_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
TO="$(awk '$2=="to/finance/shavez_home.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FPORT/finance/healthz"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK=1; echo "$KIT" > "$LOCK/owner"; }
swap_in() { local t; t="$(dirname "$1")/.$(basename "$1").s1367"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 300 "$SPY" -W ignore -B "$@" 2>&1); }
put_back() { local r=0; py "$KDIR/data_s1367.py" "$ADB" undo || r=1; py "$KDIR/data_s1367_count.py" "$FDB" undo || r=1
  if [ "$(m8 "$L")" != "$OLD" ]; then { [ "$(m8 "$B")" = "$OLD" ] && swap_in "$L" "$B" "$B" && [ "$(m8 "$L")" = "$OLD" ] && say "   shavez_home.py back: $OLD"; } || { say "   !! shavez_home.py NOT back: $(m8 "$L")"; r=1; }; fi; return $r; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; CHANGED=0; "$SYSTEMCTL" restart "$FSVC"; say "   restarted: finance $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC"; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.shavez_home.py.s1367"; }
trap on_exit EXIT; trap 'say "!! interrupted"; exit 1' INT TERM HUP
if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$L")" = "$OLD" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m5 "$L")" = "$TO" ] || stop "!! --undo: shavez_home.py is not S1367's (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:"; CHANGED=1; put_back || { CHANGED=0; stop "!! --undo incomplete - tell Claude"; }; "$SYSTEMCTL" restart "$FSVC"; H="$(wait200)"; FINISHED=1; release
  [ "$H" = 200 ] || { say "!! --undo: the file is back but finance answers $H - tell Claude"; exit 1; }; say "$KIT: UNDONE (shavez_home.py $OLD; finance 200)."; exit 0
fi
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 && [ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] && [ "$(m5 to/finance/shavez_home.py)" = "$TO" ] || stop "!! [1/5] the kit is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ "$(m5 "$L")" = "$TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$L")" = "$OLD" ] || stop "!! [2/5] $L is $(m8 "$L"), not $OLD - STOP. Nothing changed. Tell Claude."
[ -f "$FDB" ] || stop "!! [2/5] $FDB is not there - STOP. Nothing changed. Tell Claude."
[ -f "$ADB" ] || stop "!! [2/5] $ADB is not there - STOP. Nothing changed. Tell Claude."
say "   [2/5] the ground: shavez_home.py $OLD"
mkdir -p "$SCR/old"; \cp "$L" "$SCR/old/shavez_home.py"; r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
W="$(py "$KDIR/walk_s1367.py" "$KDIR/to/finance")"; C="$(py "$KDIR/walk_s1367.py" "$SCR/old")"
[ "$(r "$W")" = "RESULT S1367 10/10" ] || { echo "$W" | grep ^FAIL | head -5; stop "!! [3/5] the walk: $(r "$W") - nothing installed"; }
[ "$(r "$C")" = "RESULT S1367 1/10" ] || stop "!! [3/5] the control on today's file: $(r "$C") (must be 1/10) - nothing installed"
say "   [3/5] walk 10/10 (control 1/10)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/5]"; \cp -p "$L" "$B" && chmod 600 "$B" && [ "$(m8 "$B")" = "$OLD" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1; swap_in "$L" "$KDIR/to/finance/shavez_home.py" "$L" && [ "$(m5 "$L")" = "$TO" ] || restore "[4/5] shavez_home.py did not read back"
chmod --reference="$L" "$L" 2>/dev/null; py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$L" "$SCR/c.pyc" >/dev/null || restore "[4/5] it does not compile in place"
X="$(py "$KDIR/data_s1367.py" "$ADB" do)"; case "$X" in "DATA S1367 ok"*) say "   $X";; *) restore "[4/5] $X";; esac
X="$(py "$KDIR/data_s1367_count.py" "$FDB" do)"; case "$X" in "DATA S1367C ok"*" on ("*) say "   $X";; *) restore "[4/5] $X";; esac
[ "${FORCE_RED_AT:-}" = 4 ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: shavez_home.py $(m8 "$L")"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$FSVC"; H="$(wait200)"; [ "$H" = 200 ] || restore "[5/5] finance answers $H"
sleep "${NAP:-3}"; bad="$(slog | grep -iE 'Traceback|NOT mounted' | head -1 | cut -c1-140)"; [ -z "$bad" ] || restore "[5/5] the log: $bad"
[ "${FORCE_RED_AT:-}" = 5 ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release; say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance 200, the log clean"; say "$KIT: INSTALLED"
