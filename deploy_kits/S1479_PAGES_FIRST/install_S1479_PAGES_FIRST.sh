#!/bin/bash
# install_S1479_PAGES_FIRST.sh -- S1479 (the parent, S736, 18-Dec-2026; the owner's 'yes' 20:23). At the ten-minute marks about 35 jobs start in the same second.
#   (a) the clinic's pages go first for the processor: CPUWeight 500 for clinic-finance, clinic-portal, assetapp, staff-register; 20 for crond.service and user.slice
#       (where cron's jobs run). A share, not a limit: with nobody waiting, every job runs at full speed. Six small drop-in files named s1479.conf; no unit file edited.
#   (b) NEW /root/finance/mark_watch.py, run once by systemd-run until 19-Dec 21:35, then gone: who uses the processor and who holds the lock at each mark.
#   (c) /root/finance/freshness_page.py: ?marks=1 shows (b) to the owner. clinic-finance restarted for it.
#   [1/5] sums [2/5] the ground [3/5] walk 9/9 [4/5] place [5/5] weights read back, restart, health, the recorder running.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1479_PAGES_FIRST/install_S1479_PAGES_FIRST.sh --undo
set -u
KIT="S1479_PAGES_FIRST"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SC="${SYSTEMCTL:-systemctl}"; SRUN="${SYSTEMD_RUN:-systemd-run}"
SD="${SD:-/etc/systemd/system}"; RT="${RT:-/run/systemd/system.control}"; CG="${CG:-/sys/fs/cgroup}"; UNTIL="${UNTIL:-2026-12-19 21:35}"; RUN=s1479-mark-watch
F="$FD/freshness_page.py"; W="$FD/mark_watch.py"; FROM=5c38847e; BAK="$F.bak_S1479_$FROM"
UNITS="system.slice/clinic-finance.service:500 system.slice/clinic-portal.service:500 system.slice/assetapp.service:500 system.slice/staff-register.service:500 system.slice/crond.service:20 user.slice:20"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1479_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; CHANGED=0; FINISHED=0
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
m8() { m5 "$1" | cut -c1-8; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
release() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
stop() { echo "$1"; release; exit 1; }
take() { mkdir "$LOCK" 2>/dev/null || stop "!! another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK=1; echo "$KIT $1" > "$LOCK/owner"; }
weight() { cat "$CG/$1/cpu.weight" 2>/dev/null; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else local h=000 _t; for _t in $(seq 1 20); do sleep 2; h=$(curl -s -o /dev/null -m 8 -w '%{http_code}' http://127.0.0.1:8106/finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; fi; }
weights_on() { local e u n s; for e in $UNITS; do u="${e%:*}"; n="$(basename "$u")"; mkdir -p "$SD/$n.d"; s=Service; [ "${n##*.}" = slice ] && s=Slice; printf '# %s\n[%s]\nCPUWeight=%s\n' "$KIT" "$s" "${e##*:}" > "$SD/$n.d/s1479.conf"; done
  $SC daemon-reload; for e in $UNITS; do u="${e%:*}"; [ "$(weight "$u")" = "${e##*:}" ] || $SC set-property --runtime "$(basename "$u")" "CPUWeight=${e##*:}"; done; }
weights_off() { local e u n; for e in $UNITS; do u="${e%:*}"; n="$(basename "$u")"; [ -f "$SD/$n.d/s1479.conf" ] || continue; $SC set-property --runtime "$n" CPUWeight=100; rm -f "${SD:?}/$n.d/s1479.conf"; rmdir "$SD/$n.d" 2>/dev/null; rm -f "${RT:?}/$n.d/50-CPUWeight.conf"; done; $SC daemon-reload; }
swap_in() { local t="$FD/.freshness_page.py.s1479"; \cp "$1" "$t" && chmod --reference="$F" "$t" && chown --reference="$F" "$t" && mv -f "$t" "$F"; }
put_back() { $SC stop "$RUN" >/dev/null 2>&1; weights_off; rm -f "${W:?}"; [ "$(m8 "$F")" = "$FROM" ] || swap_in "$BAK"; $SC restart clinic-finance; [ "$(m8 "$F")" = "$FROM" ] && CHANGED=0; echo "   put back: the page $(m8 "$F"), the weights at their default, the recorder gone; finance $(hz)"; }
restore() { trap '' INT TERM HUP; echo "!! RED ($1) - putting back"; put_back; echo "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ] && { echo "!! the run ended before its proof"; put_back; }; release; rm -rf "${SCR:?}"; rm -f "$FD/.freshness_page.py.s1479"; }
trap on_exit EXIT; trap 'echo "!! interrupted"; exit 1' INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 200 "$SPY" -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && [ ! -f "$W" ] && { echo "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m5 "$F")" = "$(pin freshness_page.py)" ] && [ "$(m8 "$BAK")" = "$FROM" ] || stop "!! --undo: freshness_page.py is $(m8 "$F") or its backup is gone - not undoing. Tell Claude."
  take undo; CHANGED=1; put_back; [ "$CHANGED" = 0 ] || exit 1; FINISHED=1; echo "$KIT: UNDONE."; exit 0
fi
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 && [ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] && [ "$(m5 mark_watch.py)" = "$(pin mark_watch.py)" ] && [ "$(m5 freshness_page.py)" = "$(pin freshness_page.py)" ] || stop "!! [1/5] the kit is not whole - nothing installed"
echo "   [1/5] kit sums ok"
[ "$(m5 "$F")" = "$(pin freshness_page.py)" ] && [ "$(m5 "$W")" = "$(pin mark_watch.py)" ] && { echo "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] && [ ! -e "$W" ] || stop "!! [2/5] freshness_page.py is $(m8 "$F"), not $FROM, or mark_watch.py is there already - nothing changed. Tell Claude."
grep -qw cpu "$CG/cgroup.controllers" 2>/dev/null || stop "!! [2/5] this server does not share the processor by groups (cgroup v2) - nothing changed. Tell Claude."
for e in $UNITS; do [ -d "$CG/${e%:*}" ] || stop "!! [2/5] ${e%:*} is not running here - nothing changed. Tell Claude."; done
echo "   [2/5] the ground: the page at its pin, the six groups are there"
R="$(py "$KDIR/walk_s1479.py" "$KDIR" "$F")"
[ "$(echo "$R" | tail -1)" = "RESULT S1479 9/9" ] || { echo "$R" | grep -E "^FAIL|Error" | head -4 | cut -c1-220; stop "!! [3/5] the walk: $(echo "$R" | tail -1 | cut -c1-100) - nothing installed. Send a photo of this screen to Claude."; }
echo "   [3/5] walk 9/9"
[ "${DRY:-0}" = 1 ] && { echo "$KIT: DRY ok - nothing changed"; exit 0; }
take install
\cp -p "$F" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1; swap_in "$KDIR/freshness_page.py"; \cp "$KDIR/mark_watch.py" "$W" && chmod --reference="$F" "$W" && chown --reference="$F" "$W"
[ "$(m5 "$F")" = "$(pin freshness_page.py)" ] && [ "$(m5 "$W")" = "$(pin mark_watch.py)" ] || restore "[4/5] did not read back"
[ "${FORCE_RED_AT:-}" = 4 ] && restore "[4/5] forced red (rehearsal)"
echo "   [4/5] placed: freshness_page.py $(m8 "$F") . mark_watch.py $(m8 "$W")"
weights_on; S=""; for e in $UNITS; do u="${e%:*}"; g="$(weight "$u")"; S="$S$(basename "$u") $g . "; [ "$g" = "${e##*:}" ] || restore "[5/5] $(basename "$u") has weight '${g:-none}', not ${e##*:}"; done
echo "   [5/5] weights read back: $S"
T0="$(date +%s)"; $SC restart clinic-finance; H="$(hz)"; [ "$H" = 200 ] || restore "[5/5] finance answers $H"
bad="$(if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u clinic-finance --since "@$T0" --no-pager 2>/dev/null; fi | grep -iE "Traceback|NOT mounted" | head -1)"; [ -z "$bad" ] || restore "[5/5] the log: $(echo "$bad" | cut -c1-140)"
$SC reset-failed "$RUN" >/dev/null 2>&1; $SRUN --unit="$RUN" --collect -p CPUWeight=100 -p WorkingDirectory=/ --setenv=TZ=Asia/Kolkata "$SPY" -B "$W" --until "$UNTIL" >/dev/null 2>&1; sleep "${NAP:-2}"
[ "$($SC is-active "$RUN")" = active ] || restore "[5/5] the recorder did not start"
[ "${FORCE_RED_AT:-}" = 5 ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
echo "         finance $H . the log clean . the recorder runs until $UNTIL, then ends by itself"
echo "$KIT: INSTALLED $(TZ=Asia/Kolkata date '+%H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
