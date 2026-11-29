#!/bin/bash
# =============================================================================
#  install_S1000_STOCK_RETURN_NAME.sh · kit S1000 (29-Nov-2026, Sanjeevni session 558) · THE STOCK RETURN'S NAME
#  The fault (owner, 29-Nov 18:30 IST, day 28-Nov): Darpan's STOCK return CN00313 had "1" typed in Marg's MOBILE field. Marg prints
#  the mobile field and the name in one cell, so the stored name read "1 STOK" and S982's whole-name rule took it for a counter
#  return: the Hub's Cash received, Darpan's Kal ka hisaab and card, Bhati's sale check, the month tables and the returns check
#  all Rs 599 low / one return too many.
#   /root/finance/stock_adj.py        834b7c66 : STOCK is decided on the NAME field alone -- a value in the mobile field never stops
#                                                it, a clinic ID on the bill always does; setting stock.name_field (default 1; 0 = S982)
#   /root/finance/day_resync.py       2786a17b : the review row's text read AS TYPED first (sanjeevni_day's order); the rule above
#   /root/finance/returns_kinds.py    4f085370 : the returns check asks stock_adj by the bill (the same rule)
#   /root/finance/sanjeevni_day.py    af5f979c : the Hub's STOCK line carries each bill's item lines, as Without cash does
#   /root/finance/finance_ui/finance_approvals.html 34141b06 : the STOCK line opens to its bills and medicines (itemTable)
#  Then ONE re-sync (resync_s1000.py): every UNAPPROVED pharmacy day since 01-Nov whose bills now match, through day_resync's own
#  path; an approved day is only listed. Audited; undo_s1000.sh returns it.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1000kit && \cp -rp /root/deploy/repo/deploy_kits/S1000_STOCK_RETURN_NAME /tmp/s1000kit && bash /tmp/s1000kit/install_S1000_STOCK_RETURN_NAME.sh
#  (DRY=1 before bash: every gate, the walks and the proof on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1000_STOCK_RETURN_NAME"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; REPO_KITS="${REPO_KITS:-/root/deploy/repo/deploy_kits}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/stock_adj.py 834b7c663aae240f49ad5057cce635b2" "finance/day_resync.py 2786a17bc07eb38a23f541ea42d64cd3"
       "finance/returns_kinds.py 4f085370d2daf6a82c6d9399d482d5ac" "finance/sanjeevni_day.py af5f979ccc5d6c30380ddebbca3ec9d7"
       "finance/finance_ui/finance_approvals.html 34141b06120388de24b4d0ce7bc1d9ee")
READS=("finance/finance_app.py 15f6b32b" "finance/finance_ingest.py e5853428" "finance/finance_returns_audit.py b9dc1f9f"
       "finance/bank_match.py 16007613" "finance/batch_swap.py c2ae0531" "finance/darpan_kal.py 52b55b93" "finance/darpan_app.py 1bc7c7df"
       "finance/sanjeevni_cash.py 10cf9e5e" "finance/sanjeevni_approvals.py e194c0bb" "finance/sale_check.py 00126cf6")
