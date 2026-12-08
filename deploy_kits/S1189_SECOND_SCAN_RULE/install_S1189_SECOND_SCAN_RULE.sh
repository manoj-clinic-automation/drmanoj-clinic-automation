#!/bin/bash
# =============================================================================
#  install_S1189_SECOND_SCAN_RULE.sh · kit S1189 (08-Dec-2026, Sanjeevni session 656) · SJ-7 kit 8 (K4c-f), his rule 11:15 + 'Proceed' 11:25
#   Two papers are one bill only when the dealer, the FULL bill number and the date agree; the total then decides: the same = a repeat, set
#   aside quietly; different = the dealer's corrected re-issue, the newer paper takes the bill (his Undo on the Purchase check page).
#   finance/purchase_app.py: ONE block appended at the end (nothing above it changed). NEW finance/s1189_rematch.py: the 23:59 cron's pass
#   with purchase_app imported whole (the old `purchase_app.py rematch` never loaded the blocks after its first __main__). Setting
#   purchase.second_scan_rule = 1. The S439 crontab line calls s1189_rematch.py instead (its tag kept, + S1189). clinic-finance restarted.
#  [3/6] = the walk on copies of the live data (the old and the new pass side by side, every difference the rule's; made-up papers in every
#          shape), the control (4 mutants). [5/6] = the first pass on the live database (the one-time re-reading of every paper set aside:
#          each named with both papers' readings and the rule's word; a person's answer kept).
#  One line (keeps running if the window closes; its output also in /root/deploy/S1189_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1189kit && \cp -rp /root/deploy/repo/deploy_kits/S1189_SECOND_SCAN_RULE /tmp/s1189kit && : > /root/deploy/S1189_install.log && (setsid nohup bash /tmp/s1189kit/install_S1189_SECOND_SCAN_RULE.sh > /root/deploy/S1189_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1189_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1189_SECOND_SCAN_RULE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; ASSETS="${ASSETS:-$ROOT/assetapp/assets.db}"
CRON_KEEP="${CRON_KEEP:-/root/deploy/S1189_cron_before.txt}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/purchase_app.py 2e61d214")
NEWF=("finance/s1189_rematch.py")
READS=("finance/scan_register.py 2cc89def" "finance/pharm_alert.py fc18b7fe")
WALK_MIN="${WALK_MIN:-23}"; CONTROL_MIN="${CONTROL_MIN:-4}"
OLDTAG="# S439_SCANS_SMS_SCROLL"; TAG="S1189_SECOND_SCAN_RULE"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1189_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1189"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
on_exit() { for r in "${FILES[@]}" "${NEWF[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" VPY="$VPY" CRONTAB="$CRONTAB" LIVE_DB="$LIVE_DB" SYSTEMCTL="$SYSTEMCTL" CRON_KEEP="$CRON_KEEP" NORESTART=1 bash "$KDIR/undo_s1189.sh" 2>&1 | sed 's/^/   /'
  restart || true
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/" 2>/dev/null
  \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 900 "$VPY" -u -W ignore -B "$KDIR/walk_s1189.py" "$SCR/w.db" "$SCR/wa.db" "$KDIR/to" "$SCR/fin" ${1:-} 2>&1); }
