#!/bin/bash
# =============================================================================
#  install_S1347_PORTAL_BAR_STAFF_NOTICE_LINK.sh · kit S1347 (15-Dec-2026, Scan App session 700) · the parent's S706 asks (his word 14-Dec
#   21:53 + 15-Dec 05:13): (1) the green Portal home bar for the new staff homes -- /root/assetapp/portal_bar.py 5a79b4d3 -> its logins from
#   the setting portal_bar.who (the data step sets it to the nine names); (2) a notice opens its page -- /root/assetapp/reader_watch.py 5ba95fce
#   -> the push carries data.url = /scanapp/admin#claude-reads, the ntfy copy a Click link to the same page. assetapp restarted (the bar);
#   reader_watch is the cron's (every 5 minutes) and takes the new file at its next run.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1347kit && \cp -rp /root/deploy/repo/deploy_kits/S1347_PORTAL_BAR_STAFF_NOTICE_LINK /tmp/s1347kit && bash /tmp/s1347kit/install_S1347_PORTAL_BAR_STAFF_NOTICE_LINK.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1347_PORTAL_BAR_STAFF_NOTICE_LINK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; FDB="${FDB:-$ROOT/finance/finance.db}"
FILES=("assetapp/portal_bar.py 5a79b4d3" "assetapp/reader_watch.py 5ba95fce")
NEWF=()
READS=("assetapp/scanapp_home.py 609b488f" "assetapp/asset_register.py de3707e7")
WHO_LIST="bhawna, shivani, alisha, shavez, sukhveer, ranjit, sandeep, surendra, vikky"
WALK_N="${WALK_N:-10}"
CTL_N="${CTL_N:-6}"
LIVE_ANY="${LIVE_ANY:-}"                                              # the rehearsal only: its made-up database has no owner login
# the earlier kits' walks: each must say the SAME on the box's files today and on the new files (name . walk)
OTHERS=("S1324 S1324_SCANAPP_PORTAL_HOME_BAR/walk_s1324_app.py" "S833 S833_READER_TOLD/walk_s833_app.py" "S1325 S1325_SWITCHES_WHAT_WENT_OUT/walk_s1325_app.py"
        "S1216 S1216_SCANAPP_HOME/walk_s1216_app.py")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1347_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1347"; }
