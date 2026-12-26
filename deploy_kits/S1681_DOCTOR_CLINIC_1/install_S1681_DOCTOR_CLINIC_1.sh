#!/bin/bash
# install_S1681_DOCTOR_CLINIC_1.sh -- S1681 (the parent, S799, 26-Dec-2026; D12_PARENT_REVIEW §3-§5; D1717; F-2492, F-2493).
#   ONE of the parent's files: /root/finance/doctor_core.py 416bea46 (S1669) -> TO_PINS: five read-only checks of the parent's own
#     engines (project parent, no S1) -- bank-sms (the reception phone's bank-SMS road), staff-push (logins at the clinic with no
#     device that allowed notifications; a phone dropped as gone), money-flags (old clinic money flags, bank credits with no counter
#     money, old reconciliation lanes), statements (monthly and card statements not come, files unplaced or locked), day-check (lines
#     open for days, a missing payment, 'don't know' waiting for him, a day the check could not judge) -- through reconcile().
#     finance.db opened read only; the portal's push_subs.json / clinic_users.json read as files; day_check and presence imported by
#     path under the doctor's own names. The doctor's own clinic_kv is the only thing written.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1681 green, the live file red; S1669's (its R01 'the eight are last' red by design),
#   S1652's, S1650's, S1647's, S1645's, S1637's, S1636's, S1632's, S1627's, S1623's walks no worse; the five checks once on the live
#   data (read only; their small memory on a copy)  [4/6] backup, place, read back, compile  [5/6] clinic-finance restarted, health,
#   the log, the doors  [6/6] the doctor's run.   Any red after [4/6]: the file put back.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1681_DOCTOR_CLINIC_1/install_S1681_DOCTOR_CLINIC_1.sh --undo
set -u
KIT="S1681_DOCTOR_CLINIC_1"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; AD="${AD:-$ROOT/assetapp}"; SB="${SB:-$ROOT/state_backup}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
NAMES="doctor_core.py"
path_of() { echo "$FD/$1"; }
from_of() { echo 416bea46; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1681_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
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
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1681"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }
put_back() { local okk=0 n p f
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
    [ "$(m8 "$p")" = "$f" ] && continue
    if [ "$(m8 "$p.bak_S1681_$f")" = "$f" ] && swap_in "$p.bak_S1681_$f" "$p.bak_S1681_$f" "$p" && [ "$(m8 "$p")" = "$f" ]; then say "   $n back: $f"
    else say "   !! $n NOT back: $(m8 "$p")"; okk=1; fi; done
  [ "$okk" = 0 ] && CHANGED=0; return $okk; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.doctor_core.py.s1681"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
passed() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); print a[1]+0}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$FD/pulse_mark.sh" "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  n_in=0; for n in $NAMES; do [ "$(m8 "$(path_of "$n")")" = "$(from_of "$n")" ] || n_in=1; done
  [ "$n_in" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] || [ "$(m8 "$p.bak_S1681_$f")" = "$f" ] \
    || stop "!! --undo: the backup of $n is not $f - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (doctor_core.py 416bea46 back; $HH; its clinic_kv rows stay, unused)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ -n "$(pin "$n")" ] && [ "$(m5 "$KDIR/to/$n")" = "$(pin "$n")" ] || stop "!! [1/6] to/$n is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
