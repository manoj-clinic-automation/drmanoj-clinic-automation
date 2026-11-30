#!/bin/bash
# =============================================================================
#  install_S1009_STATEMENT_FROM_FIRST.sh · kit S1009 (30-Nov-2026, Sanjeevni session 565) · the owner's word 10:37 (D1156) + 'Ok , build' 11:13
#  THE BILL-WISE STATEMENT FROM THE 1st -- it no longer waits for Amir's month-end Marg export; that export only proves the list.
#   /root/finance/purchase_statement.py   718443fd -> v1.1 : version 1 from the 1st; stage 'proof'; carried scan bills; Amir asked from the 3rd
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1009kit && \cp -rp /root/deploy/repo/deploy_kits/S1009_STATEMENT_FROM_FIRST /tmp/s1009kit && bash /tmp/s1009kit/install_S1009_STATEMENT_FROM_FIRST.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1009_STATEMENT_FROM_FIRST"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/purchase_statement.py 718443fd8fe3858d2f9b5668bd72d052")
WALK_MIN="${WALK_MIN:-35}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1009_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1009"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1009_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   the three new bws_month columns stay (the old file never reads them)"
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz); $(cd /tmp && "$VPY" -B "$KDIR/reset_s1009.py" "$LIVE_DB" 2>&1 | tail -1). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1009 walk "*) a=${r#S1009 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance_ui" "$d/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null
  \cp -rp "$ROOT"/finance/xlrd "$d/" 2>/dev/null; return 0; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - the file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
say "[2/6] purchase_statement.py at its FROM pin (S1007's); the kit compiles on both pythons"
layout "$SCR/rest"; mkdir -p "$SCR/to" "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/to/" && \cp -p "$ROOT/$n" "$SCR/old/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1009.py" "$SCR/to" "$SCR/rest" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1009.py" "$SCR/to" "$SCR/rest" "$SCR/copyW.db"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1009.py" "$SCR/old" "$SCR/rest" "$SCR/copyW.db")
echo "$W0" | grep -q "^FAIL A4 " || stop "!! [3/6] the control on the live file did not go red ($(echo "$W0" | tail -1)) - nothing installed"
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live file ($(echo "$W0" | tail -1))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1009_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import purchase_statement as P, purchase_app as A, amir_day as D, porders as O
print('S1009 modules ok', P.VERSION, P.KIT_S1009, hasattr(A, '_lock_gate_before_s1007'), hasattr(D, 's1007_bws_act'), P.selftest())" 2>&1 | tail -1)
[ "$TK" = "S1009 modules ok 1.1 S1009_STATEMENT_FROM_FIRST True True True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1007: the bill-wise statement NOT mounted|porders NOT mounted|No module named .purchase_statement|purchase_statement.*Error" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] purchase_statement.py placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance $c1, the modules load, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
layout "$SCR/inst"; copydb "$LIVE_DB" "$SCR/copyI.db" || restore "could not copy the database for the last walk"
W3=$(py "$KDIR/walk_s1009.py" "$SCR/inst" "$SCR/inst" "$SCR/copyI.db"); walkok "$W3" || restore "the walk on the installed file: $(echo "$W3" | tail -1)"
rm -f "$SCR"/copy?.db
say "[5/6] the walk on the installed file: $(echo "$W3" | tail -1)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backup: *.bak_S1009_*. Undo: bash $KDIR/undo_s1009.sh"
