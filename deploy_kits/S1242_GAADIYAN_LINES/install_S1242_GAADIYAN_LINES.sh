#!/bin/bash
# =============================================================================
#  install_S1242_GAADIYAN_LINES.sh · kit S1242 (12-Dec-2026, the Scan App's session 679) · his 'go' 21:08 (K3 of the gaadiyan plan; D1370)
#   The lines on the lists for Darpan's 'गाड़ियाँ' card: Darpan's one line darpan.gaadiyan (from the card's own door; hidden while the card is
#   OFF), the old Gaadi ki jaanch + Kaagaz ki yaad lines quiet once the card is ON, and manoj.gaadiyan on his console (open repairs and
#   shortfalls + the month's check not saved by the 3rd). The card stays SWITCHED OFF until his tap -- nothing changes for Darpan before it.
#   THE PARENT'S files (PLANNED planned_S678_gaadiyan), counted edits by make_s1242.py on the box's own bytes:
#     finance/month_jobs.py c8200bff · finance/aaj_duties.json 5c3247bc · finance/aaj_seed.py 91c9d3ef.   clinic-finance restarted. No data step.
#  [3/6] = the walk (37 cases over a copy of the live finance.db and a made-up assets.db) on the old files (the control) and the new; 4 mutants.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1242_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1242kit && \cp -rp /root/deploy/repo/deploy_kits/S1242_GAADIYAN_LINES /tmp/s1242kit && : > /root/deploy/S1242_install.log && (setsid nohup bash /tmp/s1242kit/install_S1242_GAADIYAN_LINES.sh > /root/deploy/S1242_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1242_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1242_GAADIYAN_LINES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/month_jobs.py c8200bff" "finance/aaj_duties.json 5c3247bc" "finance/aaj_seed.py 91c9d3ef")
CONTROL_RED_MIN="${CONTROL_RED_MIN:-6}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1242_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1242"; }
on_exit() { for e in "${FILES[@]}"; do set -- $e; rm -f "$(stg "$1")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1242.sh" 2>&1 | sed 's/^/   /'
  restart || true
  for e in "${FILES[@]}"; do set -- $e; say "   $1 $(p8 "$ROOT/$1") (expected $2)"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$1/" 2>/dev/null; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
walk() { \cp -p "$SCR/w.db" "$SCR/w_$(basename "$1").db" && RENEWALS_PY="$ROOT/assetapp/renewals_one.py" pyr "$KDIR/walk_s1242.py" "$1" "$SCR/w_$(basename "$1").db"; rm -f "$SCR/w_$(basename "$1").db"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do set -- $e; to="$(to_of "$1")"
  [ -n "$to" ] && [ "$(m5 "$KDIR/to/$(basename "$1")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$1") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$1")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do set -- $e
  [ -s "$ROOT/$1" ] || stop "!! [2/6] $ROOT/$1 is not there - STOP, nothing installed."
  [ "$(p8 "$ROOT/$1")" = "$2" ] || stop "!! [2/6] $ROOT/$1 is $(p8 "$ROOT/$1"), not $2 - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
mkdir -p "$SCR/from" "$SCR/rebuilt" || stop "!! cannot lay out $SCR"
for e in "${FILES[@]}"; do set -- $e; \cp -p "$ROOT/$1" "$SCR/from/"; done
pyr "$KDIR/make_s1242.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do set -- $e; [ "$(m5 "$SCR/rebuilt/$(basename "$1")")" = "$(to_of "$1")" ] || stop "!! [2/6] the rebuild of $(basename "$1") on the box differs from the kit's - nothing installed"; done
for p in "$APY" "$VPY"; do for f in to/month_jobs.py to/aaj_seed.py walk_s1242.py mutate_s1242.py make_s1242.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
"$VPY" -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" "$KDIR/to/aaj_duties.json" || stop "!! [2/6] to/aaj_duties.json does not read - nothing installed"
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
[ -s "$ROOT/assetapp/renewals_one.py" ] || stop "!! [2/6] the Scan App's renewals_one.py is not there - nothing installed. Tell Claude."
say "[2/6] the three files read at their pins; rebuilt on the box = the kit's; the kit compiles on both pythons"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR"/to/* "$SCR/new/"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
FN=$(echo "$WN" | awk '/^FAILS /{print $2}' | tail -1); FO=$(echo "$WO" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FN:-x}" = 0 ] || { echo "$WN" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${FN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${FO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MUTS="${MUTANTS:-m1 m2 m3 m4}"; NMUT=$(echo $MUTS | wc -w)
MR=""; nred=0; for m in $MUTS; do rm -rf "${SCR:?}/${m:?}"; \cp -rp "$SCR/new" "$SCR/$m"; pyr "$KDIR/mutate_s1242.py" "$SCR/$m" $m >/dev/null || stop "!! [3/6] mutant $m could not be made - nothing installed"
  F=$(walk "$SCR/$m" | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/${m:?}"; done
[ "$nred" = "$NMUT" ] && [ "$NMUT" -ge 1 ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}') green, the old files $FO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for e in "${FILES[@]}"; do set -- $e; b="$ROOT/$1.bak_S1242_$2"; { \cp -p "$ROOT/$1" "$b" && [ "$(p8 "$b")" = "$2" ]; } || stop "!! [4/6] could not back up $1 - nothing placed"; done
for e in "${FILES[@]}"; do set -- $e; S="$(stg "$1")"
  { cat "$KDIR/to/$(basename "$1")" > "$S" && chmod --reference="$ROOT/$1" "$S" 2>/dev/null; chown --reference="$ROOT/$1" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$1")" ]; } || stop "!! [4/6] could not stage $1 - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do set -- $e; mv -f "$(stg "$1")" "$ROOT/$1" || restore "the rename of $1"; [ "$(m5 "$ROOT/$1")" = "$(to_of "$1")" ] || restore "the read back of $1"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|month_jobs vehicle papers NOT" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] three files placed (backups .bak_S1242_*), read back at their pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B -c "import month_jobs as F, aaj_seed as S, json; d = json.load(open('aaj_duties.json', encoding='utf-8')); ids = [r['id'] for r in d['extra']]; dl = [l['id'] for l in next(p for p in S.PEOPLE if p['key'] == 'darpan')['lines']]; print('LOADED', F.K_S1242 == 'S1242' and 'darpan.gaadiyan' in ids and 'manoj.gaadiyan' in ids and 'darpan.gaadiyan' in dl)" 2>&1) )
echo "$LR" | grep -q "^LOADED True" || restore "the placed files do not load: $(echo "$LR" | tail -1 | cut -c1-120)"
say "[5/6] the placed files load: Darpan's 'गाड़ियाँ' line and your console line are on the lists (hidden while the card is OFF)"
say "      Your switch (Darpan sees the card and his one line from the moment you tap it): https://followup.dr-manoj.in/finance/monthjobs/gaadiyan"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1242.sh"
