#!/bin/bash
# =============================================================================
#  install_S1026_OPEN_AT_ITEM.sh · kit S1026 (01-Dec-2026, the parent's session 582) · D1187 -- K5's OTHER HALF: OPEN AT THE ITEM
#  (his words 30-Nov 19:58 IST: "Check karein should boldly come up, opening directly where it is to be attended, additional to the
#  current flow"; his "go" 05:59 IST 01-Dec).
#   /root/finance/check_screens.py      2fafa5d4 : one appended block -- ?go=first|kal on Check karein / Report baaki brings the first item
#                                                  to attend into view, outlined red; the red bar's button carries ?go=first
#   /root/portal/portal.py              892d5b39 : one block before __main__ -- the same red bar on the portal home /portal
#   /root/finance/owner_console.py      55a3daa2 : one line -- his console's Check karein line opens at the item
#   /root/finance/xray_photo_nudge.py   c15d0f68 : one block before __main__ -- the 15:00 / 18:00 push opens Report baaki at the first X-ray
#   /root/finance/xray_day_messages.py  63073eef : one block before __main__ -- 09:30 opens the Kal ki X-ray card, 19:00 Report baaki
#  No patient ID, name or number in any link. No table, no crontab line, no setting.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1026kit && \cp -rp /root/deploy/repo/deploy_kits/S1026_OPEN_AT_ITEM /tmp/s1026kit && bash /tmp/s1026kit/install_S1026_OPEN_AT_ITEM.sh
#  (DRY=1 before bash: every gate, the walks and the controls on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1026_OPEN_AT_ITEM"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/check_screens.py 2fafa5d43f1dc3d9edb52bdc371c63de"
       "portal/portal.py 892d5b3955e1123c187780dbd5e10d46"
       "finance/owner_console.py 55a3daa2bf1d5a21be16c881f886f2f4"
       "finance/xray_photo_nudge.py c15d0f680c3a9aa53fa64732d15a8638"
       "finance/xray_day_messages.py 63073eefd6a2d055d750bb52b2a9edd2")
WALK_MIN="${WALK_MIN:-36}"; JSWALK_MIN="${JSWALK_MIN:-25}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1026_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/to/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1026"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { "$SYSTEMCTL" restart "$FSVC"; local a=$?; "$SYSTEMCTL" restart "$PSVC"; local b=$?; [ $a = 0 ] && [ $b = 0 ]; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1026_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz), portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "RESULT "*" GREEN") a=${r#RESULT }; a=${a% GREEN}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$2" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d"; for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$ROOT/$n" "$d/" || return 1; done; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - the five files are at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
grep -q "_s757.attach(_s757_sys.modules" "$ROOT/finance/records.py" || stop "!! [2/6] records.py no longer attaches check_screens - STOP, nothing installed. Tell Claude."
[ -s "$ROOT/finance/desk_money.py" ] || stop "!! [2/6] $ROOT/finance/desk_money.py is not there - STOP, nothing installed. Tell Claude."
command -v node >/dev/null 2>&1 && HAVE_NODE=1 || HAVE_NODE=0
for f in to/check_screens.py to/portal.py to/owner_console.py to/xray_photo_nudge.py to/xray_day_messages.py walk_s1026.py make_s1026.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
say "[2/6] the five files at their FROM pins; records.py attaches check_screens; the kit compiles"
# [3/6] the kit remade from the LIVE bytes must equal the kit's files; the walk on them (twice); the control on the live files (red)
layout "$SCR/old" || stop "!! [3/6] could not copy the live files - nothing installed"
MK=$(py "$KDIR/make_s1026.py" "$SCR/old" "$KDIR/blocks" "$SCR/new") || { echo "$MK" | tail -3; stop "!! [3/6] make_s1026.py refused the live files - nothing installed"; }
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/new/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [3/6] $(basename "$n") remade from the live bytes is not the kit's file - nothing installed"; done
W1=$(py "$KDIR/walk_s1026.py" "$SCR/new" "$SCR/old"); R1=$(echo "$W1" | tail -1)
walkok "$W1" "$WALK_MIN" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1026.py" "$SCR/new" "$SCR/old"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1026.py" "$SCR/old"); walkok "$W0" 1 && stop "!! [3/6] the control on the live files did not go red - nothing installed"
JS="node not on the box (the JS walk was run at the build)"
if [ "$HAVE_NODE" = 1 ]; then J1=$(cd /tmp && timeout 60 node "$KDIR/jswalk_s1026.js" "$SCR/new/check_screens.py" 2>&1)
  walkok "$J1" "$JSWALK_MIN" || stop "!! [3/6] the JS walk: $(echo "$J1" | tail -1) - nothing installed"
  J0=$(cd /tmp && timeout 60 node "$KDIR/jswalk_s1026.js" "$SCR/old/check_screens.py" 2>&1); walkok "$J0" 1 && stop "!! [3/6] the JS control did not go red - nothing installed"
  JS="the JS walk $(echo "$J1" | tail -1 | cut -d' ' -f2), its control red"; fi
say "[3/6] remade from the live bytes = the kit; the walk: $R1, twice; the control red on the live files; $JS"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the controls green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz); p0=$(hz "$PPORT" /portal/health)
[ "$f0" = 200 ] && [ "$p0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0, portal $p0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1026_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "the restart of $FSVC / $PSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "portal health $c2 after the restart"
# the gates answer 302 to every path not signed in (F-1688): a door is judged only by 404 / 000 / 5xx (F-1841)
for u in "/finance/checks" "/finance/checks?go=first" "/finance/checks/go.js" "/finance/checks/bar.js" "/finance/checks/api/bar" "/finance/slips/pending?t=xray&go=first" "/finance/records/xray-check"; do
  d=$(door "$FIN_PORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
for u in /portal /portal/login; do d=$(door "$PPORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import check_screens as C, xray_photo_nudge as N, xray_day_messages as M
print('S1026 modules ok', 'go.js' in C.S1026_TAG, callable(C._s1026_inject), N.URL.endswith('go=first'), M.S1026_URL_MORNING.endswith('go=kal'))" 2>&1 | tail -1)
[ "$TK" = "S1026 modules ok True True True True" ] || restore "the modules do not load ($TK)"
grep -q "^def _s1026_portal_bar" "$ROOT/portal/portal.py" || restore "the portal block is not in the placed file"
pdry() { if [ -n "${PUSHDRY_CMD:-}" ]; then $PUSHDRY_CMD "$@"; else (cd /tmp && timeout 120 "$VPY" -W ignore -B "$@" 2>&1); fi; }
DN=$(pdry "$ROOT/finance/xray_photo_nudge.py" --dry | grep -c "^DRY ")
[ "$DN" = 1 ] || restore "xray_photo_nudge.py --dry did not answer"
DM=$(pdry "$ROOT/finance/xray_day_messages.py" morning --dry | grep -c "^DRY ")
[ "$DM" = 1 ] || restore "xray_day_messages.py morning --dry did not answer"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1026|check_screens|records NOT mounted|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] five files placed and read back; $FSVC + $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance $c1, portal $c2, the doors answer, the modules load, both pushes answer --dry (nothing sent), the log clean"
say "[5/6] nothing else to place (no crontab line, no table, no setting). Switch: records' setting checks.bar = off hides the bar (the portal's too)."
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1026_<from8> beside each file. Undo: bash $KDIR/undo_s1026.sh"
