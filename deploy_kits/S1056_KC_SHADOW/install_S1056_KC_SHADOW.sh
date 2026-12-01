#!/bin/bash
# =============================================================================
#  install_S1056_KC_SHADOW.sh · kit S1056 (01-Dec-2026, Sanjeevni session 591) · his "start kc build" 21:51 IST -- K-C IN SHADOW (D1189, D1190):
#  the system's medicine order worked out with K-C's rules every morning BESIDE the live list -- the Monday + Friday rhythm, cover to the
#  dealer's next K-C day + lead + safety 7, no usual lot / box / 14-day cap. NOTHING staff or dealers see changes; no service restart.
#   NEW /root/finance/order_kc.py          : the shadow (its own process, an in-memory copy of finance.db; the web server never imports it)
#   + the data step order_kc.py seed       : one K-C rhythm row per dealer (new table order_kc_rhythm; audited)
#   + one crontab line (# S1056_KC_SHADOW)  : order_kc.py shadow at 09:12 Mon-Sat IST, behind ALL_OFF, under flock
#  Read, never written: /root/finance/order_rules.py 7201cf1a (the names it swaps in its own process are checked against these bytes).
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1056kit && \cp -rp /root/deploy/repo/deploy_kits/S1056_KC_SHADOW /tmp/s1056kit && bash /tmp/s1056kit/install_S1056_KC_SHADOW.sh
#  (DRY=1 before bash: every gate, the walks and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1056_KC_SHADOW"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
NEWF="$ROOT/finance/order_kc.py"
READS=("finance/order_rules.py 7201cf1a")
WALK_MIN="${WALK_MIN:-17}"
TAG="# S1056_KC_SHADOW"
CLINE="12 9 * * 1-6 [ -e /root/finance/_off/ALL_OFF ] || (cd /root/finance && TZ=Asia/Kolkata flock -n /tmp/s1056_kc.lock /root/wa/venv/bin/python3 -B order_kc.py shadow >> /root/finance/spine/order_kc.log 2>&1) $TAG K-C in shadow beside the live list (IST)"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1056_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_CHANGED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
TO="$(awk '$2=="finance/order_kc.py"{print $1}' "$KDIR/TO_PINS.md5" 2>/dev/null)"
say() { echo "$@"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.order_kc.py.s1056"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" SPINE_DB="$SPINE" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "$CRON_CHANGED" = 1 ]; then "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"; fi
  [ -f "$NEWF" ] && mv -f "$NEWF" "$NEWF.red_S1056_$STAMP" && say "   order_kc.py moved aside as order_kc.py.red_S1056_$STAMP (nothing imports it)"
  say "   The K-C tables (order_kc_*) and kc.* settings stay; nothing else reads them. Nothing staff see was touched. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1056 walk "*) a=${r#S1056 walk }; a=${a%% *}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; rm -f "$d/finance/order_kc.py"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$TO" ] && [ "$(m5 "$KDIR/order_kc.py")" = "$TO" ] || { say "!! [1/6] the kit's order_kc.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$NEWF")" = "$TO" ] && [ "$(cron_n)" = 1 ] && cron_has; then say "$KIT: ALREADY INSTALLED - order_kc.py is at the new version and the crontab line is there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${READS[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(p8 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected $fr - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -e "$NEWF" ] && stop "!! [2/6] $NEWF is already there and is not this kit's ($(p8 "$NEWF")) - nothing installed. Tell Claude."
for f in order_kc.py walk_s1056.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
[ -s "$SPINE" ] || stop "!! [2/6] the spine ($SPINE) is not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
case "$(cron_n)" in 0) ;; *) stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude.";; esac
say "[2/6] order_rules.py at 7201cf1a (read only); order_kc.py new; the kit compiles; the database, the spine and the crontab read"
# [3/6] the walk on a COPY of the live database (twice); the control on the live folder (no order_kc.py) must go red
layout "$SCR/new"; layout "$SCR/old"; \cp -p "$KDIR/order_kc.py" "$SCR/new/finance/order_kc.py" || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
\cp -p "$SCR/copyW.db" "$SCR/copyX.db"; \cp -p "$SCR/copyW.db" "$SCR/copyC.db"
W1=$(py "$KDIR/walk_s1056.py" "$SCR/new/finance" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^RED|^NOTE|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1056.py" "$SCR/new/finance" "$SCR/copyX.db" | tail -1); [ "$W2" = "$R1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(py "$KDIR/walk_s1056.py" "$SCR/old/finance" "$SCR/copyC.db" --control | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live folder: $W0 - nothing installed";; esac
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control: $W0"
[ "${REHEARSE_RED_AT:-}" = 3 ] && stop "!! [3/6] rehearsal: a forced stop before anything is placed"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
S="$ROOT/finance/.order_kc.py.s1056"
{ cat "$KDIR/order_kc.py" > "$S" && chmod --reference="$ROOT/finance/order_rules.py" "$S" 2>/dev/null; chown --reference="$ROOT/finance/order_rules.py" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$TO" ]; } || stop "!! [4/6] could not stage order_kc.py - nothing placed"
PLACING=1
mv -f "$S" "$NEWF" || restore "the rename of order_kc.py"
[ "$(m5 "$NEWF")" = "$TO" ] || restore "the read back of order_kc.py"
SD=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" FINANCE_DB="$LIVE_DB" timeout 120 "$VPY" -W ignore -B order_kc.py seed 2>&1 | tail -1)
case "$SD" in "{\"made\": "*) ;; *) restore "the seed ($SD)";; esac
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] order_kc.py placed and read back; the K-C rhythm seeded: $SD"
{ grep -v -F -- "$TAG" "$SCR/crontab.before"; echo "$CLINE"; } > "$SCR/crontab.want"
[ "$(wc -l < "$SCR/crontab.before")" = "$(( $(wc -l < "$SCR/crontab.want") - 1 ))" ] || restore "the new crontab would lose a line"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
SH=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" FINANCE_DB="$LIVE_DB" SPINE_DB="$SPINE" TZ=Asia/Kolkata timeout 600 "$VPY" -W ignore -B order_kc.py shadow 2>&1 | tail -1)
case "$SH" in *"\"day\": "*"\"lines\": "*) ;; *) restore "the first shadow run ($SH)";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the crontab line $TAG in (09:12 Mon-Sat IST); today's first K-C run (counts): ${SH#* }"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Nothing staff see changed. Undo: bash $KDIR/undo_s1056.sh"