alltop() { for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; [ "$(cron_n)" = 1 ]; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in purchase_app.py s1189_rematch.py; do [ "$(m5 "$KDIR/to/$f")" = "$(to_of "finance/$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - purchase_app.py and s1189_rematch.py at their TO pins and the crontab line in."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -e "$ROOT/finance/s1189_rematch.py" ] && stop "!! [2/6] $ROOT/finance/s1189_rematch.py is there already and is not this kit's - STOP, nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in to/purchase_app.py to/s1189_rematch.py walk_s1189.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
[ -s "$ASSETS" ] || stop "!! [2/6] the asset app's database is not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] root's crontab could not be read - nothing installed. Tell Claude."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] a line naming $TAG is in the crontab already - STOP, nothing installed. Tell Claude."
NOLD=$(grep -F -- "$OLDTAG" "$SCR/cron.before" | grep -c -F "/finance/purchase_app.py rematch")
[ "$NOLD" = 1 ] || stop "!! [2/6] the 23:59 scan pass line ($OLDTAG, purchase_app.py rematch) is there $NOLD times, not once - STOP, nothing installed. Tell Claude."
say "[2/6] the files read at their pins; s1189_rematch.py new; the kit compiles on both pythons; the crontab read (the 23:59 pass line once)"
layout "$SCR/fin"; copydb "$LIVE_DB" "$SCR/w.db" && copydb "$ASSETS" "$SCR/wa.db" || stop "!! [3/6] no copy of the live data - nothing installed"
MUTS="${MUTS:-total exactdate noask older}"
W0=""; nred=0; for m in $MUTS; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"; case "$R" in "WALK "*) a=${R#WALK }; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; esac; done
[ "${nred:-0}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of the mutants ($MUTS) went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED|side by side|^     B-" | head -14 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -6 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
rm -f "$SCR/w.db" "$SCR/wa.db"
SBS=$(echo "$W1" | grep -E "^   side by side: " | head -1); NX=$(echo "$SBS" | awk '{print $4}'); NY=$(echo "$SBS" | awk '{print $8}')
{ [ -n "$NX" ] && [ "$NX" -le "${MAX_STATES:-15}" ] && [ "$NY" -le "${MAX_MOVES:-3}" ]; } || { echo "$W1" | grep -E "side by side|^     B-" | head -16 | cut -c1-200
  stop "!! [3/6] the first pass would change more than expected ($NX papers, $NY bills; at most ${MAX_STATES:-15} and ${MAX_MOVES:-3}) - nothing installed. Send a photo of this screen to Claude."; }
say "[3/6] the walk on copies of the live data: $R1; the control: $nred of the mutants red ($W0)"
echo "$W1" | grep -E "side by side|^     B-[0-9]+ [a-z_]+ -> |made-up acts" | head -14 | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then echo "$W1" | grep -E "^     B-" | cut -c1-260; say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
\cp -p "$SCR/cron.before" "$CRON_KEEP" || stop "!! [4/6] could not keep the crontab before - nothing placed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1189_$p" && [ "$(m5 "$ROOT/$n.bak_S1189_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/finance/purchase_app.py"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
ST=$(py -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
c.execute(\"INSERT OR REPLACE INTO setting (key, value, note) VALUES ('purchase.second_scan_rule', '1', 'S1189: two papers are one bill on dealer + full number + date; the total picks the paper')\")
c.commit(); print('purchase.second_scan_rule=%s' % c.execute(\"SELECT value FROM setting WHERE key='purchase.second_scan_rule'\").fetchone()[0])" "$LIVE_DB" | tail -1)
[ "$ST" = "purchase.second_scan_rule=1" ] || restore "the setting ($ST)"
sed '/S439_SCANS_SMS_SCROLL/ { s#/finance/purchase_app.py rematch#/finance/s1189_rematch.py rematch#; s#$# S1189_SECOND_SCAN_RULE#; }' "$SCR/cron.before" > "$SCR/cron.new"
[ "$(grep -c -F "/finance/s1189_rematch.py rematch" "$SCR/cron.new")" = 1 ] && [ "$(grep -c -F "/finance/purchase_app.py rematch" "$SCR/cron.new")" = 0 ] \
  && [ "$(wc -l < "$SCR/cron.new")" = "$(wc -l < "$SCR/cron.before")" ] || restore "the crontab line could not be rewritten"
"$CRONTAB" - < "$SCR/cron.new" && [ "$(cron_n)" = 1 ] || restore "the crontab line"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/purchase/page/scans" "8106 /finance/porders/s454/scan"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] purchase_app.py placed (backup .bak_S1189_2e61d214), s1189_rematch.py new, each read back; $ST; the 23:59 line now runs s1189_rematch.py; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages answer; the log clean"
P5=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" ASSETS_DB="$ASSETS" REMATCH_WHO="S1189 install" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B s1189_rematch.py rematch 2>&1 | tail -1)
case "$P5" in "S439 rematch "*) ;; *) restore "the first pass: $P5";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
AC=$(py -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
n = lambda q: c.execute(q).fetchone()[0]
print('moved %d . held %d . set aside now %d . asked about a bill with its paper %d' % (n(\"SELECT COUNT(*) FROM s1189_reissue WHERE what='moved'\"),
      n(\"SELECT COUNT(*) FROM s1189_reissue WHERE what LIKE 'held%'\"), n(\"SELECT COUNT(*) FROM purchase_scan_state WHERE why='dup'\"),
      n(\"SELECT COUNT(*) FROM purchase_scan_state s JOIN purchase_scan_link l ON l.bill_id=s.likely_bill AND l.asset_bill_id<>s.asset_bill_id WHERE s.why IN ('number_differs','amount_differs','no_digits') AND s.dup_ok IS NULL\")))" "$LIVE_DB" | tail -1)
say "[5/6] ${P5}" | cut -c1-300
say "[5/6] $AC"
say "[5/6] every paper set aside, read again by the rule:"
(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" ASSETS_DB="$ASSETS" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B s1189_rematch.py --review 2>&1) | cut -c1-260 | sed 's/^/   /'
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1189.sh"
