#!/bin/bash
# install_S1687_WALK_GUARD_TABLES.sh -- S1687 (the parent, S800, 26-Dec-2026; F-2480's test folded into the login walk, D12 G).
#   /root/portal/login_walk.py 2c0d5555 (S1674's) -> TO_PINS: the guard reads every table's highest rowid beside PRAGMA data_version;
#   a confirmed 'writes on open' names the table(s) whose rows moved, or says 'no row added or removed'. The three rows the first runs
#   learned (/finance/lab/statement, /finance/lab/b/changes, /finance/lab/pending) are cleared from login_walk_learned.json (backup
#   kept) so the next 05:45 walk opens them again under the new guard and names the table -- or finds none (F-2480 closes on that).
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1687 green on the new file, red on the live one; S1674's walk still green on the new
#   file, a planted hole red  [4/6] backup, place, read back, compile  [5/6] --probe (the owner's home once)  [6/6] the learned list.
#   No restart (the walk is cron 05:45). Red after [4/6]: put back.  DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1687_WALK_GUARD_TABLES/install_S1687_WALK_GUARD_TABLES.sh --undo
set -u
KIT="S1687_WALK_GUARD_TABLES"; KDIR="$(cd "$(dirname "$0")" && pwd)"
PD="${PD:-/root/portal}"; FIN="${FIN:-/root/finance}"; PY="${PY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
REPO="${REPO:-/root/deploy/repo}"; K1674="${K1674:-$REPO/deploy_kits/S1674_LOGIN_WALK_CALIBRATE}"
G="$PD/login_walk.py"; GFROM=2c0d5555
LRN="$PD/login_walk_learned.json"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1687_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
GTO="$(awk '$2=="to/login_walk.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1687"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && env -u WALK_CONFIG -u WALK_LEARNED -u WALK_OUT -u WALK_DBS -u WALK_PORTAL_DIR -u WALK_FIN_DIR TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 900 "$PY" -W ignore -B "$@" 2>&1); }
put_back() { local ok=0
  if [ "$(m8 "$G")" != "$GFROM" ]; then
    if [ "$(m8 "$G.bak_S1687_$GFROM")" = "$GFROM" ] && swap_in "$G.bak_S1687_$GFROM" "$G.bak_S1687_$GFROM" "$G" && [ "$(m8 "$G")" = "$GFROM" ]; then say "   login_walk.py back: $GFROM"; else say "   !! login_walk.py NOT back: $(m8 "$G")"; ok=1; fi; fi
  if [ -f "$LRN.bak_S1687" ]; then \cp -p "$LRN.bak_S1687" "$LRN" && say "   the learned list back"; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$PD/.login_walk.py.s1687"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  hg="$(m5 "$G")"
  [ "${hg:0:8}" = "$GFROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$hg" = "$GTO" ] || stop "!! --undo: login_walk.py is ${hg:0:8}, neither S1687's nor the one before it - not undoing. Tell Claude."
  [ "$(m8 "$G.bak_S1687_$GFROM")" = "$GFROM" ] || stop "!! --undo: the backup is not $GFROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (login_walk.py back: $GFROM; the learned list back)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$GTO" ] && [ "$(m5 "$KDIR/to/login_walk.py")" = "$GTO" ] || stop "!! [1/6] the kit's file is not as built - nothing installed"
