#!/bin/bash
# =============================================================================
#  install_S1089_STOCK_RECORD_CLEAN.sh · kit S1089 (04-Dec-2026, Sanjeevni session 610) · plan v2 STEP 3 -- one clean stock record on the
#  one item list (S607_CONSOLIDATION_PLAN_v2; his "proceed with step 3" 06:39 IST; mock-up OK 06:21, wording 06:34).
#   /root/finance/stock_record.py eecd6dbb : v2.0 -- a row only for a key of the item list; a gone item at nothing leaves Stock check; a gone
#                                            item still holding a figure stays, marked 'not in Marg since'; S1040 folded in (no wrapper)
#   /root/finance/item_ledger.py  4a485ccd : v2.0 -- the search and the item page on Marg's current names; the record's figure with
#                                            'N purchased (Marg entry pending)'; old names one grey line; S975 folded in (no wrapper)
#   /root/finance/data_doctor.py  a493747c : v1.2 -- GONE_HOLDS; LEDGER_GHOST through the ledger's own search; PAGE_FIGURE (new)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1089kit && \cp -rp /root/deploy/repo/deploy_kits/S1089_STOCK_RECORD_CLEAN /tmp/s1089kit && bash /tmp/s1089kit/install_S1089_STOCK_RECORD_CLEAN.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1089_STOCK_RECORD_CLEAN"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/stock_record.py" "finance/item_ledger.py" "finance/data_doctor.py")
WALK_MIN="${WALK_MIN:-12}"; CTRL_MIN="${CTRL_MIN:-5}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1089_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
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
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1089"; }
on_exit() { for n in "${FILES[@]}"; do rm -f "$(stg "$n")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
rebuild() { (cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" SPINE_DB="$LIVE_SPINE" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$VPY" -W ignore -B stock_record.py --build --force 2>/dev/null | tail -1); }
recmeta() { (cd /tmp && "$VPY" -W ignore -B -c "import sqlite3,sys; c=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); m=dict(c.execute('SELECT key, value FROM stock_record_meta').fetchall()); print('v%s rows %s . gone at nothing out %s . gone kept %s' % (m.get('version'), m.get('n_rows'), m.get('n_gone_out', '-'), m.get('n_gone_kept', '-')))" "$LIVE_DB" 2>&1 | tail -1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for n in "${FILES[@]}"; do fr="$(from_of "$n")"; b="$ROOT/$n.bak_S1089_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  for n in "${FILES[@]}"; do fr="$(from_of "$n")"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   the stock record rebuilt by the old file: $(rebuild | cut -c1-120) . $(recmeta)"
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
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version. The record: $(recmeta)"; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for n in "${FILES[@]}"; do fr="$(from_of "$n")"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -f "$ROOT/finance/item_name.py" ] || stop "!! [2/6] item_name.py (S1087) is not there - step 2 first. Nothing installed. Tell Claude."
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] the evidence spine ($LIVE_SPINE) is not there - nothing installed. Tell Claude."
HC=$(cd /tmp && "$VPY" -W ignore -B -c "import sqlite3,sys; c=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); print(c.execute(\"SELECT COUNT(*) FROM sp_item_current\").fetchone()[0])" "$LIVE_SPINE" 2>/dev/null)
[ "${HC:-0}" -gt 100 ] 2>/dev/null || stop "!! [2/6] the spine has no item list (sp_item_current: ${HC:-none}) - step 2 first. Nothing installed. Tell Claude."
for f in stock_record.py item_ledger.py data_doctor.py walk_s1089.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
say "[2/6] the three files at their FROM pins; item_name.py there; the spine's item list $HC keys; the kit compiles"
layout "$SCR/new"; layout "$SCR/old"
for n in "${FILES[@]}"; do \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
copydb "$LIVE_SPINE" "$SCR/copyS.db" || stop "!! [3/6] could not take a copy of the spine - nothing installed"
W1=$(py "$KDIR/walk_s1089.py" "$SCR/new" "$SCR/old" "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walk"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1089 walk "*) a=${R1#S1089 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep "^RED" | head -6 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
echo "$W1" | grep -E "^ok  W0[1346]|^ok  W1[12]" | cut -c1-200
C1=$(py "$KDIR/walk_s1089.py" "$SCR/old" "$SCR/old" "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walkc" --control | tail -1)
case "$C1" in "CONTROL: red "*) n=${C1#CONTROL: red }; [ "${n%% *}" -ge "$CTRL_MIN" ] || stop "!! [3/6] the control did not go red enough ($C1) - nothing installed";; *) stop "!! [3/6] the control did not finish ($C1) - nothing installed";; esac
rm -rf "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walk" "$SCR/walkc"
say "[3/6] the walk on a copy of the live data: $R1 . the control on the live files: $C1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for n in "${FILES[@]}"; do fr="$(from_of "$n")"; b="$ROOT/$n.bak_S1089_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for n in "${FILES[@]}"; do S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for n in "${FILES[@]}"; do mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/sanjeevni/ledger "/finance/sanjeevni/ledger/api/find?q=ab" /finance/stockcheck/; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import stock_record as SR, item_ledger as IL, data_doctor as DD; print('S1089 modules ok', SR.VERSION, IL.VERSION, DD.VERSION)" 2>&1 | tail -1)
[ "$TK" = "S1089 modules ok 2.0 S1089-ITEM-LEDGER-2.0 1.2" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1089|S933 record head failed|item_ledger NOT mounted|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] three files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, the doors answer, the modules load, the log clean"
B=$(rebuild); echo "$B" | grep -q '"ok": true' || restore "the live record's rebuild: $(echo "$B" | cut -c1-160)"
RM=$(recmeta); case "$RM" in v2.0*) ;; *) restore "the live record is not v2.0 ($RM)";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the live stock record rebuilt by v2.0: $RM"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1089_*. First proof: the 00:20 nightly check (GHOST_ROW 0 . LEDGER_GHOST 0 . PAGE_FIGURE 0). Undo: bash $KDIR/undo_s1089.sh"
