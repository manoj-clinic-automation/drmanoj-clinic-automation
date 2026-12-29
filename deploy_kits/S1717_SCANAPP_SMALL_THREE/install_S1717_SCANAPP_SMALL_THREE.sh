#!/bin/bash
# =============================================================================
#  install_S1717_SCANAPP_SMALL_THREE.sh · kit S1717 (29-Dec-2026, Scan App session 806) · plan card c2g, tidy-up 7 of 8:
#   /root/assetapp/renewals_one.py 70ff84e2 -> TO · /root/assetapp/sorting_desk.py fda55ebe -> TO · /root/shared/scan_checks_s441.py eb6ca742 -> TO
#   each file written once (every name bound once; the earlier bodies under the names the next layer already called); NO behaviour
#   change, but one line beside it: F-2106(b) -- the Renewals list's "1 months" now reads "1 month". No data step.
#   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1717_SCANAPP_SMALL_THREE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; SH="$ROOT/shared"; DB="${ASSETS_DB_FILE:-$AD/assets.db}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1717_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
# name · its home · the live bytes it replaces
FILES="renewals_one.py:$AD:70ff84e22facb2fc861043973b358b23 sorting_desk.py:$AD:fda55ebee513c27d0666459807ca0dde scan_checks_s441.py:$SH:eb6ca7426363171a96b0d22df9f0b7a8"
fname() { echo "$1" | cut -d: -f1; }; fhome() { echo "$1" | cut -d: -f2; }; ffrom() { echo "$1" | cut -d: -f3; }
bak() { echo "$(fhome "$1")/$(fname "$1").bak_S1717_$(ffrom "$1" | cut -c1-8)"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1717 "$SH"/.*.py.s1717; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPATH="$SH" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  local back=""
  for e in $FILES; do b="$(bak "$e")"; [ -f "$b" ] && \cp -p "$b" "$(fhome "$e")/$(fname "$e")"
    find "$(fhome "$e")" -maxdepth 2 -name "$(fname "$e" | sed 's/\.py$//')*.pyc" -delete 2>/dev/null
    back="$back $(fname "$e") $(m5 "$(fhome "$e")/$(fname "$e")" | cut -c1-8)"; done
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back:$back (expected 70ff84e2 / fda55ebe / eb6ca742); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$(dirname "$dst")/.$(basename "$dst").s1717"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in renewals_one.py sorting_desk.py scan_checks_s441.py control_s1717.py walk_s1717.py eq_s1717.py; do
  [ -n "$(pin $f)" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
n_done=0; for e in $FILES; do [ "$(m5 "$(fhome "$e")/$(fname "$e")")" = "$(pin "$(fname "$e")")" ] && n_done=$((n_done+1)); done
if [ "$n_done" = 3 ]; then say "$KIT: ALREADY INSTALLED (renewals_one $(pin renewals_one.py | cut -c1-8) . sorting_desk $(pin sorting_desk.py | cut -c1-8) . scan_checks_s441 $(pin scan_checks_s441.py | cut -c1-8))"; exit 0; fi
for e in $FILES; do f="$(fhome "$e")/$(fname "$e")"
  [ "$(m5 "$f")" = "$(ffrom "$e")" ] || stop "!! [1/6] $f $(m5 "$f" | cut -c1-8), expected $(ffrom "$e" | cut -c1-8) - changed since. STOP, nothing installed. Tell Claude."; done
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/ctl" "$SCR/old"
for f in renewals_one.py sorting_desk.py scan_checks_s441.py; do \cp -p "$KDIR/$f" "$SCR/to/"; \cp -p "$KDIR/$f" "$SCR/ctl/"; done
\cp -p "$KDIR/control_s1717.py" "$SCR/ctl/renewals_one.py"
\cp -p "$AD/renewals_one.py" "$AD/sorting_desk.py" "$SH/scan_checks_s441.py" "$SCR/old/"
for f in "$SCR"/to/*.py "$KDIR/walk_s1717.py" "$KDIR/eq_s1717.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
EQ=$(cd "$AD" && apy "$KDIR/eq_s1717.py" --app "$AD" --shared "$SH" --old "$SCR/old" --new "$SCR/to" --allow renewals_one.py:every_word); FE=$(echo "$EQ" | fails)
[ "$FE" = 0 ] || { echo "$EQ" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the code proof: $FE red - nothing installed. Send a photo of this screen to Claude."; }
NF=$(echo "$EQ" | awk '/^PASS .* functions with the same code/{n+=$3} END{print n+0}')
WK=$(apy "$KDIR/walk_s1717.py" --live "$AD" --shared "$SH" --files "$SCR/to" --fix); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the kit's files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
NW=$(echo "$WK" | awk '/^FAILS /{print $4}'); NP=$(echo "$WK" | sed -n 's/^PASS the same \([0-9]*\) probes.*/\1/p')
FO=$(apy "$KDIR/walk_s1717.py" --live "$AD" --shared "$SH" --files "$SCR/ctl" --fix | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (S1147's style dropped) fails ${FO} (at least 1 expected) - nothing installed"
cp "$DB" "$SCR/a1.db" 2>/dev/null && cp "$DB" "$SCR/a2.db" || stop "!! [3/6] could not copy the database for the read-only checks - nothing installed"
mkdir -p "$SCR/rn_old" "$SCR/rn_new"; \cp -p "$AD"/*.py "$SCR/rn_old/"; \cp -p "$AD"/*.py "$SCR/rn_new/"; \cp -p "$KDIR/renewals_one.py" "$KDIR/sorting_desk.py" "$SCR/rn_new/"
C1=$( (cd "$SCR/rn_old" && PYTHONPATH="$SH" apy "$SCR/rn_old/renewals_one.py" --wa-check "$SCR/a1.db") ); C2=$( (cd "$SCR/rn_new" && PYTHONPATH="$SH" apy "$SCR/rn_new/renewals_one.py" --wa-check "$SCR/a2.db") )
K1=$(apy "$SCR/old/scan_checks_s441.py" s1101 check "$SCR/a1.db"); K2=$(apy "$SCR/to/scan_checks_s441.py" s1101 check "$SCR/a2.db")
rm -f "$SCR/a1.db" "$SCR/a2.db"
[ -n "$C1" ] && [ "$C1" = "$C2" ] || stop "!! [3/6] the hourly insurance-message check reads differently on your data with the kit's file - nothing installed. Tell Claude."
[ -n "$K1" ] && [ "$K1" = "$K2" ] || stop "!! [3/6] the duplicate rule's check reads differently on your data with the kit's file - nothing installed. Tell Claude."
say "[3/6] the code proof: every function the same (${NF:-?}), every value the same, but every_word (F-2106(b)); the walk ${NW}/${NW} (${NP} answers: as before but '1 month'); the control ${FO} red; on a copy of your data the insurance-message check ($(echo "$C2" | wc -l) lines) and the duplicate rule's check: the same"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in $FILES; do b="$(bak "$e")"; { \cp -p "$(fhome "$e")/$(fname "$e")" "$b" && [ "$(m5 "$b")" = "$(ffrom "$e")" ]; } || stop "!! [4/6] could not write the backup $b - nothing placed"; done
PLACING=1
for e in $FILES; do place "$KDIR/$(fname "$e")" "$(fhome "$e")/$(fname "$e")" "$(pin "$(fname "$e")")" "$(bak "$e")"; done
EN=$(inapp -c "import renewals_one as r, sorting_desk as s, scan_checks_s441 as c; print('loads:', r.FOLDED, s.FOLDED, c.FOLDED, c.VERSION, r.every_word(1))" | tail -1)
[ "$EN" = "loads: S1717 S1717 S1717 S441.3 1 month" ] || restore "the kit's files do not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] renewals_one $(pin renewals_one.py | cut -c1-8) . sorting_desk $(pin sorting_desk.py | cut -c1-8) . scan_checks_s441 $(pin scan_checks_s441.py | cut -c1-8) placed (backups .bak_S1717_*); they load"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /renewals); case "$o2" in 302|401|403) ;; *) restore "/renewals answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /desk); case "$o3" in 302|401|403) ;; *) restore "/desk answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|renewals_one S1|sorting_desk|scan_checks" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /renewals $o2, /desk $o3, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1717.sh"
