#!/bin/bash
# =============================================================================
#  install_S1093_ASK_DEALER_WA.sh · kit S1093 (04-Dec-2026, Sanjeevni session 612) · the owner 13:44-13:47 IST: a difference that is the
#  dealer's own goes back to the dealer on our WhatsApp, bill by bill. Row 7's ASK THE DEALER queues it for the reception phone; one reminder.
#   /root/finance/scan_register.py 661747e3 (S1092's) : one appended S1093 block. INSTALLS AFTER S1092.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1093kit && \cp -rp /root/deploy/repo/deploy_kits/S1093_ASK_DEALER_WA /tmp/s1093kit && bash /tmp/s1093kit/install_S1093_ASK_DEALER_WA.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1093_ASK_DEALER_WA"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/scan_register.py")
WALK_MIN="${WALK_MIN:-9}"; CTRL_MIN="${CTRL_MIN:-6}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1093_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
from_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/FROM_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1093"; }
on_exit() { for n in "${FILES[@]}"; do rm -f "$(stg "$n")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for n in "${FILES[@]}"; do fr="$(from_of "$n")"; b="$ROOT/$n.bak_S1093_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  for n in "${FILES[@]}"; do fr="$(from_of "$n")"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for n in "${FILES[@]}"; do to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - scan_register.py is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for n in "${FILES[@]}"; do fr="$(from_of "$n")"
  [ "$(m5 "$ROOT/$n")" = "8fe7b85c1f71e5b0ca09728a2ea685c7" ] && stop "!! [2/6] S1092_SUMMARY_HALVES is not installed yet - install it first (its line), then this one. Nothing installed."
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
for f in scan_register.py walk_s1093.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
say "[2/6] scan_register.py at its FROM pin; the database there; the kit compiles"
layout "$SCR/new"; layout "$SCR/old"
for n in "${FILES[@]}"; do \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1093.py" "$SCR/new/finance" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/walk"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1093 walk "*) a=${R1#S1093 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep "^RED" | head -6 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
echo "$W1" | grep -E "^ok  W0[1567]" | cut -c1-220
C1=$(py "$KDIR/walk_s1093.py" "$SCR/old/finance" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/walkc" --control | tail -1)
case "$C1" in "CONTROL: red "*) n=${C1#CONTROL: red }; [ "${n%% *}" -ge "$CTRL_MIN" ] || stop "!! [3/6] the control did not go red enough ($C1) - nothing installed";; *) stop "!! [3/6] the control did not finish ($C1) - nothing installed";; esac
rm -rf "$SCR/copyW.db" "$SCR/walk" "$SCR/walkc"
say "[3/6] the walk on a copy of the live data: $R1 . the control on the live files: $C1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for n in "${FILES[@]}"; do fr="$(from_of "$n")"; b="$ROOT/$n.bak_S1093_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for n in "${FILES[@]}"; do S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for n in "${FILES[@]}"; do mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/purchase/page/check "/finance/purchase/page/check?month=2026-11"; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "import scan_register as S; print('S1093 module ok', S.KIT_S1093)" 2>&1 | tail -1)
[ "$TK" = "S1093 module ok S1093_ASK_DEALER_WA" ] || restore "the module does not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1093|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] scan_register.py placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, the doors answer, the modules load, the log clean"
copydb "$LIVE_DB" "$SCR/copyR.db" || restore "a copy of the database for the live read"
RD=$(cd "$ROOT/finance" && FINANCE_DB="$SCR/copyR.db" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B -c "
import sqlite3, scan_register as S
c = sqlite3.connect('$SCR/copyR.db'); c.row_factory = sqlite3.Row
ds = S.s750_dealers(c, '2026-11')
n = {}
for d in ds: n[S._s756_cat(d)] = n.get(S._s756_cat(d), 0) + 1
mn = [d for d in ds if 'MANNAT' in d['key']]
b = S.s1093_body(mn[0], '2026-11') if mn else ''
print('November row 7 now: %s . Mannat: %s . its WhatsApp would read: %s' % (S._s756_words(ds), S._s756_cat(mn[0]) if mn else '-', (b.split(chr(10))[0] + ' ... ' + b.split(chr(10))[-1][:40]) if b else '(nothing differs)'))
" 2>&1 | tail -1)
case "$RD" in "November row 7 now:"*) ;; *) restore "the live read of row 7: $(echo "$RD" | cut -c1-160)";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] $(echo "$RD" | cut -c1-230)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1093_*. Undo: bash $KDIR/undo_s1093.sh"
