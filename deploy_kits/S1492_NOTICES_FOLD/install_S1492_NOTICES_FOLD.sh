#!/bin/bash
# install_S1492_NOTICES_FOLD.sh -- S1492 (the parent, S738, 19-Dec-2026; the clean-up plan's p7; F-2256; the owner's 'Start' 16:29).
#   (a) /root/finance/owner_notice.py: five layers written as one; every message, time and link equal.
#   (b) /root/finance/patients_part2.py and /root/wa/portal_console.py: a telecaller's number (telecaller.py) that is no patient's is left out of the front desk's
#       figures and of the old console's 'net missed'. The calls stay in the record.
#   [1/5] sums [2/5] the ground [3/5] walk 40/40 on copies, old beside new [4/5] placed [5/5] clinic-finance restarted, health, log.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1492_NOTICES_FOLD/install_S1492_NOTICES_FOLD.sh --undo
set -u
KIT="S1492_NOTICES_FOLD"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; FD="$ROOT/finance"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SC="${SYSTEMCTL:-systemctl}"
FILES="finance/owner_notice.py:fa111d61 finance/patients_part2.py:6eae4a20 wa/portal_console.py:22c22ad5"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1492_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
m8() { m5 "$1" | cut -c1-8; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
bak() { echo "$ROOT/${1%:*}.bak_S1492_${1#*:}"; }
release() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
stop() { echo "$1"; release; exit 1; }
take() { mkdir "$LOCK" 2>/dev/null || stop "!! another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK=1; echo "$KIT $1" > "$LOCK/owner"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else local h=000 _t; for _t in $(seq 1 20); do sleep 2; h=$(curl -s -o /dev/null -m 8 -w '%{http_code}' http://127.0.0.1:8106/finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; fi; }
swap() { local t; t="$(dirname "$2")/.$(basename "$2").s1492"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$2"; }
put_back() { local e f r=0; for e in $FILES; do f="$ROOT/${e%:*}"; [ "$(m8 "$f")" = "${e#*:}" ] || swap "$(bak "$e")" "$f"; [ "$(m8 "$f")" = "${e#*:}" ] || r=1; done
  $SC restart clinic-finance; [ "$r" = 0 ] && CHANGED=0; echo "   put back: $([ "$r" = 0 ] && echo "the three files as before" || echo "NOT whole - the .bak_S1492_* files are beside them"); finance $(hz)"; return $r; }
restore() { trap '' INT TERM HUP; echo "!! RED ($1) - putting back"; put_back; echo "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ] && { echo "!! the run ended before its proof"; put_back; }; release; rm -rf "${SCR:?}"; rm -f "$FD"/.*.s1492 "$ROOT"/wa/.*.s1492; }
trap on_exit EXIT; trap 'echo "!! interrupted"; exit 1' INT TERM HUP
at_to() { local e; for e in $FILES; do [ "$(m5 "$ROOT/${e%:*}")" = "$(pin "${e%:*}")" ] || return 1; done; }

if [ "${1:-}" = "--undo" ]; then
  at_to || stop "!! --undo: the three files are not all at this kit's pins (not installed, or changed later) - nothing undone. Tell Claude."
  for e in $FILES; do [ "$(m8 "$(bak "$e")")" = "${e#*:}" ] || stop "!! --undo: the backup of ${e%:*} is gone - nothing undone. Tell Claude."; done
  take undo; CHANGED=1; put_back || exit 1; FINISHED=1; echo "$KIT: UNDONE."; exit 0
fi
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 && [ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] the kit is not whole - nothing installed"
echo "   [1/5] kit sums ok"
at_to && { echo "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do [ "$(m8 "$ROOT/${e%:*}")" = "${e#*:}" ] || stop "!! [2/5] ${e%:*} is $(m8 "$ROOT/${e%:*}"), not ${e#*:} - changed after this kit was built. Nothing changed. Tell Claude."; done
[ -f "$ROOT/portal/telecaller.py" ] && [ -s "$FD/finance.db" ] || stop "!! [2/5] telecaller.py or finance.db is not there - nothing changed. Tell Claude."
echo "   [2/5] the ground: the three files at their pins"
mkdir -p "$SCR/old" "$SCR/new" "$SCR/live/spine"
for e in $FILES; do \cp "$ROOT/${e%:*}" "$SCR/old/"; done
B="$(cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 "$SPY" -B "$KDIR/make_s1492.py" "$SCR/old" "$SCR/new" 2>&1)"     # built here from the live files: portal_console.py's own test holds made-up numbers the repository does not take
for e in $FILES; do f="${e%:*}"; [ "$(m5 "$SCR/new/$(basename "$f")")" = "$(pin "$f")" ] || stop "!! [3/5] the new $(basename "$f") is not at its pin ($(echo "$B" | tail -1 | cut -c1-120)) - nothing installed. Tell Claude."; done
\cp "$FD"/*.py "$FD"/*.json "$FD"/*.html "$FD"/*.sql "$SCR/live/" 2>/dev/null; \cp "$FD"/spine/*.py "$FD"/spine/*.json "$SCR/live/spine/" 2>/dev/null
cpdb() { [ -s "$1" ] || return 0; (cd "$SCR" && "$SPY" -B -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1) && [ -s "$2" ]; }
cpdb "$FD/finance.db" "$SCR/fin.db" && cpdb "$FD/spine/spine.db" "$SCR/live/spine/spine.db" || stop "!! [3/5] no copy of the databases - nothing installed. Tell Claude."
R="$(cd "$SCR" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" SHARED_LIB_DIR="$ROOT/shared" ORDER_PUSH_STUB="$SCR/push" OWNER_NOTICE_STUB="$SCR/notice" TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata \
  timeout 600 nice -n 5 "$SPY" -B -W ignore "$KDIR/walk_s1492.py" "$SCR/old" "$SCR/new" "$ROOT/portal/telecaller.py" "$SCR/fin.db" "$SCR/live" 2>&1)"
[ "$(echo "$R" | tail -1)" = "RESULT S1492 40/40" ] || { echo "$R" | grep -E "^FAIL|Error" | head -4 | cut -c1-300; stop "!! [3/5] the walk: $(echo "$R" | tail -1 | cut -c1-100) - nothing installed. Send a photo of this screen to Claude."; }
"$SPY" -B "$SCR/new/portal_console.py" --selftest 2>/dev/null | tail -1 | grep -q "^SELFTEST PASSED" || stop "!! [3/5] portal_console's own test - nothing installed. Tell Claude."
echo "   [3/5] walk 40/40, old beside new on copies.$(echo "$R" | grep "^   B:" | cut -c1-200 | sed 's/^  //')"
[ "${DRY:-0}" = 1 ] && { echo "$KIT: DRY ok - nothing changed"; exit 0; }
take install
for e in $FILES; do \cp -p "$ROOT/${e%:*}" "$(bak "$e")" && chmod 600 "$(bak "$e")" && [ "$(m8 "$(bak "$e")")" = "${e#*:}" ] || stop "!! [4/5] the backup of ${e%:*} did not read back - nothing placed"; done
CHANGED=1; for e in $FILES; do swap "$SCR/new/$(basename "${e%:*}")" "$ROOT/${e%:*}" || restore "[4/5] ${e%:*}"; done
at_to || restore "[4/5] did not read back"
[ "${FORCE_RED_AT:-}" = 4 ] && restore "[4/5] forced red (rehearsal)"
echo "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "$ROOT/${e%:*}")"; done)(backups .bak_S1492_*)"
T0="$(date +%s)"; $SC restart clinic-finance; H="$(hz)"; [ "$H" = 200 ] || restore "[5/5] finance answers $H"
bad="$(if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u clinic-finance --since "@$T0" --no-pager 2>/dev/null; fi | grep -iE "Traceback|NOT mounted" | head -1)"; [ -z "$bad" ] || restore "[5/5] the log: $(echo "$bad" | cut -c1-140)"
L="$(cd "$FD" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONDONTWRITEBYTECODE=1 "$SPY" -B -W ignore -c "import owner_notice as O, patients_part2 as P; print('LOADED', callable(O._pass), callable(P.telecaller_hit))" 2>&1 | tail -1)"; [ "$L" = "LOADED True True" ] || restore "[5/5] the placed files do not load: $(echo "$L" | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = 5 ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
echo "   [5/5] finance $H . the log clean . the notices' pass runs every five minutes as before"
echo "$KIT: INSTALLED $(TZ=Asia/Kolkata date '+%H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