on_exit() { for e in "${FILES[@]}" "${NEWF[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1347_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  for n in "${NEWF[@]}"; do [ -f "$ROOT/$n" ] && mv -f "$ROOT/$n" "$ROOT/$n.off_S1347_$STAMP"; done
  "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  for n in "${NEWF[@]}"; do say "   $n $([ -f "$ROOT/$n" ] && echo 'STILL THERE' || echo 'taken out')"; done
  say "   restarted: scan app $(wait200 "$A_PORT" /healthz). The database was not changed by the step that went red. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "${NEWF[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(p8 "$ROOT/$n")" = "${fr:0:8}" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for n in "${NEWF[@]}"; do [ -e "$ROOT/$n" ] && stop "!! [2/6] $ROOT/$n is already there (not this kit's) - STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(p8 "$ROOT/$n")" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
mkdir -p "$SCR/from" "$SCR/rebuilt" && for e in "${FILES[@]}"; do \cp -p "$ROOT/${e%% *}" "$SCR/from/"; done \
  && apy "$KDIR/make_s1347.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/rebuilt/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [2/6] the rebuild of $(basename "$n") on the box differs from the kit's - nothing installed"; done
for e in "${FILES[@]}" "${NEWF[@]}"; do n="${e%% *}"
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/6] $(basename "$n") does not compile on $APY - nothing installed"; done
say "[2/6] portal_bar.py + reader_watch.py at their FROM pins, rebuilt on the box = the kit's; scanapp_home / asset_register at their pins"
lay() { mkdir -p "$SCR/to" "$SCR/k3old" "$SCR/k3new" || return 1
  for e in "${FILES[@]}" "${NEWF[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/to/" || return 1; done
  for f in "$ROOT"/assetapp/*.py "$ROOT"/assetapp/*.js "$ROOT"/assetapp/*.json; do if [ -f "$f" ]; then \cp -p "$f" "$SCR/k3old/" && \cp -p "$f" "$SCR/k3new/" || return 1; fi; done
  for e in "${FILES[@]}" "${NEWF[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/k3new/" || return 1; done; }
lay || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1347_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1347_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1347_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
[ "$W0" = "CONTROL: $CTL_N went red as they must" ] || stop "!! [3/6] the control on the live file: $W0 - nothing installed"
OK_OTHERS=""
for o in "${OTHERS[@]}"; do set -- $o; nm="$1"; wk="$2"
  [ -f "$REPO/deploy_kits/$wk" ] || stop "!! [3/6] $nm's walk is not in the repository - nothing installed"
  a=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3old" --shared "$ROOT/shared" --files "$SCR/k3old")
  b=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3new" --shared "$ROOT/shared" --files "$SCR/k3new")
  ga="$(echo "$a" | grep -E '^WALK' | tail -1) red $(echo "$a" | awk '/^RED /{print $2}' | paste -sd, -)"
  gb="$(echo "$b" | grep -E '^WALK' | tail -1) red $(echo "$b" | awk '/^RED /{print $2}' | paste -sd, -)"
  [ -n "$(echo "$a" | grep -E '^WALK')" ] && [ "$ga" = "$gb" ] || stop "!! [3/6] $nm's own walk differs: today '$ga', with the new files '$gb' - nothing installed"
  OK_OTHERS="$OK_OTHERS $nm same ($(echo "$ga" | sed 's/WALK: //')) ."; done
L1=$(apy "$KDIR/live_s1347.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" --fin "$FDB" $LIVE_ANY)
LL=$(echo "$L1" | tail -1)
case "$LL" in "LIVE: "*) ;; *) echo "$L1" | sed 's/^/      /' | tail -16; stop "!! [3/6] the live shape: $LL - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live files: $W0"
say "      the earlier kits' walks, today and with the new files:$OK_OTHERS"
echo "$L1" | grep -E '^  (data|list)' | cut -c1-230 | sed 's/^/      /'
say "      the live shape (a copy of the live database, read only): ${LL#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1347_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1347_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
REF="$ROOT/assetapp/asset_register.py"
for e in "${FILES[@]}" "${NEWF[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"; [ -f "$f" ] || f="$REF"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${NEWF[@]}" "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import sys, stationery, scanapp_home as h, portal_bar as p, reader_watch as r; print('loads:', h.VERSION, p.VERSION, p.S1347, r.URL)" 2>&1 | tail -1)
case "$EN" in "loads: S1216 S1324 True /scanapp/admin#claude-reads") ;; *) restore "the files do not load: $EN";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1347" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
PLACING=0
say "[4/6] portal_bar.py + reader_watch.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && { PLACING=1; restore "rehearsal: a forced red at [5/6]"; }
DS=$(apy -c "
import sqlite3, sys
d = sqlite3.connect(sys.argv[1], timeout=30); d.execute(\"INSERT OR REPLACE INTO settings(key, value) VALUES('portal_bar.who', ?)\", (sys.argv[2],)); d.commit()
print(d.execute(\"SELECT value FROM settings WHERE key='portal_bar.who'\").fetchone()[0])" "$ADB" "$WHO_LIST" | tail -1)
[ "$DS" = "$WHO_LIST" ] || { PLACING=1; restore "the setting portal_bar.who was not written ($DS)"; }
say "[5/6] the setting portal_bar.who = $DS"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The Portal home bar for the nine staff logins; the reader's notice opens:"
say "      https://followup.dr-manoj.in/scanapp/admin#claude-reads"
say "      Backups: portal_bar.py.bak_S1347_5a79b4d3 . reader_watch.py.bak_S1347_5ba95fce. Undo: bash $KDIR/undo_s1347.sh"
