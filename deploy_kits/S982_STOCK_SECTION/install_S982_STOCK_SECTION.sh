#!/bin/bash
# =============================================================================
#  install_S982_STOCK_SECTION.sh · kit S982 (28-Nov-2026, Sanjeevni session 547) · D1113 s2.5: STOCK AS ITS OWN SECTION
#  (kit B of S543_BATCH_SWAP_DESIGN). A bill whose WHOLE customer name is STOCK -- Darpan's batch swap -- is its own section:
#  never in the cash he hands over, never home / procedure, never 'other without cash', never a counter return, never looked
#  for in the bank; the batch-swap judge reads the name.
#   NEW /root/finance/stock_adj.py              : the one place that says what a STOCK bill is (the name rule, the books' marks)
#   /root/finance/day_resync.py      0480d1cc   : a STOCK sale -> one day_noncash_bill row (head 'other', head_text STOCK ADJUSTMENT);
#                                                 a STOCK return -> one cash_adjustment 'STOCK credit note ...' (the home road)
#   /root/finance/darpan_kal.py      b9967ca6   : Darpan's expected cash and the month / day lists carry STOCK on its own line
#   /root/finance/darpan_kal.html    f9fc6cfe   : the STOCK line on his Kal ka hisaab and the owner's view
#   /root/finance/darpan_month.html  cee5478b   : a '- Stock adj.' column in the month table
#   /root/finance/darpan_app.py      e9e69393   : Darpan's card: a stock section; his net cash never counts it
#   /root/finance/sanjeevni_cash.py  818ed0a2   : the month rows: stock_p / stock_back_p; other and cash income never hold STOCK
#   /root/finance/sanjeevni_approvals.py b9d27f27 + finance_ui/finance_approvals.html 0f1a517e : the Hub's month shows it
#   /root/finance/sanjeevni_day.py   c0f11163   : the Hub's day names it 'Stock adjustment'
#   /root/finance/returns_kinds.py   a1b9ea77   : a STOCK return out of the counter returns and the return %, never his OK
#   /root/finance/bank_match.py      6ada9a34   : a STOCK bill is never looked for in the bank
#   /root/finance/batch_swap.py      5ed7cdc7   : the judge takes only bills NAMED STOCK once the day's names are in
#   /root/finance/sale_check.html    53cf611f   : Bhati's sale check: the STOCK line, never inside home / procedure
#   /root/finance/darpan_card.html   8510c9cb   : Darpan's card: the STOCK category and its net cash words
#   /root/finance/sale_check.py      5a0bf967   : Bhati's day payload carries the STOCK line to his page
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s982kit && \cp -rp /root/deploy/repo/deploy_kits/S982_STOCK_SECTION /tmp/s982kit && bash /tmp/s982kit/install_S982_STOCK_SECTION.sh
#  (DRY=1 before bash: every gate, the walks and the proof on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S982_STOCK_SECTION"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; REPO_KITS="${REPO_KITS:-/root/deploy/repo/deploy_kits}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/day_resync.py 0480d1cc06c32d39f39d640b4477cd79" "finance/returns_kinds.py a1b9ea7746f1c2cb2fc2a9d5d728ee94"
       "finance/sanjeevni_cash.py 818ed0a2464fc079fd87740f7a0ade11" "finance/sanjeevni_approvals.py b9d27f27843f668971f0a6e258ae37df"
       "finance/finance_ui/finance_approvals.html 0f1a517ef28506e945966ec0975fd87c" "finance/sanjeevni_day.py c0f11163fb1f943592f063e906539e08"
       "finance/darpan_app.py e9e69393d7be4096ee7658cb34b1889c" "finance/darpan_kal.py b9967ca69527783870b941b4ab28ded3"
       "finance/darpan_kal.html f9fc6cfec1aeb1ef51993113617af9a8" "finance/darpan_month.html cee5478bc7384812c787c5149283854f"
       "finance/bank_match.py 6ada9a3468cfd95a6eebf727753bfc89" "finance/batch_swap.py 5ed7cdc7b24032d57c039c9f6e2301b4"
       "finance/sale_check.html 53cf611fa9d1ba012cfec128108dda0b" "finance/darpan_card.html 8510c9cbadffa42a7d4c49baff1e2aae"
       "finance/sale_check.py 5a0bf9676c02f303791329c0fb744305")
