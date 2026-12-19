#!/bin/bash
# install_S1495_SALARY_MONTH_FLOW.sh -- S1495 (the parent, S741, 19-Dec-2026; his FINAL of 18:51 and 20:24). The salary month-end in six steps; the days without
# a punch on the staff's own screens.
#   Phone or PC, in Termius:  publish S1495
#   After a double-click of PUBLISH_ALL.bat:  cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1495_SALARY_MONTH_FLOW/install_S1495_SALARY_MONTH_FLOW.sh
#   [1/5] kit sums  [2/5] the ground  [3/5] both walks on made-up staff, today's files red, the new pages drawn over this server's own months (a copy, read only)
#   [4/5] backup, place, read back, compile  [5/5] register, ledger and finance restarted, health, log.     DRY=1: [1]-[3].   --undo at the end of the line.
set -u
KIT="S1495_SALARY_MONTH_FLOW"; KDIR="$(cd "$(dirname "$0")" && pwd)"; N="S1495"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; RD="${RD:-$ROOT/staff_register}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
GPORT="${GPORT:-8044}"; GSVC="${GSVC:-staff-register}"; LPORT="${LPORT:-8043}"; LSVC="${LSVC:-staff-ledger}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
EDIT="$RD/staff_register.py $ROOT/staff_ledger.py $FD/reception_home.py $FD/shavez_home.py $FD/darpan_home.py $FD/staff_home.py $FD/aaj_kaam.html $FD/owner_console.html"
NEWF="$RD/salary_month.py $RD/no_punch.py"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/$N.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
topin() { awk -v f="$1" -v o="$2" '$2==f && $3==o{print $1}' "$KDIR/TO_PINS.md5"; }          # the pin this file becomes, from the pin it has
isto() { awk -v f="$1" -v t="$2" '$2==f && $1==t{n++} END{exit !n}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$GSVC" -u "$LSVC" -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").$N"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 f b
  for f in $EDIT; do b="$f.bak_$N"; [ -f "$b" ] || continue; [ "$(m5 "$f")" = "$(m5 "$b")" ] && continue
    if swap_in "$f" "$b" "$f" && [ "$(m5 "$f")" = "$(m5 "$b")" ]; then say "   $(basename "$f") back: $(m8 "$f")"; else say "   !! $(basename "$f") NOT back"; r=1; fi; done
  for f in $NEWF; do rm -f "$f"; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restart() { for s in "$GSVC" "$LSVC" "$FSVC"; do "$SYSTEMCTL" restart "$s" || true; done; }
healths() { local g l f; g="$(wait200 "$GPORT" /register/login)"; l="$(wait200 "$LPORT" /ledger/login)"; f="$(wait200 "$FPORT" /finance/healthz)"; echo "register $g . ledger $l . finance $f"; }
GOOD="register 200 . ledger 200 . finance 200"
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart; fi
  release; rm -rf "${SCR:?}"; for f in $EDIT $NEWF; do rm -f "$(tmpn "$f")"; done
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  any=0; for f in $NEWF; do [ -f "$f" ] && any=1; done
  for f in $EDIT; do n="$(basename "$f")"; h="$(m5 "$f")"; if isto "$n" "$h"; then any=1; [ -f "$f.bak_$N" ] || stop "!! --undo: the backup of $n is not there - not undoing. Tell Claude."
    elif [ -z "$(topin "$n" "$h")" ]; then stop "!! --undo: $n is ${h:0:8}, neither $N's nor the one before it (a later kit is on top) - not undoing. Tell Claude."; fi; done
  [ $any = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restart; H="$(healths)"; FINISHED=1; release
  [ "$H" = "$GOOD" ] || { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H). What was settled, asked or approved meanwhile stays recorded."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
say "   [1/5] kit sums ok"
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer - nothing changed. Tell Claude."
all=1; for f in $EDIT $NEWF; do isto "$(basename "$f")" "$(m5 "$f")" || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $EDIT; do n="$(basename "$f")"; h="$(m5 "$f")"; [ -n "$(topin "$n" "$h")" ] || stop "!! [2/5] $n is ${h:0:8}, not a file this kit was built on - it changed since. Nothing changed. Tell Claude."; done
for f in $NEWF; do [ ! -e "$f" ] || isto "$(basename "$f")" "$(m5 "$f")" || stop "!! [2/5] $f is already there and is not this kit's - nothing changed. Tell Claude."; done
[ -f "${LR_DB:-$RD/staff_register.db}" ] || stop "!! [2/5] the register's database is not there - nothing changed. Tell Claude."
say "   [2/5] the ground: eight files at the pins this kit was built on"
mkdir -p "$SCR/new/staff_register" "$SCR/old/staff_register"
for f in $EDIT; do n="$(basename "$f")"; h="$(m5 "$f")"; py "$KDIR/patch_s1495.py" "$f" "$SCR/new/$n" | grep -q "^patched $n" || stop "!! [3/5] $n could not be edited - nothing installed. Tell Claude."
  [ "$(m5 "$SCR/new/$n")" = "$(topin "$n" "$h")" ] || stop "!! [3/5] $n did not come out as pinned - nothing installed. Tell Claude."; done
for x in old new; do for f in "$ROOT"/att_month_report.py "$ROOT"/att_core.py "$ROOT"/att_scenario.py "$ROOT"/staff_ledger.py; do \cp "$f" "$SCR/$x/" 2>/dev/null || stop "!! [3/5] $f is not there - nothing installed"; done
  for f in "$RD"/*.py; do case "$f" in *.bak*) ;; *) \cp "$f" "$SCR/$x/staff_register/";; esac; done; done
(cd "$KDIR" && \cp salary_month.py no_punch.py "$SCR/new/staff_register/"); for f in $NEWF; do rm -f "$SCR/old/staff_register/$(basename "$f")"; done
mv "$SCR/new/staff_register.py" "$SCR/new/staff_register/staff_register.py"
py "$KDIR/patch_s1495.py" "$ROOT/staff_ledger.py" "$SCR/new/staff_ledger.py" >/dev/null
for w in "walk_s1495.py:WALK S1495: 56 of 56 green" "walk_np.py:WALK NP: 26 of 26 green"; do
  W="$(py "$KDIR/${w%%:*}" "$SCR/new")"; echo "$W" | grep -qxF "${w#*:}" || { echo "$W" | grep -E "^RED|Error" | head -6 | cut -c1-200; stop "!! [3/5] ${w%%:*} is not green - nothing installed. Send a photo of this screen to Claude."; }
  C="$(py "$KDIR/${w%%:*}" "$SCR/old" | grep -xF "${w#*:}")"; [ -z "$C" ] || stop "!! [3/5] the control (today's files) is green too - nothing installed. Tell Claude."; done
LS="$(py -c 'import datetime,runpy,sys
D=datetime.date
class F(D):
    @classmethod
    def today(c): return D(2026,11,15)
datetime.date=F; sys.argv=[sys.argv[1],"--selftest"]; runpy.run_path(sys.argv[0],run_name="__main__")' "$SCR/new/staff_ledger.py" | tail -1)"
case "$LS" in "SELFTEST PASSED"*) ;; *) stop "!! [3/5] the staff ledger's own selftest: $(echo "$LS" | cut -c1-140) - nothing installed. Tell Claude.";; esac
RS="$(cd "$SCR/new/staff_register" && SR_DB_PATH="$SCR/st.db" py "$SCR/new/staff_register/staff_register.py" --selftest | grep -c '^SELFTEST OK')"
[ "$RS" = 1 ] || stop "!! [3/5] the staff register's own selftest is not OK - nothing installed. Tell Claude."
say "   [3/5] walks 56/56 and 26/26 on made-up staff, today's files red; both selftests green"
LRV="$(py "$KDIR/liveread_s1495.py" "$SCR/new" "$RD" "$SCR")"; echo "$LRV" | grep '^   ' | cut -c1-160
echo "$LRV" | grep -qx "LIVEREAD S1495: OK" || { echo "$LRV" | tail -2 | cut -c1-400; stop "!! [3/5] the new pages over this server's own months are not right - nothing installed. Send a photo of this screen to Claude."; }
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for f in $EDIT; do b="$f.bak_$N"; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m5 "$b")" = "$(m5 "$f")" ] || stop "!! [4/5] the backup of $(basename "$f") did not read back - nothing placed"; done
CHANGED=1
for f in $NEWF; do n="$(basename "$f")"; swap_in "$f" "$KDIR/$n" "$RD/staff_register.py" && isto "$n" "$(m5 "$f")" || restore "[4/5] $n did not read back"; done
for f in $EDIT; do n="$(basename "$f")"; s="$SCR/new/$n"; [ "$n" = staff_register.py ] && s="$SCR/new/staff_register/$n"; t="$(topin "$n" "$(m5 "$f.bak_$N")")"
  # the backup is mode 600; the live file keeps its own mode, taken from itself before the swap
  swap_in "$f" "$s" "$f" && [ "$(m5 "$f")" = "$t" ] || restore "[4/5] $n did not read back"; done
for f in $EDIT $NEWF; do case "$f" in *.py) py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $(basename "$f") does not compile in place";; esac; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: ten files (backups .bak_$N)"
T0="$(date +%s)"; restart; H="$(healths)"
[ "$H" = "$GOOD" ] || restore "[5/5] after the restart: $H"
J="$(hz "$GPORT" /register/nopunch.js)"; [ "$J" = 200 ] || restore "[5/5] the new script does not answer: $J"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|not installed|NOT mounted|NOT opened|home_frame NOT" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
say "$KIT: INSTALLED. Undo: the same line with --undo at its end"
