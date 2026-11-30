#!/bin/bash
# =============================================================================
#  install_S1005_SYSTEM_ORDER_SCREENS.sh · kit S1005 (29-Nov-2026, Sanjeevni session 564) · D1150, K-B2 of S558_KB_DESIGN, F-1804
#  THE SYSTEM'S MEDICINE ORDER ON HIS PAGE AND DARPAN'S TAB -- the top section of his Purchase orders page, a section of Darpan's
#  "आज का ऑर्डर" under the Marg sheet's list, the portal box, the Hub's Go to + Needs-you line, three pushes to him.
#  Until the switch (K-C) a final is a SHADOW final (kept and compared); reception still orders from Darpan's Marg sheet.
#   NEW /root/finance/order_today.py                    : the one reader + the doors (edits only through S997's audited doors)
#   /root/finance/order_flow.py                0ee59a55 : his page's top section + the doors mounted (an appended block)
#   /root/finance/darpan_kal.py                52b55b93 : the tab's payload carries the list; POST .../api/order/sys (an appended block)
#   /root/finance/darpan_kal.html              be840dbf : the section drawn under the one list
#   /root/finance/finance_ui/finance_approvals.html  a1a855bb : the Hub's Go to link
#   /root/finance/sanjeevni_approvals.py       e194c0bb : the Hub's Needs-you line (not final after 11:00)
#   /root/portal/portal.py                     4bb0b96a : the parent's -- ONE box in his home strip (PLANNED on the board, D646)
#   the crontab: one line # S1005_ORDER_PUSH (every 5 minutes 09:00-20:55, Monday to Saturday, IST; a push no phone took is tried again)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1005kit && \cp -rp /root/deploy/repo/deploy_kits/S1005_SYSTEM_ORDER_SCREENS /tmp/s1005kit && bash /tmp/s1005kit/install_S1005_SYSTEM_ORDER_SCREENS.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1005_SYSTEM_ORDER_SCREENS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/order_flow.py 0ee59a55b1bbaf8566e648ad8e262c35"
       "finance/darpan_kal.py 52b55b932b4678f5fc3c89be9c93ab7e"
       "finance/darpan_kal.html be840dbfb066cf9b5cb47ee227ccc33a"
       "finance/finance_ui/finance_approvals.html a1a855bbb1c61f19aa24c3d947256f39"
       "finance/sanjeevni_approvals.py e194c0bb7c20026f9b91e2da4a57f19e"
       "portal/portal.py 4bb0b96a71c3a5814719d00de0859f8b")
NEWF="finance/order_today.py"
READS=("finance/order_rules.py 280c79d9" "finance/order_d1053.py 9d65cf0a" "finance/order_sheet.py c2d599d3" "finance/porders.py daf6f92b" "finance/porders_s454.py 25d9767d")
CRON_LINE='*/5 9-20 * * 1-6 [ -e /root/finance/_off/ALL_OFF ] || (cd /root/finance && flock -n /tmp/s1005_push.lock /root/wa/venv/bin/python3 -B order_today.py tick >> /root/finance/spine/order_today.log 2>&1) # S1005_ORDER_PUSH the system-order pushes to the owner (IST)'
WALK_MIN="${WALK_MIN:-45}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1005_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_DONE=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q '# S1005_ORDER_PUSH'; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1005"; }
on_exit() { for e in "${FILES[@]}" "$NEWF x"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { "$SYSTEMCTL" restart "$FSVC"; local a=$?; "$SYSTEMCTL" restart "$PSVC"; local b=$?; [ $a = 0 ] && [ $b = 0 ]; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ "$CRON_DONE" = 1 ] && { "$CRONTAB" -l 2>/dev/null | grep -v '# S1005_ORDER_PUSH' | "$CRONTAB" -; }
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1005_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.removed_S1005_$STAMP"
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   order_today.py moved aside; the crontab line $(cron_has && echo STILL THERE || echo out); its tables stay (nothing reads them)"
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz), portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1005 walk "*) a=${r#S1005 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine" "$d/portal"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; \cp -p "$ROOT/portal/portal.py" "$d/portal/"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
cron_has || ALL=0
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version and the crontab line is in."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ ! -e "$ROOT/$NEWF" ] || stop "!! [2/6] $ROOT/$NEWF already exists - STOP, nothing installed. Tell Claude."
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
cron_has && stop "!! [2/6] a # S1005_ORDER_PUSH line is already in the crontab - STOP, nothing installed. Tell Claude."
"$CRONTAB" -l >/dev/null 2>&1 || stop "!! [2/6] the crontab cannot be read - nothing installed"
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
[ -s "$SPINE" ] && [ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) or the spine ($SPINE) is not there - nothing installed. Tell Claude."
say "[2/6] the six files at their FROM pins, order_today.py new; order_rules / order_d1053 / order_sheet / porders / porders_s454 at their pins; the crontab readable; the kit compiles on both pythons"
# [3/6] the walk on a COPY of the live database and spine (twice), and the control on the live files (it must go red)
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$SPINE" "$SCR/spine.db" || stop "!! [3/6] could not take a copy of the database or the spine - nothing installed"
W1=$(py "$KDIR/walk_s1005.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/spine.db" "$SCR/new/portal"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1005.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/spine.db" "$SCR/new/portal"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1005.py" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/spine.db" "$SCR/old/portal" --control)
echo "$W0" | grep -q "^FAIL W0 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
[ -s "$SCR/push_stub.jsonl" ] && grep -qv '"user": "manoj"' "$SCR/push_stub.jsonl" && stop "!! [3/6] a run on a copy pushed to someone other than the owner - nothing installed"
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live files ($(echo "$W0" | tail -1 | cut -c1-40))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz); p0=$(hz "$PPORT" /portal/health)
[ "$f0" = 200 ] && [ "$p0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0, portal $p0 - nothing installed"
"$CRONTAB" -l > "$ROOT/deploy/crontab.bak_S1005_$STAMP" 2>/dev/null && [ -s "$ROOT/deploy/crontab.bak_S1005_$STAMP" ] || stop "!! [4/6] could not back up the crontab - nothing placed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1005_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"; ref="$f"; [ -e "$f" ] || ref="$ROOT/finance/order_flow.py"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "$NEWF x" "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "the restart of $FSVC / $PSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "portal health $c2 after the restart"
for u in /finance/porders/api/today/healthz /finance/porders/flow /finance/darpan/kal/api/healthz /finance/approvals; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import order_today as T, order_flow as F, darpan_kal as D; print('S1005 modules ok', T.KIT, hasattr(F, '_s1005_insert'), hasattr(D, 'api_s1005_sys'))" 2>&1 | tail -1)
[ "$TK" = "S1005 modules ok S1005_SYSTEM_ORDER_SCREENS True True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1005 doors not mounted|S1005 owner section failed|S1005 sysorder payload failed|S1005 payload failed|No module named .order_today" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] seven files placed and read back; $FSVC + $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance $c1, portal $c2, the doors answer, the modules load, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
# [5/6] the crontab line (F-1744: a last line with no newline is mended first)
{ "$CRONTAB" -l 2>/dev/null | sed -e '$a\'; echo "$CRON_LINE"; } | "$CRONTAB" - && CRON_DONE=1 && cron_has || restore "the crontab line"
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red after the crontab line"
say "[5/6] the crontab line in (# S1005_ORDER_PUSH, every 5 minutes 09:00-20:55, Monday to Saturday)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1005_* · $ROOT/deploy/crontab.bak_S1005_$STAMP. Undo: bash $KDIR/undo_s1005.sh"