NEWF="finance/stock_adj.py"
READS=("finance/finance_app.py 15f6b32b" "finance/finance_ingest.py e5853428" "finance/finance_returns_audit.py b9dc1f9f"
       "finance/expiry_watch.py 38805560" "finance/stockmatch.py ffcbe936" "finance/stock_watch.py 02894900")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s982_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; rm -f "$ROOT/$(dirname "$n")/.$(basename "$n").s982"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S982_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.removed_S982_$STAMP"
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   stock_adj.py moved aside; the kit itself wrote nothing to the database (a STOCK row a cron run made meanwhile stays as 'other' -- never cash)"
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
fails() { echo "$1" | grep -E "^FAIL|^ *FAIL|Traceback|Error" | cut -c1-90 | sort; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - the sixteen files are at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ ! -e "$ROOT/$NEWF" ] || [ "$(m5 "$ROOT/$NEWF")" = "$(to_of "$NEWF")" ] || stop "!! [2/6] $ROOT/$NEWF exists and is not this kit's - STOP, nothing installed. Tell Claude."
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
ST=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -B "$KDIR/stock_adj.py" 2>&1 | tail -1); [ "$ST" = "stock_adj selftest 13 ok" ] || stop "!! [2/6] stock_adj's own test: $ST - nothing installed"
say "[2/6] the fifteen files at their FROM pins, stock_adj.py new; finance_app / finance_ingest / finance_returns_audit / expiry_watch / stockmatch / stock_watch at their pins; the kit compiles on both pythons; $ST"
# [3/6] the walk on made-up 2099 days over a COPY of the live database (twice), the control red on the live files, the earlier walks the SAME, every live figure the same
for side in new old; do mkdir -p "$SCR/$side/finance_ui" "$SCR/$side/spine"
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$SCR/$side/spine/" 2>/dev/null
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$SCR/$side/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$SCR/$side/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$SCR/$side/finance_ui/" 2>/dev/null; \cp -p "$ROOT/finance/finance_ui/finance_approvals.html" "$SCR/$side/"; done
rm -f "$SCR/old/stock_adj.py"
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; case "$n" in finance/finance_ui/*) \cp -p "$(kf "$n")" "$SCR/new/finance_ui/"; \cp -p "$(kf "$n")" "$SCR/new/";;
  *) \cp -p "$(kf "$n")" "$SCR/new/";; esac || stop "!! [3/6] could not lay out the walk - nothing installed"; done
for c in W A B; do py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$LIVE_DB" "$SCR/copy$c.db" >/dev/null
  [ -s "$SCR/copy$c.db" ] || stop "!! [3/6] could not take a copy of the database - nothing installed"; done
W1=$(py "$KDIR/walk_s982.py" "$SCR/new" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 45 ] || { echo "$W1" | grep "^FAIL" | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -5 | cut -c1-200; stop "!! [3/6] the walk did not finish - nothing installed";; esac
W2=$(py "$KDIR/walk_s982.py" "$SCR/new" "$SCR/copyW.db"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s982.py" "$SCR/old" "$SCR/copyW.db")
echo "$W0" | grep -q "^FAIL  A1 stock_adj.py present" || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
for w in "S979_BATCH_SWAP/walk_s979.py F" "S927_HUB_NEEDS_YOU_INLINE/walk_s927.py D" "S939_ORDER_FINAL/walk_s939.py D"; do wp="$REPO_KITS/${w% *}"; ex="${w#* }"
  [ -f "$wp" ] || stop "!! [3/6] the earlier walk $wp is missing - nothing installed"
  for side in old new; do
    if [ "$ex" = D ]; then cp "$SCR/copyW.db" "$SCR/ew_$side.db"; o=$(py "$wp" "$SCR/$side" "$SCR/ew_$side.db"); rm -f "$SCR/ew_$side.db"; else o=$(py "$wp" "$SCR/$side"); fi
    eval "F_$side=\"\$(fails \"\$o\")\""; eval "L_$side=\"\$(echo \"\$o\" | tail -1 | cut -c1-80)\""; done
  [ "$F_old" = "$F_new" ] && [ "$L_old" = "$L_new" ] || { diff <(echo "$F_old") <(echo "$F_new") | head -4 | cut -c1-160; stop "!! [3/6] $(basename "$wp") answers differently on the new files - nothing installed"; }
  say "    $(basename "$wp"): the same on old and new ($L_new)"; done
RA=$(py "$KDIR/live_s982.py" run "$SCR/old" "$SCR/copyA.db" "$SCR/liveA.json" | tail -1)
RB=$(py "$KDIR/live_s982.py" run "$SCR/new" "$SCR/copyB.db" "$SCR/liveB.json" | tail -1)
LS=$(py "$KDIR/live_s982.py" compare "$SCR/liveA.json" "$SCR/liveB.json" | tail -1)
rm -f "$SCR"/copy?.db; echo "    old: $RA" | cut -c1-200; echo "    new: $RB" | cut -c1-200; echo "    $LS" | cut -c1-300
case "$RA $RB" in "RUN ok=1 "*"RUN ok=1 "*) ;; *) stop "!! [3/6] the live read on a copy did not finish - nothing installed";; esac
case "$LS" in "LIVE-SHAPE same=True "*) ;; *) stop "!! [3/6] a live figure differs between the old and new files on a day with no STOCK bill - nothing installed";; esac
[ -s "$SCR/push_stub.jsonl" ] && stop "!! [3/6] a run on a copy tried to push - nothing installed"
say "[3/6] the walk on made-up 2099 days over a copy of the live database: $R1, twice; the control red on the live files; three earlier walks the same; every live figure as before (above)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the copies green; NOTHING written"; exit 0; fi
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S982_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; S="$ROOT/$(dirname "$n")/.$(basename "$n").s982"; f="$ROOT/$n"; ref="$f"; [ -e "$f" ] || ref="$ROOT/finance/day_resync.py"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "$NEWF x" "${FILES[@]}"; do n="${e%% *}"; mv -f "$ROOT/$(dirname "$n")/.$(basename "$n").s982" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "restart $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/approvals /finance/sanjeevni/api/months /finance/darpan/kal/month /finance/darpan/api/card /finance/stockmatch/api/healthz /finance/sanjeevni/expiry; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
TK=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B -c "
import stock_adj,day_resync,returns_kinds,sanjeevni_cash,sanjeevni_approvals,sanjeevni_day,darpan_app,darpan_kal,bank_match,batch_swap
ms=(day_resync,returns_kinds,sanjeevni_cash,sanjeevni_day,darpan_app,darpan_kal,batch_swap)
print('S982 modules ok', stock_adj.KIT, all(getattr(m,'KIT_S982','')=='S982_STOCK_SECTION' for m in ms), all(m._s982 is not None for m in ms[:-1]), hasattr(bank_match,'_s982_drop'))" 2>&1 | tail -1)
case "$TK" in "S982 modules ok S982_STOCK_SECTION True True True") ;; *) restore "the modules do not load ($TK)";; esac
sleep "${NAP:-3}"; LG=$(flog); bad=$(echo "$LG" | grep -iE "stock_adj|day_resync\.py|returns_kinds\.py|sanjeevni_cash\.py|sanjeevni_approvals\.py|sanjeevni_day\.py|darpan_app\.py|darpan_kal\.py|batch_swap\.py|not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] sixteen files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance healthz $c1, the doors answer, the modules load, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
RD=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -W ignore -B -c "
import sqlite3,stock_adj
c=sqlite3.connect('file:$LIVE_DB?mode=ro',uri=True)
s=stock_adj.stock_bills(c,'medical',None,None)
r=c.execute(\"SELECT COUNT(*) FROM day_noncash_bill WHERE head='other' AND head_text=?\",(stock_adj.MARK,)).fetchone()[0]
print('READ ok=True stock_bills=%d stock_rows=%d names=%s' % (len(s), r, ','.join(sorted(stock_adj.names(c)))))" 2>&1 | tail -1)
case "$RD" in "READ ok=True "*) ;; *) restore "the live read ($(echo "$RD" | cut -c1-140))";; esac
PLACING=0
say "[5/6] $RD"
say "[6/6] Backups: $ROOT/finance/*.bak_S982_* and $ROOT/finance/finance_ui/finance_approvals.html.bak_S982_0f1a517e"
release_lock
say "    undo (one line): bash /root/deploy/repo/deploy_kits/$KIT/undo_s982.sh"
say ""
say "$KIT: DONE."
exit 0
