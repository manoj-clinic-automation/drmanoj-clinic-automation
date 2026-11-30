#!/bin/bash
# install_S1008_TRACKER_BACKUP.sh -- kit S1008 (the parent, S566, 30-Nov-2026): the weekly audit's AF-46 (HIGH) + AF-45.
#   AF-46: /root/state_backup/clinic_state_backup.py 02485a9e -> TO: the server Follow-up Tracker's data/ (not data/backups/),
#          uploads/ and archive/ join the ENCRYPTED nightly (01:50) as three trees, under their own names, copied with the
#          runner's own lock held.
#   AF-45: /root/state_backup/code_bundle.py b5c955f5 -> TO: the portal's login module clinic_users.py joins the code bundle
#          (clinic_users.json, the password hashes, stays out -- it is in the encrypted leg).
#   [1/6] SUMS   [2/6] both FROMs (or TOs); the tracker's three folders; what would be taken (counts and sizes only); the lock
#   [3/6] walk_s1008 green on the kit's files, red on the live ones (the control)   [4/6] both placed (.bak_S1008_ beside), read back
#   [5/6] the backup's own preflight (every source, the encryption round trip, Drive -- nothing shipped) shows the three trees
#         taken; code_bundle.py build (the local tar only, no Drive) carries clinic_users.py and not the json -- else both back
#   [6/6] done.   DRY=1: every gate and the walk; nothing written.   --undo: both files back.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1008kit && \cp -rp /root/deploy/repo/deploy_kits/S1008_TRACKER_BACKUP /tmp/s1008kit && bash /tmp/s1008kit/install_S1008_TRACKER_BACKUP.sh
set -u
KIT="S1008_TRACKER_BACKUP"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/}"; SB="${SB:-${ROOT%/}/root/state_backup}"; FTR="${FTR:-${ROOT%/}/root/followup_tracker}"
APY="${APY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
CSB="clinic_state_backup.py"; CB="code_bundle.py"
CSB_FROM="02485a9ea185a03d352840c860186d33"; CB_FROM="b5c955f5ca8bf74d00bf4c41c51abfb2"
WALK_OK="WALK 22/22"; REPO_KIT="/root/deploy/repo/deploy_kits/$KIT"
SCR="$(mktemp -d /tmp/s1008_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
m8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { release_lock; rm -rf "${SCR:?}" "$SB/.$CSB.s1008" "$SB/.$CB.s1008"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
pya() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$APY" -W ignore -B "$@" 2>&1); }
CSB_TO="$(to_of "$CSB")"; CB_TO="$(to_of "$CB")"
CSB_BAK="$SB/$CSB.bak_S1008_${CSB_FROM:0:8}"; CB_BAK="$SB/$CB.bak_S1008_${CB_FROM:0:8}"
put_back() { # $1 file name, $2 backup, $3 FROM
  [ -f "$2" ] || return 0
  [ "$(m5 "$2")" = "$3" ] || { say "   !! the backup $2 is not the old $1 -- $1 left as it is ($(m8 "$SB/$1")). Tell Claude."; return 0; }
  \cp -p "$2" "$SB/$1"; [ "$(m5 "$SB/$1")" = "$3" ] || say "   !! $1 did NOT go back (it reads $(m8 "$SB/$1")) -- copy $2 over $SB/$1 by hand"; }
restore() { say "!! RED ($1) - putting back"
  if [ "$CHANGED" = 1 ]; then put_back "$CSB" "$CSB_BAK" "$CSB_FROM"; put_back "$CB" "$CB_BAK" "$CB_FROM"; fi
  say "   restored: $CSB $(m8 "$SB/$CSB") (expected ${CSB_FROM:0:8}) . $CB $(m8 "$SB/$CB") (expected ${CB_FROM:0:8}); tonight's backups run as before. Tell Claude."
  release_lock; exit 1; }
place() { # $1 file name, $2 FROM, $3 TO, $4 backup
  local live="$SB/$1" l; l="$(m5 "$live")"
  [ "$l" = "$3" ] && return 0
  { \cp -p "$live" "$4" && [ "$(m5 "$4")" = "$2" ]; } || restore "could not keep a backup of $1"
  chmod 600 "$4"
  { cat "$KDIR/$1" > "$SB/.$1.s1008" && chmod --reference="$live" "$SB/.$1.s1008" && chown --reference="$live" "$SB/.$1.s1008" && [ "$(m5 "$SB/.$1.s1008")" = "$3" ]; } || restore "could not stage $1"
  CHANGED=1; mv -f "$SB/.$1.s1008" "$live" || restore "the rename of $1"
  [ "$(m5 "$live")" = "$3" ] || restore "$1 read back $(m8 "$live"), not the TO pin ${3:0:8}"; }
if [ "${1:-}" = "--undo" ]; then
  HM="$(TZ=Asia/Kolkata date +%H%M)"
  if [ "${S1008_ANYTIME:-0}" != 1 ] && [ "$HM" -ge 0130 ] && [ "$HM" -lt 0230 ]; then
    stop "!! --undo: the nightly backups run 01:30-02:30 IST -- an undo now could be overwritten by the night's own state file. Run it after 02:30."
  fi
  for p in "$CSB:$CSB_TO:$CSB_BAK" "$CB:$CB_TO:$CB_BAK"; do
    IFS=: read -r fn to bk <<< "$p"
    [ -f "$bk" ] || continue
    l="$(m5 "$SB/$fn")"; { [ "$l" = "$to" ] || [ "$l" = "$(m5 "$bk")" ]; } || stop "!! --undo: $SB/$fn is ${l:0:8}, not this kit's (a later kit on top?) - nothing undone"
  done
  mkdir "$LOCK" 2>/dev/null || stop "!! --undo: another build holds $LOCK - try again in five minutes"; TOOK_LOCK=1; echo "$KIT undo" > "$LOCK/owner"
  CHANGED=1; put_back "$CSB" "$CSB_BAK" "$CSB_FROM"; put_back "$CB" "$CB_BAK" "$CB_FROM"
  ST="state not touched"
  if [ "$(m5 "$SB/$CSB")" = "$CSB_FROM" ]; then
    ST="$(S1008_CONF="${S1008_CONF:-}" pya "$KDIR/undo_state_s1008.py" "$KDIR/$CSB" | tail -1)"
    case "$ST" in "STATE none"|"STATE unchanged"|"STATE cleaned"*) ;; *) say "   !! the backup's state file: $ST -- tonight's backup may refuse (FATAL 41). Tell Claude.";; esac
  fi
  release_lock
  if [ "$(m5 "$SB/$CSB")" = "$CSB_FROM" ] && [ "$(m5 "$SB/$CB")" = "$CB_FROM" ]; then say "$KIT: UNDONE ($CSB $(m8 "$SB/$CSB") . $CB $(m8 "$SB/$CB") . $ST)"; exit 0; fi
  say "$KIT: PARTLY UNDONE ($CSB $(m8 "$SB/$CSB") . $CB $(m8 "$SB/$CB") . $ST) -- tell Claude."; exit 1
