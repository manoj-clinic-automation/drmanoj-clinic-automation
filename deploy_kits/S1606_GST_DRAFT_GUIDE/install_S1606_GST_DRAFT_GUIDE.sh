#!/bin/bash
# install_S1606_GST_DRAFT_GUIDE.sh -- S1606 (the parent, S767, 25-Dec-2026; his 'Build it' 07:21 IST): Sanjeevni's quarterly CMP-08 drafted from
#   Marg's sale bills (1% of taxable turnover: 0.5% CGST + 0.5% SGST), Marg's report as the check, the bank SMS for the NEFT, the six-step GST
#   portal guide (his own screens: Dashboard -> CREATE CHALLAN -> Any other payment -> CGST(0005)/Uttar Pradesh SGST(0006) -> NEFT/RTGS),
#   Hemant told once when the quarter is done.
#   NEW /root/finance/gst_draft.py . /root/finance/aaj_kaam.py 039f8105 (S1575's) -> TO: one appended mount block (as S1575).
#   + ONE crontab line # S1606_GST_TELL (10:20 and 19:20: gst_draft.py --tell). packs.py and packs.html are NOT touched.
#   [1/6] kit sums  [2/6] the ground + the crontab read  [3/6] walk_s1606 green on the TO (made-up bills over a copy of today's finance.db's
#   shapes), RED on the live files (the control)  [4/6] backup, place, read back, compile  [5/6] clinic-finance restarted, health, the log,
#   the doors, then the crontab line  [6/6] ON.  Any red after [4/6] began: files and crontab put back.  DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1606_GST_DRAFT_GUIDE/install_S1606_GST_DRAFT_GUIDE.sh --undo
#   (aaj_kaam.py back, gst_draft.py moved aside, the crontab line out; its tables stay with what he ticked)
set -u
KIT="S1606_GST_DRAFT_GUIDE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; DB="${DB:-$FD/finance.db}"
A="$FD/aaj_kaam.py"; AFROM=039f8105; G="$FD/gst_draft.py"
TAG="# S1606_GST_TELL"
CLINE="20 10,19 * * * [ -e $FD/_off/ALL_OFF ] || (cd $FD && mkdir -p logs && TZ=Asia/Kolkata flock -n /tmp/s1606_gst.lock $SPY -B gst_draft.py --tell >> $FD/logs/gst_draft.log 2>&1) $TAG"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1606_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; CRON_CHANGED=0; T0="$(date +%s)"
ATO="$(awk '$2=="aaj_kaam.py"{print $1}' "$KDIR/TO_PINS.md5")"; GTO="$(awk '$2=="gst_draft.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
cron_out() { "$CRONTAB" -l > "$SCR/cron.u" 2>/dev/null && [ -s "$SCR/cron.u" ] || return 1
  grep -v -F -- "$TAG" "$SCR/cron.u" > "$SCR/cron.u2"
  [ "$(( $(wc -l < "$SCR/cron.u") - $(wc -l < "$SCR/cron.u2") ))" = "$(grep -c -F -- "$TAG" "$SCR/cron.u")" ] || return 1
  "$CRONTAB" - < "$SCR/cron.u2"; }
