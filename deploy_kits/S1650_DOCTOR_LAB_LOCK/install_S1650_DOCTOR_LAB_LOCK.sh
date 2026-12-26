#!/bin/bash
# install_S1650_DOCTOR_LAB_LOCK.sh -- S1650 (the parent, S787, 26-Dec-2026; D9_NK_REVIEW fixes 4 + 9 and step 0; F-2460 / D1690).
#   Two of the parent's files, nothing of NK's:
#   /root/finance/doctor_core.py bb850734 (S1647) -> TO_PINS: check 'lab-lock' (lab.db's Labmate copies read under the write lock today:
#     over 15 s S2 . S1620's 'BUSY lab.db' answers in finance's journal S3 . a -wal over 64 MB S3), check 'lab-centre' (NK S771's centre
#     slips 'on its way' over 2 days S2), and the lab PC not yet switched on today is no finding before 10:30 IST (D1690).
#   /root/state_backup/code_bundle.py 0c7902c7 (S1638) -> TO_PINS: the nightly also carries /root/labdata/*.py and *.sh (top level;
#     never lab.db or its folders) -- F-2345, so the lab's reader can be pinned and read whole before D9 kit 1.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1650 green, the live files red; S1647's, S1645's, S1637's, S1636's, S1632's, S1627's,
#   S1623's walks no worse; D9 step 0 measured on the live lab.db (read only) and the two checks once; the bundle's gather dry
#   [4/6] backups, place, read back, compile  [5/6] clinic-finance restarted, health, the log, the doors  [6/6] the doctor's run.
#   Any red after [4/6]: both files put back.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1650_DOCTOR_LAB_LOCK/install_S1650_DOCTOR_LAB_LOCK.sh --undo
set -u
KIT="S1650_DOCTOR_LAB_LOCK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; SB="${SB:-$ROOT/state_backup}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; LDB="${LAB_DB_LIVE:-/root/labdata/lab.db}"
NAMES="doctor_core.py code_bundle.py"
path_of() { case "$1" in code_bundle.py) echo "$SB/$1";; *) echo "$FD/$1";; esac; }
from_of() { case "$1" in doctor_core.py) echo bb850734;; code_bundle.py) echo 0c7902c7;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1650_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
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
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1650"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }
put_back() { local okk=0 n p f
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
    [ "$(m8 "$p")" = "$f" ] && continue
    if [ "$(m8 "$p.bak_S1650_$f")" = "$f" ] && swap_in "$p.bak_S1650_$f" "$p.bak_S1650_$f" "$p" && [ "$(m8 "$p")" = "$f" ]; then say "   $n back: $f"
    else say "   !! $n NOT back: $(m8 "$p")"; okk=1; fi; done
  [ "$okk" = 0 ] && CHANGED=0; return $okk; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.doctor_core.py.s1650" "$SB/.code_bundle.py.s1650"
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
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] || [ "$(m8 "$p.bak_S1650_$f")" = "$f" ] \
    || stop "!! --undo: the backup of $n is not $f - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (doctor_core.py bb850734 . code_bundle.py 0c7902c7 back; $HH)."; exit 0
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
say "   [2/6] the ground: doctor_core.py bb850734 . code_bundle.py 0c7902c7"
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/$n does not compile here - nothing installed"; done
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR/to/doctor_core.py" "$SCR/fnew/"; \cp "$KDIR/to/code_bundle.py" "$SCR/fnew/"; \cp -p "$SB/code_bundle.py" "$SCR/fref/"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; X="RESULT x 1/1"
  R47="$X"; R47o="$X"; R45="$X"; R45o="$X"; R37="$X"; R37o="$X"; R36="$X"; R36o="$X"; R32="$X"; R32o="$X"; R27="$X"; R27o="$X"; R23="$X"; R23o="$X"
  CAL="CAL (rehearsal)"; MEAS="(rehearsal)"; GATH="GATHER (rehearsal)"; else
  K="$KDIR/.."; [ -d "$K/S1647_DOCTOR_LAB_URINE" ] || K="${KITS:-/root/deploy/repo/deploy_kits}"     # a copy run from /tmp finds the others in the repo
  for k in S1647_DOCTOR_LAB_URINE S1645_DOCTOR_SLIPS_ROAD S1637_DOCTOR_MESSAGES S1636_NIGHTLY_PUSH S1632_DOCTOR_MAILS S1627_DOCTOR_WIDE S1623_DOCTOR_RING; do
    [ -d "$K/$k" ] || stop "!! [3/6] the kit $k is not in $K - nothing installed. Tell Claude."; done
  W="$(py "$KDIR/walk_s1650.py" "$SCR/fnew" "$FD")"; WC="$(py "$KDIR/walk_s1650.py" "$SCR/fref" "$FD")"
  "$SPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$FD/finance.db" "$SCR/db.copy" || stop "!! [3/6] could not copy finance.db for the walks - nothing installed"
  chmod 600 "$SCR/db.copy"
  R47="$(py "$K/S1647_DOCTOR_LAB_URINE/walk_s1647.py" "$SCR/fnew" "$FD")"; R47o="$(py "$K/S1647_DOCTOR_LAB_URINE/walk_s1647.py" "$SCR/fref" "$FD")"
  R45="$(py "$K/S1645_DOCTOR_SLIPS_ROAD/walk_s1645.py" "$SCR/fnew" "$FD" "$SCR/db.copy")"; R45o="$(py "$K/S1645_DOCTOR_SLIPS_ROAD/walk_s1645.py" "$SCR/fref" "$FD" "$SCR/db.copy")"; rm -f "$SCR/db.copy"
  R37="$(py "$K/S1637_DOCTOR_MESSAGES/walk_s1637.py" "$SCR/fnew")"; R37o="$(py "$K/S1637_DOCTOR_MESSAGES/walk_s1637.py" "$SCR/fref")"
  R36="$(py "$K/S1636_NIGHTLY_PUSH/walk_s1636.py" "$SCR/fnew" - -)"; R36o="$(py "$K/S1636_NIGHTLY_PUSH/walk_s1636.py" "$SCR/fref" - -)"
  R32="$(py "$K/S1632_DOCTOR_MAILS/walk_s1632.py" "$SCR/fnew")"; R32o="$(py "$K/S1632_DOCTOR_MAILS/walk_s1632.py" "$SCR/fref")"
  R27="$(py "$K/S1627_DOCTOR_WIDE/walk_s1627.py" "$SCR/fnew")"; R27o="$(py "$K/S1627_DOCTOR_WIDE/walk_s1627.py" "$SCR/fref")"
  R23="$(py "$K/S1623_DOCTOR_RING/walk_s1623.py" "$SCR/fnew")"; R23o="$(py "$K/S1623_DOCTOR_RING/walk_s1623.py" "$SCR/fref")"
  MEAS="(no lab.db on this box)"; CAL="CAL (no lab.db on this box)"
  if [ -f "$LDB" ]; then                                          # D9 step 0 (read only on the live lab.db, counts and seconds only)
    MEAS="$(TZ=Asia/Kolkata timeout 120 "$SPY" -B - "$LDB" <<'EOF' 2>&1 | tail -6
