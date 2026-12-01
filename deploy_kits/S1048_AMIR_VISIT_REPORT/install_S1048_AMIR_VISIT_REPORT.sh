#!/bin/bash
# =============================================================================
#  install_S1048_AMIR_VISIT_REPORT.sh · kit S1048 (01-Dec-2026, Sanjeevni session 585) · the owner's "Ok" 15:19 IST (mockups v4)
#  THE OWNER'S REPORT OF EACH AMIR VISIT: one WhatsApp to his own number + one notification from our own server, 15 minutes after Amir
#  taps Band (or 3 hours after his punch, "Band not tapped"): Done · Left, numbered and named in full · his last 7 visits.
#   /root/finance/amir_visit.py    NEW      : the report (his card read through amir_day.state, in English), its table, the send
#   /root/finance/owner_notice.py  2e52ec12 : one block before __main__ -- the five-minute pass asks amir_visit; the notification opens its page
#   /root/finance/amir_day.py      878bf801 : one block at the end -- GET /finance/amir/visit (the owner only)   [S1046 first]
#   /root/finance/supplier_msg.py  2d53398e : one block at the end -- the report never on the staff's stuck-message list
#   finance.db : nothing written by the install (the module writes its table and five amir_visit.* settings on its first tick)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1048kit && \cp -rp /root/deploy/repo/deploy_kits/S1048_AMIR_VISIT_REPORT /tmp/s1048kit && bash /tmp/s1048kit/install_S1048_AMIR_VISIT_REPORT.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1048_AMIR_VISIT_REPORT"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/owner_notice.py 2e52ec12e3d2b0ec8ad5ac42b3368905"
       "finance/amir_day.py 878bf801159e50b5033c9d4f2f825d03"
       "finance/supplier_msg.py 2d53398e5fc53351d79f4f9e37700ea7"
       "finance/amir_visit.py NEW")
READS=("finance/purchase_statement.py 41784e7d")
WALK_MIN="${WALK_MIN:-15}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1048_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; SETDONE=0  # (no settings written by this kit)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1048"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" SPINE_DB="$SCR/spine.db" ORDER_PUSH_NONE=1 OWNER_NOTICE_LOCK="$SCR/on.lock" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"
    if [ "$fr" = NEW ]; then rm -f "$f"; else b="$f.bak_S1048_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; fi; done
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $( [ -f "$ROOT/$n" ] && m5 "$ROOT/$n" | cut -c1-8 || echo absent) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK "*) a=${r#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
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
  if [ "$fr" = NEW ]; then [ -e "$ROOT/$n" ] && stop "!! [2/6] $ROOT/$n already exists - this kit makes it new. STOP, nothing installed. Tell Claude."
  else [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in amir_visit.py owner_notice.py amir_day.py supplier_msg.py walk_s1048.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
say "[2/6] three files at their FROM pins, amir_visit.py not there yet; purchase_statement.py read at its pin; the kit compiles on both pythons"
# [3/6] the walk on a COPY of the live database (twice), and the control (the live files) must go red
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" && { [ ! -s "$SPINE" ] || copydb "$SPINE" "$SCR/spine.db"; } || stop "!! [3/6] could not take a copy of the database or the spine - nothing installed"
W1=$(py "$KDIR/walk_s1048.py" "$SCR/new/finance" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1048.py" "$SCR/new/finance" "$SCR/copyW.db")
[ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1048.py" "$SCR/old/finance" "$SCR/copyW.db")
echo "$W0" | grep -q "^FAIL W01 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live files ($(echo "$W0" | tail -1))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$fr" = NEW ] && continue; b="$ROOT/$n.bak_S1048_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
REF="$ROOT/finance/owner_notice.py"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$REF" "$S" 2>/dev/null; chown --reference="$REF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/amir/visit /finance/amir/step/3 /finance/amir/api/bws_line; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import amir_visit as V, owner_notice as ON, amir_day as A, supplier_msg as SM
print('S1048 modules ok', V.KIT, ON.KIT_S1048, A.KIT_S1048, SM.KIT_S1048, hasattr(ON, '_collect_before_s1048'))" 2>&1 | tail -1)
  [ "$TK" = "S1048 modules ok S1048_AMIR_VISIT_REPORT S1048_AMIR_VISIT_REPORT S1048_AMIR_VISIT_REPORT S1048_AMIR_VISIT_REPORT True" ] || restore "the modules do not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1048 .*failed|No module named .amir_visit|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] four files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance $c1, the doors answer, the modules load on both pythons, the log clean"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_NONE=1 timeout 300 "$VPY" -W ignore -B -c "
import sqlite3, amir_visit as V
c = sqlite3.connect('$SCR/copyS.db'); c.row_factory = sqlite3.Row
d = V.now_ist().date().isoformat()
it = V.open_items(c, d); h = V.history(c, d)
print('S1048 shape: %d open on Amir\'s card now; %d earlier visits; WhatsApp to ..%s' % (len(it), len(h), V._wa_to(c)[-4:] or 'NO NUMBER'))" 2>&1 | tail -1)
case "$SH" in "S1048 shape: "*) ;; *) restore "the live shape ($SH)";; esac
rm -f "$SCR/copyS.db"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] $SH  (on a copy)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1048_*. Undo: bash /root/deploy/repo/deploy_kits/S1048_AMIR_VISIT_REPORT/undo_s1048.sh"
