#!/bin/bash
# install_S1252_HEALTH_MAIL_FRESHNESS_OFFDAY.sh -- S1252 (the parent, S682, 13-Dec-2026).
#   (1) F-1993: the 08:00 clinic health mail gets a DATA FEEDS line from freshness.py's own record -- a stale feed goes to
#       ANYTHING NEEDING YOU (on 02-Dec the Marg feeds died and the mail said ALL GREEN). /root/wa/clinic_health_report.py 670d8388 -> TO.
#   (2) The 10-Dec false alert: a follow-up log alone (no slip, no consultation report) is no longer a sign the clinic worked.
#       /root/portal/docterz_missing_alert.py 475db691 -> TO. And 10-Dec is marked "not sitting" on his word (13-Dec 08:43 IST)
#       through off_days.mark -- the same as his own Off days page.
#   Both are cron scripts read fresh each run: no service restart. No crontab, no setting.
#   [1/5] kit sums  [2/5] the ground  [3/5] both TOs remade from the live bytes; walk green, control (live code) red
#   [4/5] backups, place, read back, compile  [5/5] 10-Dec marked; the mail's new line read (nothing sent). DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1252_HEALTH_MAIL_FRESHNESS_OFFDAY/install_S1252_HEALTH_MAIL_FRESHNESS_OFFDAY.sh --undo
set -u
KIT="S1252_HEALTH_MAIL_FRESHNESS_OFFDAY"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; FDIR="${FDIR:-$ROOT/finance}"; FDB="${FDB:-$ROOT/finance/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
declare -A LIVE=( [clinic_health_report.py]="$ROOT/wa/clinic_health_report.py" [docterz_missing_alert.py]="$ROOT/portal/docterz_missing_alert.py" )
declare -A FROM=( [clinic_health_report.py]=670d8388 [docterz_missing_alert.py]=475db691 )
FILES="clinic_health_report.py docterz_missing_alert.py"; OFFDAY="2026-12-10"; NOTE="S1252: his word in chat 13-Dec-2026 08:43 IST -- 10th dec I didn't see patients"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1252_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "${LIVE[$1]}.bak_S1252_${FROM[$1]}"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1252"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local ok=0 f
  for f in $FILES; do
    [ "$(m8 "${LIVE[$f]}")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "${LIVE[$f]}" "$(bak "$f")" && [ "$(m8 "${LIVE[$f]}")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "${LIVE[$f]}")"; ok=1; fi
  done; [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$ROOT/wa/.clinic_health_report.py.s1252" "$ROOT/portal/.docterz_missing_alert.py.s1252"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$VPY" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
offpy() { py -c 'import sys,sqlite3; sys.path.insert(0, sys.argv[1]); import off_days as O
con = sqlite3.connect(sys.argv[2], timeout=30); a = sys.argv[3]
if a == "mark":
    r = O.mark(con, sys.argv[4], "manoj", how="owner", note=sys.argv[5]); print("MARK", r[0], r[1])
elif a == "is":
    print("OFF", O.is_off(con, sys.argv[4]))
elif a == "unmark":
    n = con.execute("SELECT note FROM clinic_off_day WHERE day=?", (sys.argv[4],)).fetchone()
    if n and str(n[0]).startswith("S1252"):
        print("UNMARK", O.unmark(con, sys.argv[4], "manoj"))
    else:
        print("UNMARK skipped (not marked by S1252)")' "$FDIR" "$FDB" "$@"; }

if [ "${1:-}" = "--undo" ]; then
  for f in $FILES; do h="$(m5 "${LIVE[$f]}")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1252's (a later change?) - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  offpy unmark "$OFFDAY"; FINISHED=1; release; say "$KIT: UNDONE (both files back; 10-Dec unmarked if this kit marked it)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/5] $VPY is not there - STOP. Tell Claude."
all=1; for f in $FILES; do [ "$(m5 "${LIVE[$f]}")" = "$(pin "to/$f")" ] || all=0; done
[ "$all" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "${LIVE[$f]}")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/5] ${LIVE[$f]} is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/5] the ground: clinic_health_report.py ${FROM[clinic_health_report.py]} . docterz_missing_alert.py ${FROM[docterz_missing_alert.py]}"
py "$KDIR/make_s1252.py" "${LIVE[clinic_health_report.py]}" "${LIVE[docterz_missing_alert.py]}" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/5] make_s1252.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/5] $f remade from the live bytes is not the kit's TO - nothing installed"; done
mkdir -p "$SCR/old"; for f in $FILES; do \cp -p "${LIVE[$f]}" "$SCR/old/$f"; done
W="$(py "$KDIR/walk_s1252.py" "$KDIR/to" "$SCR/wn")"; WC="$(py "$KDIR/walk_s1252.py" "$SCR/old" "$SCR/wo")"
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/5] walk_s1252 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (the walk on the live code) did not go red - nothing installed"
say "   [3/5] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); both TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for f in $FILES; do \cp -p "${LIVE[$f]}" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/5] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in $FILES; do swap_in "${LIVE[$f]}" "$KDIR/to/$f" && [ "$(m5 "${LIVE[$f]}")" = "$(pin "to/$f")" ] || restore "[4/5] $f did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "${LIVE[$f]}" "$SCR/c.pyc" >/dev/null || restore "[4/5] $f does not compile in place"; done
say "   [4/5] placed and read back: clinic_health_report.py $(m8 "${LIVE[clinic_health_report.py]}") . docterz_missing_alert.py $(m8 "${LIVE[docterz_missing_alert.py]}") (backups kept)"
FL="$(py -c 'import sys; sys.path.insert(0, sys.argv[1]); import clinic_health_report as H
s, b, n, ok = H.build_report(); print([l for l in b.splitlines() if l.startswith("DATA FEEDS")][0])' "$ROOT/wa" | tail -1)"
echo "$FL" | grep -q "^DATA FEEDS" || restore "[5/5] the mail's DATA FEEDS line did not build: $(echo "$FL" | cut -c1-120)"
FINISHED=1; CHANGED=0
OM="$(offpy mark "$OFFDAY" "$NOTE" | tail -1)"; OI="$(offpy is "$OFFDAY" | tail -1)"; release
say "   [5/5] the 08:00 mail will read: $FL"
if [ "$OI" = "OFF True" ]; then say "         10-Dec marked not sitting ($OM)"
else say "   !! 10-Dec NOT marked ($OM) - the two files ARE installed; tell Claude (no harm, the alert fix works without it)."; fi
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1252_HEALTH_MAIL_FRESHNESS_OFFDAY.sh --undo"
