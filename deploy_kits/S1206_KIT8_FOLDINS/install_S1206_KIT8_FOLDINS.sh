#!/bin/bash
# =============================================================================
#  install_S1206_KIT8_FOLDINS.sh · kit S1206 (09-Dec-2026, Sanjeevni session 667) · F-2090 (b) and (c), kit 8's two fold-ins
#   (b) S1189's same-bill test: the paper linked to a Marg bill also carries Marg's bill number (B-0044 reads 15496; its bill's first
#       paper B-0045 was read 7615486 -- the pass called them two bills and released B-0044). The dealer and the date are tested as before.
#   (c) Row 7 says what S1200 found: a dealer that agrees by the paper's own total reads "... (N lines misread by the reader)" (Mannat Nov).
#   finance/purchase_app.py and finance/scan_register.py: ONE block appended at the end of each (nothing above changed). No table, no
#   setting -- the S1189 and S1200 switches cover it. clinic-finance restarted.
#  [3/6] = the walk (12 made-up cases) on the old files (the control: they must go red) and the new; four mutants, each red;
#          side by side old vs new on copies of the live data (papers and row 7), at most MAX_MOVES lines changing.
#  [5/6] = the live reading after placing: the papers the next 23:59 pass now reads as one bill, the row-7 lines that now name a misread.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1206_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1206kit && \cp -rp /root/deploy/repo/deploy_kits/S1206_KIT8_FOLDINS /tmp/s1206kit && : > /root/deploy/S1206_install.log && (setsid nohup bash /tmp/s1206kit/install_S1206_KIT8_FOLDINS.sh > /root/deploy/S1206_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1206_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the side by side on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1206_KIT8_FOLDINS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; ASSETS="${ASSETS:-$ROOT/assetapp/assets.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/purchase_app.py df991880" "finance/scan_register.py 1af48543")
WALK_MIN="${WALK_MIN:-12}"; CONTROL_RED_MIN="${CONTROL_RED_MIN:-5}"; MAX_MOVES="${MAX_MOVES:-10}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1206_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1206"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1206.sh" 2>&1 | sed 's/^/   /'
  restart || true
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$ROOT"/finance/*.txt "$d/" 2>/dev/null
  \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null; }
pyr() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
fails() { pyr "$KDIR/walk_s1206.py" "$1" | awk '/^FAILS /{print $2}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$ROOT/finance/purchase_app.py")" = "$(to_of finance/purchase_app.py)" ] && [ "$(m5 "$ROOT/finance/scan_register.py")" = "$(to_of finance/scan_register.py)" ]; then say "$KIT: ALREADY INSTALLED - both files at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/purchase_app.py to/scan_register.py walk_s1206.py side_s1206.py mutate_s1206.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -s "$ASSETS" ] || stop "!! [2/6] a database is not there - nothing installed. Tell Claude."
say "[2/6] both files read at their pins; the kit compiles on both pythons"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR"/to/*.py "$SCR/new/"
FO=$(fails "$SCR/old"); FN=$(fails "$SCR/new")
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${FO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
[ "$FN" = 0 ] || { pyr "$KDIR/walk_s1206.py" "$SCR/new" | grep -E "^FAIL" | head -6 | cut -c1-200; stop "!! [3/6] the walk on the new files: $FN case(s) red - nothing installed"; }
MR=""; nred=0; for m in m1 m2 m3 m4; do rm -rf "$SCR/$m"; \cp -rp "$SCR/new" "$SCR/$m"; pyr "$KDIR/mutate_s1206.py" "$SCR/$m" $m >/dev/null || stop "!! [3/6] mutant $m could not be made - nothing installed"
  F=$(fails "$SCR/$m"); MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "$SCR/$m"; done
[ "$nred" = 4 ] || stop "!! [3/6] the control: only $nred of 4 mutants went red ($MR) - nothing installed"
copydb "$LIVE_DB" "$SCR/w.db" && copydb "$ASSETS" "$SCR/wa.db" || stop "!! [3/6] no copy of the live data - nothing installed"
pyr "$KDIR/side_s1206.py" "$SCR/old" "$SCR/w.db" "$SCR/wa.db" > "$SCR/side_old.txt"; pyr "$KDIR/side_s1206.py" "$SCR/new" "$SCR/w.db" "$SCR/wa.db" > "$SCR/side_new.txt"
grep -q "^SIDE END" "$SCR/side_old.txt" && grep -q "^SIDE END" "$SCR/side_new.txt" || { tail -3 "$SCR/side_old.txt" "$SCR/side_new.txt" | cut -c1-200; stop "!! [3/6] the side by side did not finish - nothing installed"; }
NM=$(diff "$SCR/side_old.txt" "$SCR/side_new.txt" | grep -c '^>')
BAD=$(diff "$SCR/side_old.txt" "$SCR/side_new.txt" | grep '^>' | grep -vE "ONE BILL|misread by the reader" | grep -v '^> PAPERS ' | head -3)
[ -z "$BAD" ] || { echo "$BAD" | cut -c1-220; stop "!! [3/6] a line changed that this kit should not change - nothing installed. Send a photo of this screen to Claude."; }
[ "$NM" -le "$MAX_MOVES" ] || stop "!! [3/6] $NM lines would change (at most $MAX_MOVES expected) - nothing installed. Send a photo of this screen to Claude."
rm -f "$SCR/w.db" "$SCR/wa.db"
say "[3/6] the walk: new 12/12 green, the old files $FO red (the control); mutants$MR all red; side by side on copies of the live data: $NM line(s) change"
diff "$SCR/side_old.txt" "$SCR/side_new.txt" | grep '^>' | sed 's/^> /      now: /' | cut -c1-240
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the side by side green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1206_$p" && [ "$(m5 "$ROOT/$n.bak_S1206_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/$n"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/purchase/page/check?month=2026-11" "8106 /finance/purchase/page/scans"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|scan_register S1206" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] purchase_app.py and scan_register.py placed (backups .bak_S1206_df991880 / .bak_S1206_1af48543), read back; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages answer; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/p5.db" && copydb "$ASSETS" "$SCR/p5a.db" || restore "no copy for the live reading"
LR=$( (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B "$KDIR/side_s1206.py" "$ROOT/finance" "$SCR/p5.db" "$SCR/p5a.db" 2>&1) )
rm -f "$SCR/p5.db" "$SCR/p5a.db"
echo "$LR" | grep -q "^SIDE END" || restore "the live reading: $(echo "$LR" | tail -1 | cut -c1-160)"
say "[5/6] $(echo "$LR" | grep '^PAPERS ') paper(s) whose number is Marg's while their bill's paper was read otherwise; $(echo "$LR" | grep -c 'misread by the reader') row-7 line(s) naming a misread"
echo "$LR" | grep -E "^PAPER |misread by the reader" | sed 's/^/      /' | cut -c1-240
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1206.sh"
