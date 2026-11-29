#!/bin/bash
# install_S989_DOCTOR_AFTER_OUTAGE.sh -- S989 (the parent, S551, 29-Nov-2026; his "proceed" 08:42 IST, after the morning's outages).
#   /root/deploy/cert_doctor.py   a381fd36 -> TO : reads LiteSpeed's own spelling 'virtualHost x {' (it saw NO site since S983), says a
#                                                 site with no certificate, calls an empty site list a fault.
#   /root/deploy/clinic_doctor.py 10ca7a9f -> TO : section 3a -- the web server's own certificate feature (autoSSL): told by --check,
#                                                 written back to off by every other run (dated backup), nothing restarted for it;
#                                                 after a web server restart it looks again for up to 60 s.
#   [1/5] kit sums  [2/5] the FROMs  [3/5] walk_s989 green on the TO and red on the FROM; S578's and S983's walks green on the TO
#   (made-up servers in temp folders -- never the box's own LiteSpeed file)  [4/5] backup, swap, read back  [5/5] a read-only look by
#   both new files on the real box.  No service is restarted.  DRY=1: [1]-[3].  --undo: both files back.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s989kit && \cp -rp /root/deploy/repo/deploy_kits/S989_DOCTOR_AFTER_OUTAGE /tmp/s989kit && bash /tmp/s989kit/install_S989_DOCTOR_AFTER_OUTAGE.sh
set -u
KIT="S989_DOCTOR_AFTER_OUTAGE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; DD="${DD:-$ROOT/deploy}"; WA="${WA:-$ROOT/wa}"; PY="${PY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
A="$DD/cert_doctor.py"; A_FROM="a381fd364953d847498a1e1b2442caba"; A_TO="$(awk '$2=="to/cert_doctor.py"{print $1}' "$KDIR/TO_PINS.md5")"
B="$DD/clinic_doctor.py"; B_FROM="10ca7a9f6c2bbff2fd1c1c1ad159d753"; B_TO="$(awk '$2=="to/clinic_doctor.py"{print $1}' "$KDIR/TO_PINS.md5")"
ABAK="$A.bak_S989_${A_FROM:0:8}"; BBAK="$B.bak_S989_${B_FROM:0:8}"
SCR="$(mktemp -d /tmp/s989_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s989"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
back1() { [ "$(m5 "$1")" = "$2" ] && return 0
  if [ "$(m5 "$3")" = "$2" ] && swap_in "$1" "$3" && [ "$(m5 "$1")" = "$2" ]; then say "   $(basename "$1") back: ${2:0:8}"; return 0; fi
  say "   !! $(basename "$1") NOT back: $(m8 "$1") (backup $(m8 "$3"))"; return 1; }
put_back() { local r=0; back1 "$A" "$A_FROM" "$ABAK" || r=1; back1 "$B" "$B_FROM" "$BBAK" || r=1; [ "$r" = 0 ] && CHANGED=0; return $r; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; release; say "   Send a photo of this screen to Claude."; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$DD/.cert_doctor.py.s989" "$DD/.clinic_doctor.py.s989"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 timeout "${PY_TIMEOUT:-600}" "$PY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  ha="$(m5 "$A")"; hb="$(m5 "$B")"
  [ "$ha" = "$A_FROM" ] && [ "$hb" = "$B_FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  { [ "$ha" = "$A_TO" ] || [ "$ha" = "$A_FROM" ]; } && { [ "$hb" = "$B_TO" ] || [ "$hb" = "$B_FROM" ]; } \
    || stop "!! --undo: cert_doctor ${ha:0:8} / clinic_doctor ${hb:0:8} are not S989's (a later kit?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  release; say "$KIT: UNDONE (both doctors as S983 left them; the web server's setting is NOT changed by the undo)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$A_TO" ] && [ "$(m5 "$KDIR/to/cert_doctor.py")" = "$A_TO" ] && [ -n "$B_TO" ] && [ "$(m5 "$KDIR/to/clinic_doctor.py")" = "$B_TO" ] \
  || stop "!! [1/5] the kit's TO files are not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$PY" ] || stop "!! [2/5] $PY is not there - STOP. Tell Claude."
[ "$(m5 "$A")" = "$A_TO" ] && [ "$(m5 "$B")" = "$B_TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m5 "$A")" = "$A_FROM" ] || stop "!! [2/5] $A is $(m8 "$A"), not ${A_FROM:0:8} (S983) - STOP. Tell Claude."
[ "$(m5 "$B")" = "$B_FROM" ] || stop "!! [2/5] $B is $(m8 "$B"), not ${B_FROM:0:8} (S983) - STOP. Tell Claude."
[ -f "$WA/cert_land.py" ] || stop "!! [2/5] $WA/cert_land.py is missing - STOP. Tell Claude."
say "   [2/5] the ground: cert_doctor ${A_FROM:0:8} . clinic_doctor ${B_FROM:0:8}"
if [ -n "${WALK_CMD:-}" ]; then W1="$($WALK_CMD new)"; W0="$($WALK_CMD old)"; W2="$($WALK_CMD s578)"; W3="$($WALK_CMD s983)"; else
  W1="$(py "$KDIR/walk_s989.py" "$KDIR/to/clinic_doctor.py" "$KDIR/to/cert_doctor.py" "$WA/cert_land.py")"
  W0="$(py "$KDIR/walk_s989.py" "$KDIR/from/clinic_doctor.py" "$KDIR/from/cert_doctor.py" "$WA/cert_land.py")"
  W2="$(py "$KDIR/walk_s578.py" "$KDIR/to/clinic_doctor.py")"
  W3="$(py "$KDIR/walk_s983.py" "$KDIR/to/cert_doctor.py" "$WA/cert_land.py" "$KDIR/to/clinic_doctor.py")"; fi
echo "$W1" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W1" | grep "^RED" | head -6; stop "!! [3/5] walk_s989 is not green on the new files - nothing installed. Send a photo to Claude."; }
echo "$W0" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/5] the control (walk_s989 on the live files) did not go red - nothing installed"
echo "$W2" | tail -1 | grep -q "55 of 55 green" || { echo "$W2" | grep "^RED" | head -4; stop "!! [3/5] S578's walk is not green on the new clinic_doctor - nothing installed. Send a photo to Claude."; }
echo "$W3" | tail -1 | grep -q "^WALK OK" || { echo "$W3" | grep "FAIL" | head -4; stop "!! [3/5] S983's walk is not green on the new files - nothing installed. Send a photo to Claude."; }
say "   [3/5] $(echo "$W1" | tail -1); control red ($(echo "$W0" | tail -1 | sed 's/^WALK S989: //')); $(echo "$W2" | tail -1); S983 $(echo "$W3" | tail -1)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$A" "$ABAK" && chmod 600 "$ABAK" && [ "$(m5 "$ABAK")" = "$A_FROM" ] && \cp -p "$B" "$BBAK" && chmod 600 "$BBAK" && [ "$(m5 "$BBAK")" = "$B_FROM" ] \
  || stop "!! [4/5] a backup did not read back - nothing placed"
CHANGED=1
swap_in "$A" "$KDIR/to/cert_doctor.py" && [ "$(m5 "$A")" = "$A_TO" ] || restore "[4/5] cert_doctor.py did not read back"
swap_in "$B" "$KDIR/to/clinic_doctor.py" && [ "$(m5 "$B")" = "$B_TO" ] || restore "[4/5] clinic_doctor.py did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: cert_doctor $(m8 "$A") . clinic_doctor $(m8 "$B")"
if [ -n "${LOOK_CMD:-}" ]; then L="$($LOOK_CMD)"; else L="$(cd /tmp && timeout 120 "$PY" -B "$A" 2>&1)"; fi
n=$(echo "$L" | grep -cE "^   (OK|DUE|EXPIRED|\?\?|!!|--) ")
echo "$L" | grep -q "no site could be read" && restore "[5/5] the certificate look on this box still reads no site"
[ "$n" -ge 3 ] || restore "[5/5] the certificate look on this box listed $n sites"
echo "$L" | grep -q "the job itself failed" && restore "[5/5] the certificate look failed on this box"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
say "   [5/5] the certificate look on this box (read only): $n sites"; echo "$L" | grep -E "^   (OK|DUE|EXPIRED|\?\?|!!|--) " | cut -c1-80
FINISHED=1; CHANGED=0; release
say "$KIT: INSTALLED. Run clinic-doctor once to see section 4 filled. Undo: bash $KDIR/install_S989_DOCTOR_AFTER_OUTAGE.sh --undo"