import os, sqlite3, sys
p = sys.argv[1]; c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10); c.execute("PRAGMA busy_timeout=4000")
for k, n, a, m in c.execute("SELECT status, COUNT(*), ROUND(AVG(seconds),1), MAX(seconds) FROM copies WHERE status IN ('read','delta')"
                            " AND read_at >= date('now','-7 day') GROUP BY status"):
    print("STEP0 last 7 days %s: %d reads, avg %s s, longest %s s" % ("full copies" if k == "read" else "deltas", n, a, m))
print("STEP0 reads over 20 s in 7 days: %d" % c.execute("SELECT COUNT(*) FROM copies WHERE seconds > 20 AND read_at >= date('now','-7 day')").fetchone()[0])
print("STEP0 25-Dec 13:30-13:50: %s" % "; ".join("%s %s %ss" % (r[0], str(r[1])[11:16], r[2]) for r in
      c.execute("SELECT status, read_at, seconds FROM copies WHERE read_at BETWEEN '2026-12-25 13:30' AND '2026-12-25 13:50' ORDER BY read_at")))
try:
    w = os.path.getsize(p + "-wal") / 1048576.0
except OSError:
    w = 0.0
print("STEP0 lab.db %.0f MB, lab.db-wal %.1f MB now" % (os.path.getsize(p) / 1048576.0, w))
EOF
)"
    CAL="$(cd "$SCR/fnew" && DOCTOR_LAB_DB="$LDB" TZ=Asia/Kolkata timeout 120 "$SPY" -B -c 'import doctor_core as D
