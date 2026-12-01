#!/bin/bash
# =============================================================================
#  install_S1038_SIGNIN_DOOR.sh · kit S1038 (01-Dec-2026, the parent's session 587) · AF-43 of the weekly audit (his word 11:11 IST)
#   NEW /root/portal/signin_guard.py              : the sign-in doors count wrong passwords; 5 for one name from one address in
#                                                    15 min (20 from one address, 20 for one name in an hour) -> a 15-minute pause
#   /root/portal/clinic_users.py        2e85a7c8  : a password change / a switch-off stamps that person's own "tokens_from"
#   /root/portal/clinic_sso.py          6344e09c  : every app refuses a sign-in issued before it (or a person no longer there / off)
#   /root/portal/portal.py              12f60b11  : /portal/login counted and paused; a reset says "signed out on every device"
#   /root/staff_register/staff_register.py eccef586 : /register/login counted and paused; its session ends on a password change
#   /root/wa/clinic_health_report.py    02b909e7  : one line "SIGN-INS (24h)" in the daily health mail (ATTENTION on a pause)
#  Nothing deleted; no crontab line; the record /root/portal/signin_log.db is made by the first sign-in.
#  Restarts the six services that read clinic_sso: clinic-portal, clinic-finance, staff-register, assetapp,
#  attendance-dashboard, staff-ledger.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1038kit && \cp -rp /root/deploy/repo/deploy_kits/S1038_SIGNIN_DOOR /tmp/s1038kit && bash /tmp/s1038kit/install_S1038_SIGNIN_DOOR.sh
#  (DRY=1 before bash: every gate and the walks + control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1038_SIGNIN_DOOR"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
SVCS=(clinic-portal clinic-finance staff-register assetapp attendance-dashboard staff-ledger)
FILES=("portal/clinic_users.py 2e85a7c85d047d400b0417e7aca9f3b7" "portal/clinic_sso.py 6344e09c07c0506924d19824d5604b3a"
       "portal/portal.py 12f60b11df1a94fb3634cc675011e976" "staff_register/staff_register.py eccef586473c5648f8647347e8c8ceeb"
       "wa/clinic_health_report.py 02b909e77fb6aa51286dc2973da5e8fd")
