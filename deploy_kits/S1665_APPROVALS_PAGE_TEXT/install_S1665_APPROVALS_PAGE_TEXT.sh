#!/bin/bash
# install_S1665_APPROVALS_PAGE_TEXT.sh -- S1665 (the parent, S791, 26-Dec-2026; his word 14:24). /root/finance/finance_app.py 6f2b21db -> TO_PINS:
#   ONE route body, page_approvals(): finance_approvals.html is sent as a text answer instead of send_file, so once_save.after() dresses
#   it and his day-entry saves (S1663's covered doors) carry the once-only key. The file cannot travel in the repository (D1688), so the
#   change is made IN PLACE by patch_s1665.py under this hash gate: the anchor is the live file's own line. Nothing else changes.
#   [1/5] kit sums  [2/5] the ground  [3/5] the change on a copy: walk_s1665 green, the live file red  [4/5] backup, place, read back, compile
#   [5/5] clinic-finance restarted (a few seconds), health, the page's door, the log.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1665_APPROVALS_PAGE_TEXT/install_S1665_APPROVALS_PAGE_TEXT.sh --undo
set -u
KIT="S1665_APPROVALS_PAGE_TEXT"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FD="${FD:-/root/finance}"; SPY="${SPY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
F="$FD/finance_app.py"; FROM="${FROM:-6f2b21db}"; PIN_TO="$(awk '$2=="finance_app.py"{print $1}' "$KDIR/TO_PINS.md5")"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1665_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1665"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
put_back() { [ "$(m8 "$F")" = "$FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$F.bak_S1665_$FROM")" = "$FROM" ] && swap_in "$F.bak_S1665_$FROM" "$F.bak_S1665_$FROM" "$F" && [ "$(m8 "$F")" = "$FROM" ]; then
    say "   finance_app.py back: $FROM"; CHANGED=0; return 0; fi
  say "   !! finance_app.py NOT back: $(m8 "$F")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.finance_app.py.s1665"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m8 "$F.bak_S1665_$FROM")" = "$FROM" ] || stop "!! --undo: the backup of finance_app.py is not $FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release; say "$KIT: UNDONE (finance_app.py $FROM back: the approvals page by send_file again; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ -f "$FD/once_save.py" ] || stop "!! [2/5] $FD/once_save.py is not there (S1652/S1659 first) - nothing installed"
[ -f "$FD/finance_ui/finance_approvals.html" ] || stop "!! [2/5] $FD/finance_ui/finance_approvals.html is not there - nothing installed"
if py "$KDIR/patch_s1665.py" --check "$F" >/dev/null; then say "$KIT: ALREADY in place ($(m8 "$F")) - nothing to do"; exit 0; fi
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/5] the ground: finance_app.py $FROM"
py "$KDIR/patch_s1665.py" "$F" "$SCR/finance_app.new.py" >/dev/null || stop "!! [3/5] the anchor is not in the live file exactly once - nothing installed. Tell Claude."
TO="$(m5 "$SCR/finance_app.new.py")"
if [ "$FROM" = "6f2b21db" ]; then [ "$TO" = "$PIN_TO" ] || stop "!! [3/5] the changed file reads $(echo "$TO" | cut -c1-8), not the kit's TO_PINS $(echo "$PIN_TO" | cut -c1-8) - nothing installed. Tell Claude."; fi
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$SCR/finance_app.new.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] the changed file does not compile here - nothing installed"
W="$(py "$KDIR/walk_s1665.py" "$SCR/finance_app.new.py" "$FD" "$FD/finance_ui/finance_approvals.html")"; WC="$(py "$KDIR/walk_s1665.py" "$F" "$FD" "$FD/finance_ui/finance_approvals.html")"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -4 | cut -c1-200; stop "!! [3/5] walk_s1665 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1665 on the live file) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1); control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed (would place $(echo "$TO" | cut -c1-8))"; exit 0; }

take_lock "[4/5]" install
\cp -p "$F" "$F.bak_S1665_$FROM" && chmod 600 "$F.bak_S1665_$FROM" && [ "$(m8 "$F.bak_S1665_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup of finance_app.py did not read back - nothing placed"
CHANGED=1
swap_in "$SCR/finance_app.new.py" "$F" "$F" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] finance_app.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] finance_app.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: finance_app.py $(m8 "$F") (backup .bak_S1665_$FROM)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/5] after the restart: $HH"
sleep "${NAP:-3}"
c="$(hz "$FPORT" /finance/approvals)"; case "$c" in 5??|000|404) restore "[5/5] the approvals page answers $c";; esac
bad=$(slog | grep -iE "Traceback|once_save: after skipped" | head -3)
[ -z "$bad" ] || restore "[5/5] the finance log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . /finance/approvals answers $c (sign-in first) . the log clean"
say "   ON: https://followup.dr-manoj.in/finance/approvals  (view source: the page now carries id=\"s1652once\")"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
