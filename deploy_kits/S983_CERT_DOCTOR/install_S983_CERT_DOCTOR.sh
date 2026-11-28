#!/bin/bash
# =============================================================================
#  install_S983_CERT_DOCTOR.sh . kit S983 (28-Nov-2026, session S548, the parent) . D1111, D1118, F-1761
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s983kit && \cp -rp /root/deploy/repo/deploy_kits/S983_CERT_DOCTOR /tmp/s983kit && bash /tmp/s983kit/install_S983_CERT_DOCTOR.sh
#  DRY=1 before bash: everything up to the LOOK; nothing placed.
#  Undo:  bash /tmp/s983kit/install_S983_CERT_DOCTOR.sh --undo
#
#  Places NEW /root/deploy/cert_doctor.py (hourly at :41, cron # S983_CERT_DOCTOR); /root/deploy/clinic_doctor.py 32c4a916 ->
#  section 4 "The certificates"; /root/wa/cert_watch.py d10be1a0 -> family.dr-manoj.in watched (only when the web server
#  hosts it); one health leg "certificate doctor" in /root/finance/freshness_legs.json (47 -> 48). No service is restarted
#  by this installer; the first hourly run may restart the web server only if a site serves 12 days or fewer at night.
# =============================================================================
set -u
KIT="S983_CERT_DOCTOR"
KDIR="$(cd "$(dirname "$0")" && pwd)"
PY="${PY:-/usr/bin/python3}"                      # the doctor's own python (stdlib only)
VPY="${VPY:-/root/wa/venv/bin/python3}"           # cert_watch's python
DOC="${DOC:-/root/deploy/clinic_doctor.py}"
CDR="${CDR:-/root/deploy/cert_doctor.py}"
CW="${CW:-/root/wa/cert_watch.py}"
CL="${CL:-/root/wa/cert_land.py}"
LEGS="${LEGS:-/root/finance/freshness_legs.json}"
FRESH="${FRESH:-/root/finance/freshness.py}"
HTTPD="${HTTPD:-/usr/local/lsws/conf/httpd_config.conf}"
STATE="${STATE:-/root/deploy/cert_doctor_state.json}"
BIN="${BIN:-/usr/local/bin/clinic-doctor}"
CRONBAK="${CRONBAK:-/root/crontab.bak_S983}"
DOC_FROM="32c4a916861d48676e09e7f9723cc326"
CW_FROM="d10be1a08cdbd5d03c3c12b2549ac3e2"
LEGS_FROM="fd6b543a29b668460b7ea47d4def7b98"
CL_PIN="0d7c69423763afff08fa6bca0da32ce3"       # S974's cert_land.py, read and used, never changed
CRONTAG="# S983_CERT_DOCTOR"
CRONLINE="41 * * * * $PY -B $CDR --auto >> /root/deploy/cert_doctor.cron.log 2>&1 $CRONTAG"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; HAVE_LOCK=0
release() { [ "$HAVE_LOCK" = 1 ] && rm -rf "$LOCK"; HAVE_LOCK=0; rm -rf "$KDIR/_w"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap release EXIT
stop() { echo "!! STOPPED: $1"; echo "   ${2:-Nothing was changed.} Send a photo of this screen to Claude."; exit 1; }
md5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }

echo "== $KIT =="
cd "$KDIR" || stop "kit folder not found"
md5sum -c SUMS.md5 --quiet >/dev/null 2>&1 || stop "the kit's files do not match SUMS.md5"
[ "$(awk 'NR==1{print $3}' KIT_ID.txt)" = "$KIT" ] || stop "KIT_ID.txt names another kit"
DOC_TO="$(md5 "$KDIR/clinic_doctor.py")"; CW_TO="$(md5 "$KDIR/cert_watch.py")"
LEGS_TO="$(md5 "$KDIR/freshness_legs.json")"; CDR_TO="$(md5 "$KDIR/cert_doctor.py")"

