#!/bin/bash
# =============================================================================
#  install_S990_PURCHASE_LINE_READERS.sh · kit S990 (29-Nov-2026, Sanjeevni session 552) · F-1710 kit B: THE READERS ON THE LINE OF RECORD
#  S989 marked one copy of record per purchase line (purchase_line.cur). Two readers still listed every copy Marg ever sent:
#   /root/finance/hub_panels.py    17e79d72 : the Hub's order-line panel 'Marg's purchases from X since d (N lines)' -- KEDAR since 01-Nov
#                                             141 rows for 33 lines, each line up to 7 times, the pick list cut at 60. Now each line once.
#   /root/finance/scan_register.py 44d6e05e : the returns tracker's line quantities of a return bill (one copy today; a re-export would
#                                             have doubled them). Now s990_return_lines -- each line once.
#  Reads: purchase_app.py 12d7516b (S989's EFF_LINE). Nothing in the database changes.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s990kit && \cp -rp /root/deploy/repo/deploy_kits/S990_PURCHASE_LINE_READERS /tmp/s990kit && bash /tmp/s990kit/install_S990_PURCHASE_LINE_READERS.sh
#  (DRY=1 before bash: every gate, the walk and the proof on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S990_PURCHASE_LINE_READERS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/hub_panels.py 17e79d725a8e78b81b1d0d176066581f" "finance/scan_register.py 44d6e05e598edd815f62d99853d20cb7")
READS=("finance/purchase_app.py 12d7516b")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s990_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for e in "${FILES[@]}"; do n="${e%% *}"; rm -f "$ROOT/$(dirname "$n")/.$(basename "$n").s990"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB=/nonexistent/s990_assets.db timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S990_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   the kit writes nothing to the database. $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$LIVE_DB" "$1" >/dev/null; [ -s "$1" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK "*) a=${r#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 8 ];; *) false;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - both files are at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
say "[2/6] both files at their FROM pins; purchase_app.py at S989's pin; the kit compiles on both pythons"
# [3/6] the walk on COPIES of the live database (twice) on the new files, the control red on the live files, the returns model the same
for side in new old; do mkdir -p "$SCR/$side/spine" "$SCR/$side/finance_ui"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$SCR/$side/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$SCR/$side/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$SCR/$side/spine/" 2>/dev/null; done
for e in "${FILES[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/new/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
copydb "$SCR/copyW2.db" && copydb "$SCR/copyW0.db" && copydb "$SCR/copyA.db" && copydb "$SCR/copyB.db" || stop "!! [3/6] could not take the copies of the database - nothing installed"
W1=$(py "$KDIR/walk_s990.py" "$SCR/new" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s990.py" "$SCR/new" "$SCR/copyW2.db"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s990.py" "$SCR/old" "$SCR/copyW0.db")
echo "$W0" | grep -q "^FAIL  H1 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
RA=$(py "$KDIR/live_s990.py" run "$SCR/old" "$SCR/copyA.db" "$SCR/la.json" | tail -1); RB=$(py "$KDIR/live_s990.py" run "$SCR/new" "$SCR/copyB.db" "$SCR/lb.json" | tail -1)
LS=$(py "$KDIR/live_s990.py" compare "$SCR/la.json" "$SCR/lb.json" | tail -1)
case "$RA $RB" in "RUN ok=1 "*"RUN ok=1 "*) ;; *) stop "!! [3/6] the live read on a copy did not finish ($RA / $RB) - nothing installed";; esac
case "$LS" in "LIVE-SHAPE same=True "*) ;; *) stop "!! [3/6] the returns tracker's model differs between the old and new files ($LS) - nothing installed";; esac
say "[3/6] the walk on copies of the live database: $R1, twice; the control red on the live files ($(echo "$W0" | grep '^FAIL  H1 ' | cut -c7-150)); the returns model: $LS"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the copies green; NOTHING written"; exit 0; fi
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S990_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$ROOT/$(dirname "$n")/.$(basename "$n").s990"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$ROOT/$(dirname "$n")/.$(basename "$n").s990" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "restart $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/purchase/api/healthz /finance/sanjeevni/api/needs-you/healthz; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
TK=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB=/nonexistent/s990_assets.db timeout 300 "$VPY" -W ignore -B -c "
import hub_panels, scan_register; print('S990 modules ok', hasattr(scan_register, 's990_return_lines'))" 2>&1 | tail -1)
[ "$TK" = "S990 modules ok True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "hub_panels\.py|scan_register\.py|not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] both files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance healthz $c1, the doors answer, the module loads, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
# [5/6] the walk on the INSTALLED files, a fresh copy
copydb "$SCR/copyL.db" || restore "a fresh copy of the database"
WL=$(py "$KDIR/walk_s990.py" "$ROOT/finance" "$SCR/copyL.db"); walkok "$WL" || restore "the walk on the installed files: $(echo "$WL" | tail -1)"
rm -f "$SCR"/copy*.db
say "[5/6] the walk on the installed files over a fresh copy: $(echo "$WL" | tail -1)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S990_*. Undo: bash $KDIR/undo_s990.sh"