cron_back() { [ "$CRON_CHANGED" = 1 ] && [ -s "$SCR/cron.before" ] && "$CRONTAB" - < "$SCR/cron.before" && say "   the crontab is back as it was"; CRON_CHANGED=0; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1606"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { local ok=0
  if [ "$(m8 "$A")" != "$AFROM" ]; then
    if [ "$(m8 "$A.bak_S1606_$AFROM")" = "$AFROM" ] && swap_in "$A.bak_S1606_$AFROM" "$A.bak_S1606_$AFROM" "$A" && [ "$(m8 "$A")" = "$AFROM" ]; then say "   aaj_kaam.py back: $AFROM"; else say "   !! aaj_kaam.py NOT back: $(m8 "$A")"; ok=1; fi; fi
  if [ -f "$G" ]; then mv -f "$G" "$G.removed_S1606_$(date +%Y%m%d%H%M%S)" && say "   gst_draft.py moved aside" || { say "   !! gst_draft.py could not be moved aside"; ok=1; }; fi
  cron_back
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.aaj_kaam.py.s1606" "$FD/.gst_draft.py.s1606"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$SPY" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$1/" 2>/dev/null; \cp -p "$FD"/*.html "$FD"/*.json "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  ha="$(m5 "$A")"
  if [ "${ha:0:8}" = "$AFROM" ] && [ ! -f "$G" ]; then
    if [ "$(cron_n)" != 0 ]; then cron_out && [ "$(cron_n)" = 0 ] && say "$KIT: the crontab line taken out (the files were already back)" || say "!! --undo: the crontab line did not come out - tell Claude"; exit 0; fi
    say "-- $KIT is not installed; nothing to undo"; exit 0; fi
  [ "$ha" = "$ATO" ] || stop "!! --undo: aaj_kaam.py is ${ha:0:8}, neither S1606's nor the one before it - not undoing. Tell Claude."
  [ "$(m8 "$A.bak_S1606_$AFROM")" = "$AFROM" ] || stop "!! --undo: the backup is not $AFROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  if [ "$(cron_n)" != 0 ]; then cron_out && [ "$(cron_n)" = 0 ] || say "!! --undo: the crontab line did not come out (left as it was) - tell Claude"; fi
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "finance [^2]" && { say "!! --undo: the files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (aaj_kaam.py back: $AFROM; gst_draft.py moved aside; the 10:20 line out; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$ATO" ] && [ -n "$GTO" ] && [ "$(m5 "$KDIR/to/aaj_kaam.py")" = "$ATO" ] && [ "$(m5 "$KDIR/to/gst_draft.py")" = "$GTO" ] || stop "!! [1/6] the kit's files are not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/6] $SPY does not answer with flask - nothing changed. Tell Claude."
[ "$(m5 "$A")" = "$ATO" ] && [ "$(m5 "$G")" = "$GTO" ] && [ "$(cron_n)" = 1 ] && cron_has && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$A")" = "$AFROM" ] || stop "!! [2/6] $A is $(m8 "$A"), not $AFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ -e "$G" ] && stop "!! [2/6] $G is already there ($(m8 "$G")) - nothing changed. Tell Claude."
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] the crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(grep -c -F -- "$TAG" "$SCR/cron.before")" = 0 ] || stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude."
say "   [2/6] the ground: aaj_kaam.py $AFROM . gst_draft.py not there . the crontab read"
for f in aaj_kaam.py gst_draft.py; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$f" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] $f does not compile here - nothing installed"; done
[ -s "$DB" ] || stop "!! [3/6] $DB is not there - STOP. Tell Claude."
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR/to/aaj_kaam.py" "$KDIR/to/gst_draft.py" "$SCR/fnew/"
"$SPY" -B -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b)' "$DB" "$SCR/copy.db" || stop "!! [3/6] the database copy - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD f new)"; WC="$($WALK_CMD f old)"; else
  W="$(py "$KDIR/walk_s1606.py" "$SCR/fnew" "$SCR/copy.db")"; WC="$(py "$KDIR/walk_s1606.py" "$SCR/fref" "$SCR/copy.db")"; rm -f "$SCR"/copy.db*; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1606 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1606 on the live files) did not go red - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files (made-up bills over a copy of today's finance.db); control red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
\cp -p "$A" "$A.bak_S1606_$AFROM" && chmod 600 "$A.bak_S1606_$AFROM" && [ "$(m8 "$A.bak_S1606_$AFROM")" = "$AFROM" ] || stop "!! [4/6] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/gst_draft.py" "$A" "$G" && [ "$(m5 "$G")" = "$GTO" ] || restore "[4/6] gst_draft.py did not read back"
swap_in "$KDIR/to/aaj_kaam.py" "$A" "$A" && [ "$(m5 "$A")" = "$ATO" ] || restore "[4/6] aaj_kaam.py did not read back"
for f in "$A" "$G"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $(basename "$f") does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: aaj_kaam.py $(m8 "$A") . gst_draft.py $(m8 "$G") (backup .bak_S1606_$AFROM)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $H"
sleep "${NAP:-3}"
slog | grep -q "gst_draft mounted S1606" || restore "[5/6] the log does not say that gst_draft.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/packs /finance/packs/gst /finance/packs/gst/q/cmp08:2026-10 /finance/packs/gst/api/q/cmp08:2026-10 /finance/aaj /finance/ot; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
TL="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B -c 'import gst_draft as G, sqlite3; c=sqlite3.connect("file:%s?mode=ro" % "'"$DB"'", uri=True); d=G.draft(c, G.pick(c, G._today().isoformat())); print("DRAFT %s bills %d value %d tax %d" % (d["period"], d["bills"], d["value_r"], d["total_r"]))' 2>&1 | tail -1)"
echo "$TL" | grep -q '^DRAFT ' || restore "[5/6] the draft could not be read from the live database: $(echo "$TL" | cut -c1-140)"
{ grep -v -F -- "$TAG" "$SCR/cron.before"; echo "$CLINE"; } > "$SCR/cron.want"
[ "$(grep -v -F -- "$TAG" "$SCR/cron.before" | wc -l)" = "$(grep -v -F -- "$TAG" "$SCR/cron.want" | wc -l)" ] || restore "the new crontab would lose a line"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/cron.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; CRON_CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean . the doors answer . $TL"
say "   [6/6] ON: https://followup.dr-manoj.in/finance/packs/gst (the GST section of the packs page links to it); $TAG in (10:20, 19:20)"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
