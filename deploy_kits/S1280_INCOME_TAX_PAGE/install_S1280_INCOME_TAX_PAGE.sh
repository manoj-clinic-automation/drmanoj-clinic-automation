#!/bin/bash
# install_S1280_INCOME_TAX_PAGE.sh -- S1280 (the parent, S693, 13-Dec-2026; his FINAL mock-up 1s71bDmJMPRyckgMd2v4SV, 20:31 IST).
#   His income tax page: /finance/packs/tax (manoj alone) -- advance tax for the three persons, the CA's figures, mark paid, the
#   accountants' months, the nudges (the reception phone's S1261 door, kind 'tax'; his own by ntfy), the tax files.
#   FILES  /root/finance/income_tax.py          NEW
#          /root/finance/finance_app.py 15f6b32b -> TO   one guarded mount block before __main__ (NOT shipped: built on the box from
#          the live bytes by make_s1280.py and pinned in TO_PINS.md5 as built/finance/finance_app.py -- the repository's number gate
#          objects to arithmetic in the file's own selftest, as it would to any copy of it)
#          /root/portal/portal.py       a423c409 -> TO   one block before __main__ (the 'Income tax' tile, his folder's line)
#          /root/portal/tile_grants.json v56 cd58f026 -> v57 (manoj's extra + 'Income tax')
#   DATA   finance.db: the tax_* tables; settings supplier_msg.local_kinds + tax, supplier_msg.local_callers + income_tax (appended;
#          planned_S693_tax); tax.since = today. The folder /root/wa/casepack/tax_files (the encrypted nightly's tree).
#   CRON   one line # S1280_TAX_DAILY (10:00 daily; the ALL_OFF switch honoured). clinic-finance and clinic-portal restarted.
#   [1/7] kit sums  [2/7] the ground  [3/7] the TOs remade from the live bytes; the page walk green, its control red; the portal walk
#   green on the real portal, red on the live code  [4/7] backups, place, read back, compile  [5/7] the data step  [6/7] restarts, health,
#   the doors answer, the logs clean  [7/7] the cron line; a dry daily run (nothing sent). DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1280_INCOME_TAX_PAGE/install_S1280_INCOME_TAX_PAGE.sh --undo
set -u
KIT="S1280_INCOME_TAX_PAGE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; WD="${WD:-$ROOT/wa}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; VPY="${VPY:-$ROOT/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
FPORT="${FPORT:-8106}"; PPORT="${PPORT:-8099}"; FSVC="${FSVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"
TAXDIR="${TAXDIR:-$WD/casepack/tax_files}"
TAG="# S1280_TAX_DAILY"
CRON="0 10 * * * [ -e $FD/_off/ALL_OFF ] || (cd $FD && mkdir -p logs && TZ=Asia/Kolkata flock -n /tmp/s1280_tax.lock $SPY -B income_tax.py --daily >> $FD/logs/tax_remind.log 2>&1) $TAG"
declare -A FROM=( [finance_app.py]=15f6b32b [portal.py]=a423c409 [tile_grants.json]=cd58f026 )
declare -A DIR=( [finance_app.py]="$FD" [portal.py]="$PD" [tile_grants.json]="$PD" [income_tax.py]="$FD" )
declare -A TOP=( [finance_app.py]="built/finance/finance_app.py" [portal.py]="to/portal/portal.py" [tile_grants.json]="to/portal/tile_grants.json" [income_tax.py]="to/finance/income_tax.py" )
SHIPPED="portal.py tile_grants.json income_tax.py"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1280_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "${DIR[$1]}/$1"; }
bak() { echo "${DIR[$1]}/$1.bak_S1280_${FROM[$1]}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1280"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
restart() { "$SYSTEMCTL" restart "$FSVC" && "$SYSTEMCTL" restart "$PSVC"; }
cron_off() { local n0; "$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || return 1; n0=$(wc -l < "$SCR/cron.old")
  grep -vF "$TAG" "$SCR/cron.old" > "$SCR/cron.new"; [ "$(wc -l < "$SCR/cron.new")" = "$((n0-1))" ] || return 1; "$CRONTAB" "$SCR/cron.new"; }
put_back() { local ok=0 f
  for f in finance_app.py portal.py tile_grants.json; do
    [ "$(m8 "$(live $f)")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(live $f)" "$(bak "$f")" && [ "$(m8 "$(live $f)")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(live $f)")"; ok=1; fi
  done
  if [ -f "$FD/income_tax.py" ]; then mv -f "$FD/income_tax.py" "$FD/income_tax.py.set_aside_S1280" && say "   income_tax.py set aside" || ok=1; fi
  if "$CRONTAB" -l 2>/dev/null | grep -qF "$TAG"; then cron_off && say "   the cron line removed" || ok=1; fi
  if [ -f "$FDB" ]; then local du; du="$(cd "$SCR" && "$SPY" -B "$KDIR/data_s1280.py" --undo "$FDB" 2>&1 | tail -1)"
    case "$du" in --undo:*) say "   the door's lists: ${du#--undo: }";; *) say "   !! the door's lists NOT put back: $(echo "$du" | cut -c1-120)"; ok=1;; esac; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz) . portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.finance_app.py.s1280" "$FD/.income_tax.py.s1280" "$PD/.portal.py.s1280" "$PD/.tile_grants.json.s1280"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }
pyv() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$VPY" -W ignore -B "$@" 2>&1); }   # the portal's own python (the venv)
lay() { mkdir -p "$1/portal" "$1/wa"; \cp -p "$PD"/*.py "$PD"/*.html "$PD"/*.js "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
  rm -f "$1/portal/portal_config.py" "$1/portal/clinic_users.json" "$1/portal/signin_log.db"; }   # the walk refuses a real user store (review 10)

if [ "${1:-}" = "--undo" ]; then
  for f in finance_app.py portal.py tile_grants.json; do h="$(m5 "$(live $f)")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "${TOP[$f]}")" ] \
    || stop "!! --undo: $f ${h:0:8} is neither S1280's nor the one before it (a later change?) - not undoing. Tell Claude."; done
  all=1; for f in finance_app.py portal.py tile_grants.json; do [ "$(m8 "$(live $f)")" = "${FROM[$f]}" ] || all=0; done
  [ "$all" = 1 ] && [ ! -f "$FD/income_tax.py" ] && ! "$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: a restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FPORT" /finance/healthz)"; h2="$(wait200 "$PPORT" /portal/health)"; FINISHED=1; release
  say "$KIT: UNDONE (the three files back, income_tax.py set aside, the cron line out, the door's lists as before; finance $h1 . portal $h2). His tax data stays in finance.db and $TAXDIR."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/7] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/7] KIT_ID.txt names another kit - nothing installed"
for f in $SHIPPED; do [ -n "$(pin "${TOP[$f]}")" ] && [ "$(m5 "${TOP[$f]}")" = "$(pin "${TOP[$f]}")" ] \
  || stop "!! [1/7] the kit's $f is not as built - nothing installed"; done
[ -n "$(pin "${TOP[finance_app.py]}")" ] || stop "!! [1/7] TO_PINS.md5 does not pin the built finance_app.py - nothing installed"
say "   [1/7] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/7] $SPY is not there - STOP. Tell Claude."
[ -x "$VPY" ] || stop "!! [2/7] $VPY (the portal's python) is not there - STOP. Tell Claude."
all=1; for f in finance_app.py portal.py tile_grants.json income_tax.py; do [ "$(m5 "$(live $f)")" = "$(pin "${TOP[$f]}")" ] || all=0; done
"$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" || all=0
[ "$all" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in finance_app.py portal.py tile_grants.json; do h="$(m8 "$(live $f)")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/7] $(live $f) is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
[ ! -e "$FD/income_tax.py" ] || stop "!! [2/7] $FD/income_tax.py is already there ($(m8 "$FD/income_tax.py")) - STOP. Tell Claude."
[ -f "$FD/reception_phone_queue.py" ] || stop "!! [2/7] $FD/reception_phone_queue.py (Sanjeevni's S1261 door) is not there - STOP. Tell Claude."
[ -f "$FD/reports_watch.py" ] || stop "!! [2/7] $FD/reports_watch.py (the ntfy address) is not there - STOP. Tell Claude."
[ -f "$FDB" ] || stop "!! [2/7] $FDB is not there - STOP. Tell Claude."
[ -d "$WD/casepack" ] || stop "!! [2/7] $WD/casepack (the backed-up tree) is not there - STOP. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" && stop "!! [2/7] a $TAG line is already in the crontab - STOP. Tell Claude."
DS="$(py "$KDIR/data_s1280.py" --check "$FDB")" || stop "!! [2/7] finance.db could not be read: $DS"
say "   [2/7] the ground: finance_app.py ${FROM[finance_app.py]} . portal.py ${FROM[portal.py]} . tile_grants.json ${FROM[tile_grants.json]} (v56) . income_tax.py not there . the S1261 door there . no cron line"
say "         finance.db: $DS"
mkdir -p "$SCR/remade" "$SCR/new" "$SCR/old" "$SCR/pnew" "$SCR/pref" "$SCR/pscr"
py "$KDIR/make_s1280.py" "$(live finance_app.py)" "$(live portal.py)" "$(live tile_grants.json)" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/7] make_s1280.py refused the live files - nothing installed"; }
for f in finance_app.py portal.py tile_grants.json income_tax.py; do t="${TOP[$f]#to/}"; t="${t#built/}"; [ "$(m5 "$SCR/remade/$t")" = "$(pin "${TOP[$f]}")" ] || stop "!! [3/7] $f remade from the live bytes is not the kit's TO - nothing installed"; done
\cp -p "$SCR/remade/finance/finance_app.py" "$KDIR/to/finance/income_tax.py" "$FD/reception_phone_queue.py" "$SCR/new/"
\cp -p "$(live finance_app.py)" "$FD/reception_phone_queue.py" "$SCR/old/"
W="$(py "$KDIR/walk_s1280.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1280.py" "$SCR/old")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1280 24/24" ] || { echo "$W" | grep -E "^FAIL|Error" | head -8 | cut -c1-220; stop "!! [3/7] the page walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1280 0/24" ] || { echo "$WC" | tail -3 | cut -c1-200; stop "!! [3/7] the page walk's control on today's files: ${CL:-no result} (must be 0/24) - nothing installed"; }
lay "$SCR/pnew"; lay "$SCR/pref"
[ -f "$SCR/pref/portal/portal.py" ] && [ -f "$SCR/pref/portal/tile_grants.json" ] || stop "!! [3/7] could not lay out the portal walk - nothing installed"
\cp "$KDIR/to/portal/portal.py" "$KDIR/to/portal/tile_grants.json" "$SCR/pnew/portal/"
P="$(pyv "$KDIR/walk_s1280_portal.py" "$SCR/pnew" "$SCR/pref" "$SCR/pscr")"; PL="$(echo "$P" | grep -E '^RESULT ' | tail -1)"
[ "$PL" = "RESULT S1280P 10/10" ] || { echo "$P" | grep -E "^FAIL|HALF" | head -6 | cut -c1-220; stop "!! [3/7] the portal walk: ${PL:-no result} - nothing installed. Send a photo to Claude."; }
PC="$(pyv "$KDIR/walk_s1280_portal.py" "$SCR/pref" "$SCR/pref" "$SCR/pscr")"; PCL="$(echo "$PC" | grep -E '^RESULT ' | tail -1)"
[ "$PCL" = "RESULT S1280P 5/10" ] || { echo "$PC" | tail -3 | cut -c1-200; stop "!! [3/7] the portal walk's control on the live code: ${PCL:-no result} (must be 5/10) - nothing installed"; }
say "   [3/7] the TOs remade from the live bytes; page walk 24/24, its control 0/24; portal walk 10/10 on the real portal, its control 5/10"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/7]" install
for f in finance_app.py portal.py tile_grants.json; do \cp -p "$(live $f)" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] \
  || stop "!! [4/7] the backup of $f did not read back - nothing placed"; done
"$CRONTAB" -l > "$FD/.crontab.bak_S1280" 2>/dev/null; chmod 600 "$FD/.crontab.bak_S1280" 2>/dev/null
CHANGED=1
\cp "$KDIR/to/finance/income_tax.py" "$FD/.income_tax.py.s1280" && chmod 644 "$FD/.income_tax.py.s1280" && chown --reference="$(live finance_app.py)" "$FD/.income_tax.py.s1280" \
  && mv -f "$FD/.income_tax.py.s1280" "$FD/income_tax.py" && [ "$(m5 "$FD/income_tax.py")" = "$(pin to/finance/income_tax.py)" ] || restore "[4/7] income_tax.py did not read back"
swap_in "$(live finance_app.py)" "$SCR/remade/finance/finance_app.py" && [ "$(m5 "$(live finance_app.py)")" = "$(pin "${TOP[finance_app.py]}")" ] || restore "[4/7] finance_app.py did not read back"
for f in portal.py tile_grants.json; do swap_in "$(live $f)" "$KDIR/${TOP[$f]}" && [ "$(m5 "$(live $f)")" = "$(pin "${TOP[$f]}")" ] || restore "[4/7] $f did not read back"; done
for f in "$FD/finance_app.py" "$FD/income_tax.py" "$PD/portal.py"; do
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/7] $(basename "$f") does not compile in place"; done
py -c 'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); assert d.get("version")==57 and "Income tax" in d["users"]["manoj"]["extra"]' "$PD/tile_grants.json" >/dev/null || restore "[4/7] tile_grants.json in place is not v57"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/7] forced red (rehearsal)"
say "   [4/7] placed and read back: income_tax.py $(m8 "$FD/income_tax.py") . finance_app.py $(m8 "$FD/finance_app.py") . portal.py $(m8 "$PD/portal.py") . tile_grants.json $(m8 "$PD/tile_grants.json") (backups .bak_S1280_*)"
mkdir -p "$TAXDIR" && chmod 700 "$TAXDIR" || restore "[5/7] $TAXDIR could not be made"
DA="$(cd "$FD" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 120 "$SPY" -W ignore -B "$KDIR/data_s1280.py" --apply "$FDB" 2>&1 | tail -1)"
echo "$DA" | grep -q "^--apply:" || restore "[5/7] the data step: $(echo "$DA" | cut -c1-160)"
DS="$(py "$KDIR/data_s1280.py" --check "$FDB")"; echo "$DS" | grep -q "(tax in) .* (income_tax in) . tax.since '20" || restore "[5/7] the data step did not read back: $DS"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/7] forced red (rehearsal)"
say "   [5/7] the data step: $DA"
say "         $DS"
T0="$(date +%s)"; restart || restore "[6/7] a restart"
c1=$(wait200 "$FPORT" /finance/healthz); [ "$c1" = 200 ] || restore "[6/7] finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "[6/7] portal health $c2 after the restart"
d1=$(door "$FPORT" /finance/packs/tax); case "$d1" in 200|302|401|403) ;; *) restore "[6/7] the page answered $d1 without a login (expected the front gate, not a fault)";; esac
d2=$(door "$FPORT" /finance/packs/tax/api/state); case "$d2" in 200|302|401|403) ;; *) restore "[6/7] the state door answered $d2";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|income_tax NOT mounted|portal S1280|ungrouped tile" | head -3)
[ -z "$bad" ] || restore "[6/7] a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "6" ] && restore "[6/7] forced red (rehearsal)"
say "   [6/7] $FSVC and $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . portal $c2 . the page $d1 and its state door $d2 behind the front gate . the logs clean"
"$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || restore "[7/7] the crontab could not be read - not touched"
N0=$(wc -l < "$SCR/cron.old")
(cat "$SCR/cron.old"; echo "$CRON") > "$SCR/cron.new" && "$CRONTAB" "$SCR/cron.new" || restore "[7/7] the cron line could not be written"
[ "$("$CRONTAB" -l 2>/dev/null | grep -cF "$TAG")" = 1 ] && [ "$("$CRONTAB" -l 2>/dev/null | wc -l)" = "$((N0+1))" ] \
  || { "$CRONTAB" "$SCR/cron.old"; restore "[7/7] the crontab did not read back as before + one line (put back)"; }
DR="$(cd "$FD" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 120 "$SPY" -W ignore -B income_tax.py --daily --dry --db "$FDB" 2>&1 | tail -1)"
echo "$DR" | grep -q "^TAX S1280 20" || { "$CRONTAB" "$SCR/cron.old"; restore "[7/7] the dry daily run did not answer: $(echo "$DR" | cut -c1-160)"; }
[ "${FORCE_RED_AT:-}" = "7" ] && { "$CRONTAB" "$SCR/cron.old"; restore "[7/7] forced red (rehearsal)"; }
FINISHED=1; CHANGED=0; release
say "   [7/7] the cron line is in (10:00 daily; ALL_OFF honoured). A dry run now, nothing sent: $DR"
say "$KIT: INSTALLED. His page: https://followup.dr-manoj.in/finance/packs/tax (the 'Income tax' tile in Accounts & month-end). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1280_INCOME_TAX_PAGE.sh --undo"