if [ "${1:-}" = "--undo" ]; then
  mkdir "$LOCK" 2>/dev/null || stop "another install is running (lock $LOCK)"; HAVE_LOCK=1
  crontab -l > "$CRONBAK.undo" 2>/dev/null && [ -s "$CRONBAK.undo" ] || stop "could not read the crontab"
  [ -z "$(tail -c1 "$CRONBAK.undo")" ] || echo >> "$CRONBAK.undo"
  N0=$(wc -l < "$CRONBAK.undo"); NT=$(grep -c -F "$CRONTAG" "$CRONBAK.undo")
  grep -v -F "$CRONTAG" "$CRONBAK.undo" | crontab - || stop "could not write the crontab" "Its copy is $CRONBAK.undo."
  [ "$(crontab -l | wc -l)" = "$((N0 - NT))" ] || { crontab "$CRONBAK.undo"; stop "the crontab came back the wrong length -- put back from $CRONBAK.undo"; }
  for f in "$DOC:$DOC_FROM:$DOC_TO" "$CW:$CW_FROM:$CW_TO" "$LEGS:$LEGS_FROM:$LEGS_TO"; do
    P="${f%%:*}"; R="${f#*:}"; FR="${R%%:*}"; T="${R#*:}"; B="$P.bak_S983_$(echo "$FR" | cut -c1-8)"
    if [ "$(md5 "$P")" = "$T" ] && [ -f "$B" ]; then \cp -p "$B" "$P" && echo "   put back $P"; else echo "   $P left as it is ($(md5 "$P" | cut -c1-8))"; fi
  done
  [ -f "$CDR" ] && mv "$CDR" "$CDR.removed_S983"
  [ "$(md5 "$LEGS")" = "$LEGS_TO" ] || grep -q '"certificate doctor"' "$LEGS" && echo "   !! the legs file still holds the 'certificate doctor' leg (it was changed since this kit); it turns red in 3 h -- tell Claude."
  echo "UNDONE: the hourly certificate run is off; clinic-doctor, cert_watch and the legs as before ($(crontab -l | grep -c -F "$CRONTAG") cron lines left)."
  exit 0
fi

echo "[1/7] kit files: all match SUMS.md5"
for t in openssl flock crontab; do command -v $t >/dev/null || stop "$t is not on this server"; done
[ -x "$PY" ] || stop "no python at $PY"
[ -x "$VPY" ] || VPY="$PY"
D="$(md5 "$DOC")"; C="$(md5 "$CW")"; L="$(md5 "$LEGS")"
[ "$D" = "$DOC_FROM" ] || [ "$D" = "$DOC_TO" ] || stop "$DOC is not the file this kit was built on (md5 $D)"
[ "$C" = "$CW_FROM" ] || [ "$C" = "$CW_TO" ] || stop "$CW is not the file this kit was built on (md5 $C)"
[ "$L" = "$LEGS_FROM" ] || [ "$L" = "$LEGS_TO" ] || stop "$LEGS is not the file this kit was built on (md5 $L)"
[ "$(md5 "$CL")" = "$CL_PIN" ] || stop "$CL is not S974's cert_land.py (md5 $(md5 "$CL"))"
if [ -f "$CDR" ] && [ "$(md5 "$CDR")" != "$CDR_TO" ]; then stop "$CDR already exists and is not this kit's"; fi
[ -f "$HTTPD" ] || stop "the web server's site list $HTTPD is not there"
FAM=0; grep -q -E '^virtualhost[[:space:]]+family\.dr-manoj\.in([[:space:]]|$)' "$HTTPD" && FAM=1
echo "[2/7] the box: clinic-doctor $([ "$D" = "$DOC_TO" ] && echo "already this kit's" || echo "the expected FROM") . cert_watch $([ "$C" = "$CW_TO" ] && echo "already this kit's" || echo "the expected FROM") . legs $([ "$L" = "$LEGS_TO" ] && echo "already this kit's" || echo "the expected FROM") . cert_land S974 . family.dr-manoj.in $([ $FAM = 1 ] && echo "hosted: added to the watch" || echo "NOT hosted: cert_watch left as it is")"

mkdir -p "$KDIR/_w"
W="$("$PY" -B "$KDIR/walk_s983.py" "$KDIR/cert_doctor.py" "$CL" "$KDIR/clinic_doctor.py" 2>&1)"; RC=$?
[ "$RC" = 0 ] || { echo "$W" | grep FAIL | head -8; stop "the walk on a made-up server failed"; }
sed 's/^        r.update(look_site(r\["site"\]))$/        pass/' "$KDIR/cert_doctor.py" > "$KDIR/_w/mutant.py"
cmp -s "$KDIR/cert_doctor.py" "$KDIR/_w/mutant.py" && stop "the control copy could not be made (the re-read line was not found)"
"$PY" -B "$KDIR/walk_s983.py" "$KDIR/_w/mutant.py" "$CL" "$KDIR/clinic_doctor.py" > "$KDIR/_w/mutant.out" 2>&1 && stop "the control did NOT go red (a copy that does not re-read what the site serves passed)"
grep -q "^  FAIL B2 " "$KDIR/_w/mutant.out" || stop "the control went red for the wrong reason (B2 did not fail)"
W5="$("$PY" -B "$KDIR/walk_s578.py" "$KDIR/clinic_doctor.py" 2>&1 | tail -1)"
case "$W5" in *"55 of 55 green"*) ;; *) echo "   $W5"; stop "S578's walk of clinic-doctor is not all green on the kit's file";; esac
CS="$(cd "$KDIR" && "$VPY" -B cert_watch.py --selftest 2>&1 | tail -1)"
case "$CS" in *", 0 failures"*) ;; *) echo "   $CS"; stop "the kit's cert_watch.py selftest is not clean";; esac
echo "[3/7] walk: $(echo "$W" | tail -1) . control red at B2 . S578's walk of clinic-doctor 55/55 . cert_watch selftest: $CS"

