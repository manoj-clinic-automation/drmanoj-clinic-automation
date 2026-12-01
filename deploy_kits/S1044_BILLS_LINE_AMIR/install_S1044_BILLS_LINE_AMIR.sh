#!/bin/bash
# =============================================================================
#  install_S1044_BILLS_LINE_AMIR.sh · kit S1044 (01-Dec-2026, Sanjeevni session 585) · the owner's 'mockups ok' 12:42 IST
#  AMIR GETS THE BILL CHECK'S GREEN LINE TOO (the owner 14:18 IST: "this line comes to Amir as well").
#   /root/finance/purchase_statement.py  (S1043 TO) : one block before main -- the door's line for Amir (amir_open, green)
#   /root/finance/aaj_duties.json        (S1043 TO) : one fetch duty amir.bws_status (the parent's file, PLANNED)
#   /root/finance/aaj_seed.py            (S1043 TO) : one block at the end -- the line in Amir's panel after his purchase exports (parent's)
#  finance.db: nothing written. Services restarted: clinic-finance.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1044kit && \cp -rp /root/deploy/repo/deploy_kits/S1044_BILLS_LINE_AMIR /tmp/s1044kit && bash /tmp/s1044kit/install_S1044_BILLS_LINE_AMIR.sh
#  (DRY=1 before bash: every gate, the walk and the control on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1044_BILLS_LINE_AMIR"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; DMAP="${DMAP:-$ROOT/deploy/repo/claude_code_briefs/DUTY_MAP.json}"
FILES=("finance/purchase_statement.py 8a12b7cec004fcf85cf31cefcfb3a586"
       "finance/aaj_duties.json 177962216b8fcd6672101bc380a5f4d1"
       "finance/aaj_seed.py f7764e2fe910fe3d2f1a6d693a9ebccb")
READS=("finance/aaj_kaam.py cd232b1c")
WALK_MIN="${WALK_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1044_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1044"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1044_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK "*) a=${r#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine" "$d/staff_register"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null
  \cp -p "$ROOT"/staff_register/att_correction.py "$d/staff_register/" 2>/dev/null; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in aaj_seed.py purchase_statement.py walk_s1044.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done
  "$p" -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" "$KDIR/aaj_duties.json" || stop "!! [2/6] aaj_duties.json does not read on $p - nothing installed"; done
[ -s "$LIVE_DB" ] && [ -s "$DMAP" ] || stop "!! [2/6] the database ($LIVE_DB) or the duty map ($DMAP) is not there - nothing installed. Tell Claude."
say "[2/6] three files at their FROM pins; aaj_kaam.py read at its pin; the kit compiles on both pythons, the duties read"
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1044.py" "$SCR/new/finance" "$SCR/copyW.db" "$DMAP"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W0=$(py "$KDIR/walk_s1044.py" "$SCR/old/finance" "$SCR/copyW.db" "$DMAP")
echo "$W0" | grep -q "^FAIL W02 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
rm -f "$SCR/copyW.db"
say "[3/6] the walk on a copy: $R1; the control red on the live files ($(echo "$W0" | tail -1))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1044_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ROOT/$n" "$S" 2>/dev/null; chown --reference="$ROOT/$n" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders/bws/api/line" "8106 /finance/porders/bws/api/healthz" "8106 /finance/aaj/api/list" "8106 /finance/aaj" "8106 /finance/console/api/state"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import aaj_seed as S, purchase_statement as P
ids=[l['id'] for p in S.PEOPLE for l in p['lines']]
print('S1044 modules ok', P.KIT_S1044, 'amir.bws_status' in ids)" 2>&1 | tail -1)
  [ "$TK" = "S1044 modules ok S1044_BILLS_LINE_AMIR True" ] || restore "the modules do not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|purchase_statement line:|NOT mounted" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] three files placed and read back; finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the modules load on both pythons; the logs clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && FINANCE_DB="$SCR/copyS.db" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import sqlite3, purchase_statement as P
c = sqlite3.connect('$SCR/copyS.db'); c.row_factory = sqlite3.Row
a = P.s1041_line(c, 'amir')
print('S1044 shape: amir %s' % (a.get('amir_text') or 'nothing yet'))" 2>&1 | tail -1)
case "$SH" in "S1044 shape: "*) ;; *) restore "the live shape ($SH)";; esac
rm -f "$SCR/copyS.db"
say "[5/6] $SH  (on a copy)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1044_*. Undo: bash /root/deploy/repo/deploy_kits/S1044_BILLS_LINE_AMIR/undo_s1044.sh"
