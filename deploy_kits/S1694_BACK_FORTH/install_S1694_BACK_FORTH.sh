#!/bin/bash
# install_S1694_BACK_FORTH.sh -- S1694 (the parent, S804, 27-Dec-2026; his words 13:28 / 13:30: "back and forth flow shd be everywhere, please
#   ensure" and "make it shavez morning task, on his portal with proper navigation"). Carries S1695's morning match (folded in: one install).
#   /root/portal/home_frame.py e8d5e206 -> TO: Back / Home / Forward on every page -- the owner's pill (finance, portal, register, ledger), the staff's
#       Wapas / Home / Aage inside their own bars; the tab's trail in sessionStorage (paths only). Switch: /root/finance/_off/S1694.
#   /root/portal/login_walk.py 0c8d4b5e -> TO: the 05:45 walk raises S3 'A page has no Back button' for a page with no way back.
#   /root/finance/aaj_seed.py 3deb06a5 -> TO: Shavez's line 'Morning match: kal ka din band kijiye' ON (it opens the day itself).
#   /root/finance/clinic_money.py a0064d19 -> TO: a closed day sends a staff login back to Aaj ka kaam (link + 2.5 s).
#   DUTY_MAP.json v40 comes with the publish (/root/deploy/repo): [shavez.match_check] counts clinic days from 26-Dec not closed; reception's
#       first pass [alisha.match_first_pass] retired (reads 0) -- the console's '67 days' line goes.
#   [1/5] kit sums  [2/5] the ground (four files, the map v40)  [3/5] walk_s1694 + walk_s1695 green on the new files, red on the live ones;
#   S1687's and S1674's walks green on the new login_walk  [4/5] backup, place, read back, compile  [5/5] finance, portal, register and the
#   ledger restarted (seconds each), health, the logs, Shavez's line read from finance.db read-only.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1694_BACK_FORTH/install_S1694_BACK_FORTH.sh --undo   (the map stays v40; reception's line stays off)
set -u
KIT="S1694_BACK_FORTH"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
REPO="${REPO:-/root/deploy/repo}"; MAP="${MAP:-$REPO/claude_code_briefs/DUTY_MAP.json}"; DB="${DB:-$ROOT/finance/finance.db}"
K87="${K87:-$REPO/deploy_kits/S1687_WALK_GUARD_TABLES}"; K74="${K74:-$REPO/deploy_kits/S1674_LOGIN_WALK_CALIBRATE}"
SVCS="${SVCS:-clinic-finance:8106:/finance/healthz clinic-portal:8099:/portal/health staff-register:8044:/register/login staff-ledger:8043:/ledger/login}"
NAMES="home_frame.py login_walk.py aaj_seed.py clinic_money.py"
path_of() { case "$1" in home_frame.py|login_walk.py) echo "$ROOT/portal/$1";; aaj_seed.py|clinic_money.py) echo "$ROOT/finance/$1";; esac; }
from_of() { case "$1" in home_frame.py) echo e8d5e206;; login_walk.py) echo 0c8d4b5e;; aaj_seed.py) echo 3deb06a5;; clinic_money.py) echo a0064d19;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1694_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in $SVCS; do journalctl -u "${s%%:*}" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait2() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); case "$h" in 200|302) break;; esac; done; echo "$h"; }
healths() { local o="" s n p u; for s in $SVCS; do n="${s%%:*}"; p="${s#*:}"; u="${p#*:}"; p="${p%%:*}"; o="$o $n $(wait2 "$p" "$u")"; done; echo "${o# }"; }
restarts() { local s; for s in $SVCS; do "$SYSTEMCTL" restart "${s%%:*}" || true; done; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1694"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { local okk=0 n p f
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] && continue
    if [ "$(m8 "$p.bak_S1694_$f")" = "$f" ] && swap_in "$p.bak_S1694_$f" "$p.bak_S1694_$f" "$p" && [ "$(m8 "$p")" = "$f" ]; then say "   $n back: $f"
    else say "   !! $n NOT back: $(m8 "$p")"; okk=1; fi; done
  [ "$okk" = 0 ] && CHANGED=0; return $okk; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do p="$(path_of "$n")"; rm -f "$(dirname "$p")/.$n.s1694"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }
mk_seed_dir() { mkdir -p "$SCR/$1" && \cp "$2" "$SCR/$1/aaj_seed.py"; }

if [ "${1:-}" = "--undo" ]; then
  n_in=0; for n in $NAMES; do [ "$(m8 "$(path_of "$n")")" = "$(from_of "$n")" ] || n_in=1; done
  [ "$n_in" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] || [ "$(m8 "$p.bak_S1694_$f")" = "$f" ] || stop "!! --undo: the backup of $n is not $f - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release; say "$KIT: UNDONE (the four files back; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ -n "$(pin "$n")" ] && [ "$(m5 "$KDIR/to/$n")" = "$(pin "$n")" ] || stop "!! [1/5] to/$n is not as built - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