LOOK="$("$PY" -B "$KDIR/cert_doctor.py" --look 2>&1)" || true
echo "$LOOK" | grep -q "^   due " || stop "the LOOK could not run: $(echo "$LOOK" | tail -1)"
echo "$LOOK" | grep -q "file checks failed 0" || { echo "$LOOK" | sed 's/^/    /'; stop "a site that serves well has a file this server's browser check refuses -- the check would never let a renewal go live"; }
echo "[4/7] the LOOK on the live sites (nothing changed):"
echo "$LOOK" | tail -n +2 | sed 's/^/    /'
\cp -p "$FRESH" "$KDIR/_w/freshness.py" || stop "could not copy the health page's collector"
"$PY" -B -c "import sys; sys.path.insert(0, sys.argv[1]); import freshness as f; sys.exit(0 if len(f.load_legs(sys.argv[2], {})) == 48 else 3)" "$KDIR/_w" "$KDIR/freshness_legs.json" >/dev/null 2>&1 || stop "the health page's own collector refuses the kit's legs file"
echo "      the health page's collector reads the kit's 48 legs"
[ "${DRY:-0}" = 1 ] && { echo "DRY=1: stopped after the LOOK; nothing placed."; exit 0; }

mkdir "$LOCK" 2>/dev/null || stop "another install is running (lock $LOCK). Wait 5 minutes and run the line again"; HAVE_LOCK=1
crontab -l > "$CRONBAK" 2>/dev/null && [ -s "$CRONBAK" ] || stop "could not read the crontab"
[ -z "$(tail -c1 "$CRONBAK")" ] || echo >> "$CRONBAK"
place() {   # $1 kit file . $2 live path . $3 FROM md5 . $4 mode or "ref"
  local B="$2.bak_S983_$(echo "$3" | cut -c1-8)"
  if [ -f "$2" ] && [ "$(md5 "$2")" = "$3" ]; then \cp -p "$2" "$B" || return 1; fi
  \cp "$KDIR/$1" "$2.tmp_S983" || return 1
  if [ "$4" = ref ]; then chmod --reference="$2" "$2.tmp_S983"; else chmod "$4" "$2.tmp_S983"; fi
  mv "$2.tmp_S983" "$2"
}
place cert_doctor.py "$CDR" none 700 || stop "could not place $CDR"
place freshness_legs.json "$LEGS" "$LEGS_FROM" ref || stop "could not place the legs file" "cert_doctor.py is placed (not scheduled); run the line with --undo."
place clinic_doctor.py "$DOC" "$DOC_FROM" 755 || { \cp -p "$DOC.bak_S983_32c4a916" "$DOC" 2>/dev/null; stop "could not place $DOC" "clinic-doctor is put back; run the line with --undo."; }
if [ $FAM = 1 ]; then place cert_watch.py "$CW" "$CW_FROM" ref || stop "could not place $CW" "Run the line with --undo."; fi
if ! grep -q -F "$CRONTAG" "$CRONBAK"; then
  N0=$(wc -l < "$CRONBAK")
  ( cat "$CRONBAK"; echo "$CRONLINE" ) | crontab - || stop "could not add the cron line" "The files are placed; run the line with --undo."
  [ "$(crontab -l | wc -l)" = "$((N0 + 1))" ] || { crontab "$CRONBAK"; stop "the crontab came back the wrong length -- put back from $CRONBAK" "Run the line with --undo."; }
fi
OKF=1
[ "$(md5 "$CDR")" = "$CDR_TO" ] && [ "$(md5 "$DOC")" = "$DOC_TO" ] && [ "$(md5 "$LEGS")" = "$LEGS_TO" ] || OKF=0
[ $FAM = 0 ] || [ "$(md5 "$CW")" = "$CW_TO" ] || OKF=0
[ "$(crontab -l | grep -c -F "$CRONTAG")" = 1 ] || OKF=0
[ $OKF = 1 ] || stop "the read-back of the placed files does not match" "Files may be placed: run the line with --undo, then send a photo."
echo "[5/7] placed: cert_doctor $CDR_TO . clinic_doctor $DOC_TO . legs $LEGS_TO (48)$([ $FAM = 1 ] && echo " . cert_watch $CW_TO") . cron :41 hourly (backups .bak_S983_*)"
release

R="$("$PY" -B "$CDR" --look 2>&1)"
echo "[6/7] the placed file's look (nothing acted; the first hourly run is at :11 IST and writes the health leg):"
echo "$R" | tail -n +2 | sed 's/^/    /' | tail -14
echo "[7/7] clinic-doctor --check, section 4:"
"$BIN" --check 2>&1 | sed -n '/^4\. The certificates/,/^=====/p' | sed 's/^/    /' | head -16
echo ""; echo "$KIT: INSTALLED."