want="$(awk '$2=="walk_s1674.py" || $2=="./walk_s1674.py"{print $1}' "$K1674/SUMS.md5" 2>/dev/null)"
[ -n "$want" ] && [ "$(m5 "$K1674/walk_s1674.py")" = "$want" ] || stop "!! [1/6] $K1674/walk_s1674.py is missing or not as its kit shipped it - nothing installed"
say "   [1/6] kit sums ok (and S1674's walk as shipped)"
[ -x "$PY" ] || stop "!! [2/6] $PY is not there - STOP. Tell Claude."
[ "$(m5 "$G")" = "$GTO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$G")" = "$GFROM" ] || stop "!! [2/6] $G is $(m8 "$G"), not $GFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ -f "$PD/clinic_sso.py" ] && [ -f "$FIN/doctor_core.py" ] || stop "!! [2/6] clinic_sso.py or doctor_core.py is not where the walk needs it - nothing changed. Tell Claude."
say "   [2/6] the ground: login_walk.py $GFROM (S1674's)"
mkdir -p "$SCR/new" && \cp "$KDIR/to/login_walk.py" "$SCR/new/"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$SCR/new/login_walk.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] the new file does not compile here - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; R74="$($WALK_CMD reg)"; WH="$($WALK_CMD hole)"; else
  W="$(py "$KDIR/walk_s1687.py" "$SCR/new/login_walk.py")"
  WC="$(py "$KDIR/walk_s1687.py" "$G")"
  R74="$(py "$K1674/walk_s1674.py" "$SCR/new/login_walk.py" "$PD/clinic_sso.py" "$FIN/doctor_core.py")"
  WH="$(py "$K1674/walk_s1674.py" "$SCR/new/login_walk.py" "$PD/clinic_sso.py" "$FIN/doctor_core.py" --hole)"; fi
allgreen "$W" || { echo "$W" | grep FAIL | head -5 | cut -c1-200; stop "!! [3/6] walk_s1687 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1687 on the live file) did not go red - nothing installed"
allgreen "$R74" || { echo "$R74" | grep FAIL | head -5 | cut -c1-200; stop "!! [3/6] S1674's walk is not all green on the new file - nothing installed. Send a photo to Claude."; }
allgreen "$WH" && stop "!! [3/6] the planted gate hole did not go red - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new file, the live file red; $(echo "$R74" | grep '^RESULT' | tail -1) kept; a planted hole red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/6]" install
\cp -p "$G" "$G.bak_S1687_$GFROM" && chmod 600 "$G.bak_S1687_$GFROM" && [ "$(m8 "$G.bak_S1687_$GFROM")" = "$GFROM" ] || stop "!! [4/6] the backup did not read back - nothing placed"
[ -f "$LRN" ] && { \cp -p "$LRN" "$LRN.bak_S1687" || stop "!! [4/6] the learned list's backup failed - nothing placed"; }
CHANGED=1
swap_in "$KDIR/to/login_walk.py" "$G" "$G" && [ "$(m5 "$G")" = "$GTO" ] || restore "[4/6] login_walk.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$G" "$SCR/c.pyc" >/dev/null || restore "[4/6] login_walk.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: login_walk.py $(m8 "$G") (backup .bak_S1687_$GFROM)"
if [ -n "${WALK_CMD:-}" ]; then PR="PROBE ok 200 /portal (rehearsal)"; else PR="$(cd "$PD" && py "$PD/login_walk.py" --probe)"; fi
echo "$PR" | grep -q '^PROBE ok 200' || restore "[5/6] the probe: $(echo "$PR" | tail -1 | cut -c1-160)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $(echo "$PR" | tail -1 | cut -c1-200)"
if [ -f "$LRN" ]; then
  LC="$(py -c "import json,sys; p=sys.argv[1]; d=json.load(open(p,encoding='utf-8')); n=0
for k in ('/finance/lab/statement','/finance/lab/b/changes','/finance/lab/pending'):
    n+=1 if d.pop(k,None) is not None else 0
json.dump(d,open(p,'w',encoding='utf-8'),indent=1,sort_keys=True); print('LEARNED cleared %d, kept %d' % (n,len(d)))" "$LRN")"
  echo "$LC" | grep -q '^LEARNED cleared' || restore "[6/6] the learned list: $(echo "$LC" | tail -1 | cut -c1-160)"
else LC="LEARNED: no list on the box, nothing to clear"; fi
[ "${FORCE_RED_AT:-}" = "6" ] && restore "[6/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [6/6] $LC (backup $LRN.bak_S1687)"
say "$KIT: INSTALLED (the 05:45 walk re-opens the three lab pages under the per-table guard). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