fi
cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt | tr -d '\r')" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$CSB_TO" ] && [ -n "$CB_TO" ] && [ "$(m5 "$KDIR/$CSB")" = "$CSB_TO" ] && [ "$(m5 "$KDIR/$CB")" = "$CB_TO" ] || stop "!! [1/6] the kit's files are not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$APY" ] || stop "!! [2/6] $APY is not there - STOP. Tell Claude."
[ -f "$SB/$CSB" ] && [ -f "$SB/$CB" ] || stop "!! [2/6] $SB/$CSB or $SB/$CB missing - STOP. Tell Claude."
a="$(m5 "$SB/$CSB")"; b="$(m5 "$SB/$CB")"
if [ "$a" = "$CSB_TO" ] && [ "$b" = "$CB_TO" ]; then say "-- $KIT is already installed ($CSB ${a:0:8} . $CB ${b:0:8}). Nothing done."; exit 0; fi
{ [ "$a" = "$CSB_FROM" ] || [ "$a" = "$CSB_TO" ]; } || stop "!! [2/6] $CSB is ${a:0:8}, not ${CSB_FROM:0:8} - it changed after this kit was built: STOP, nothing installed. Tell Claude."
{ [ "$b" = "$CB_FROM" ] || [ "$b" = "$CB_TO" ]; } || stop "!! [2/6] $CB is ${b:0:8}, not ${CB_FROM:0:8} - it changed after this kit was built: STOP, nothing installed. Tell Claude."
for d in data uploads archive; do
  [ -d "$FTR/$d" ] || stop "!! [2/6] $FTR/$d is not on the box - a tree that is not there would read as missing every night: STOP, nothing installed. Tell Claude."
