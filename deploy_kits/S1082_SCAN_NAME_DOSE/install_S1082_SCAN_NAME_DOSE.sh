#!/bin/bash
# =============================================================================
#  install_S1082_SCAN_NAME_DOSE.sh · kit S1082 (02-Dec-2026, Sanjeevni session 602) · the owner's word 14:29 IST "do what is required"
#  DOLONEX: Yogendra's bill B-0379 prints "DOLONEX INJ", Marg and the order "DOLONEX 2 ML INJ" -- never paired, so the 63 vials tapped on
#  01-Dec counted nothing and the next morning's list ordered 63 again. The one pairing learns ONE narrow rule (same words, only the
#  strength / volume left off the bill, the only such item on the order and the only such line on the bill).
#   /root/finance/order_track.py (S958 TO c8b1659a) : one block at the end -- match_lines makes that pair after its own
#  finance.db: nothing written by the install (the stock record's own 10-minute cron picks it up). Services restarted: clinic-finance.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1082kit && \cp -rp /root/deploy/repo/deploy_kits/S1082_SCAN_NAME_DOSE /tmp/s1082kit && bash /tmp/s1082kit/install_S1082_SCAN_NAME_DOSE.sh
#  (DRY=1 before bash: every gate, the walk and the control on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1082_SCAN_NAME_DOSE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_track.py c8b1659abc5795b99f1b7ac2d1201b4e")
READS=("finance/med_names.py" "finance/stock_figure.py 9dc7a5e7" "finance/order_judge.py 03c27c73")
WALK_MIN="${WALK_MIN:-7}"; CONTROL_MIN="${CONTROL_MIN:-2}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1082_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1082"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1082_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1082 walk "*) a=${r#S1082 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }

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
for r in "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$p" = "$n" ] || [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in order_track.py walk_s1082.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
say "[2/6] order_track.py at its FROM pin; med_names / stock_figure / order_judge read; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
\cp -p "$SCR/copyW.db" "$SCR/copyC.db"
W1=$(py "$KDIR/walk_s1082.py" "$SCR/new/finance" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^RED|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W0=$(py "$KDIR/walk_s1082.py" "$SCR/old/finance" "$SCR/copyC.db" --control | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") a=${W0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: $W0 - nothing installed";;
  *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy: $R1; the control on the live files: $W0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1082_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ROOT/$n" "$S" 2>/dev/null; chown --reference="$ROOT/$n" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders/flow" "8106 /finance/porders/api/today" "8106 /finance/stockcheck/api/rows" "8106 /finance/darpan/kal"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import order_track as T
print('S1082 module ok', T.KIT_S1082, T.match_lines.__module__, T.s1082_same('DOLONEX 2 ML INJ', 'DOLONEX INJ'))" 2>&1 | tail -1)
  [ "$TK" = "S1082 module ok S1082_SCAN_NAME_DOSE order_track True" ] || restore "order_track does not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1082" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] order_track.py placed and read back; finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the module loads on both pythons; the logs clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B -c "
import sqlite3, order_track as OT
c = sqlite3.connect('$SCR/copyS.db'); c.row_factory = sqlite3.Row
x = OT.Ctx(c)
sid = [i for i, s in x.scans.items() if s.get('stamp_no') == 'B-0379'] if x.ok else []
if not sid:
    print('S1082 shape: B-0379 not in reach of the scan store -- the walk stands')
else:
    rd = [(n, 'B-0379') for n in x.names(sid[0])]
    h = OT.match_lines(c, 'YOGENDRA AGENCIES', ['DOLONEX 2 ML INJ'], rd, x.sf)
    print('S1082 shape: B-0379 reads %d line(s); DOLONEX 2 ML INJ %s' % (len(rd), ('paired with ' + h['DOLONEX 2 ML INJ'][0]) if h else 'NOT PAIRED'))" 2>&1 | tail -1)
case "$SH" in "S1082 shape: "*"NOT PAIRED"*) restore "the live shape ($SH)";; "S1082 shape: "*) ;; *) restore "the live shape ($SH)";; esac
rm -f "$SCR/copyS.db"
say "[5/6] $SH  (on a copy)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1082_*. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1082.sh"
