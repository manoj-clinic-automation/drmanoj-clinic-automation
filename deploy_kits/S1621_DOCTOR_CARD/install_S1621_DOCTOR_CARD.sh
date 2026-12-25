#!/bin/bash
# install_S1621_DOCTOR_CARD.sh -- S1621 (the parent, S775, 25-Dec-2026; the doctor plan's D5; CLINIC_DOCTOR_PROTOCOL_v1 §3/§7/§8). ONE findings
#   table (clinic_finding) over the watchers that already exist, the Doctor card on his Command console (above the Clean-up plan), and the
#   doctor's line as the 08:00 health mail's first line. Read-only on everything it reads; it writes its own tables only.
#   NEW /root/finance/doctor_core.py . /root/finance/owner_console.py 216b7e2d -> one mount block . /root/finance/owner_console.html 58f22fe8
#   -> the card's place + doctor.js . /root/wa/clinic_health_report.py 4500a538 -> the first line . + ONE crontab line # S1621_DOCTOR_CARD
#   (every 15 minutes: doctor_core.py --run).
#   [1/6] kit sums  [2/6] the ground + the crontab read  [3/6] walk_s1621 green on the TO (made-up sources and database), RED on the live files
#   [4/6] backup, place, read back, compile  [5/6] clinic-finance restarted, health, the log, the doors, the crontab line  [6/6] the first run
#   and the open findings.  Any red after [4/6]: files and crontab put back.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1621_DOCTOR_CARD/install_S1621_DOCTOR_CARD.sh --undo
set -u
KIT="S1621_DOCTOR_CARD"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; WD="${WD:-$ROOT/wa}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; DB="${DB:-$FD/finance.db}"
C="$FD/owner_console.py"; CFROM=216b7e2d; H="$FD/owner_console.html"; HFROM=58f22fe8; R="$WD/clinic_health_report.py"; RFROM=4500a538; G="$FD/doctor_core.py"
TAG="# S1621_DOCTOR_CARD"
CLINE="7,22,37,52 * * * * cd $FD && mkdir -p logs && TZ=Asia/Kolkata flock -n /tmp/s1621_doc.lock $SPY -B doctor_core.py --run >> $FD/logs/doctor_core.log 2>&1 $TAG"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1621_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; CRON_CHANGED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
CTO="$(pin owner_console.py)"; HTO="$(pin owner_console.html)"; RTO="$(pin clinic_health_report.py)"; GTO="$(pin doctor_core.py)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
cron_out() { "$CRONTAB" -l > "$SCR/cron.u" 2>/dev/null && [ -s "$SCR/cron.u" ] || return 1
  grep -v -F -- "$TAG" "$SCR/cron.u" > "$SCR/cron.u2"
  [ "$(( $(wc -l < "$SCR/cron.u") - $(wc -l < "$SCR/cron.u2") ))" = "$(grep -c -F -- "$TAG" "$SCR/cron.u")" ] || return 1
  "$CRONTAB" - < "$SCR/cron.u2"; }
