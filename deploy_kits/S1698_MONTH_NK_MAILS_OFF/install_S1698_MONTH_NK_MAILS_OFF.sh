#!/bin/bash
# install_S1698_MONTH_NK_MAILS_OFF.sh -- S1698 (the parent, S804, 27-Dec-2026; the owner 15:03 / 15:17).
#   /root/finance/month_read.py c48a9218 -> TO: the month view's revenue gains NK Pathology from December 2026 (lab net after discount and
#       collection charges, DTH's share, sugar tests; NK's own month figures, lab.db opened read-only); the head opens NK's month page.
#   /root/finance/doctor_probe.py 83f136ba -> TO: the three Apps Script report mails are no longer expected (they are switched off).
#   /root/finance/freshness_legs.json d774446c -> TO: the legs 'daily call digest' and 'attendance mailer' out (their jobs go).
#   root's crontab: four lines out -- att_mailer.py morning / evening, daily_digest.py --pulse / --digest (the mails only).
#   [1/4] kit sums  [2/4] the ground  [3/4] walk_s1698 green on the new files, red on the live ones  [4/4] backups, place, read back,
#   compile; the crontab written and read back. No restart (the console builder, the probe and the collector are cron runs). DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1698_MONTH_NK_MAILS_OFF/install_S1698_MONTH_NK_MAILS_OFF.sh --undo
set -u
KIT="S1698_MONTH_NK_MAILS_OFF"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; BAKDIR="${BAKDIR:-/root/deploy}"
NAMES="month_read.py doctor_probe.py freshness_legs.json"
path_of() { echo "$ROOT/finance/$1"; }
from_of() { case "$1" in month_read.py) echo c48a9218;; doctor_probe.py) echo 83f136ba;; freshness_legs.json) echo d774446c;; esac; }
kitfile() { case "$1" in freshness_legs.json) echo "$KDIR/freshness_legs_v_s1698.txt";; *) echo "$KDIR/to/$1";; esac; }
pinname() { case "$1" in freshness_legs.json) echo freshness_legs_v_s1698.txt;; *) echo "$1";; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1698_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; STAMP="$(date +%Y%m%d_%H%M%S)"
pin() { awk -v f="$(pinname "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
cl() { if [ -n "${CRON_FILE:-}" ]; then cat "$CRON_FILE"; else crontab -l 2>/dev/null; fi; }
cw() { if [ -n "${CRON_FILE:-}" ]; then cat "$1" > "$CRON_FILE"; else crontab "$1"; fi; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1698"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { local okk=0 n p f
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] && continue
    if [ "$(m8 "$p.bak_S1698_$f")" = "$f" ] && swap_in "$p.bak_S1698_$f" "$p.bak_S1698_$f" "$p" && [ "$(m8 "$p")" = "$f" ]; then say "   $n back: $f"
    else say "   !! $n NOT back: $(m8 "$p")"; okk=1; fi; done
  if [ -f "$SCR/cron_before.txt" ] && ! cmp -s <(cl) "$SCR/cron_before.txt"; then cw "$SCR/cron_before.txt" && say "   the crontab back"; fi
  [ "$okk" = 0 ] && CHANGED=0; return $okk; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do rm -f "$ROOT/finance/.$n.s1698"; done; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1; echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 600 "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  take_lock "--undo:" undo; CHANGED=1
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] || [ "$(m8 "$p.bak_S1698_$f")" = "$f" ] || stop "!! --undo: the backup of $n is not $f - not undoing. Tell Claude."; done
  put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  cl > "$SCR/c.txt"; missing="$(grep -vxF -f "$SCR/c.txt" "$KDIR/cron_lines_out.txt")"
  if [ -n "$missing" ]; then \cp "$SCR/c.txt" "$BAKDIR/crontab_before_S1698_undo_$STAMP.txt"; { cat "$SCR/c.txt"; echo "$missing"; } > "$SCR/c2.txt"; cw "$SCR/c2.txt" || stop "!! --undo: the crontab was refused. Tell Claude."; fi
  FINISHED=1; release; say "$KIT: UNDONE (the three files back; the four cron lines back)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/4] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/4] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ -n "$(pin "$n")" ] && [ "$(m5 "$(kitfile "$n")")" = "$(pin "$n")" ] || stop "!! [1/4] the kit's $n is not as built - nothing installed"; done