NEWF="portal/signin_guard.py"
WALK_MIN="${WALK_MIN:-29}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1038_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/to/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1038"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; rm -f "$(stg "$NEWF")"; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart_all() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1038_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1038_$STAMP"
  restart_all || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: portal $(wait200 8099 /portal/login), finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "RESULT "*" GREEN") a=${r#RESULT }; a=${a% GREEN}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$2" ];; *) false;; esac; }
mkwalk() { # $1 = folder; $2 = new|old -- only what the walk needs: never a config, the user store or the record (the walk refuses them)
  mkdir -p "$1/portal" "$1/staff_register" "$1/wa" || return 1
  \cp -p "$ROOT/portal/clinic_sso.py" "$ROOT/portal/clinic_users.py" "$ROOT/portal/portal.py" "$1/portal/" || return 1
  [ -f "$ROOT/portal/tile_grants.json" ] && \cp -p "$ROOT/portal/tile_grants.json" "$1/portal/"
  for f in "$ROOT"/staff_register/*.py; do case "$(basename "$f")" in *_config.py) ;; *) \cp -p "$f" "$1/staff_register/" || return 1;; esac; done
  \cp -p "$ROOT/wa/clinic_health_report.py" "$1/wa/" || return 1
  if [ "$2" = new ]; then \cp -p "$KDIR"/to/clinic_sso.py "$KDIR"/to/clinic_users.py "$KDIR"/to/portal.py "$KDIR"/to/signin_guard.py "$1/portal/" &&
    \cp -p "$KDIR/to/staff_register.py" "$1/staff_register/" && \cp -p "$KDIR/to/clinic_health_report.py" "$1/wa/"; fi; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "$NEWF -"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - the six files are at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -e "$ROOT/$NEWF" ] && stop "!! [2/6] $ROOT/$NEWF already exists (not this kit's) - STOP, nothing installed. Tell Claude."
for f in to/clinic_users.py to/clinic_sso.py to/portal.py to/signin_guard.py to/staff_register.py to/clinic_health_report.py walk_s1038.py make_s1038.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
say "[2/6] the five files at their FROM pins, signin_guard.py not there yet; the kit compiles"
# [3/6] remade from the live bytes = the kit; the selftests; the walk on copies (twice); the control (red at P01)
mkdir -p "$SCR/live" || stop "!! [3/6] cannot make the scratch folders - nothing installed"
for e in "${FILES[@]}"; do \cp -p "$ROOT/${e%% *}" "$SCR/live/" || stop "!! [3/6] could not copy the live files - nothing installed"; done
MK=$(py "$KDIR/make_s1038.py" "$SCR/live" "$KDIR" "$SCR/remade") || { echo "$MK" | tail -2; stop "!! [3/6] make_s1038.py refused the live files - nothing installed"; }
for e in "${FILES[@]}" "$NEWF -"; do n="${e%% *}"; [ "$(m5 "$SCR/remade/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [3/6] $(basename "$n") remade from the live bytes is not the kit's file - nothing installed"; done
ST1=$(py "$KDIR/to/clinic_users.py" --file "$SCR/st_users.json" selftest | tail -1)
[ "$ST1" = "clinic_users S1038 selftest: 9/9 PASSED" ] || stop "!! [3/6] clinic_users selftest: $ST1 - nothing installed"
ST2=$(cd /tmp && CLINIC_SSO_SECRET=selftest-only TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B "$KDIR/to/clinic_sso.py" --selftest 2>&1 | tail -1)
[ "$ST2" = "clinic_sso S1038 selftest: 7/7 PASSED" ] || stop "!! [3/6] clinic_sso selftest: $ST2 - nothing installed"
mkwalk "$SCR/new" new && mkwalk "$SCR/old" old || stop "!! [3/6] could not copy the code for the walk - nothing installed"
W1=$(py "$KDIR/walk_s1038.py" "$SCR/new" "$SCR/st1"); R1=$(echo "$W1" | tail -1)
walkok "$W1" "$WALK_MIN" || { echo "$W1" | grep -E "^FAIL|Error|REFUSED" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1038.py" "$SCR/new" "$SCR/st2"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1038.py" "$SCR/old" "$SCR/st0"); { walkok "$W0" 1 || ! echo "$W0" | grep -q "^FAIL P01"; } && stop "!! [3/6] the control on the live files did not go red at P01 - nothing installed"
rm -rf "$SCR/st0" "$SCR/st1" "$SCR/st2"
say "[3/6] remade from the live bytes = the kit; selftests 9/9 + 7/7; the walk through the real doors (made-up users): $R1, twice; the control red at P01"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
p0=$(hz 8099 /portal/login); f0=$(hz 8106 /finance/healthz)
[ "$p0" = 200 ] && [ "$f0" = 200 ] || stop "!! [4/6] before the install portal $p0 / finance $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1038_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
S="$(stg "$NEWF")"; { cat "$(kf "$NEWF")" > "$S" && chmod 644 "$S" && [ "$(m5 "$S")" = "$(to_of "$NEWF")" ]; } || stop "!! [4/6] could not stage $NEWF - nothing placed"
PLACING=1
mv -f "$(stg "$NEWF")" "$ROOT/$NEWF" || restore "the placing of $NEWF"
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
[ "$(m5 "$ROOT/$NEWF")" = "$(to_of "$NEWF")" ] || restore "the read back of $NEWF"
T0=$(date +%s); restart_all || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8099 /portal/login); [ "$c1" = 200 ] || restore "portal /portal/login $c1 after the restart"
c2=$(wait200 8106 /finance/healthz); [ "$c2" = 200 ] || restore "finance healthz $c2 after the restart"
c3=$(wait200 8044 /register/login); [ "$c3" = 200 ] || restore "staff register /register/login $c3 after the restart"
for s in "${SVCS[@]}"; do [ "$("$SYSTEMCTL" is-active "$s" 2>/dev/null)" = active ] || restore "$s is not active after the restart"; done
TK=$(cd "$ROOT/portal" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import time, clinic_users as U, clinic_sso as S, signin_guard as G
st = U.load_store(U.DEFAULT_STORE); act = [u for u, r in st['users'].items() if r.get('active')]
good = sum(1 for u in act if S._s1038_user_ok({'user': u, 'iat': int(time.time())}))
print('S1038 modules ok', G.VERSION, callable(U.tokens_from), '%d/%d' % (good, len(act)), good == len(act) and len(act) > 0)" 2>&1 | tail -1)
case "$TK" in "S1038 modules ok S1038 1 True "*" True") ;; *) restore "the modules do not load, or a live login fails the new check ($TK)";; esac
HR=$(cd "$ROOT/wa" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import clinic_health_report as H
s, b, o, k = H.build_report(); print([l for l in b.splitlines() if l.startswith('SIGN-INS (24h)')][:1])" 2>&1 | tail -1)
case "$HR" in *"SIGN-INS (24h)"*) ;; *) restore "the health mail's sign-in line ($HR)";; esac
sleep "${NAP:-3}"; bad=$(slog | grep -iE "S1038|Traceback" | grep -v "INSTALLED" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] six files placed and read back; the six services restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (portal $c1, finance $c2, register $c3, all active); ${TK#S1038 modules ok S1038 1 True } live logins pass the new check; the health mail line ok; the logs clean"
# cold review: is the address the proxy's own? One made-up sign-in through the public door with a made-up X-Forwarded-For.
ADDR="not checked"
q() { (cd /tmp && "$VPY" -B -c "import sqlite3,sys;c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);r=c.execute(\"SELECT COUNT(*), MAX(id) FROM signin_try WHERE name='(unknown)' AND door='portal'\").fetchone();print(r[0], r[1] or 0)" "${SIGNIN_LOG_DB:-$ROOT/portal/signin_log.db}" 2>/dev/null); }
ipof() { (cd /tmp && "$VPY" -B -c "import sqlite3,sys;c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);r=c.execute('SELECT ip FROM signin_try WHERE id=?',(int(sys.argv[2]),)).fetchone();print(r[0] if r else '')" "${SIGNIN_LOG_DB:-$ROOT/portal/signin_log.db}" "$1" 2>/dev/null); }
if [ "${PROBE:-1}" = 1 ]; then
  B4=$(q); [ -n "$B4" ] || B4="0 0"
  HC=$(curl -s -o /dev/null -m 10 -w '%{http_code}' -X POST -H "X-Forwarded-For: 192.0.2.250" --data "user=s1038-probe&password=x" "https://followup.dr-manoj.in/portal/login" 2>/dev/null)
  AF=$(q)
  if [ "$HC" = 200 ] && [ -n "$AF" ] && [ "${AF%% *}" = "$(( ${B4%% *} + 1 ))" ]; then
    GOT=$(ipof "${AF##* }")
    if [ "$GOT" = "192.0.2.250" ]; then ADDR="NO -- the proxy passes a made-up address through (the name rule and a person's own address still hold; tell Claude)"
    elif [ -n "$GOT" ]; then ADDR="yes (a made-up X-Forwarded-For was not taken)"; fi
  fi
fi
say "[5/6] nothing else to place (no crontab line, no table in finance.db, no setting; nothing deleted). Nobody is signed out by this install. The address the doors see is the proxy's own: $ADDR"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1038_<from8> beside each file. Undo: bash $KDIR/undo_s1038.sh"