done
UP="${ROOT%/}/root/portal/clinic_users.py"
[ -f "$UP" ] || stop "!! [2/6] $UP is not on the box - STOP, nothing installed. Tell Claude."
NS="$(pya -c 'import re,sys
t=open(sys.argv[1],encoding="utf-8",errors="ignore").read()
a=re.findall(r"(?im)^[ \t]*[A-Za-z_]*(?:password|passwd|pwd|secret|token|api_?key|pin)[A-Za-z_]*[ \t]*=[ \t]*[rbuRBU]?[\x27\x22][^\x27\x22\n]+[\x27\x22]",t)
h=re.findall(r"[\x27\x22][0-9a-fA-F]{32,}[\x27\x22]",t)
print("%d %d" % (len(a),len(h)))' "$UP")"
[ "$NS" = "0 0" ] || stop "!! [2/6] clinic_users.py holds secret-shaped literal(s) (assignments, hex) = $NS - it would go into the UNENCRYPTED code bundle: STOP, nothing installed. Tell Claude."
pya -m py_compile "$KDIR/$CSB" >/dev/null 2>&1 && pya -m py_compile "$KDIR/$CB" >/dev/null 2>&1 || stop "!! [2/6] a kit file does not compile under $APY - nothing installed"
M="$(pya "$KDIR/measure_s1008.py" "$KDIR/$CSB" "$FTR")"; ML="$(echo "$M" | tail -1)"
case "$ML" in "MEASURE files="*) ;; *) stop "!! [2/6] the measure did not finish: $ML - nothing installed";; esac
echo "$M" | grep '^tree ' | sed 's/^/        /'
case "$ML" in *"files=-1"*) stop "!! [2/6] a tracker tree is absent - nothing installed";; *" over=0") ;; *) stop "!! [2/6] a tracker file is over the backup's 64 MB guard: $ML - nothing installed. Tell Claude.";; esac
if [ "${DRY:-0}" = 1 ]; then say "   [2/6] DRY RUN: $CSB ${a:0:8} . $CB ${b:0:8}; compile; the three trees there; no lock"
elif mkdir "$LOCK" 2>/dev/null; then echo "$KIT $$" > "$LOCK/owner"; TOOK_LOCK=1; say "   [2/6] $CSB ${a:0:8} . $CB ${b:0:8}; compile; the three trees there; the build lock taken"
else stop "!! [2/6] another build holds $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - try again in five minutes"; fi
\cp -p "$SB/$CSB" "$SCR/live_csb.py"; \cp -p "$SB/$CB" "$SCR/live_cb.py"
W="$(pya "$KDIR/walk_s1008.py" "$KDIR/$CSB" "$KDIR/$CB" "$KDIR/from/$CSB" "$KDIR/from/$CB" "$SCR/w" | tail -1)"
[ "$W" = "$WALK_OK" ] || { pya "$KDIR/walk_s1008.py" "$KDIR/$CSB" "$KDIR/$CB" "$KDIR/from/$CSB" "$KDIR/from/$CB" "$SCR/w2" | grep FAIL | head -5; stop "!! [3/6] walk_s1008: $W - nothing installed"; }
Wc="$(pya "$KDIR/walk_s1008.py" "$SCR/live_csb.py" "$SCR/live_cb.py" "$KDIR/from/$CSB" "$KDIR/from/$CB" "$SCR/wc" | tail -1)"
case "$Wc" in "WALK RED"*) ;; *) { [ "$a" = "$CSB_TO" ] && [ "$b" = "$CB_TO" ]; } || stop "!! [3/6] the control (the live files in the kit's place) did not go red ($Wc) - nothing installed";; esac
say "   [3/6] walk $W (control: the live files -> $Wc)"
[ "${DRY:-0}" = 1 ] && { say "-- DRY RUN: every gate and the walk green; nothing live changed"; exit 0; }
place "$CSB" "$CSB_FROM" "$CSB_TO" "$CSB_BAK"
place "$CB" "$CB_FROM" "$CB_TO" "$CB_BAK"
say "   [4/6] placed $CSB ${CSB_FROM:0:8} -> $(m8 "$SB/$CSB") . $CB ${CB_FROM:0:8} -> $(m8 "$SB/$CB") (backups .bak_S1008_ beside)"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
if [ -n "${PF_FAKE:-}" ]; then pya "$PF_FAKE" > "$SCR/pre.txt"; PF=$?
else (cd "$SB" && pya "$SB/$CSB" preflight) > "$SCR/pre.txt"; PF=$?; fi
grep -E "tree: followup_tracker|would include|round trip|PREFLIGHT OK|FATAL" "$SCR/pre.txt" | sed 's/^\[[^]]*\] /        /' | head -8
[ "$PF" = 0 ] && grep -q "PREFLIGHT OK" "$SCR/pre.txt" || restore "[5/6] the backup's preflight did not pass (exit $PF)"
for d in data uploads archive; do grep -q "tree: followup_tracker/$d " "$SCR/pre.txt" || restore "[5/6] the preflight does not show followup_tracker/$d taken"; done
grep -qE "source not present: $FTR/(data|uploads|archive)\$" "$SCR/pre.txt" && restore "[5/6] the preflight says a tracker tree is not present"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
(cd "$SB" && ROOT="$ROOT" pya "$SB/$CB" build) > "$SCR/build.txt" 2>&1; B="$(tail -3 "$SCR/build.txt")"
echo "$B" | grep -q 'SUMMARY files=' || restore "[5/6] code_bundle.py build did not finish: $B"
TAR="$SB/code_nightly.tar.gz"; [ -f "$TAR" ] || restore "[5/6] no local bundle at $TAR after the build"
MAN="$(tar -xzOf "$TAR" MANIFEST.md5 2>/dev/null)"
UL="$(echo "$MAN" | awk '$2=="root/portal/clinic_users.py"{print $1}')"
[ -n "$UL" ] || { grep -E 'EXCLUDED' "$SCR/build.txt" | sed 's/^/        build said: /'; restore "[5/6] the built bundle's MANIFEST does not list root/portal/clinic_users.py"; }
echo "$MAN" | grep -q 'clinic_users\.json' && restore "[5/6] the built bundle carries clinic_users.json"
[ "$UL" = "$(m5 "${ROOT%/}/root/portal/clinic_users.py")" ] || restore "[5/6] the bundle's clinic_users.py is not the live file"
release_lock
say "   [5/6] preflight OK with the three tracker trees; the local code bundle rebuilt: clinic_users.py ${UL:0:8} in, the json out"
say "   [6/6] from tonight (01:35 the code bundle, 01:50 the encrypted state) both legs carry them. Undo: bash $REPO_KIT/install_$KIT.sh --undo"
say "$KIT: INSTALLED."
exit 0
