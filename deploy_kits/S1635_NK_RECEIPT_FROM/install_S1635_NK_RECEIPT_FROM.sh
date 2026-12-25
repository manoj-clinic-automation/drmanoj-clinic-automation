#!/bin/bash
# =============================================================================
#  install_S1635_NK_RECEIPT_FROM.sh · kit S1635 (25-Dec-2026, Scan App session 778) · F-2442: the NK receipt book is given from the
#   first book that came on a challan (10301); its prints since April (9201 - 10300) count as used books.
#   /root/assetapp/stk_give.py 0e785536 -> TO_G ; /root/assetapp/stk_history.py bec4501c -> TO_H. stk_numbers.py 197bdc0a and
#   stationery.py 7cc31178 stay. The start number is written once into settings at the scan app's start.  (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1635_NK_RECEIPT_FROM"
AR_PIN="7cc31178ae83075304356202f89def15"; SN_PIN="197bdc0a46069ce3d0b20b7d3b11ed00"; FROM_H="bec4501c4fc9670ecfce03c0a9a26ccf"; FROM_G="0e7855360aaf88e6cf89f0d55460a032"
TO_H="946268e21d60bcf63e72fcf1c73dc8ae"; TO_G="e600fe5b4cb9edc1f7621f7a2982f653"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; AR="$AD/stationery.py"; SN="$AD/stk_numbers.py"; HF="$AD/stk_history.py"; GF="$AD/stk_give.py"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1635_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BH="$HF.bak_S1635_${FROM_H:0:8}"; BG="$GF.bak_S1635_${FROM_G:0:8}"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD/.stk_history.py.s1635" "$AD/.stk_give.py.s1635"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1635.py" --live "$AD" --files "$1"; }
DBL="${ASSETS_DB_LIVE:-$AD/assets.db}"
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BH" ] && \cp -p "$BH" "$HF"; [ -f "$BG" ] && \cp -p "$BG" "$GF"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stk_history.py $(m5 "$HF" | cut -c1-8) (expected ${FROM_H:0:8}); stk_give.py $(m5 "$GF" | cut -c1-8) (expected ${FROM_G:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" pin="$3" stg; stg="$AD/.$(basename "$dst").s1635"
  { cat "$src" > "$stg" && chmod --reference="$dst" "$stg" 2>/dev/null; chown --reference="$dst" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$pin" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$pin" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stk_history.py")" = "$TO_H" ] && [ "$(m5 "$KDIR/stk_give.py")" = "$TO_G" ] || { say "!! [1/5] the kit's files are not at their pins - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LH=$(m5 "$HF"); LG=$(m5 "$GF")
if [ "$LH" = "$TO_H" ] && [ "$LG" = "$TO_G" ]; then say "$KIT: ALREADY INSTALLED (stk_history.py ${TO_H:0:8}, stk_give.py ${TO_G:0:8})"; exit 0; fi
[ "$LH" = "$FROM_H" ] && [ "$LG" = "$FROM_G" ] || stop "!! [1/5] stk_history.py ${LH:0:8} / stk_give.py ${LG:0:8}, expected ${FROM_H:0:8} / ${FROM_G:0:8} (S1634) - S1634 not installed, or changed since. STOP, nothing installed. Tell Claude."
[ "$(m5 "$SN")" = "$SN_PIN" ] && [ "$(m5 "$AR")" = "$AR_PIN" ] || stop "!! [1/5] stk_numbers.py $(m5 "$SN" | cut -c1-8) / stationery.py $(m5 "$AR" | cut -c1-8), expected ${SN_PIN:0:8} / ${AR_PIN:0:8}. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was"
\cp -p "$AR" "$SN" "$SCR/to/"; \cp -p "$KDIR/stk_history.py" "$KDIR/stk_give.py" "$SCR/to/"; \cp -p "$AR" "$SN" "$HF" "$GF" "$SCR/was/"
for f in "$SCR/to/stk_history.py" "$SCR/to/stk_give.py" "$KDIR/walk_s1635.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/was" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 1 ] || stop "!! [3/5] the control (the live files) fails ${FO:-?} (at least 1 expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the live files (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$HF" "$BH" && [ "$(m5 "$BH")" = "$FROM_H" ] && \cp -p "$GF" "$BG" && [ "$(m5 "$BG")" = "$FROM_G" ]; } || stop "!! [4/5] could not write the backups - nothing placed"
PLACING=1
place "$KDIR/stk_give.py" "$GF" "$TO_G"; place "$KDIR/stk_history.py" "$HF" "$TO_H"
EN=$(cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery, stk_numbers, stk_history as h, stk_give as g; print('loads:', h.VERSION, g.VERSION)" 2>&1 | tail -1)
[ "$EN" = "loads: S1635 S1635" ] || restore "the new files do not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery/books/give); case "$o2" in 302|401|403|405) ;; *) restore "/stationery/books/give answered $o2 after the restart (the door is not there)";; esac
o3=$(hz "$A_PORT" /stationery/history/1); case "$o3" in 302|401|403) ;; *) restore "/stationery/history/1 answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|not set|Traceback|S1633|S1634|S1635" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] stk_give.py ${TO_G:0:8}, stk_history.py ${TO_H:0:8} placed (backups .bak_S1635_*); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the give door $o2, the history door $o3, the log clean"
LK=$(cd "$AD" && "$APY" -W ignore -B -c "
import sys, stk_give as g
xs = g.look(sys.argv[1]); print('; '.join('%s: %d books left, the next to give %s, %d old books counted as used (giving from %s)' % (n, k, f, o, (gf[0] if gf else 'not set yet')) for n, k, f, _t, gf, o in xs) or 'no item given by the book')" "$DBL" 2>&1 | tail -1)
say "[5/5] read only on the live database: $LK"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Giving books is still OFF: turn it on from your Switches card when the old NK book runs out. Undo: bash $KDIR/undo_s1635.sh"