out = []
for nm, fn in (("lab-lock", D.check_lab_lock), ("lab-centre", D.check_lab_centre)):
    try:
        items, src = fn(D.now()); out.append("%s %d: %s" % (nm, len(items), "; ".join("%s %s" % (i["severity"], i["key"]) for i in items) or "none"))
    except D.Blind as b:
        out.append("%s blind: %s" % (nm, b))
print("CAL " + " | ".join(out))' 2>&1 | tail -1)"
    echo "$CAL" | grep -q '^CAL ' || stop "!! [3/6] the checks could not read the live lab.db: $(echo "$CAL" | cut -c1-160) - nothing installed"
    echo "$CAL" | grep -q "blind" && stop "!! [3/6] a check is blind on the live lab.db: $(echo "$CAL" | cut -c1-200) - nothing installed"
  fi
  GATH="$(cd "$SCR/fnew" && ROOT="${BUNDLE_ROOT:-/}" TZ=Asia/Kolkata timeout 300 "$SPY" -B -c 'import code_bundle as B
items, skipped, hits = B.gather()
lab = [r for r, _ in items if r.startswith("root/labdata/")]
bad = [r for r in lab if not (r.endswith(".py") or r.endswith(".sh")) or r.count("/") != 2]
print("GATHER %d files in all, %d from /root/labdata (%s)%s" % (len(items), len(lab), ", ".join(r.split("/")[-1] for r in lab[:12]),
      "; BAD %s" % bad if bad else ""))' 2>&1 | tail -1)"
  echo "$GATH" | grep -q '^GATHER ' || stop "!! [3/6] the new bundle's gather did not run: $(echo "$GATH" | cut -c1-160) - nothing installed"
  echo "$GATH" | grep -q "BAD" && stop "!! [3/6] the new bundle would carry a file it must not: $(echo "$GATH" | cut -c1-200) - nothing installed"
fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1650 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1650 on the live files) did not go red - nothing installed"
for pr in "S1647:$(passed "$R47"):$(passed "$R47o")" "S1645:$(passed "$R45"):$(passed "$R45o")" "S1637:$(passed "$R37"):$(passed "$R37o")" "S1636:$(passed "$R36"):$(passed "$R36o")" "S1632:$(passed "$R32"):$(passed "$R32o")" "S1627:$(passed "$R27"):$(passed "$R27o")" "S1623:$(passed "$R23"):$(passed "$R23o")"; do
  n="${pr#*:}"; new="${n%%:*}"; old="${n##*:}"
  [ "${new:-0}" -ge "${old:-0}" ] && [ "${old:-0}" -gt 0 ] || stop "!! [3/6] ${pr%%:*}'s walk passes fewer checks on the new file ($new) than on the live one ($old) - nothing installed"; done
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files; control red; S1647 $(passed "$R47") . S1645 $(passed "$R45") . S1637 $(passed "$R37") . S1636 $(passed "$R36") . S1632 $(passed "$R32") . S1627 $(passed "$R27") . S1623 $(passed "$R23") (each = or > live)"
echo "$MEAS" | sed 's/^/   [3\/6] /'
say "   [3/6] the checks on the live lab.db (read only): ${CAL#CAL }"
say "   [3/6] the new bundle: ${GATH#GATHER }"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
  \cp -p "$p" "$p.bak_S1650_$f" && chmod 600 "$p.bak_S1650_$f" && [ "$(m8 "$p.bak_S1650_$f")" = "$f" ] || stop "!! [4/6] the backup of $n did not read back - nothing placed"; done
CHANGED=1
for n in $NAMES; do p="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$p" "$p" && [ "$(m5 "$p")" = "$(pin "$n")" ] || restore "[4/6] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$p" "$SCR/c.pyc" >/dev/null || restore "[4/6] $n does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: doctor_core.py $(m8 "$FD/doctor_core.py") . code_bundle.py $(m8 "$SB/code_bundle.py") (backups .bak_S1650_*)"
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
