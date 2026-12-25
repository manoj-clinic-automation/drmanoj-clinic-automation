#!/bin/bash
# =============================================================================
#  install_S1634_NK_RECEIPT_ISSUE.sh · kit S1634 (25-Dec-2026, Scan App session 778) · his 'Ok final build' 22:26: the NK receipt book
#   given book by book from Stationery diya (switch stationery.give_books, OFF), and the history panel in simple English for all.
#   NEW /root/assetapp/stk_give.py ; /root/assetapp/stk_numbers.py 8bae7a3b -> TO_SN ; /root/assetapp/stk_history.py c4d58065 -> TO_H.
#   stationery.py stays 7cc31178. Table stk_book_issue (made at mount).  (DRY=1 before bash: NOTHING written.)
# =============================================================================
set -u
KIT="S1634_NK_RECEIPT_ISSUE"
AR_PIN="7cc31178ae83075304356202f89def15"; FROM_SN="8bae7a3b314ca54551a7ef68338e8f35"; FROM_H="c4d58065356225f7c05c3d5359493726"
TO_SN="197bdc0a46069ce3d0b20b7d3b11ed00"; TO_H="bec4501c4fc9670ecfce03c0a9a26ccf"; TO_G="0e7855360aaf88e6cf89f0d55460a032"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; AR="$AD/stationery.py"; SN="$AD/stk_numbers.py"; HF="$AD/stk_history.py"; GF="$AD/stk_give.py"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1634_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BS="$SN.bak_S1634_${FROM_SN:0:8}"; BH="$HF.bak_S1634_${FROM_H:0:8}"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD/.stk_numbers.py.s1634" "$AD/.stk_history.py.s1634" "$AD/.stk_give.py.s1634"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1634.py" --live "$AD" --files "$1"; }
DBL="${ASSETS_DB_LIVE:-$AD/assets.db}"
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BS" ] && \cp -p "$BS" "$SN"; [ -f "$BH" ] && \cp -p "$BH" "$HF"; rm -f "$GF"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stk_numbers.py $(m5 "$SN" | cut -c1-8) (expected ${FROM_SN:0:8}); stk_history.py $(m5 "$HF" | cut -c1-8) (expected ${FROM_H:0:8}); stk_give.py $( [ -e "$GF" ] && echo still there || echo gone ); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" pin="$3" stg; stg="$AD/.$(basename "$dst").s1634"
  { cat "$src" > "$stg" && chmod --reference="$AR" "$stg" 2>/dev/null; chown --reference="$AR" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$pin" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$pin" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stk_numbers.py")" = "$TO_SN" ] && [ "$(m5 "$KDIR/stk_history.py")" = "$TO_H" ] && [ "$(m5 "$KDIR/stk_give.py")" = "$TO_G" ] || { say "!! [1/5] the kit's files are not at their pins - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LS=$(m5 "$SN"); LH=$(m5 "$HF"); LG=$(m5 "$GF")
if [ "$LS" = "$TO_SN" ] && [ "$LH" = "$TO_H" ] && [ "$LG" = "$TO_G" ]; then say "$KIT: ALREADY INSTALLED (stk_numbers.py ${TO_SN:0:8}, stk_history.py ${TO_H:0:8}, stk_give.py ${TO_G:0:8})"; exit 0; fi
[ "$LS" = "$FROM_SN" ] && [ "$LH" = "$FROM_H" ] || stop "!! [1/5] stk_numbers.py ${LS:0:8} / stk_history.py ${LH:0:8}, expected ${FROM_SN:0:8} / ${FROM_H:0:8} (S1633) - S1633 not installed, or changed since. STOP, nothing installed. Tell Claude."
[ -e "$GF" ] && stop "!! [1/5] $GF is already there (${LG:0:8}) but not this kit's. STOP, nothing installed. Tell Claude."
[ "$(m5 "$AR")" = "$AR_PIN" ] || stop "!! [1/5] $AR is $(m5 "$AR" | cut -c1-8), expected ${AR_PIN:0:8}. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was"
\cp -p "$AR" "$SCR/to/stationery.py"; \cp -p "$KDIR/stk_numbers.py" "$KDIR/stk_history.py" "$KDIR/stk_give.py" "$SCR/to/"
\cp -p "$AR" "$SCR/was/stationery.py"; \cp -p "$SN" "$HF" "$SCR/was/"
for f in "$SCR/to/stk_numbers.py" "$SCR/to/stk_history.py" "$SCR/to/stk_give.py" "$KDIR/walk_s1634.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/was" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 1 ] || stop "!! [3/5] the control (the live files) fails ${FO:-?} (at least 1 expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the live files (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$SN" "$BS" && [ "$(m5 "$BS")" = "$FROM_SN" ] && \cp -p "$HF" "$BH" && [ "$(m5 "$BH")" = "$FROM_H" ]; } || stop "!! [4/5] could not write the backups - nothing placed"
PLACING=1
place "$KDIR/stk_give.py" "$GF" "$TO_G"; place "$KDIR/stk_history.py" "$HF" "$TO_H"; place "$KDIR/stk_numbers.py" "$SN" "$TO_SN"
EN=$(cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery, stk_numbers, stk_history as h, stk_give as g; print('loads:', h.VERSION, g.VERSION)" 2>&1 | tail -1)
[ "$EN" = "loads: S1634 S1634" ] || restore "the new files do not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery/books/give); case "$o2" in 302|401|403|405) ;; *) restore "/stationery/books/give answered $o2 after the restart (the door is not there)";; esac
o3=$(hz "$A_PORT" /stationery/history/1); case "$o3" in 302|401|403) ;; *) restore "/stationery/history/1 answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1633|S1634" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] stk_give.py ${TO_G:0:8}, stk_history.py ${TO_H:0:8}, stk_numbers.py ${TO_SN:0:8} placed (backups .bak_S1634_*); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the give door $o2, the history door $o3, the log clean"
LK=$(cd "$AD" && "$APY" -W ignore -B -c "
import sys, stk_give as g
xs = g.look(sys.argv[1]); print('; '.join('%s: %d books printed, the first to give %s' % (n, k, f) for n, k, f, _t in xs) or 'no item given by the book')" "$DBL" 2>&1 | tail -1)
say "[5/5] read only on the live database: $LK"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). It is OFF: turn on 'Stationery: give NK receipt books one by one' on your Switches card when the old NK book runs out. Undo: bash $KDIR/undo_s1634.sh"
