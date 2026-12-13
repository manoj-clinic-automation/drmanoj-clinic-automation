#!/bin/bash
# install_S1289_PACKS_WA_LINES.sh -- S1289 (the parent, S693, 13-Dec-2026; his word 20:31 IST, 'go' 22:15).
#   The packs page's WhatsApp lines: on Send, a short WhatsApp to the two accountants (the pack is emailed, check mail); on the 1st at
#   09:05, Vikrant (Yes Bank) and Shadab (ICICI) asked for last month's statements. Through the reception phone's S1261 door only.
#   FILES  /root/finance/packs.py   a06dd265 -> TO   one block appended at the end (nothing above it changed)
#          /root/finance/packs.html 7701c4e3 -> TO   one card (after the GST card) + its script
#   DATA   finance.db settings supplier_msg.local_kinds + pack, supplier_msg.local_callers + packs (appended; planned_S693_pack).
#   CRON   one line # S1289_PACK_WA (09:05-20:05 hourly; the ALL_OFF switch honoured). clinic-finance restarted (seconds).
#   [1/7] kit sums  [2/7] the ground  [3/7] the TOs remade from the live bytes; walk green on them, red on the live files
#   [4/7] backups, place, read back, compile  [5/7] the data step  [6/7] restart, health, the doors, the log clean  [7/7] the cron line
#   DRY=1: [1]-[3] only.   --undo: bash /root/deploy/repo/deploy_kits/S1289_PACKS_WA_LINES/install_S1289_PACKS_WA_LINES.sh --undo
set -u
KIT="S1289_PACKS_WA_LINES"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"; SPY="${SPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
TAG="# S1289_PACK_WA"
CRON="5 9-20 * * * [ -e $FD/_off/ALL_OFF ] || (cd $FD && mkdir -p logs && TZ=Asia/Kolkata flock -n /tmp/s1289_packwa.lock $SPY -B -c 'import packs; packs.s1289_run()' >> $FD/logs/pack_wa.log 2>&1) $TAG"
FILES="packs.py packs.html"
declare -A FROM=( [packs.py]=a06dd265 [packs.html]=7701c4e3 )
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1289_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$FD/$1.bak_S1289_${FROM[$1]}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1289"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
cron_off() { local n0; "$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || return 1; n0=$(wc -l < "$SCR/cron.old")
  grep -vF "$TAG" "$SCR/cron.old" > "$SCR/cron.new"; [ "$(wc -l < "$SCR/cron.new")" = "$((n0-1))" ] || return 1; "$CRONTAB" "$SCR/cron.new"; }
put_back() { local ok=0 f du
  for f in $FILES; do
    [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$FD/$f" "$(bak "$f")" && [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$FD/$f")"; ok=1; fi
  done
  if "$CRONTAB" -l 2>/dev/null | grep -qF "$TAG"; then cron_off && say "   the cron line removed" || ok=1; fi
  if [ -f "$FDB" ]; then du="$(cd "$SCR" && PACKS_WA_DOOR="$FD/reception_phone_queue.py" "$SPY" -B "$KDIR/data_s1289.py" --undo "$FDB" 2>&1 | tail -1)"
    case "$du" in --undo:*) say "   the door's lists: ${du#--undo: }";; *) say "   !! the door's lists NOT put back: $(echo "$du" | cut -c1-120)"; ok=1;; esac; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.packs.py.s1289" "$FD/.packs.html.s1289"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  for f in $FILES; do h="$(m5 "$FD/$f")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "to/finance/$f")" ] \
    || stop "!! --undo: $f ${h:0:8} is neither S1289's nor the one before it (a later change?) - not undoing. Tell Claude."; done
  all=1; for f in $FILES; do [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] || all=0; done
  [ "$all" = 1 ] && ! "$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { CHANGED=0; restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FPORT" /finance/healthz)"; FINISHED=1; release
  say "$KIT: UNDONE (packs.py and packs.html back, the cron line out, the door's lists as before; finance $h1). The numbers typed on the page stay."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/7] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/7] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/finance/$f")" ] && [ "$(m5 "to/finance/$f")" = "$(pin "to/finance/$f")" ] || stop "!! [1/7] the kit's $f is not as built - nothing installed"; done