cron_back() { [ "$CRON_CHANGED" = 1 ] && [ -s "$SCR/cron.before" ] && "$CRONTAB" - < "$SCR/cron.before" && say "   the crontab is back as it was"; CRON_CHANGED=0; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1621"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
back_one() { local f="$1" from="$2" b="$1.bak_S1621_$2"
  if [ "$(m8 "$f")" != "$from" ]; then
    if [ "$(m8 "$b")" = "$from" ] && swap_in "$b" "$b" "$f" && [ "$(m8 "$f")" = "$from" ]; then say "   $(basename "$f") back: $from"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; return 1; fi; fi; return 0; }
put_back() { local ok=0
  back_one "$C" "$CFROM" || ok=1; back_one "$H" "$HFROM" || ok=1; back_one "$R" "$RFROM" || ok=1
  if [ -f "$G" ]; then mv -f "$G" "$G.removed_S1621_$(date +%Y%m%d%H%M%S)" && say "   doctor_core.py moved aside" || { say "   !! doctor_core.py could not be moved aside"; ok=1; }; fi
  cron_back
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.owner_console.py.s1621" "$FD/.owner_console.html.s1621" "$FD/.doctor_core.py.s1621" "$WD/.clinic_health_report.py.s1621"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$SPY" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$1/" 2>/dev/null; \cp -p "$FD"/*.html "$1/" 2>/dev/null; \cp -p "$R" "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }
is_in() { [ "$(m5 "$C")" = "$CTO" ] && [ "$(m5 "$H")" = "$HTO" ] && [ "$(m5 "$R")" = "$RTO" ] && [ "$(m5 "$G")" = "$GTO" ]; }

if [ "${1:-}" = "--undo" ]; then
  if [ "$(m8 "$C")" = "$CFROM" ] && [ "$(m8 "$H")" = "$HFROM" ] && [ "$(m8 "$R")" = "$RFROM" ] && [ ! -f "$G" ]; then
    if [ "$(cron_n)" != 0 ]; then cron_out && [ "$(cron_n)" = 0 ] && say "$KIT: the crontab line taken out (the files were already back)" || say "!! --undo: the crontab line did not come out - tell Claude"; exit 0; fi
    say "-- $KIT is not installed; nothing to undo"; exit 0; fi
  for p in "$C:$CTO:$CFROM" "$H:$HTO:$HFROM" "$R:$RTO:$RFROM"; do f="${p%%:*}"; r="${p#*:}"; to="${r%%:*}"; fr="${r#*:}"; h="$(m5 "$f")"
    [ "$h" = "$to" ] || [ "${h:0:8}" = "$fr" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1621's nor the one before it - not undoing. Tell Claude."
    [ "${h:0:8}" = "$fr" ] || [ "$(m8 "$f.bak_S1621_$fr")" = "$fr" ] || stop "!! --undo: the backup of $(basename "$f") is not $fr - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  if [ "$(cron_n)" != 0 ]; then cron_out && [ "$(cron_n)" = 0 ] || say "!! --undo: the crontab line did not come out (left as it was) - tell Claude"; fi
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: the files back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (owner_console.py $CFROM . owner_console.html $HFROM . clinic_health_report.py $RFROM back; doctor_core.py moved aside; the line out; $HH). Its tables stay in finance.db, unread."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in owner_console.py owner_console.html clinic_health_report.py doctor_core.py; do [ -n "$(pin $f)" ] && [ "$(m5 "$KDIR/to/$f")" = "$(pin $f)" ] || stop "!! [1/6] to/$f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/6] $SPY does not answer with flask - nothing changed. Tell Claude."
is_in && [ "$(cron_n)" = 1 ] && cron_has && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$C")" = "$CFROM" ] || stop "!! [2/6] $C is $(m8 "$C"), not $CFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ "$(m8 "$H")" = "$HFROM" ] || stop "!! [2/6] $H is $(m8 "$H"), not $HFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ "$(m8 "$R")" = "$RFROM" ] || stop "!! [2/6] $R is $(m8 "$R"), not $RFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ -e "$G" ] && stop "!! [2/6] $G is already there ($(m8 "$G")) - nothing changed. Tell Claude."
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] the crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(grep -c -F -- "$TAG" "$SCR/cron.before")" = 0 ] || stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude."
say "   [2/6] the ground: owner_console.py $CFROM . owner_console.html $HFROM . clinic_health_report.py $RFROM . doctor_core.py not there . the crontab read"
for f in owner_console.py clinic_health_report.py doctor_core.py; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$f" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] $f does not compile here - nothing installed"; done
[ -s "$DB" ] || stop "!! [3/6] $DB is not there - STOP. Tell Claude."
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR"/to/* "$SCR/fnew/"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD f new)"; WC="$($WALK_CMD f old)"; else
  W="$(py "$KDIR/walk_s1621.py" "$SCR/fnew")"; WC="$(py "$KDIR/walk_s1621.py" "$SCR/fref")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1621 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1621 on the live files) did not go red - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files (made-up sources and database); control red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for p in "$C:$CFROM" "$H:$HFROM" "$R:$RFROM"; do f="${p%%:*}"; fr="${p#*:}"
  \cp -p "$f" "$f.bak_S1621_$fr" && chmod 600 "$f.bak_S1621_$fr" && [ "$(m8 "$f.bak_S1621_$fr")" = "$fr" ] || stop "!! [4/6] the backup of $(basename "$f") did not read back - nothing placed"; done
CHANGED=1
swap_in "$KDIR/to/doctor_core.py" "$C" "$G" && [ "$(m5 "$G")" = "$GTO" ] || restore "[4/6] doctor_core.py did not read back"
swap_in "$KDIR/to/owner_console.py" "$C" "$C" && [ "$(m5 "$C")" = "$CTO" ] || restore "[4/6] owner_console.py did not read back"
swap_in "$KDIR/to/owner_console.html" "$H" "$H" && [ "$(m5 "$H")" = "$HTO" ] || restore "[4/6] owner_console.html did not read back"
swap_in "$KDIR/to/clinic_health_report.py" "$R" "$R" && [ "$(m5 "$R")" = "$RTO" ] || restore "[4/6] clinic_health_report.py did not read back"
for f in "$C" "$R" "$G"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $(basename "$f") does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: doctor_core.py $(m8 "$G") . owner_console.py $(m8 "$C") . owner_console.html $(m8 "$H") . clinic_health_report.py $(m8 "$R") (backups .bak_S1621_*)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
slog | grep -q "doctor_core mounted S1621" || restore "[5/6] the log does not say that doctor_core.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/console /finance/console/api/doctor /finance/console/doctor.js /finance/console/api/plan /finance/console/plan.js /finance/packs/errors; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
{ grep -v -F -- "$TAG" "$SCR/cron.before"; echo "$CLINE"; } > "$SCR/cron.want"
[ "$(grep -v -F -- "$TAG" "$SCR/cron.before" | wc -l)" = "$(grep -v -F -- "$TAG" "$SCR/cron.want" | wc -l)" ] || restore "the new crontab would lose a line"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/cron.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; CRON_CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer . $TAG in (every 15 minutes)"
N1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B doctor_core.py --run 2>&1 | tail -1)"
say "   [6/6] the first run: ${N1:0:400}"
say "   THE OPEN FINDINGS (read only):"
(cd "$FD" && TZ=Asia/Kolkata timeout 120 "$SPY" -B doctor_core.py --list 2>&1 | head -40 | cut -c1-200 | sed 's/^/     /')
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
