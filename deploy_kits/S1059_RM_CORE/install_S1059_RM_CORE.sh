#!/bin/bash
# =============================================================================
#  install_S1059_RM_CORE.sh · kit S1059 (02-Dec-2026, Scan App session 597) · K1 of S595_RM_FINAL_PLAN (D1217, D1219; his word
#  08:22 IST: the mock-up v2 is FINAL) -- THE REPAIR & MAINTENANCE SECTION.
#   NEW  /root/assetapp/rm.py               : the section -- jobs, papers, contractors + contacts + Call/WhatsApp taps, his view, the bar tile
#   /root/assetapp/asset_register.py 1c0883b0 : the bar's tile; rm.py mounted by one guarded block at the foot
#   /root/assetapp/sorting_desk.py   2eeb8b39 : ONE new desk choice "Repair & maintenance" + its short form; The month's R&M section;
#                                               the switch "Repair & maintenance for Shavez" (rm.on, installed OFF)
#   /root/assetapp/clinic_papers.py  91305fe0 : 'rm' kept apart from the consumables (never counted as one, never auto-grouped as one)
#  Data step (once): the genset machine record + RM-0001 from B-0368 through the desk's own Save (rm.py --first; refuses and writes
#  nothing unless B-0368 is exactly as read on 02-Dec). The database is backed up first.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1059kit && \cp -rp /root/deploy/repo/deploy_kits/S1059_RM_CORE /tmp/s1059kit && bash /tmp/s1059kit/install_S1059_RM_CORE.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1059_RM_CORE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/asset_register.py 1c0883b0" "assetapp/sorting_desk.py 2eeb8b39" "assetapp/clinic_papers.py 91305fe0")
NEW="assetapp/rm.py"
READS=("assetapp/claude_reader.py 4a66ee35")
WALK_N="${WALK_N:-55}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1059_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1059"; }
on_exit() { for e in "${FILES[@]}" "$NEW x"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1059_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEW" ] && mv -f "$ROOT/$NEW" "$ROOT/$NEW.undone_S1059_$STAMP"
  "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   rm.py moved aside; restarted: scan app $(wait200 "$A_PORT" /healthz). The R&M tables, if made, stay (empty or unused). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { apy "$KDIR/walk_s1059_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$1" "${@:2}"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "$NEW x"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
# [2/6] the FROM pins; rm.py absent; the readers pinned; the three files REBUILT on the box from its own bytes = the kit's TO files
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(p8 "$ROOT/$n")" = "${fr:0:8}" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -e "$ROOT/$NEW" ] && stop "!! [2/6] $ROOT/$NEW already exists and is not this kit's - STOP, nothing installed. Tell Claude."
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(p8 "$ROOT/$n")" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
mkdir -p "$SCR/rebuilt" && apy "$KDIR/make_s1059.py" "$ROOT/assetapp" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/rebuilt/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [2/6] the rebuilt $(basename "$n") differs from the kit's - nothing installed"; done
for e in "${FILES[@]}" "$NEW x"; do n="${e%% *}"; PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/6] $(basename "$n") does not compile on $APY - nothing installed"; done
say "[2/6] three files at their FROM pins, rebuilt on the box = the kit's; rm.py new; claude_reader at its pin; all compile"
# [3/6] the walk on the REAL scan app (its own made-up database) -- twice; the control on the live files (red); S973's own walk;
#       the live shape on a COPY of the live database (counts only)
mkdir -p "$SCR/to" "$SCR/from" && for e in "${FILES[@]}" "$NEW x"; do \cp -p "$(kf "${e%% *}")" "$SCR/to/"; done \
  && for e in "${FILES[@]}"; do \cp -p "$ROOT/${e%% *}" "$SCR/from/"; done && \cp -p "$ROOT/assetapp/claude_reader.py" "$SCR/to/" \
  || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(walk "$SCR/to" | tail -1); [ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(walk "$SCR/to" | tail -1); [ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(walk "$SCR/from" --expect-red | tail -1); case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
mkdir -p "$SCR/lk" && \cp -p "$ROOT"/assetapp/*.py "$SCR/lk/" && \cp -p "$SCR"/to/*.py "$SCR/lk/" || stop "!! [3/6] could not lay out S973's walk - nothing installed"
A1=$(apy "$REPO/deploy_kits/S973_VOUCHER_SCANS/walk_s973_app.py" --live "$SCR/lk" --shared "$ROOT/shared" --files "$SCR/to" | grep -E "^WALK" | tail -1)
case "$A1" in "WALK: 26 green, 0 red") ;; *) stop "!! [3/6] S973's own walk on the new files: $A1 - nothing installed";; esac
L1=$(apy "$KDIR/live_s1059.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" | tail -1)
case "$L1" in "LIVE: "*) ;; *) stop "!! [3/6] the live shape: $L1 - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live files: $W0; S973's walk $A1"
say "      the live shape (a copy of the live database): ${L1#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
# [4/6] backups (the three files, the database), place, restart, health, the log
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1059_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1059_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
for e in "${FILES[@]}" "$NEW x"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"; ref="$f"; [ -f "$ref" ] || ref="$ROOT/assetapp/asset_register.py"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "$NEW x" "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B "$ROOT/$NEW" --ensure "$ADB" 2>&1 | tail -1)
case "$EN" in "rm S1059: tables ready"*) ;; *) restore "the R&M tables: $EN";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | grep -iE "NOT mounted|Traceback|S1059 (menu|panel)" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] rm.py, asset_register.py, sorting_desk.py, clinic_papers.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
# [5/6] the first entries (once; the database was backed up above), then the switch's state read live
FE=$(cd "$ROOT/assetapp" && ASSETS_DB="$ADB" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$ROOT/assetapp/rm.py" --first "$ADB" 2>/dev/null | tail -1)
SW=$(apy -c "
import sqlite3, sys
d = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=10)
r = d.execute(\"SELECT value FROM settings WHERE key='rm.on'\").fetchone()
print('Shavez: ' + ('ON' if (r and (r[0] or '').strip().lower() == 'on') else 'OFF (until your tap on the Switches card)'))" "$ADB" | tail -1)
say "[5/6] $FE"
say "      $SW"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). On your scan app bar: Repair & maintenance (beside Batteries). On the sorting desk:"
say "      a new choice under Clinic expense. Backups: *.bak_S1059_* beside each file; the database $(basename "$DBB"). Undo: bash $KDIR/undo_s1059.sh"