SELFTEST="stock_adj selftest 13 ok, S1000 27 ok"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1000_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; SYNCED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for e in "${FILES[@]}"; do n="${e%% *}"; rm -f "$ROOT/$(dirname "$n")/.$(basename "$n").s1000" "$ROOT/$(dirname "$n")/.$(basename "$n").s1000back"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
livepy() { (cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
putback() { local t; t="$(dirname "$2")/.$(basename "$2").s1000back"   # atomic: a whole copy beside it, read back, then one rename
  \cp -p "$1" "$t" && [ "$(m5 "$t")" = "$3" ] && mv -f "$t" "$2" || { rm -f "$t"; say "   !! could not put $2 back from $1"; }; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1000_${fr:0:8}"; [ -f "$b" ] && putback "$b" "$f" "$fr"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  # S4 (cold review): the files go back FIRST, so the half-hourly re-sync cannot re-add a row once the re-sync's rows are out
  if [ "$SYNCED" = 1 ]; then say "   the re-sync: $(livepy "$KDIR/resync_s1000.py" undo "$ROOT/finance" "$LIVE_DB" | tail -1)"; fi
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
fails() { echo "$1" | grep -E "^FAIL|^ *FAIL|Traceback|Error" | cut -c1-90 | sort; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - the five files are at the new version (the re-sync is done once, at install)."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
# S3 (cold review): the box's STOCK names must accept STOK (A005078 matched live) -- never DONE with 28-Nov unfixed
SN=$(py -c "import sqlite3,sys; sys.path.insert(0, sys.argv[2]); import stock_adj as s; c=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); print('STOK' in s.names(c))" "$LIVE_DB" "$KDIR" | tail -1)
[ "$SN" = True ] || stop "!! [2/6] The STOCK names on this box (setting noncash.stock_names) do not include STOK, so the 28-Nov STOCK bills would stay unfixed. Nothing installed. Tell Claude."
ST=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -B "$KDIR/stock_adj.py" 2>&1 | tail -1); [ "$ST" = "$SELFTEST" ] || stop "!! [2/6] stock_adj's own test: $ST - nothing installed"
say "[2/6] the five files at their FROM pins; the ten files they read at their pins; the kit compiles on both pythons; $ST; the STOCK names hold STOK"
# [3/6] the walk on made-up 2099 days over a COPY of the live database (twice), the control red on the live files, the earlier walks
#       the SAME, the 45-day figures the same, and the live shape: the re-sync on a copy, every figure of the month old vs new
for side in new old; do mkdir -p "$SCR/$side/finance_ui" "$SCR/$side/spine"
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$SCR/$side/spine/" 2>/dev/null
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$SCR/$side/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$SCR/$side/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$SCR/$side/finance_ui/" 2>/dev/null; \cp -p "$ROOT/finance/finance_ui/finance_approvals.html" "$SCR/$side/"; done
for e in "${FILES[@]}"; do n="${e%% *}"; case "$n" in finance/finance_ui/*) \cp -p "$(kf "$n")" "$SCR/new/finance_ui/"; \cp -p "$(kf "$n")" "$SCR/new/";;
  *) \cp -p "$(kf "$n")" "$SCR/new/";; esac || stop "!! [3/6] could not lay out the walk - nothing installed"; done
[ -f "$ROOT/finance/spine/spine.db" ] && export SPINE_DB="$ROOT/finance/spine/spine.db"
for c in W A M; do py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$LIVE_DB" "$SCR/copy$c.db" >/dev/null
  [ -s "$SCR/copy$c.db" ] || stop "!! [3/6] could not take a copy of the database - nothing installed"; done
W1=$(py "$KDIR/walk_s1000.py" "$SCR/new" "$SCR/copyW.db" "$KDIR"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK 37/37") ;; *) echo "$W1" | grep "^FAIL" | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed";; esac
W2=$(py "$KDIR/walk_s1000.py" "$SCR/new" "$SCR/copyW.db" "$KDIR"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1000.py" "$SCR/old" "$SCR/copyW.db" "$KDIR"); R0=$(echo "$W0" | tail -1)
for k in "A1 the 28-Nov return" "B1 the return is ONE" "C1 the Hub's Cash received" "C5 the returns check: the return is STOCK" "E1 the STOCK line opens"; do
  echo "$W0" | grep -q "^FAIL  $k" || stop "!! [3/6] the control on the live files did not go red at '$k' ($R0) - nothing installed"; done
case "$R0" in "WALK 12/37") ;; *) stop "!! [3/6] the control on the live files: $R0, expected WALK 12/37 - nothing installed";; esac
for w in "S982_STOCK_SECTION/walk_s982.py D" "S979_BATCH_SWAP/walk_s979.py F" "S927_HUB_NEEDS_YOU_INLINE/walk_s927.py D" "S939_ORDER_FINAL/walk_s939.py D"; do wp="$REPO_KITS/${w% *}"; ex="${w#* }"
  [ -f "$wp" ] || stop "!! [3/6] the earlier walk $wp is missing - nothing installed"
  for side in old new; do
    if [ "$ex" = D ]; then cp "$SCR/copyW.db" "$SCR/ew_$side.db"; o=$(py "$wp" "$SCR/$side" "$SCR/ew_$side.db"); rm -f "$SCR/ew_$side.db"; else o=$(py "$wp" "$SCR/$side"); fi
    eval "F_$side=\"\$(fails \"\$o\")\""; eval "L_$side=\"\$(echo \"\$o\" | tail -1 | cut -c1-80)\""; done
  [ "$F_old" = "$F_new" ] && [ "$L_old" = "$L_new" ] || { diff <(echo "$F_old") <(echo "$F_new") | head -4 | cut -c1-160; stop "!! [3/6] $(basename "$wp") answers differently on the new files - nothing installed"; }
  say "    $(basename "$wp"): the same on old and new ($L_new)"; done
L982="$REPO_KITS/S982_STOCK_SECTION/live_s982.py"
RA=$(py "$L982" run "$SCR/old" "$SCR/copyA.db" "$SCR/liveA.json" | tail -1); RB=$(py "$L982" run "$SCR/new" "$SCR/copyA.db" "$SCR/liveB.json" | tail -1)
LS=$(py "$L982" compare "$SCR/liveA.json" "$SCR/liveB.json" | tail -1); echo "    45 days: $LS" | cut -c1-220
case "$RA $RB" in "RUN ok=1 "*"RUN ok=1 "*) ;; *) stop "!! [3/6] the 45-day read on a copy did not finish - nothing installed";; esac
case "$LS" in "LIVE-SHAPE same=True "*) ;; *) stop "!! [3/6] a 45-day figure differs on a day with no STOCK bill - nothing installed";; esac
PL=$(py "$KDIR/resync_s1000.py" plan "$SCR/new" "$SCR/copyM.db"); echo "$PL" | sed 's/^/    plan: /' | cut -c1-260
case "$(echo "$PL" | tail -1)" in "RESYNC plan ok=1 "*) ;; *) stop "!! [3/6] the re-sync plan did not finish - nothing installed";; esac
FA=$(py "$KDIR/live_s1000.py" figures "$SCR/old" "$SCR/copyA.db" "$SCR/figA.json" | tail -1)
AP=$(py "$KDIR/resync_s1000.py" apply "$SCR/new" "$SCR/copyM.db" | tail -1)
FB=$(py "$KDIR/live_s1000.py" figures "$SCR/new" "$SCR/copyM.db" "$SCR/figB.json" | tail -1)
FC=$(py "$KDIR/live_s1000.py" compare "$SCR/figA.json" "$SCR/figB.json"); echo "$FC" | sed 's/^/   /' | cut -c1-260
case "$FA $FB $AP" in "FIGURES ok=1 "*"FIGURES ok=1 "*"RESYNC apply ok=1 "*) ;; *) stop "!! [3/6] the live shape on a copy did not finish ($AP) - nothing installed";; esac
case "$(echo "$FC" | tail -1)" in "LIVE-SHAPE same=True "*) ;; *) stop "!! [3/6] a figure moved on a day with no name-field STOCK bill - nothing installed";; esac
rm -f "$SCR"/copy?.db
[ -s "$SCR/push_stub.jsonl" ] && stop "!! [3/6] a run on a copy tried to push - nothing installed"
say "[3/6] the walk on made-up 2099 days over a copy of the live database: $R1, twice; the control red on the live files ($R0); four earlier walks the same; 45 days the same; the re-sync and every figure of the month on a copy (above)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the copies green; NOTHING written"; exit 0; fi
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1000_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$ROOT/$(dirname "$n")/.$(basename "$n").s1000"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$ROOT/$(dirname "$n")/.$(basename "$n").s1000" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "restart $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/approvals /finance/sanjeevni/api/months /finance/darpan/kal/month /finance/darpan/api/card /finance/stockmatch/api/healthz /finance/sanjeevni/expiry; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
TK=$(livepy -c "
import stock_adj,day_resync,returns_kinds,sanjeevni_day
print('S1000 modules ok', stock_adj.KIT_S1000, all(getattr(m,'KIT_S1000','')=='S1000_STOCK_RETURN_NAME' for m in (day_resync,returns_kinds,sanjeevni_day)), stock_adj.field_on(None))" | tail -1)
case "$TK" in "S1000 modules ok S1000_STOCK_RETURN_NAME True True") ;; *) restore "the modules do not load ($TK)";; esac
sleep "${NAP:-3}"; LG=$(flog); bad=$(echo "$LG" | grep -iE "stock_adj|day_resync\.py|returns_kinds\.py|sanjeevni_day\.py|not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] five files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance healthz $c1, the doors answer, the modules load, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
[ -n "${REHEARSE_CRON:-}" ] && say "    rehearsal: the half-hourly re-sync runs now: $(livepy "$ROOT/finance/day_resync.py" --db "$LIVE_DB" --no-reconcile | grep -E 'ADDED|summary2' | tail -2 | tr '\n' ' ' | cut -c1-200)"
DBB="$LIVE_DB.bak_S1000_$STAMP"
py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$LIVE_DB" "$DBB" >/dev/null
[ -s "$DBB" ] || restore "could not take the database backup before the re-sync"
SYNCED=1
RS=$(livepy "$KDIR/resync_s1000.py" apply "$ROOT/finance" "$LIVE_DB"); echo "$RS" | sed 's/^/    /' | cut -c1-260
case "$(echo "$RS" | tail -1)" in "RESYNC apply ok=1 "*) ;; *) restore "the re-sync ($(echo "$RS" | tail -1 | cut -c1-120))";; esac
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red after the re-sync"
PLACING=0
say "[5/6] the one-time re-sync: $(echo "$RS" | tail -1) (database copy before it: $DBB)"
say "[6/6] Backups: $ROOT/finance/*.bak_S1000_* and $ROOT/finance/finance_ui/finance_approvals.html.bak_S1000_34141b06"
release_lock
say "    undo (one line): bash /root/deploy/repo/deploy_kits/$KIT/undo_s1000.sh"
say ""
say "$KIT: DONE."
exit 0
