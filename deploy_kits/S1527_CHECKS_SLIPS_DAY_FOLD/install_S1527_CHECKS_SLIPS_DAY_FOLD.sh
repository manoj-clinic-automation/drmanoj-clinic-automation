#!/bin/bash
# install_S1527_CHECKS_SLIPS_DAY_FOLD.sh -- S1527 (the parent, S748, 21-Dec-2026; clean-up step p10, part 2 of 2): Check karein, the slip log and the day check, every function written once.
#   /root/finance/check_screens.py . slip_log.py . day_check.py. No page, no table, no crontab line changes. clinic-finance restarted. Marks p10 done on the plan card.
#   [1/5] kit sums  [2/5] the ground  [3/5] old files beside new on copies of the live database: every door, 45 days of day checks, the lists, the writes, every table equal
#   [4/5] backups, place, read back, loaded in place  [5/5] restart, health, log, p10 done on the plan card.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1527_CHECKS_SLIPS_DAY_FOLD/install_S1527_CHECKS_SLIPS_DAY_FOLD.sh --undo
set -u
KIT="S1527_CHECKS_SLIPS_DAY_FOLD"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; FD="$ROOT/finance"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SC="${SYSTEMCTL:-systemctl}"
FILES="check_screens.py:8edb56e1 slip_log.py:4c1cb332 day_check.py:b34850f7"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1527_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
m8() { m5 "$1" | cut -c1-8; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
bak() { echo "$FD/${1%:*}.bak_S1527_${1#*:}"; }
release() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
stop() { echo "$1"; release; exit 1; }
take() { mkdir "$LOCK" 2>/dev/null || stop "!! another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK=1; echo "$KIT $1" > "$LOCK/owner"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else local h=000 _t; for _t in $(seq 1 20); do sleep 2; h=$(curl -s -o /dev/null -m 8 -w '%{http_code}' http://127.0.0.1:8106/finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; fi; }
swap() { local t; t="$FD/.$(basename "$2").s1527"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$2"; }
put_back() { local e f r=0; for e in $FILES; do f="$FD/${e%:*}"; [ "$(m8 "$f")" = "${e#*:}" ] || swap "$(bak "$e")" "$f"; [ "$(m8 "$f")" = "${e#*:}" ] || r=1; done
  $SC restart clinic-finance; [ "$r" = 0 ] && CHANGED=0; echo "   put back: $([ "$r" = 0 ] && echo "the three files as before" || echo "NOT whole - the .bak_S1527_* files are beside them"); finance $(hz)"; return $r; }
restore() { trap '' INT TERM HUP; echo "!! RED ($1) - putting back"; put_back; echo "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ] && { echo "!! the run ended before its proof"; put_back; }; release; rm -rf "${SCR:?}"; rm -f "$FD"/.check_screens.py.s1527 "$FD"/.slip_log.py.s1527 "$FD"/.day_check.py.s1527; }
trap on_exit EXIT; trap 'echo "!! interrupted"; exit 1' INT TERM HUP
at_to() { local e; for e in $FILES; do [ "$(m5 "$FD/${e%:*}")" = "$(pin "${e%:*}")" ] || return 1; done; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 900 nice -n 10 "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  at_to || stop "!! --undo: the three files are not all at this kit's pins (not installed, or changed later) - nothing undone. Tell Claude."
  for e in $FILES; do [ "$(m8 "$(bak "$e")")" = "${e#*:}" ] || stop "!! --undo: the backup of ${e%:*} is gone - nothing undone. Tell Claude."; done
  take undo; CHANGED=1; put_back || exit 1; FINISHED=1; echo "$KIT: UNDONE."; exit 0
fi
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 && [ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] the kit is not whole - nothing installed"
for e in $FILES; do [ "$(m5 "$KDIR/${e%:*}")" = "$(pin "${e%:*}")" ] || stop "!! [1/5] ${e%:*} is not as pinned - nothing installed"; done
echo "   [1/5] kit sums ok"
at_to && { echo "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do [ "$(m8 "$FD/${e%:*}")" = "${e#*:}" ] || stop "!! [2/5] ${e%:*} is $(m8 "$FD/${e%:*}"), not ${e#*:} - changed after this kit was built. Nothing changed. Tell Claude."; done
[ -s "$FD/finance.db" ] && [ -x "$SPY" ] || stop "!! [2/5] finance.db or $SPY is not there - nothing changed. Tell Claude."
echo "   [2/5] the ground: the three files at their pins"
mkdir -p "$SCR/old" "$SCR/new"; for e in $FILES; do \cp "$FD/${e%:*}" "$SCR/old/"; \cp "$KDIR/${e%:*}" "$SCR/new/"; done
echo "   [3/5] comparing the old files and the new on copies, about a minute ..."
W="$(py "$KDIR/walk_s1527.py" --compare "$SCR/old" "$SCR/new" "$FD" "$FD/finance.db" "$SCR")"
[ "$(echo "$W" | grep -E '^RESULT ' | tail -1)" = "RESULT S1527 EQUAL" ] || { echo "$W" | tail -6 | cut -c1-240; stop "!! [3/5] the walk: $(echo "$W" | tail -1 | cut -c1-80) - nothing installed. Send a photo of this screen to Claude."; }
echo "   [3/5] equal .$(echo "$W" | grep -E '^   new:' | sed -E 's/^ +new://' | cut -c1-100)"
[ "${DRY:-0}" = 1 ] && { echo "$KIT: DRY ok - nothing changed"; exit 0; }
take install
for e in $FILES; do \cp -p "$FD/${e%:*}" "$(bak "$e")" && chmod 600 "$(bak "$e")" && [ "$(m8 "$(bak "$e")")" = "${e#*:}" ] || stop "!! [4/5] the backup of ${e%:*} did not read back - nothing placed"; done
CHANGED=1; for e in $FILES; do swap "$KDIR/${e%:*}" "$FD/${e%:*}" || restore "[4/5] ${e%:*}"; done
at_to || restore "[4/5] did not read back"
Y="$( (cd "$FD" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONDONTWRITEBYTECODE=1 timeout 60 "$SPY" -B -W ignore -c "import slip_log as S, day_check as D, check_screens as C; print('LOADED', callable(D._check_day_net), callable(S._s1029_split_own), not hasattr(C, '_s1054_answer_before'))") 2>&1 | tail -1)"; [ "$Y" = "LOADED True True True" ] || restore "[4/5] the placed files do not load: $(echo "$Y" | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = 4 ] && restore "[4/5] forced red (rehearsal)"
echo "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "${e%:*}" "$(m8 "$FD/${e%:*}")"; done)they load (backups .bak_S1527_*)"
T0="$(date +%s)"; $SC restart clinic-finance; H="$(hz)"; [ "$H" = 200 ] || restore "[5/5] finance answers $H"
bad="$(if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u clinic-finance --since "@$T0" --no-pager 2>/dev/null; fi | grep -iE "Traceback|NOT mounted" | head -1)"; [ -z "$bad" ] || restore "[5/5] the log: $(echo "$bad" | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = 5 ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
X="$(PLAN_FINANCE_DB="$FD/finance.db" py "$FD/cleanup_plan.py" --done p10 --kit "S1524, S1527" | tail -1 | cut -c1-80)"
echo "   [5/5] finance $H . the log clean . the plan: $X"
echo "$KIT: INSTALLED $(TZ=Asia/Kolkata date '+%H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
