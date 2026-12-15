#!/bin/bash
# install_S1358_OWN_ENTRY_MONEY_PAIR.sh -- S1358 (the parent, S712, 15-Dec-2026; his words 07:36-08:10, D1441 + D1442): the owner's own
#   discount / free / refund / radd is approved as he writes it; the money match pairs payments made in parts, reads a wrong mode against
#   the counter sheet, and each flag left has one-tap answers on his page; a daily read (11:10) so a true gap reaches him; Dr Bhawna's
#   alert times read "14-Dec 20:20".
#   FILES /root/finance/slip_adjust.py 407569f0 . clinic_money.py 4f8fa1e0 . bhawna_home.py 9b62152b (S1354) -> TO.  CRON + 1 line.
#   DATA (audited): his own waiting entries settled (XP 1700); the bank flags read again.  clinic-finance restarted.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk 23/23 (control 4/23) + S998 49/0  [4/6] backups, place, read back, compile, cron
#   [5/6] restart, health, log  [6/6] the data step.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1358_OWN_ENTRY_MONEY_PAIR/install_S1358_OWN_ENTRY_MONEY_PAIR.sh --undo  (files + cron; the data stays)
set -u
KIT="S1358_OWN_ENTRY_MONEY_PAIR"; TAG="# S1358_MONEY_SYNC"; KDIR="$(cd "$(dirname "$0")" && pwd)"; K998="$KDIR/../S998_DESK_REFUND"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRON="${CRONTAB_CMD:-crontab}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
FILES="slip_adjust.py:407569f0 clinic_money.py:4f8fa1e0 bhawna_home.py:9b62152b"
LINE="10 11 * * * [ -e $ROOT/finance/_off/ALL_OFF ] || (cd $ROOT/finance && mkdir -p logs && TZ=Asia/Kolkata FINANCE_DB=$ROOT/finance/finance.db flock -n /tmp/s1358_money.lock /usr/bin/python3 -B clinic_money.py --sync 10 >> $ROOT/finance/logs/money_sync.log 2>&1) $TAG"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1358_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="to/finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
bak() { echo "$FD/$1.bak_S1358_$2"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1358"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
cron_off() { [ "$(cronn)" = 0 ] && return 0; $CRON -l > "$SCR/c0" 2>/dev/null && [ -s "$SCR/c0" ] && grep -vF "$TAG" "$SCR/c0" > "$SCR/c1" && $CRON "$SCR/c1"; [ "$(cronn)" = 0 ]; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%%:*}"; p="${e#*:}"; b="$(bak "$f" "$p")"; [ "$(m8 "$FD/$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$FD/$f" "$b" "$FD/$f" && [ "$(m8 "$FD/$f")" = "$p" ]; then say "   $f back: $p"; else say "   !! $f NOT back: $(m8 "$FD/$f")"; r=1; fi; done
  cron_off || { say "   !! the cron line is still there"; r=1; }
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$FD/.${e%%:*}.s1358"; done
  find "$KDIR" "$K998" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%%:*}"; p="${e#*:}"; h="$(m5 "$FD/$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $f is ${h:0:8}, neither S1358's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && [ "$(cronn)" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; h1="$(wait200 "$FPORT" /finance/healthz)"; FINISHED=1; release
  [ "$h1" = 200 ] || { say "!! --undo: files back but finance $h1 - tell Claude"; exit 1; }
  say "$KIT: UNDONE (three files and the cron line; finance $h1). The settled entries stay settled."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do f="${e%%:*}"; [ -n "$(pin "$f")" ] && [ "$(m5 "to/finance/$f")" = "$(pin "$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
w="$(awk '$2=="walk_s998.py"{print $1}' "$K998/SUMS.md5" 2>/dev/null)"; [ -n "$w" ] && [ "$(m5 "$K998/walk_s998.py")" = "$w" ] || stop "!! [1/6] walk_s998.py is missing or changed - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
[ -s "$FDB" ] || stop "!! [2/6] finance.db is not there - STOP. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "$FD/${e%%:*}")" = "$(pin "${e%%:*}")" ] || all=0; done
[ $all = 1 ] && [ "$(cronn)" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%%:*}"; [ "$(m8 "$FD/$f")" = "${e#*:}" ] || stop "!! [2/6] $f is $(m8 "$FD/$f"), not ${e#*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ "$(cronn)" = 0 ] || stop "!! [2/6] the crontab already holds a $TAG line - nothing changed. Tell Claude."
say "   [2/6] the ground: slip_adjust.py . clinic_money.py . bhawna_home.py at their pins"
mkdir -p "$SCR/new" "$SCR/old"; \cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$SCR/old/" 2>/dev/null; \cp -p "$SCR"/old/* "$SCR/new/"
for e in $FILES; do \cp "$KDIR/to/finance/${e%%:*}" "$SCR/new/"; done
py -c "
import sqlite3,sys
s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True,timeout=30); d=sqlite3.connect(sys.argv[2])
for (q,) in s.execute(\"select sql from sqlite_master where sql is not null and name not like 'sqlite_%' order by type='table' desc\"):
    try: d.execute(q)
    except sqlite3.Error: pass
d.commit()" "$FDB" "$SCR/schema.db" || stop "!! [3/6] no empty copy of the schema - nothing installed"
W="$(py "$KDIR/walk_s1358.py" "$SCR/new" "$SCR/schema.db")"; WC="$(py "$KDIR/walk_s1358.py" "$SCR/old" "$SCR/schema.db")"; W9="$(py "$K998/walk_s998.py" "$SCR/new")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1358 23/23" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
[ "$(r "$WC")" = "RESULT S1358 4/23" ] || stop "!! [3/6] the walk's control on today's files: $(r "$WC") (must be 4/23) - nothing installed"
echo "$W9" | grep -q "^WALK S998: 49 PASS, 0 FAIL" || { echo "$W9" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] S998's walk on the new files: $(echo "$W9" | grep '^WALK' | tail -1) - nothing installed"; }
say "   [3/6] walk 23/23 (control 4/23); S998 49/0 on the new files"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for e in $FILES; do f="${e%%:*}"; p="${e#*:}"; b="$(bak "$f" "$p")"; \cp -p "$FD/$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/6] the $f backup did not read back - nothing placed"; done
$CRON -l > "$SCR/cron.before" 2>/dev/null; [ -s "$SCR/cron.before" ] || stop "!! [4/6] could not read the crontab - nothing placed"
CHANGED=1
for e in $FILES; do f="${e%%:*}"; swap_in "$FD/$f" "$SCR/new/$f" "$FD/$f" && [ "$(m5 "$FD/$f")" = "$(pin "$f")" ] || restore "[4/6] $f did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $f does not compile in place"; done
{ cat "$SCR/cron.before"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && [ "$(cronn)" = 1 ] || restore "[4/6] the cron line"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: slip_adjust.py $(m8 "$FD/slip_adjust.py") . clinic_money.py $(m8 "$FD/clinic_money.py") . bhawna_home.py $(m8 "$FD/bhawna_home.py"); cron 11:10 daily"
T0="$(date +%s)"; restarts
c1=$(wait200 "$FPORT" /finance/healthz)
[ "$c1" = 200 ] || restore "[5/6] finance $c1 after the restart"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . the log clean"
FINISHED=1; CHANGED=0
DS="$(py "$KDIR/data_s1358.py" "$FD" "$FDB" | tail -1)"; release
case "$DS" in "DATA S1358 ok"*) say "   [6/6] $DS";; *) say "   !! [6/6] the files are in and working, but the data step did not finish: $(echo "$DS" | cut -c1-160) - send a photo of this screen to Claude."; exit 1;; esac
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
