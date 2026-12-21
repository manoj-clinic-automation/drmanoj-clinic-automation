#!/bin/bash
# install_S1524_MONTH_JOBS_FOLD.sh -- S1524 (the parent, S748, 21-Dec-2026; clean-up step p10, part 1 of 2): Darpan's monthly jobs file, every function written once.
#   /root/finance/month_jobs.py. No page, no table, no crontab line changes. clinic-finance restarted. The plan card is marked by part 2.
#   [1/5] kit sums  [2/5] the ground  [3/5] old file beside new on a copy of the live database and on a fresh one: every page, message, save and table equal
#   [4/5] backup, place, read back, loaded in place  [5/5] restart, health, log.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1524_MONTH_JOBS_FOLD/install_S1524_MONTH_JOBS_FOLD.sh --undo
set -u
KIT="S1524_MONTH_JOBS_FOLD"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; FD="$ROOT/finance"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SC="${SYSTEMCTL:-systemctl}"
FILES="month_jobs.py:b45aabc6"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1524_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
m8() { m5 "$1" | cut -c1-8; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
bak() { echo "$FD/${1%:*}.bak_S1524_${1#*:}"; }
release() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
stop() { echo "$1"; release; exit 1; }
take() { mkdir "$LOCK" 2>/dev/null || stop "!! another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK=1; echo "$KIT $1" > "$LOCK/owner"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else local h=000 _t; for _t in $(seq 1 20); do sleep 2; h=$(curl -s -o /dev/null -m 8 -w '%{http_code}' http://127.0.0.1:8106/finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; fi; }
swap() { local t; t="$FD/.$(basename "$2").s1524"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$2"; }
put_back() { local e f r=0; for e in $FILES; do f="$FD/${e%:*}"; [ "$(m8 "$f")" = "${e#*:}" ] || swap "$(bak "$e")" "$f"; [ "$(m8 "$f")" = "${e#*:}" ] || r=1; done
  $SC restart clinic-finance; [ "$r" = 0 ] && CHANGED=0; echo "   put back: $([ "$r" = 0 ] && echo "the file as before" || echo "NOT whole - the .bak_S1524_* file is beside it"); finance $(hz)"; return $r; }
restore() { trap '' INT TERM HUP; echo "!! RED ($1) - putting back"; put_back; echo "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ] && { echo "!! the run ended before its proof"; put_back; }; release; rm -rf "${SCR:?}"; rm -f "$FD"/.month_jobs.py.s1524; }
trap on_exit EXIT; trap 'echo "!! interrupted"; exit 1' INT TERM HUP
at_to() { local e; for e in $FILES; do [ "$(m5 "$FD/${e%:*}")" = "$(pin "${e%:*}")" ] || return 1; done; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 900 nice -n 10 "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  at_to || stop "!! --undo: month_jobs.py is not at this kit's pin (not installed, or changed later) - nothing undone. Tell Claude."
  for e in $FILES; do [ "$(m8 "$(bak "$e")")" = "${e#*:}" ] || stop "!! --undo: the backup of ${e%:*} is gone - nothing undone. Tell Claude."; done
  take undo; CHANGED=1; put_back || exit 1; FINISHED=1; echo "$KIT: UNDONE."; exit 0
fi
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 && [ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] the kit is not whole - nothing installed"
for e in $FILES; do [ "$(m5 "$KDIR/${e%:*}")" = "$(pin "${e%:*}")" ] || stop "!! [1/5] ${e%:*} is not as pinned - nothing installed"; done
echo "   [1/5] kit sums ok"
at_to && { echo "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do [ "$(m8 "$FD/${e%:*}")" = "${e#*:}" ] || stop "!! [2/5] ${e%:*} is $(m8 "$FD/${e%:*}"), not ${e#*:} - changed after this kit was built. Nothing changed. Tell Claude."; done
[ -s "$FD/finance.db" ] && [ -x "$SPY" ] && [ -f "$ROOT/assetapp/renewals_one.py" ] || stop "!! [2/5] finance.db, renewals_one.py or $SPY is not there - nothing changed. Tell Claude."
echo "   [2/5] the ground: month_jobs.py at its pin"
mkdir -p "$SCR/old" "$SCR/new"; for e in $FILES; do \cp "$FD/${e%:*}" "$SCR/old/"; \cp "$KDIR/${e%:*}" "$SCR/new/"; done
echo "   [3/5] comparing the old file and the new on copies, about a minute ..."
W="$(py "$KDIR/walk_s1524.py" --compare "$SCR/old" "$SCR/new" "$FD" "$FD/finance.db" "$ROOT/assetapp/renewals_one.py" "$SCR")"
[ "$(echo "$W" | grep -E '^RESULT ' | tail -1)" = "RESULT S1524 EQUAL" ] || { echo "$W" | tail -6 | cut -c1-240; stop "!! [3/5] the walk: $(echo "$W" | tail -1 | cut -c1-80) - nothing installed. Send a photo of this screen to Claude."; }
echo "   [3/5] equal .$(echo "$W" | grep -E '^   copy new' | sed -E 's/^ +copy new://' | cut -c1-100)"
[ "${DRY:-0}" = 1 ] && { echo "$KIT: DRY ok - nothing changed"; exit 0; }
take install
for e in $FILES; do \cp -p "$FD/${e%:*}" "$(bak "$e")" && chmod 600 "$(bak "$e")" && [ "$(m8 "$(bak "$e")")" = "${e#*:}" ] || stop "!! [4/5] the backup of ${e%:*} did not read back - nothing placed"; done
CHANGED=1; for e in $FILES; do swap "$KDIR/${e%:*}" "$FD/${e%:*}" || restore "[4/5] ${e%:*}"; done
at_to || restore "[4/5] did not read back"
Y="$( (cd "$FD" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONDONTWRITEBYTECODE=1 timeout 60 "$SPY" -B -W ignore -c "import month_jobs as M; print('LOADED', callable(M.ensure), callable(M._s1156_owner_html), not hasattr(M, '_s1239_ensure_was'))") 2>&1 | tail -1)"; [ "$Y" = "LOADED True True True" ] || restore "[4/5] the placed file does not load: $(echo "$Y" | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = 4 ] && restore "[4/5] forced red (rehearsal)"
echo "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "${e%:*}" "$(m8 "$FD/${e%:*}")"; done)it loads (backup .bak_S1524_*)"
T0="$(date +%s)"; $SC restart clinic-finance; H="$(hz)"; [ "$H" = 200 ] || restore "[5/5] finance answers $H"
bad="$(if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u clinic-finance --since "@$T0" --no-pager 2>/dev/null; fi | grep -iE "Traceback|NOT mounted|NOT S1156" | head -1)"; [ -z "$bad" ] || restore "[5/5] the log: $(echo "$bad" | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = 5 ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
echo "   [5/5] finance $H . the log clean"
echo "$KIT: INSTALLED $(TZ=Asia/Kolkata date '+%H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
