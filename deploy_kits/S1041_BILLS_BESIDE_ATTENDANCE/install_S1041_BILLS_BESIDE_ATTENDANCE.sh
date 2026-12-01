#!/bin/bash
# =============================================================================
#  install_S1041_BILLS_BESIDE_ATTENDANCE.sh · kit S1041 (01-Dec-2026, Sanjeevni session 585) · the owner's 'mockups ok' 12:42 IST
#  SHIVANI ON THE 1ST: the month's bill-wise purchase list sits beside the attendance correction sheet.
#   /root/finance/aaj_duties.json           90233998 : two fetch duties after the attendance ones (the parent's file; PLANNED on the board)
#   /root/finance/aaj_seed.py               7de34a70 : one block at the end -- reception's two lines placed under their attendance twins
#   /root/finance/purchase_statement.py     e11c870a : one block before main -- GET /finance/porders/bws/api/line; the way back to the attendance screen
#   /root/staff_register/att_correction.py  448de63a : one block at the end -- the bill card on reception's attendance correction screen
#  finance.db: nothing written. Services restarted: clinic-finance, staff-register.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1041kit && \cp -rp /root/deploy/repo/deploy_kits/S1041_BILLS_BESIDE_ATTENDANCE /tmp/s1041kit && bash /tmp/s1041kit/install_S1041_BILLS_BESIDE_ATTENDANCE.sh
#  (DRY=1 before bash: every gate, the walk and the control on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1041_BILLS_BESIDE_ATTENDANCE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance staff-register)
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; DMAP="${DMAP:-$ROOT/deploy/repo/claude_code_briefs/DUTY_MAP.json}"
FILES=("finance/aaj_duties.json 90233998dd41fb86d8e65448227a5f44"
       "finance/aaj_seed.py 7de34a702a7299e2afaf49f7c4bd888f"
       "finance/purchase_statement.py e11c870a0996ab44fc44ba27687eaafa"
       "staff_register/att_correction.py 448de63aa625cc0a8fd4e01b48232a0f")
READS=("finance/aaj_kaam.py cd232b1c")
WALK_MIN="${WALK_MIN:-11}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1041_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1041"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1041_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz), register $(wait200 8044 /register/login). Send a photo of this screen to Claude."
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
for p in "$APY" "$VPY"; do for f in aaj_seed.py purchase_statement.py att_correction.py walk_s1041.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done
  "$p" -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" "$KDIR/aaj_duties.json" || stop "!! [2/6] aaj_duties.json does not read on $p - nothing installed"; done
[ -s "$LIVE_DB" ] && [ -s "$DMAP" ] || stop "!! [2/6] the database ($LIVE_DB) or the duty map ($DMAP) is not there - nothing installed. Tell Claude."
say "[2/6] four files at their FROM pins; aaj_kaam.py read at its pin; the kit compiles on both pythons, the duties read"
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1041.py" "$SCR/new/finance" "$SCR/new/staff_register" "$SCR/copyW.db" "$DMAP"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W0=$(py "$KDIR/walk_s1041.py" "$SCR/old/finance" "$SCR/old/staff_register" "$SCR/copyW.db" "$DMAP")
echo "$W0" | grep -q "^FAIL W01 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
rm -f "$SCR/copyW.db"
say "[3/6] the walk on a copy: $R1; the control red on the live files ($(echo "$W0" | tail -1))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); r0=$(hz 8044 /register/login)
[ "$f0" = 200 ] && [ "$r0" = 200 ] || stop "!! [4/6] before the install finance $f0, register $r0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1041_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ROOT/$n" "$S" 2>/dev/null; chown --reference="$ROOT/$n" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 8044 /register/login); [ "$c2" = 200 ] || restore "staff register /register/login $c2 after the restart"
for u in "8106 /finance/porders/bws/api/line" "8106 /finance/porders/bws/api/healthz" "8106 /finance/aaj/api/list" "8044 /register/attcorr/enter"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import sys; sys.path.insert(0, '$ROOT/staff_register')
import aaj_seed as S, purchase_statement as P, att_correction as A
ids=[l['id'] for p in S.PEOPLE if p['key']=='reception' for l in p['lines']]
print('S1041 modules ok', P.KIT_S1041, 'reception.bws_print' in ids and 'reception.bws_mark' in ids, A.FORM_HTML.count('<!-- S1041 -->'))" 2>&1 | tail -1)
  [ "$TK" = "S1041 modules ok S1041_BILLS_BESIDE_ATTENDANCE True 2" ] || restore "the modules do not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|purchase_statement line:|att_correction not installed|NOT mounted" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] four files placed and read back; finance + staff register restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1, register $c2); the doors answer; the modules load on both pythons; the logs clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && FINANCE_DB="$SCR/copyS.db" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import sqlite3, purchase_statement as P
c = sqlite3.connect('$SCR/copyS.db'); c.row_factory = sqlite3.Row
r = P.s1041_line(c, 'shivani')
cfg = 0
try:
    cfg = c.execute(\"SELECT COUNT(*) FROM aaj_cfg WHERE person='reception'\").fetchone()[0]
except sqlite3.Error:
    pass
print('S1041 shape: shivani print %s mark %s (%s)%s' % (r['print_open'], r['mark_open'], r['month'] or 'no month at her step', ' . the owner has edited reception panel: switch the two new lines on there' if cfg else ''))" 2>&1 | tail -1)
case "$SH" in "S1041 shape: "*) ;; *) restore "the live shape ($SH)";; esac
rm -f "$SCR/copyS.db"
say "[5/6] $SH  (on a copy)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1041_*. Undo: bash /root/deploy/repo/deploy_kits/S1041_BILLS_BESIDE_ATTENDANCE/undo_s1041.sh"
