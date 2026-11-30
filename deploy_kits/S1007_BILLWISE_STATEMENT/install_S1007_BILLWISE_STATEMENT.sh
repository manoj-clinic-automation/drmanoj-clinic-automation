#!/bin/bash
# =============================================================================
#  install_S1007_BILLWISE_STATEMENT.sh · kit S1007 (30-Nov-2026, Sanjeevni session 564) · the owner's 'Looks ok' 09:28 + 'Ok, proceed' 09:29
#  THE BILL-WISE PURCHASE STATEMENT, CHECKED BY STAFF AGAINST THE PAPER BILLS -- step 1 of his purchase check; the month lock waits for it.
#   NEW /root/finance/purchase_statement.py          : the statement, its versions, the marks, the doors, the print, the cards
#   /root/finance/porders.py           daf6f92b      : the staff doors mounted on the porders unit + the banner (an appended block)
#   /root/finance/purchase_app.py      9a5d5cd7      : the ONE lock gate waits for step 1; his taps at /api/bws/act (an appended block)
#   /root/finance/scan_register.py     60969945      : his purchase check opens with the step-1 card (an appended block)
#   /root/finance/amir_day.py          164dbceb      : Amir's card carries the marks that are his + his one door (an appended block)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1007kit && \cp -rp /root/deploy/repo/deploy_kits/S1007_BILLWISE_STATEMENT /tmp/s1007kit && bash /tmp/s1007kit/install_S1007_BILLWISE_STATEMENT.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1007_BILLWISE_STATEMENT"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/porders.py daf6f92bfe99cb952aa0a509bacf38d3"
       "finance/purchase_app.py 9a5d5cd7a17eff313a9ad880d54095ea"
       "finance/scan_register.py 6096994514fbd68a40b3c9f46603adfd"
       "finance/amir_day.py 164dbceb5889e692b6d0c9e25a1559c2")
NEWF="finance/purchase_statement.py"
WALK_MIN="${WALK_MIN:-55}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1007_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1007"; }
on_exit() { for e in "${FILES[@]}" "$NEWF x"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1007_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.removed_S1007_$STAMP"
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   purchase_statement.py moved aside; its bws_* tables stay (nothing reads them)"
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1007 walk "*) a=${r#S1007 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance_ui" "$d/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null
  \cp -rp "$ROOT"/finance/xlrd "$d/" 2>/dev/null; return 0; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ ! -e "$ROOT/$NEWF" ] || stop "!! [2/6] $ROOT/$NEWF already exists - STOP, nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
say "[2/6] the four files at their FROM pins, purchase_statement.py new; the kit compiles on both pythons"
# [3/6] the walk on a COPY of the live database (twice), and the control on the live files (it must go red)
layout "$SCR/rest"; mkdir -p "$SCR/to" "$SCR/old"
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/to/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$ROOT/$n" "$SCR/old/" || stop "!! [3/6] could not lay out the control - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1007.py" "$SCR/to" "$SCR/rest" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1007.py" "$SCR/to" "$SCR/rest" "$SCR/copyW.db"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1007.py" "$SCR/old" "$SCR/rest" "$SCR/copyW.db")
echo "$W0" | grep -q "^FAIL W0 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live files ($(echo "$W0" | grep '^FAIL W0' | head -1 | cut -c1-40))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1007_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"; ref="$f"; [ -e "$f" ] || ref="$ROOT/finance/porders.py"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "$NEWF x" "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import purchase_statement as P, purchase_app as A, scan_register as R, amir_day as D, porders as O
print('S1007 modules ok', P.KIT, hasattr(A, '_lock_gate_before_s1007'), hasattr(R, '_check_body_before_s1007'), hasattr(D, 's1007_bws_act'), hasattr(O, '_init_before_s1007'), P.selftest())" 2>&1 | tail -1)
[ "$TK" = "S1007 modules ok S1007_BILLWISE_STATEMENT True True True True True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1007: the bill-wise statement NOT mounted|porders NOT mounted|purchase_app NOT mounted|amir_day.*NOT mounted|No module named .purchase_statement" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] five files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance $c1, the modules load, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
# [5/6] the walk once more, on the INSTALLED files (a fresh copy of the database)
layout "$SCR/inst"; copydb "$LIVE_DB" "$SCR/copyI.db" || restore "could not copy the database for the last walk"
W3=$(py "$KDIR/walk_s1007.py" "$SCR/inst" "$SCR/inst" "$SCR/copyI.db"); walkok "$W3" || restore "the walk on the installed files: $(echo "$W3" | tail -1)"
rm -f "$SCR"/copy?.db
say "[5/6] the walk on the installed files: $(echo "$W3" | tail -1)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1007_*. Undo: bash $KDIR/undo_s1007.sh"
