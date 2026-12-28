#!/bin/bash
# install_S1702_SPEED_REACH_PAGES.sh -- S1702 (the parent, S804, 28-Dec-2026; the owner 07:27 'yes' to the three doctor-plan items).
#   /root/portal/home_frame.py   10de5c26 -> TO: a page sent straight from a file (/finance/review, /finance/darpan/kal) gets its Back strip;
#       a signed-in page that gets a strip is always sent whole (never the browser's old copy without it).
#   /root/portal/login_walk.py   c303328c -> TO: only a page is judged for a way back (the app's manifest is not a page).
#   /root/portal/ring_common.py  ce428b2c -> TO: each login's pushes today, tried and reached, counted in /root/portal/push_outcomes.json.
#   /root/finance/doctor_core.py 2bfe3c6e -> TO: the check 'speed'; staff-push adds 'messages reached none of a person's phones'.
#   /root/wa/clinic_health_report.py ba55ee8e -> TO: the 08:00 mail prints yesterday's page speed.
#   /root/portal/speed_probe.py  (new): seven pages timed as the owner every 5 min 08:00-20:55; root's crontab gains its one line.
#   [1/5] kit sums [2/5] the ground [3/5] walk_s1702 green on the new files, red on the live ones; S1694's and S1700's walks kept
#   [4/5] backups, place, read back, compile, the cron line [5/5] finance, portal, register, ledger restarted, health, the logs; one probe run.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1702_SPEED_REACH_PAGES/install_S1702_SPEED_REACH_PAGES.sh --undo
set -u
KIT="S1702_SPEED_REACH_PAGES"; KDIR="$(cd "$(dirname "$0")" && pwd)"; TAG="S1702"
ROOT="${ROOT:-/root}"; SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; BAKDIR="${BAKDIR:-/root/deploy}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
SVCS="${SVCS:-clinic-finance:8106:/finance/healthz clinic-portal:8099:/portal/health staff-register:8044:/register/login staff-ledger:8043:/ledger/login}"
NAMES="home_frame.py login_walk.py ring_common.py doctor_core.py clinic_health_report.py"
path_of() { case "$1" in doctor_core.py) echo "$ROOT/finance/$1";; clinic_health_report.py) echo "$ROOT/wa/$1";; *) echo "$ROOT/portal/$1";; esac; }
from_of() { case "$1" in home_frame.py) echo 10de5c26;; login_walk.py) echo c303328c;; ring_common.py) echo ce428b2c;; doctor_core.py) echo 2bfe3c6e;; clinic_health_report.py) echo ba55ee8e;; esac; }
NEW="$ROOT/portal/speed_probe.py"; CRONLINE="$KDIR/cron_line_in.txt"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1702_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; STAMP="$(date +%Y%m%d_%H%M%S)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
cl() { if [ -n "${CRON_FILE:-}" ]; then cat "$CRON_FILE"; else crontab -l 2>/dev/null; fi; }
cw() { if [ -n "${CRON_FILE:-}" ]; then cat "$1" > "$CRON_FILE"; else crontab "$1"; fi; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in $SVCS; do journalctl -u "${s%%:*}" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait2() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); case "$h" in 200|302) break;; esac; done; echo "$h"; }
healths() { local o="" s n p u; for s in $SVCS; do n="${s%%:*}"; p="${s#*:}"; u="${p#*:}"; p="${p%%:*}"; o="$o $n $(wait2 "$p" "$u")"; done; echo "${o# }"; }
restarts() { local s; for s in $SVCS; do "$SYSTEMCTL" restart "${s%%:*}" || true; done; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1702"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { local okk=0 n p f
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] && continue
    if [ "$(m8 "$p.bak_${TAG}_$f")" = "$f" ] && swap_in "$p.bak_${TAG}_$f" "$p.bak_${TAG}_$f" "$p" && [ "$(m8 "$p")" = "$f" ]; then say "   $n back: $f"
    else say "   !! $n NOT back: $(m8 "$p")"; okk=1; fi; done
  if [ -f "$NEW" ]; then rm -f "$NEW" && say "   speed_probe.py taken away" || okk=1; fi
  cl > "$SCR/c_now.txt"; if grep -qxF -f "$CRONLINE" "$SCR/c_now.txt"; then grep -vxF -f "$CRONLINE" "$SCR/c_now.txt" > "$SCR/c_out.txt"
    cw "$SCR/c_out.txt" && say "   the cron line taken out" || okk=1; fi
  [ "$okk" = 0 ] && CHANGED=0; return $okk; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES speed_probe.py; do rm -f "$(dirname "$(path_of "$n")")/.$n.s1702"; done; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1; echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 600 "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  take_lock "--undo:" undo
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] || [ "$(m8 "$p.bak_${TAG}_$f")" = "$f" ] || stop "!! --undo: the backup of $n is not $f - not undoing. Tell Claude."; done
  CHANGED=1; cl > "$SCR/c_b.txt"; \cp "$SCR/c_b.txt" "$BAKDIR/crontab_before_${TAG}_undo_$STAMP.txt" 2>/dev/null
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release; say "$KIT: UNDONE (five files back, speed_probe.py and its cron line gone; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES speed_probe.py; do [ -n "$(pin "$n")" ] && [ "$(m5 "$KDIR/to/$n")" = "$(pin "$n")" ] || stop "!! [1/5] the kit's $n is not as built - nothing installed"; done
[ "$(wc -l < "$CRONLINE")" = 1 ] || stop "!! [1/5] the kit's cron line is not one line - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
cl > "$SCR/cron_now.txt"; [ -s "$SCR/cron_now.txt" ] || stop "!! [2/5] root's crontab reads empty - nothing changed. Tell Claude."
HAS=$(grep -cxF -f "$CRONLINE" "$SCR/cron_now.txt")
all_in=1; for n in $NAMES speed_probe.py; do [ "$(m5 "$(dirname "$(path_of "$n")")/$n")" = "$(pin "$n")" ] || all_in=0; done
[ "$all_in" = 1 ] && [ "$HAS" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do p="$(path_of "$n")"; [ "$(m8 "$p")" = "$(from_of "$n")" ] || stop "!! [2/5] $p is $(m8 "$p"), not $(from_of "$n") - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ -e "$NEW" ] && stop "!! [2/5] $NEW is already there - nothing changed. Tell Claude."
[ "$HAS" = 0 ] || stop "!! [2/5] root's crontab already holds the probe's line - nothing changed. Tell Claude."
grep -q "speed_probe" "$SCR/cron_now.txt" && stop "!! [2/5] root's crontab names speed_probe in another line - nothing changed. Tell Claude."
say "   [2/5] the ground: home_frame 10de5c26 . login_walk c303328c . ring_common ce428b2c . doctor_core 2bfe3c6e . health report ba55ee8e . no probe yet"
mkdir -p "$SCR/new" "$SCR/live"
for n in $NAMES speed_probe.py; do \cp "$KDIR/to/$n" "$SCR/new/"; py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] to/$n does not compile here - nothing installed"; done
for n in $NAMES; do \cp "$(path_of "$n")" "$SCR/live/"; done; \cp "$KDIR/to/speed_probe.py" "$SCR/live/"
W="$(py "$KDIR/walk_s1702.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1702.py" "$SCR/live")"
allgreen "$W" || { echo "$W" | grep FAIL | head -4 | cut -c1-200; stop "!! [3/5] walk_s1702 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1702 on the live files) did not go red - nothing installed"
R0="$(py "$KDIR/walk_s1700.py" "$SCR/new/home_frame.py")"; R1="$(py "$KDIR/walk_s1694.py" "$SCR/new/home_frame.py" "$SCR/new/login_walk.py")"
allgreen "$R0" && allgreen "$R1" || { echo "$R0$R1" | grep FAIL | head -4 | cut -c1-200; stop "!! [3/5] the S1700 / S1694 walks are not green on the new files - nothing installed"; }
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1 | awk '{print $2" "$3}') on the new files, the live ones red; $(echo "$R0" | grep '^RESULT' | awk '{print $2" "$3}'), $(echo "$R1" | grep '^RESULT' | awk '{print $2" "$3}') kept"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/5]" install
for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
  \cp -p "$p" "$p.bak_${TAG}_$f" && chmod 600 "$p.bak_${TAG}_$f" && [ "$(m8 "$p.bak_${TAG}_$f")" = "$f" ] || stop "!! [4/5] the backup of $n did not read back - nothing placed"; done
