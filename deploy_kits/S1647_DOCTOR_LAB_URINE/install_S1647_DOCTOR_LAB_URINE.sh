#!/bin/bash
# install_S1647_DOCTOR_LAB_URINE.sh -- S1647 (the parent, S781, 26-Dec-2026; his "yes" 08:11; NK's messages/nk_S783_to_parent_watch).
#   One more check on the Doctor card -- lab-urine: NK's lab.db opened read-only; S1643's urine done on a later Lab No.:
#   open past 7 days S2 (the tick not moving it) . a link to another patient's or an earlier bill S2 . charged twice S2 . 'check' past
#   3 days S3 . a later urine bill in the window left unlinked S2 (NK's own candidates()). Row ids, Lab Nos. and days only.
#   /root/finance/doctor_core.py 237543a6 (S1645) -> TO_PINS. Nothing else; no NK file; no crontab change.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1647 green, the live file red; S1645's, S1637's, S1636's, S1632's, S1627's, S1623's
#   walks no worse; the check once on a COPY of the live lab.db with NK's real reader (it must read; what it finds is printed)
#   [4/6] backup, place, read back, compile  [5/6] clinic-finance restarted, health, the log, the doors  [6/6] the doctor's run.
#   Any red after [4/6]: the file put back.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1647_DOCTOR_LAB_URINE/install_S1647_DOCTOR_LAB_URINE.sh --undo
set -u
KIT="S1647_DOCTOR_LAB_URINE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
C="$FD/doctor_core.py"; CFROM=237543a6
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1647_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
CTO="$(pin doctor_core.py)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1645"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }
put_back() { [ "$(m8 "$C")" = "$CFROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$C.bak_S1647_$CFROM")" = "$CFROM" ] && swap_in "$C.bak_S1647_$CFROM" "$C.bak_S1647_$CFROM" "$C" && [ "$(m8 "$C")" = "$CFROM" ]; then
    say "   doctor_core.py back: $CFROM"; CHANGED=0; return 0; fi
  say "   !! doctor_core.py NOT back: $(m8 "$C")"; return 1; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.doctor_core.py.s1647"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
passed() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); print a[1]+0}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$FD/pulse_mark.sh" "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$C")" = "$CFROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m8 "$C.bak_S1647_$CFROM")" = "$CFROM" ] || stop "!! --undo: the backup of doctor_core.py is not $CFROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (doctor_core.py $CFROM back; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$CTO" ] && [ "$(m5 "$KDIR/to/doctor_core.py")" = "$CTO" ] || stop "!! [1/6] to/doctor_core.py is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$C")" = "$CTO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$C")" = "$CFROM" ] || stop "!! [2/6] $C is $(m8 "$C"), not $CFROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/6] the ground: doctor_core.py $CFROM"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/doctor_core.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/doctor_core.py does not compile here - nothing installed"
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR/to/doctor_core.py" "$SCR/fnew/"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; R32="RESULT x 1/1"; R32o="$R32"; R36="$R32"; R36o="$R32"; R27="$R32"; R27o="$R32"; R23="$R32"; R23o="$R32"; R37="$R32"; R37o="$R32"; R45="$R32"; R45o="$R32"; CAL="CAL (rehearsal)"; else
  K="$KDIR/.."; [ -d "$K/S1637_DOCTOR_MESSAGES" ] || K="${KITS:-/root/deploy/repo/deploy_kits}"     # a copy run from /tmp finds the others in the repo
  "$SPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$FD/finance.db" "$SCR/db.copy" || stop "!! [3/6] could not copy finance.db for the walk - nothing installed"
  chmod 600 "$SCR/db.copy"
  for k in S1645_DOCTOR_SLIPS_ROAD S1637_DOCTOR_MESSAGES S1636_NIGHTLY_PUSH S1632_DOCTOR_MAILS S1627_DOCTOR_WIDE S1623_DOCTOR_RING; do [ -d "$K/$k" ] || stop "!! [3/6] the kit $k is not in $K - nothing installed. Tell Claude."; done
  W="$(py "$KDIR/walk_s1647.py" "$SCR/fnew" "$FD")"; WC="$(py "$KDIR/walk_s1647.py" "$SCR/fref" "$FD")"
  R45="$(py "$K/S1645_DOCTOR_SLIPS_ROAD/walk_s1645.py" "$SCR/fnew" "$FD" "$SCR/db.copy")"; R45o="$(py "$K/S1645_DOCTOR_SLIPS_ROAD/walk_s1645.py" "$SCR/fref" "$FD" "$SCR/db.copy")"; rm -f "$SCR/db.copy"
  LDB="${LAB_DB_LIVE:-/root/labdata/lab.db}"; CAL="(no lab.db on this box)"
  if [ -f "$LDB" ]; then
    "$SPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True, timeout=20); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$LDB" "$SCR/lab.copy" || stop "!! [3/6] could not copy lab.db for the calibration - nothing installed"
    chmod 600 "$SCR/lab.copy"
    CAL="$(cd "$SCR/fnew" && DOCTOR_LAB_DB="$SCR/lab.copy" TZ=Asia/Kolkata timeout 300 "$SPY" -B -c 'import doctor_core as D