all_in=1; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(pin "$n")" ] || all_in=0; done
[ "$all_in" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do p="$(path_of "$n")"; [ "$(m8 "$p")" = "$(from_of "$n")" ] || stop "!! [2/5] $p is $(m8 "$p"), not $(from_of "$n") - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ "$(m5 "$MAP")" = "$(pin DUTY_MAP_v40.txt)" ] || stop "!! [2/5] the duty map is $(m8 "$MAP"), not v40 - run the publish first (PUBLISH_ALL.bat on your PC). Nothing changed."
[ -f "$DB" ] || stop "!! [2/5] $DB is not there - nothing changed. Tell Claude."
say "   [2/5] the ground: home_frame e8d5e206 . login_walk 0c8d4b5e . aaj_seed 3deb06a5 . clinic_money a0064d19 . the map v40"
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] to/$n does not compile here - nothing installed"; done
mk_seed_dir new "$KDIR/to/aaj_seed.py"; mk_seed_dir old "$(path_of aaj_seed.py)"
W="$(py "$KDIR/walk_s1694.py" "$KDIR/to/home_frame.py" "$KDIR/to/login_walk.py")"
WC="$(py "$KDIR/walk_s1694.py" "$(path_of home_frame.py)" "$(path_of login_walk.py)")"
M="$(py "$KDIR/walk_s1695.py" "$SCR/new" "$KDIR/to/clinic_money.py" "$MAP")"
MC="$(py "$KDIR/walk_s1695.py" "$SCR/old" "$(path_of clinic_money.py)" "$MAP")"
allgreen "$W" || { echo "$W" | grep FAIL | head -4 | cut -c1-200; stop "!! [3/5] walk_s1694 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1694 on the live files) did not go red - nothing installed"
allgreen "$M" || { echo "$M" | grep FAIL | head -4 | cut -c1-200; stop "!! [3/5] walk_s1695 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$MC" && stop "!! [3/5] the control (walk_s1695 on the live files) did not go red - nothing installed"
R87="(S1687's walk not found)"; R74="(S1674's walk not found)"
if [ -f "$K87/walk_s1687.py" ]; then W87="$(py "$K87/walk_s1687.py" "$KDIR/to/login_walk.py")"; allgreen "$W87" || stop "!! [3/5] S1687's walk is not green on the new login_walk - nothing installed"; R87="$(echo "$W87" | grep '^RESULT' | tail -1 | awk '{print $2" "$3}')"; fi
if [ -f "$K74/walk_s1674.py" ]; then W74="$(py "$K74/walk_s1674.py" "$KDIR/to/login_walk.py" "$ROOT/portal/clinic_sso.py" "$ROOT/finance/doctor_core.py")"; allgreen "$W74" || stop "!! [3/5] S1674's walk is not green on the new login_walk - nothing installed"; R74="$(echo "$W74" | grep '^RESULT' | tail -1 | awk '{print $2" "$3}')"; fi
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1 | awk '{print $2" "$3}') . $(echo "$M" | grep '^RESULT' | tail -1 | awk '{print $2" "$3}') on the new files, the live ones red; $R87 . $R74 kept"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
  \cp -p "$p" "$p.bak_S1694_$f" && chmod 600 "$p.bak_S1694_$f" && [ "$(m8 "$p.bak_S1694_$f")" = "$f" ] || stop "!! [4/5] the backup of $n did not read back - nothing placed"; done
CHANGED=1
for n in $NAMES; do p="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$p" "$p" && [ "$(m5 "$p")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$p" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: home_frame $(m8 "$(path_of home_frame.py)") . login_walk $(m8 "$(path_of login_walk.py)") . aaj_seed $(m8 "$(path_of aaj_seed.py)") . clinic_money $(m8 "$(path_of clinic_money.py)")"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE " (000|5[0-9][0-9]|404)( |$)" && restore "[5/5] after the restarts: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|home_frame NOT loaded|dialogs NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LN="$(py -c "import json,sqlite3,sys; m=json.load(open(sys.argv[1],encoding='utf-8')); q=[d['due_sql'] for d in m['duties'] if d['id']=='shavez.match_check'][0]
c=sqlite3.connect('file:%s?mode=ro' % sys.argv[2], uri=True, timeout=10); n,s=c.execute(q).fetchone(); print('SHAVEZ line: %s day(s) to close%s' % (n, (' since '+s) if s else ''))" "$MAP" "$DB")"
echo "$LN" | grep -q '^SHAVEZ line' || restore "[5/5] Shavez's line could not be read: $(echo "$LN" | tail -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the logs clean . $LN"
say "   Switch: touch /root/finance/_off/S1694 (Back / Forward off; the bars as before)"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