all_in=1; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(pin "$n")" ] || all_in=0; done
[ "$all_in" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do [ "$(m8 "$(path_of "$n")")" = "$(from_of "$n")" ] || stop "!! [2/6] $(path_of "$n") is $(m8 "$(path_of "$n")"), not $(from_of "$n") - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/6] the ground: doctor_core.py 416bea46"
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/$n does not compile here - nothing installed"; done
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR/to/doctor_core.py" "$SCR/fnew/"
for d in fnew fref; do \cp -p "$SB/code_bundle.py" "$SCR/$d/" 2>/dev/null || stop "!! [3/6] $SB/code_bundle.py is not there (S1650's walk reads it) - nothing installed"; done
WS="R69 R52 R50 R47 R45 R37 R36 R32 R27 R23"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; X="RESULT x 1/1"
  for v in $WS; do eval "$v=\"\$X\"; ${v}o=\"\$X\""; done; CAL="CAL (rehearsal)"; else
  K="$KDIR/.."; [ -d "$K/S1669_DOCTOR_PHARMACY_1" ] || K="${KITS:-/root/deploy/repo/deploy_kits}"     # a copy run from /tmp finds the others in the repo
  for k in S1669_DOCTOR_PHARMACY_1 S1652_ONCE_ONLY_SAVE S1650_DOCTOR_LAB_LOCK S1647_DOCTOR_LAB_URINE S1645_DOCTOR_SLIPS_ROAD S1637_DOCTOR_MESSAGES S1636_NIGHTLY_PUSH S1632_DOCTOR_MAILS S1627_DOCTOR_WIDE S1623_DOCTOR_RING; do
    [ -d "$K/$k" ] || stop "!! [3/6] the kit $k is not in $K - nothing installed. Tell Claude."; done
  "$SPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$FD/finance.db" "$SCR/db.copy" || stop "!! [3/6] could not copy finance.db for the walks - nothing installed"
  chmod 600 "$SCR/db.copy"
  W="$(WALK_OLD="$FD/doctor_core.py" py "$KDIR/walk_s1681.py" "$SCR/fnew" "$SCR/db.copy")"; WC="$(WALK_OLD="$FD/doctor_core.py" py "$KDIR/walk_s1681.py" "$SCR/fref" "$SCR/db.copy")"
  R69="$(py "$K/S1669_DOCTOR_PHARMACY_1/walk_s1669.py" "$SCR/fnew" "$FD" "$AD" "$SCR/db.copy")"; R69o="$(py "$K/S1669_DOCTOR_PHARMACY_1/walk_s1669.py" "$SCR/fref" "$FD" "$AD" "$SCR/db.copy")"
  R52="$(py "$K/S1652_ONCE_ONLY_SAVE/walk_s1652.py" "$SCR/fnew" "$FD")"; R52o="$(py "$K/S1652_ONCE_ONLY_SAVE/walk_s1652.py" "$SCR/fref" "$FD")"
  R50="$(py "$K/S1650_DOCTOR_LAB_LOCK/walk_s1650.py" "$SCR/fnew" "$FD")"; R50o="$(py "$K/S1650_DOCTOR_LAB_LOCK/walk_s1650.py" "$SCR/fref" "$FD")"
  R47="$(py "$K/S1647_DOCTOR_LAB_URINE/walk_s1647.py" "$SCR/fnew" "$FD")"; R47o="$(py "$K/S1647_DOCTOR_LAB_URINE/walk_s1647.py" "$SCR/fref" "$FD")"
  R45="$(py "$K/S1645_DOCTOR_SLIPS_ROAD/walk_s1645.py" "$SCR/fnew" "$FD" "$SCR/db.copy")"; R45o="$(py "$K/S1645_DOCTOR_SLIPS_ROAD/walk_s1645.py" "$SCR/fref" "$FD" "$SCR/db.copy")"
  R37="$(py "$K/S1637_DOCTOR_MESSAGES/walk_s1637.py" "$SCR/fnew")"; R37o="$(py "$K/S1637_DOCTOR_MESSAGES/walk_s1637.py" "$SCR/fref")"
  R36="$(py "$K/S1636_NIGHTLY_PUSH/walk_s1636.py" "$SCR/fnew" - -)"; R36o="$(py "$K/S1636_NIGHTLY_PUSH/walk_s1636.py" "$SCR/fref" - -)"
  R32="$(py "$K/S1632_DOCTOR_MAILS/walk_s1632.py" "$SCR/fnew")"; R32o="$(py "$K/S1632_DOCTOR_MAILS/walk_s1632.py" "$SCR/fref")"
  R27="$(py "$K/S1627_DOCTOR_WIDE/walk_s1627.py" "$SCR/fnew")"; R27o="$(py "$K/S1627_DOCTOR_WIDE/walk_s1627.py" "$SCR/fref")"
  R23="$(py "$K/S1623_DOCTOR_RING/walk_s1623.py" "$SCR/fnew")"; R23o="$(py "$K/S1623_DOCTOR_RING/walk_s1623.py" "$SCR/fref")"
  CAL="$(cd "$SCR/fnew" && DOCTOR_DB="$SCR/db.copy" DOCTOR_SPINE_STATE="$FD/spine/spine_state.json" DOCTOR_SPINE_CMP="$FD/spine/spine_compare_latest.txt" DOCTOR_ALL_OFF="$FD/_off/ALL_OFF" DOCTOR_REFUSED="$FD/logs/refused.log" TZ=Asia/Kolkata timeout 300 "$SPY" -B -c 'import sqlite3, doctor_core as D
con = sqlite3.connect(D.DB); D.ensure(con); t = D.now(); out = []
for nm, fn in D.CHECKS[-5:]:
    try:
        items, src = fn(con, t) if nm in D.WITH_CON else fn(t)
        out.append("%s %d: %s" % (nm, len(items), "; ".join("%s %s" % (i["severity"], i["key"]) for i in items) or "none"))
    except D.Blind as b:
        out.append("%s blind: %s" % (nm, str(b)[:90]))
    except Exception as e:
        out.append("%s FAILED %s: %s" % (nm, type(e).__name__, str(e)[:120]))
print("CAL " + " | ".join(out))' 2>&1 | tail -1)"
  rm -f "$SCR/db.copy"
  echo "$CAL" | grep -q '^CAL ' || stop "!! [3/6] the five checks could not run on the live data: $(echo "$CAL" | cut -c1-200) - nothing installed"
  echo "$CAL" | grep -q " FAILED " && stop "!! [3/6] a check failed on the live data: $(echo "$CAL" | grep -o '[a-z-]* FAILED [^|]*' | head -1 | cut -c1-200) - nothing installed. Send a photo to Claude."
fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1681 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1681 on the live file) did not go red - nothing installed"
for v in $WS; do eval "n=\$(passed \"\$$v\"); o=\$(passed \"\$${v}o\")"
  if [ "$v" = R69 ] && [ -z "${WALK_CMD:-}" ]; then                 # by design: S1669's R01 asks that its eight checks are the last ones
    fl="$(echo "$R69" | grep -E '^FAIL' | grep -v '^FAIL R01 ' | head -1)"; [ -z "$fl" ] || stop "!! [3/6] S1669's walk fails beyond its R01 on the new file: ${fl:0:160} - nothing installed"
    n=$(( ${n:-0} + 1 )); fi
  [ "${n:-0}" -ge "${o:-0}" ] && [ "${o:-0}" -gt 0 ] || stop "!! [3/6] S16${v#R}'s walk passes fewer checks on the new file ($n) than on the live one ($o) - nothing installed"; done
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new file; control red; S1669 $(passed "$R69") . S1652 $(passed "$R52") . S1650 $(passed "$R50") . S1647 $(passed "$R47") . S1645 $(passed "$R45") . S1637 $(passed "$R37") . S1636 $(passed "$R36") . S1632 $(passed "$R32") . S1627 $(passed "$R27") . S1623 $(passed "$R23") (each = or > live)"
echo "$W" | grep '^LIVE ' | cut -c1-220 | sed 's/^/   [3\/6] /'
say "   [3/6] the five checks on the live data (read only): ${CAL#CAL }"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
  \cp -p "$p" "$p.bak_S1681_$f" && chmod 600 "$p.bak_S1681_$f" && [ "$(m8 "$p.bak_S1681_$f")" = "$f" ] || stop "!! [4/6] the backup of $n did not read back - nothing placed"; done
CHANGED=1
for n in $NAMES; do p="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$p" "$p" && [ "$(m5 "$p")" = "$(pin "$n")" ] || restore "[4/6] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$p" "$SCR/c.pyc" >/dev/null || restore "[4/6] $n does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: doctor_core.py $(m8 "$FD/doctor_core.py") (backup .bak_S1681_416bea46)"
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
  say "   [6/6] the doctor's run: ${N1:0:600}"
fi
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