try:
    items, src = D.check_urine(D.now()); print("CAL read %d finding(s): %s" % (len(items), "; ".join("%s %s" % (i["severity"], i["key"]) for i in items) or "none"))
except D.Blind as b:
    print("CAL blind: %s" % b)' 2>&1 | tail -1)"; rm -f "$SCR/lab.copy"
    echo "$CAL" | grep -q '^CAL ' || stop "!! [3/6] the check could not read a copy of the live lab.db: $(echo "$CAL" | cut -c1-160) - nothing installed"
  fi
  R37="$(py "$K/S1637_DOCTOR_MESSAGES/walk_s1637.py" "$SCR/fnew")"; R37o="$(py "$K/S1637_DOCTOR_MESSAGES/walk_s1637.py" "$SCR/fref")"
  R36="$(py "$K/S1636_NIGHTLY_PUSH/walk_s1636.py" "$SCR/fnew" - -)"; R36o="$(py "$K/S1636_NIGHTLY_PUSH/walk_s1636.py" "$SCR/fref" - -)"
  R32="$(py "$K/S1632_DOCTOR_MAILS/walk_s1632.py" "$SCR/fnew")"; R32o="$(py "$K/S1632_DOCTOR_MAILS/walk_s1632.py" "$SCR/fref")"
  R27="$(py "$K/S1627_DOCTOR_WIDE/walk_s1627.py" "$SCR/fnew")"; R27o="$(py "$K/S1627_DOCTOR_WIDE/walk_s1627.py" "$SCR/fref")"
  R23="$(py "$K/S1623_DOCTOR_RING/walk_s1623.py" "$SCR/fnew")"; R23o="$(py "$K/S1623_DOCTOR_RING/walk_s1623.py" "$SCR/fref")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1647 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1647 on the live file) did not go red - nothing installed"
for pr in "S1645:$(passed "$R45"):$(passed "$R45o")" "S1637:$(passed "$R37"):$(passed "$R37o")" "S1636:$(passed "$R36"):$(passed "$R36o")" "S1632:$(passed "$R32"):$(passed "$R32o")" "S1627:$(passed "$R27"):$(passed "$R27o")" "S1623:$(passed "$R23"):$(passed "$R23o")"; do
  n="${pr#*:}"; new="${n%%:*}"; old="${n##*:}"
  [ "${new:-0}" -ge "${old:-0}" ] && [ "${old:-0}" -gt 0 ] || stop "!! [3/6] ${pr%%:*}'s walk passes fewer checks on the new file ($new) than on the live one ($old) - nothing installed"; done
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new file; control red; S1645 $(passed "$R45") . S1637 $(passed "$R37") . S1636 $(passed "$R36") . S1632 $(passed "$R32") . S1627 $(passed "$R27") . S1623 $(passed "$R23") (live: $(passed "$R36o") . $(passed "$R32o") . $(passed "$R27o") . $(passed "$R23o"))"
say "   [3/6] the check on a copy of the live lab.db: ${CAL#CAL }"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
\cp -p "$C" "$C.bak_S1647_$CFROM" && chmod 600 "$C.bak_S1647_$CFROM" && [ "$(m8 "$C.bak_S1647_$CFROM")" = "$CFROM" ] || stop "!! [4/6] the backup of doctor_core.py did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/doctor_core.py" "$C" "$C" && [ "$(m5 "$C")" = "$CTO" ] || restore "[4/6] doctor_core.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$C" "$SCR/c.pyc" >/dev/null || restore "[4/6] doctor_core.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: doctor_core.py $(m8 "$C") (backup .bak_S1647_$CFROM)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
slog | grep -q "doctor_core mounted S1621" || [ -n "${LOG_CMD:-}" ] || restore "[5/6] the log does not say that doctor_core.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/console /finance/console/api/doctor /finance/console/doctor.js /finance/health; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
if [ -z "${WALK_CMD:-}" ]; then
  N1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B doctor_core.py --run 2>&1 | tail -1)"
  say "   [6/6] the doctor's run: ${N1:0:500}"
fi
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