say "   [1/7] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/7] $SPY is not there - STOP. Tell Claude."
all=1; for f in $FILES; do [ "$(m5 "$FD/$f")" = "$(pin "to/finance/$f")" ] || all=0; done
"$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" || all=0
[ "$all" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$FD/$f")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/7] $FD/$f is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
[ -f "$FD/reception_phone_queue.py" ] || stop "!! [2/7] $FD/reception_phone_queue.py (Sanjeevni's S1261 door) is not there - STOP. Tell Claude."
[ -f "$FDB" ] || stop "!! [2/7] $FDB is not there - STOP. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" && stop "!! [2/7] a $TAG line is already in the crontab - STOP. Tell Claude."
DS="$(cd "$SCR" && PACKS_WA_DOOR="$FD/reception_phone_queue.py" "$SPY" -B "$KDIR/data_s1289.py" --check "$FDB" 2>&1)" || stop "!! [2/7] finance.db could not be read: $DS"
say "   [2/7] the ground: packs.py ${FROM[packs.py]} . packs.html ${FROM[packs.html]} . the S1261 door there . no cron line"
say "         finance.db: $DS"
mkdir -p "$SCR/remade" "$SCR/old"
py "$KDIR/make_s1289.py" "$FD/packs.py" "$FD/packs.html" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/7] make_s1289.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/finance/$f")" ] || stop "!! [3/7] $f remade from the live bytes is not the kit's TO - nothing installed"; done
\cp -p "$FD/packs.py" "$FD/packs.html" "$SCR/old/"
W="$(py "$KDIR/walk_s1289.py" "$SCR/remade" "$FD/reception_phone_queue.py")"; WC="$(py "$KDIR/walk_s1289.py" "$SCR/old" "$FD/reception_phone_queue.py")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1289 19/19" ] || { echo "$W" | grep -E "^FAIL|Error" | head -8 | cut -c1-220; stop "!! [3/7] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1289 0/19" ] || { echo "$WC" | tail -3 | cut -c1-200; stop "!! [3/7] the walk's control on today's files: ${CL:-no result} (must be 0/19) - nothing installed"; }
say "   [3/7] the TOs remade from the live bytes; walk 19/19 on them (the real packs module, the real S1261 door), control 0/19 on today's files"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/7]" install
for f in $FILES; do \cp -p "$FD/$f" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] \
  || stop "!! [4/7] the backup of $f did not read back - nothing placed"; done
"$CRONTAB" -l > "$FD/.crontab.bak_S1289" 2>/dev/null; chmod 600 "$FD/.crontab.bak_S1289" 2>/dev/null
CHANGED=1
for f in $FILES; do swap_in "$FD/$f" "$KDIR/to/finance/$f" && [ "$(m5 "$FD/$f")" = "$(pin "to/finance/$f")" ] || restore "[4/7] $f did not read back"; done
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/packs.py" "$SCR/c.pyc" >/dev/null || restore "[4/7] packs.py does not compile in place"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/7] forced red (rehearsal)"
say "   [4/7] placed and read back: packs.py $(m8 "$FD/packs.py") . packs.html $(m8 "$FD/packs.html") (backups .bak_S1289_*)"
DA="$(cd "$SCR" && PACKS_WA_DOOR="$FD/reception_phone_queue.py" "$SPY" -B "$KDIR/data_s1289.py" --apply "$FDB" 2>&1 | tail -1)"
echo "$DA" | grep -q "^--apply:" || restore "[5/7] the data step: $(echo "$DA" | cut -c1-160)"
DS="$(cd "$SCR" && PACKS_WA_DOOR="$FD/reception_phone_queue.py" "$SPY" -B "$KDIR/data_s1289.py" --check "$FDB" 2>&1)"
echo "$DS" | grep -q "(pack in) .* (packs in)" || restore "[5/7] the data step did not read back: $DS"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/7] forced red (rehearsal)"
say "   [5/7] the data step: $DA"
T0="$(date +%s)"; restart || restore "[6/7] the restart"
c1=$(wait200 "$FPORT" /finance/healthz); [ "$c1" = 200 ] || restore "[6/7] finance healthz $c1 after the restart"
d1=$(door "$FPORT" /finance/packs); case "$d1" in 200|302|401|403) ;; *) restore "[6/7] the packs page answered $d1 without a login";; esac
d2=$(door "$FPORT" /finance/packs/api/wa); case "$d2" in 302|401|403) ;; *) restore "[6/7] the WhatsApp door answered $d2 without a login (must be refused)";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|packs NOT mounted" | head -3)
[ -z "$bad" ] || restore "[6/7] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
IM="$(cd "$FD" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 60 "$SPY" -W ignore -B -c 'import packs; print("S1289" if hasattr(packs, "s1289_run") and hasattr(packs, "s1289_after_send") else "missing")' 2>&1 | tail -1)"
[ "$IM" = "S1289" ] || restore "[6/7] the cron's own import of packs: $(echo "$IM" | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "6" ] && restore "[6/7] forced red (rehearsal)"
say "   [6/7] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . the packs page $d1 and the WhatsApp door $d2 behind the front gate . the cron's import ok . the log clean"
"$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || restore "[7/7] the crontab could not be read - not touched"
N0=$(wc -l < "$SCR/cron.old")
(cat "$SCR/cron.old"; echo "$CRON") > "$SCR/cron.new" && "$CRONTAB" "$SCR/cron.new" || restore "[7/7] the cron line could not be written"
[ "$("$CRONTAB" -l 2>/dev/null | grep -cF "$TAG")" = 1 ] && [ "$("$CRONTAB" -l 2>/dev/null | wc -l)" = "$((N0+1))" ] \
  || { "$CRONTAB" "$SCR/cron.old"; restore "[7/7] the crontab did not read back as before + one line (put back)"; }
[ "${FORCE_RED_AT:-}" = "7" ] && { "$CRONTAB" "$SCR/cron.old"; restore "[7/7] forced red (rehearsal)"; }
FINISHED=1; CHANGED=0; release
say "   [7/7] the cron line is in (09:05-20:05 hourly; ALL_OFF honoured)"
say "$KIT: INSTALLED. The card is on https://followup.dr-manoj.in/finance/packs (WhatsApp from the reception phone). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1289_PACKS_WA_LINES.sh --undo"