\cp "$SCR/cron_now.txt" "$BAKDIR/crontab_before_${TAG}_$STAMP.txt" || stop "!! [4/5] could not back up root's crontab - nothing placed"
CHANGED=1
for n in $NAMES; do p="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$p" "$p" && [ "$(m5 "$p")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"; done
swap_in "$KDIR/to/speed_probe.py" "$(path_of login_walk.py)" "$NEW" && chmod 644 "$NEW" && [ "$(m5 "$NEW")" = "$(pin speed_probe.py)" ] || restore "[4/5] speed_probe.py did not read back"
for n in $NAMES speed_probe.py; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$(dirname "$(path_of "$n")")/$n" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
{ cat "$SCR/cron_now.txt"; cat "$CRONLINE"; } > "$SCR/cron_after.txt"
cw "$SCR/cron_after.txt" || restore "[4/5] the new crontab was refused"
cl > "$SCR/cron_read.txt"; cmp -s "$SCR/cron_read.txt" "$SCR/cron_after.txt" || restore "[4/5] the crontab did not read back as written"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: home_frame $(m8 "$(path_of home_frame.py)") . login_walk $(m8 "$(path_of login_walk.py)") . ring_common $(m8 "$(path_of ring_common.py)") . doctor_core $(m8 "$(path_of doctor_core.py)") . health report $(m8 "$(path_of clinic_health_report.py)") . speed_probe $(m8 "$NEW") . cron line in"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE " (000|5[0-9][0-9]|404)( |$)" && restore "[5/5] after the restarts: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|home_frame NOT loaded|dialogs NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
PR=""; [ -z "${NO_PROBE:-}" ] && PR="$(cd "$SCR" && timeout 300 "$SPY" -B "$NEW" 2>&1 | tail -1 | cut -c1-200)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the logs clean"
[ -n "$PR" ] && say "   one probe run: $PR"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
