#!/bin/bash
# =============================================================================
#  install_S1270_DUE_DOOR.sh · kit S1270 (13-Dec-2026, Scan App session 689) · his pick 'Due list for console' 16:4x IST,
#   answering the parent's K3 ask (messages/parent_S682_K3_scanapp). ONE NEW FILE: /root/assetapp/due_door.py -- the Scan App's
#   due items (licences . renewals . R&M upkeep . Sukhveer's jobs) as JSON, read the S1079 way (loaded by path, assets.db
#   mode=ro). No existing file changes; nothing imports it; the scan app is NOT restarted; the database is never written.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1270kit && \cp -rp /root/deploy/repo/deploy_kits/S1270_DUE_DOOR /tmp/s1270kit && bash /tmp/s1270kit/install_S1270_DUE_DOOR.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1270_DUE_DOOR"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; FPY="${FPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
NEWF=("assetapp/due_door.py")
READS=("assetapp/renewals_one.py a5bc512f" "assetapp/licences.py e56b8f85" "assetapp/staff_jobs.py 62747d09")
WALK_N="${WALK_N:-25}"; CTL_N="${CTL_N:-25}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1270_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; PLACED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1270"; }
on_exit() { for n in "${NEWF[@]}"; do rm -f "$(stg "$n")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { local P="$1"; shift; (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$P" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - taking it out"
  for n in "${NEWF[@]}"; do [ -f "$ROOT/$n" ] && mv -f "$ROOT/$n" "$ROOT/$n.off_S1270_$STAMP"; done
  for n in "${NEWF[@]}"; do say "   $n $([ -f "$ROOT/$n" ] && echo 'STILL THERE' || echo 'taken out')"; done
  say "   Nothing else was changed and nothing was restarted. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi
  if [ "$PLACED" = 1 ]; then say "!! interrupted after placing - due_door.py IS in place; run the line again (it says ALREADY INSTALLED) or undo"; else say "!! interrupted - nothing placed"; fi
  release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for n in "${NEWF[@]}"; do to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/5] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - the door is in place."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for n in "${NEWF[@]}"; do [ -e "$ROOT/$n" ] && stop "!! [2/5] $ROOT/$n is already there and is not this kit's - STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(p8 "$ROOT/$n")" = "$p" ] || stop "!! [2/5] $ROOT/$n is $(p8 "$ROOT/$n"), not $p - STOP, nothing installed. Tell Claude."; done
[ -f "$ADB" ] || stop "!! [2/5] the asset database $ADB is not there - nothing installed"
PYS="$APY"; [ -x "$FPY" ] && PYS="$APY $FPY"
for P in $PYS; do for n in "${NEWF[@]}"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$P" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/5] $(basename "$n") does not compile on $P - nothing installed"; done; done
say "[2/5] due_door.py is new here; renewals_one / licences / staff_jobs at their pins; it compiles on: $PYS"
W1=$(py "$APY" "$KDIR/walk_s1270.py" --live "$ROOT/assetapp" --files "$KDIR" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/5] the walk: $W1 - nothing installed"
W2=$(py "$APY" "$KDIR/walk_s1270.py" --live "$ROOT/assetapp" --files "$KDIR" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/5] the walk a second time: $W2 - nothing installed"
WF="-"; if [ -x "$FPY" ] && [ "$FPY" != "$APY" ]; then WF=$(py "$FPY" "$KDIR/walk_s1270.py" --live "$ROOT/assetapp" --files "$KDIR" | tail -1)
  [ "$WF" = "$W1" ] || stop "!! [3/5] the walk on $FPY: $WF - nothing installed"; fi
mkdir -p "$SCR/empty" "$SCR/root/assetapp" || stop "!! [3/5] could not lay out the walk - nothing installed"
W0=$(py "$APY" "$KDIR/walk_s1270.py" --live "$ROOT/assetapp" --files "$SCR/empty" --expect-red | tail -1)
[ "$W0" = "CONTROL: $CTL_N went red as they must" ] || stop "!! [3/5] the control (the box as it is, no door): $W0 - nothing installed"
for f in "$ROOT"/assetapp/*.py; do case "$f" in *.bak*) ;; *) \cp -p "$f" "$SCR/root/assetapp/";; esac; done
\cp -p "$(kf assetapp/due_door.py)" "$SCR/root/assetapp/due_door.py" || stop "!! [3/5] could not lay out the live shape - nothing installed"
LIVE=""
for P in $PYS; do L=$(py "$P" "$SCR/root/assetapp/due_door.py" --db "$ADB" | tail -1)
  case "$L" in *"sources 4 of 4"*) ;; *) stop "!! [3/5] the live shape on $P: $L - nothing installed";; esac; LIVE="$L"; done
say "[3/5] the walk on the box's own files: $W1, twice; on the console's python: $WF; the control: $W0"
say "      the live shape (the live database, read only): ${LIVE#DUE DOOR S1270: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
REF="$ROOT/assetapp/renewals_one.py"
for n in "${NEWF[@]}"; do S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$REF" "$S" 2>/dev/null; chown --reference="$REF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/5] could not stage $n - nothing placed"; done
PLACING=1
for n in "${NEWF[@]}"; do mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
PLACING=0; PLACED=1
say "[4/5] due_door.py placed and read back ($(p8 "$ROOT/assetapp/due_door.py")); nothing restarted"
[ "${REHEARSE_RED_AT:-}" = 5 ] && { PLACING=1; restore "rehearsal: a forced red at [5/5]"; }
for P in $PYS; do L=$(py "$P" "$ROOT/assetapp/due_door.py" --db "$ADB" | tail -1)
  case "$L" in *"sources 4 of 4"*) ;; *) PLACING=1; restore "the placed door on $P: $L";; esac; done
[ -z "$(ls "$ROOT/assetapp" | grep -E '^__pycache__$|due_door.*\.pyc$')" ] || say "   (note: a __pycache__ is in $ROOT/assetapp -- not this kit's; left as it was)"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The placed door answers: ${L#DUE DOOR S1270: }"
say "      Undo: bash $KDIR/undo_s1270.sh"
