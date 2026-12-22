#!/bin/bash
# install_S1546_ABSENCE_COVER.sh -- S1546 (the parent, S755, 22-Dec-2026; the owner's BUILD 13:54, D1602). Work passes on when someone is absent. OFF at install.
#   NEW /root/finance/cover.py . /root/finance/home_foot.py . /root/finance/task_desk.html . /root/finance/aaj_kaam.py . one crontab line . one role row (Ranjit: slips viewer, as Sukhveer).
#   [1/5] kit sums  [2/5] the ground  [3/5] the walk on a copy, today's punches read only  [4/5] backup, place, read back, compile, the role, the crontab line  [5/5] the finance app restarted, health, doors, log.
#   DRY=1: [1]-[3].   --undo: bash /root/deploy/repo/deploy_kits/S1546_ABSENCE_COVER/install_S1546_ABSENCE_COVER.sh --undo   (its tables stay)
set -u
KIT="S1546_ABSENCE_COVER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; PD="${PD:-$ROOT/portal}"; WA="${WA:-$ROOT/wa}"; RA="${RA:-$WA/recordings-archive}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; FD="${FD:-$ROOT/finance}"; BD="${BD:-$ROOT/state_backup}"
GPORT="${GPORT:-8044}"; GSVC="${GSVC:-staff-register}"
FILES="$FD/cover.py:ABSENT $FD/home_foot.py:c34f82a5 $FD/task_desk.html:d41e4909 $FD/aaj_kaam.py:5bbeb6ef"
CRON="${CRONTAB_CMD:-crontab}"; TAG="# S1546_COVER"
LINE='*/5 7-21 * * * sleep 25; [ -e /root/finance/_off/ALL_OFF ] || (cd /root/finance && TZ=Asia/Kolkata flock -n /tmp/s1546_cover.lock /root/wa/venv/bin/python3 -B /root/finance/cover.py --sweep >> /root/finance/cover.log 2>&1) # S1546_COVER'
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
cron_off() { [ "$(cronn)" = 0 ] && return 0; local n; n=$($CRON -l | wc -l); $CRON -l | grep -vF "$TAG" > "$SCR/cron.off" && [ "$(wc -l < "$SCR/cron.off")" = "$((n-1))" ] && $CRON "$SCR/cron.off" && [ "$(cronn)" = 0 ] && say "   the crontab line is out"; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1546_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$RSVC" -u "$GSVC" -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1546"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && { if [ -f "$3" ]; then chmod --reference="$3" "$t" && chown --reference="$3" "$t"; else chmod 600 "$t"; fi; } && mv -f "$t" "$1"; }
role() { "$SPY" -B - "$FD/finance.db" "$1" <<'PYR'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
q = "SELECT COUNT(*) FROM unit_role WHERE unit='slips' AND lower(username)='ranjit' AND active=1"
if sys.argv[2] == "on" and not c.execute(q).fetchone()[0]:
    c.execute("INSERT INTO unit_role (unit, username, role, active, note) VALUES ('slips','ranjit','viewer',1,'S1546 Report baaki, as Sukhveer has it')")
if sys.argv[2] == "off":
    c.execute("DELETE FROM unit_role WHERE unit='slips' AND lower(username)='ranjit' AND note LIKE 'S1546 %'")
c.commit(); print("ROLE %d" % c.execute(q).fetchone()[0])
PYR
}
put_back() { local r=0 e f p b x=""; role off >/dev/null || r=1; cron_off || { say "   !! the crontab line is NOT out"; r=1; }
  for e in $FILES; do x="$e $x"; done                          # the callers first, then what they call
  for e in $x; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1546_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$p" = ABSENT ]; then mv -f "$f" "$f.undone_S1546" && say "   $(basename "$f") taken away (kept as .undone_S1546)" || r=1; continue; fi
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1546's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "finance [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%:*}")" ] || stop "!! [1/5] no pin for ${e%:*} - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask, requests' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer with flask and requests - nothing changed. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; h="$(m8 "$f")"; [ "$h" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $h, not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/5] the ground: three files at their pins, one is new"
mkdir -p "$SCR/new"
for e in $FILES; do n="$(basename "${e%:*}")"; \cp "$KDIR/$n" "$SCR/new/"; [ "$(m5 "$SCR/new/$n")" = "$(pin "$n")" ] || stop "!! [3/5] $n is not as pinned - nothing installed"; done
"$SPY" -B -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b)' "$FD/finance.db" "$SCR/copy.db" || stop "!! [3/5] the database copy - nothing installed"
W="$(PYTHONPATH="$ROOT/shared" py "$KDIR/walk_s1546.py" "$SCR/new" "$FD" "$PD" "${ATTCORE:-$ROOT/att_core.py}" "$SCR/copy.db")"; rm -f "$SCR"/copy.db*
echo "$W" | grep -E '^   live|RED' | head -8 | cut -c1-170
echo "$W" | tail -1 | grep -qE '^WALK ([0-9]+)/\1$' || stop "!! [3/5] $(echo "$W" | tail -1 | cut -c1-140) - nothing installed. Send a photo of this screen to Claude."
W="$(cd "$SCR" && PYTHONPATH="$SCR/new:$FD:$ROOT/shared" TZ=Asia/Kolkata PYTHONDONTWRITEBYTECODE=1 "$SPY" -W ignore -B "$SCR/new/cover.py" --status --db "$FD/finance.db" 2>&1)"
echo "$W" | cut -c1-120; echo "$W" | tail -1 | grep -q '^COVER ' || stop "!! [3/5] today's punches could not be read - nothing installed. Send a photo of this screen to Claude."
[ "$(cronn)" = 0 ] || stop "!! [3/5] the crontab already holds a $TAG line - nothing installed. Tell Claude."
say "   [3/5] ready"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1546_$p"; [ "$p" = ABSENT ] && continue; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  case "$n" in *.py) :;; *) continue;; esac
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "$(role on)" = "ROLE 1" ] || restore "[4/5] Ranjit's Report baaki"
$CRON -l > "$FD/.crontab_before_S1546" 2>/dev/null; chmod 600 "$FD/.crontab_before_S1546"; [ -s "$FD/.crontab_before_S1546" ] || restore "[4/5] the crontab could not be read"
{ cat "$FD/.crontab_before_S1546"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && [ "$(cronn)" = 1 ] || restore "[4/5] the crontab line"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1546_*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "finance [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
slog | grep -q "cover mounted S1546" || restore "[5/5] the log does not say that cover.py is mounted"
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in "$FPORT /finance/cover" "$FPORT /finance/cover/api/box" "$FPORT /finance/cover/api/box.js" "$FPORT /finance/tasks" "$FPORT /finance/aaj" "$FPORT /finance/mine"; do c="$(hz $d)"; case "$c" in 404|5??|000) restore "[5/5] the door ${d#* } answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean . the switch is OFF: https://followup.dr-manoj.in/finance/cover"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