say "   [1/4] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/4] $SPY is not there - STOP. Tell Claude."
cl > "$SCR/cron_now.txt"; [ -s "$SCR/cron_now.txt" ] || stop "!! [2/4] root's crontab reads empty - nothing changed. Tell Claude."
NC=$(grep -cxF -f "$KDIR/cron_lines_out.txt" "$SCR/cron_now.txt")
all_in=1; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(pin "$n")" ] || all_in=0; done
[ "$all_in" = 1 ] && [ "$NC" = 0 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do p="$(path_of "$n")"; [ "$(m8 "$p")" = "$(from_of "$n")" ] || stop "!! [2/4] $p is $(m8 "$p"), not $(from_of "$n") - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ "$NC" = 4 ] || stop "!! [2/4] root's crontab holds $NC of the four lines this kit takes out, not 4 - nothing changed. Tell Claude."
say "   [2/4] the ground: month_read c48a9218 . doctor_probe 83f136ba . freshness_legs d774446c . the four cron lines found as built"
for n in month_read.py doctor_probe.py; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/4] to/$n does not compile here - nothing installed"; done
py -c 'import json,sys; json.load(open(sys.argv[1]))' "$KDIR/freshness_legs_v_s1698.txt" >/dev/null || stop "!! [3/4] the legs file does not read as JSON - nothing installed"
W="$(py "$KDIR/walk_s1698.py" "$KDIR/to/month_read.py" "$KDIR/to/doctor_probe.py" "$KDIR/freshness_legs_v_s1698.txt")"
WC="$(py "$KDIR/walk_s1698.py" "$(path_of month_read.py)" "$(path_of doctor_probe.py)" "$(path_of freshness_legs.json)")"
allgreen "$W" || { echo "$W" | grep FAIL | head -4 | cut -c1-200; stop "!! [3/4] walk_s1698 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/4] the control (walk_s1698 on the live files) did not go red - nothing installed"
say "   [3/4] $(echo "$W" | grep '^RESULT' | tail -1 | awk '{print $2" "$3}') on the new files, the live ones red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/4]" install
for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
  \cp -p "$p" "$p.bak_S1698_$f" && chmod 600 "$p.bak_S1698_$f" && [ "$(m8 "$p.bak_S1698_$f")" = "$f" ] || stop "!! [4/4] the backup of $n did not read back - nothing placed"; done
\cp "$SCR/cron_now.txt" "$SCR/cron_before.txt" && \cp "$SCR/cron_now.txt" "$BAKDIR/crontab_before_S1698_$STAMP.txt" || stop "!! [4/4] could not back up root's crontab - nothing placed"
CHANGED=1
for n in $NAMES; do p="$(path_of "$n")"
  swap_in "$(kitfile "$n")" "$p" "$p" && [ "$(m5 "$p")" = "$(pin "$n")" ] || restore "[4/4] $n did not read back"; done
for n in month_read.py doctor_probe.py; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$(path_of "$n")" "$SCR/c.pyc" >/dev/null || restore "[4/4] $n does not compile in place"; done
grep -vxF -f "$KDIR/cron_lines_out.txt" "$SCR/cron_before.txt" > "$SCR/cron_after.txt"
[ "$(( $(wc -l < "$SCR/cron_before.txt") - $(wc -l < "$SCR/cron_after.txt") ))" = 4 ] || restore "[4/4] taking the four lines out would not leave every other line"
cw "$SCR/cron_after.txt" || restore "[4/4] the new crontab was refused"
cl > "$SCR/cron_read.txt"; cmp -s "$SCR/cron_read.txt" "$SCR/cron_after.txt" || restore "[4/4] the crontab did not read back as written"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/4] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [4/4] placed and read back: month_read $(m8 "$(path_of month_read.py)") . doctor_probe $(m8 "$(path_of doctor_probe.py)") . freshness_legs $(m8 "$(path_of freshness_legs.json)") . crontab 4 lines out, $(wc -l < "$SCR/cron_read.txt") left (backup $BAKDIR/crontab_before_S1698_$STAMP.txt)"
say "$KIT: INSTALLED. The month view shows NK Pathology from its next build (within minutes). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
