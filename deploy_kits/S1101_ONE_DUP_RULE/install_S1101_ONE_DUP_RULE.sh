#!/bin/bash
# =============================================================================
#  install_S1101_ONE_DUP_RULE.sh · kit S1101 (06-Dec-2026, the Scan App chat's session 619) · plan S616 v1.3 K1 (F-1985) --
#  ONE DUPLICATE RULE: same_paper() decides whether two scans are one paper, everywhere.
#   /root/shared/scan_checks_s441.py   d6f78a0f : run_pass's check 2/3 reads the rule (one exact edit); one block before the main guard --
#                                                 same_paper, s1091_apart as its reader (S1091's start pass keeps its own narrow rule),
#                                                 settle_differing_s826 as its reader once the one-time pass is applied, the one-time
#                                                 pass s1101_pass (check | apply | undo); the main guard learns 's1101'
#   /root/assetapp/asset_register.py   50f8efac : one appended block -- S409's triple a reader of the rule; an image look-alike at
#                                                 capture HELD till the paper is read (then the rule), 10 minutes at most
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1101kit && \cp -rp /root/deploy/repo/deploy_kits/S1101_ONE_DUP_RULE /tmp/s1101kit && bash /tmp/s1101kit/install_S1101_ONE_DUP_RULE.sh
#  (DRY=1 before bash: every gate, the walks, the control and the pass on a copy; NOTHING written.)
#  The one-time pass is NOT run here: [3/6] and [5/6] print what it WOULD do (a copy of the live database). Its own line comes after
#  the Sanjeevni chat has read that list: bash /tmp/s1101kit/pass_s1101.sh
# =============================================================================
set -u
KIT="S1101_ONE_DUP_RULE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/asset_register.py 50f8efac" "shared/scan_checks_s441.py d6f78a0f")
WALK_N="${WALK_N:-56}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1101_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1101"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting the two files back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1101_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: scan app $(wait200 "$A_PORT" /healthz). No paper was changed by this kit. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { apy "$KDIR/walk_s1101_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$1" "${@:2}"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(p8 "$ROOT/$n")" = "${fr:0:8}" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for e in "${FILES[@]}"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "${e%% *}")" || stop "!! [2/6] $(basename "${e%% *}") does not compile on $APY - nothing installed"; done
say "[2/6] the two files at their FROM pins; the kit's two compile"
# [3/6] the walk on the REAL scan app (a made-up database it makes itself) -- twice; the control on the live files (red);
#       the walks of S1091, S973, S1052, S754 and S826 on the new files; the one-time pass on a COPY of the live database
mkdir -p "$SCR/to" "$SCR/from" && for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/to/" && \cp -p "$ROOT/$n" "$SCR/from/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
\cp -p "$ROOT/assetapp/claude_reader.py" "$SCR/to/" && \cp -p "$ROOT/assetapp/claude_reader.py" "$SCR/from/" || stop "!! [3/6] could not lay out the reader - nothing installed"
\cp -rp "$ROOT/shared" "$SCR/sh" && \cp -p "$KDIR/scan_checks_s441.py" "$SCR/sh/" || stop "!! [3/6] could not lay out the shared folder - nothing installed"
W1=$(walk "$SCR/to" | tail -1); [ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(walk "$SCR/to" | tail -1); [ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(walk "$SCR/from" --expect-red | tail -1); case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
for w in "S1091_STATEMENT_NOT_BILL/walk_s1091_app.py:23" "S973_VOUCHER_SCANS/walk_s973_app.py:26" "S1052_RETURN_SLIP_FILED/walk_s1052_app.py:14"; do p="${w%%:*}"; n="${w##*:}"
  [ -f "$REPO/deploy_kits/$p" ] || { say "   (the walk $p is not in the repository here - skipped)"; continue; }
  A1=$(apy "$REPO/deploy_kits/$p" --live "$ROOT/assetapp" --shared "$SCR/sh" --finance "$ROOT/finance" --files "$SCR/to" | tail -1)
  [ "$A1" = "WALK: $n green, 0 red" ] || stop "!! [3/6] $(basename "$p") on the new files: $A1 - nothing installed"; done
if [ -f "$REPO/deploy_kits/S754_SUMMARY_RECOGNISE/walk_s754.py" ]; then
  A2=$(apy "$REPO/deploy_kits/S754_SUMMARY_RECOGNISE/walk_s754.py" --live "$ROOT/assetapp" --files "$SCR/to" | tail -1)
  [ "$A2" = "walk_s754: 0 check(s) failed (0 of them S754 checks)" ] || stop "!! [3/6] walk_s754 on the new files: $A2 - nothing installed"; fi
if [ -f "$REPO/deploy_kits/S826_TWIN_AMOUNT_RESTORE/walk_s826.py" ]; then
  A3=$(apy "$REPO/deploy_kits/S826_TWIN_AMOUNT_RESTORE/walk_s826.py" --live "$ROOT/assetapp" --files "$SCR/to" | tail -1)
  [ "$A3" = "WALK S826 GREEN" ] || stop "!! [3/6] walk_s826 on the new files: $A3 - nothing installed"; fi
CP=$(apy - "$ADB" "$SCR" <<'PYEOF'
import sqlite3, sys
src, scr = sys.argv[1], sys.argv[2]
try:
    s = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=10)
    d = sqlite3.connect(scr + "/copy.db")
    s.backup(d); s.close()
    d.row_factory = sqlite3.Row
    sys.path.insert(0, scr + "/to")
    import scan_checks_s441 as S
    ph0 = {r[0]: (r[1], r[2]) for r in d.execute("SELECT id, status, dup_of FROM bills WHERE lane='pharmacy'")}
    oq0 = len(S.open_questions(d))
    import time
    rc = S.s1101_pass(d, apply=False)
    t0 = time.time()
    ra = S.s1101_pass(d, apply=True)
    took = time.time() - t0
    ph1 = {r[0]: (r[1], r[2]) for r in d.execute("SELECT id, status, dup_of FROM bills WHERE lane='pharmacy'")}
    moved = sorted(k for k in ph0 if ph1.get(k) != ph0[k])
    same = (sorted(rc["restored_pharmacy"]) == sorted(ra["restored_pharmacy"]) and len(moved) == len(ra["restored_pharmacy"]))
    print("would answer 'different' %d (%s) . clear ambers %d (%s) . put back %d (%s; pharmacy %s) . leave open (rule: one paper) %d . "
          "a person's set-aside kept %d . Scan ka kaam %d -> %d . pharmacy rows moved %d . the pass took %.1f s%s"
          % (len(rc["questions_two"]), " ".join(rc["questions_two"]) or "-", len(rc["ambers_cleared"]), " ".join(rc["ambers_cleared"]) or "-",
             len(rc["restored"]), " ".join(rc["restored"]) or "-", " ".join(rc["restored_pharmacy"]) or "none", len(rc["questions_one"]),
             len(rc["person_kept"]), oq0, len(S.open_questions(d)), len(moved), took, "" if same else " -- CHECK AND APPLY DISAGREE"))
    d.close()
except Exception as e:
    print("COPY PASS FAILED (%s: %s)" % (type(e).__name__, str(e)[:120]))
PYEOF
)
CP=$(echo "$CP" | tail -1); rm -f "$SCR/copy.db"
case "$CP" in "COPY PASS FAILED"*|*"DISAGREE"*) stop "!! [3/6] the pass on a copy of the live database: $CP - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live files: $W0; S1091's, S973's, S1052's, S754's and S826's walks green"
say "      the one-time pass on a COPY of today's database (NOT run on the live one): $CP"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the copy pass green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1101_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1091 start settle failed|S1101 (held|sweep)" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[4/6] two files placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the new server's log clean"
LS=$(apy - "$ADB" "$SCR" "$ROOT/shared" <<'PYEOF'
import sqlite3, sys
src, scr, sh = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    s = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=10)
    d = sqlite3.connect(scr + "/copy2.db")
    s.backup(d); s.close()
    d.row_factory = sqlite3.Row
    sys.path.insert(0, sh)
    import scan_checks_s441 as S
    r = S.s1101_pass(d, apply=False)
    print("S1101 check %s: answer 'different' %d (%s) . clear ambers %d (%s) . put back %d (%s; pharmacy %s) . leave open %d (%s) . person kept %d (%s)"
          % (S.now_ist()[:16], len(r["questions_two"]), " ".join(r["questions_two"]) or "-", len(r["ambers_cleared"]), " ".join(r["ambers_cleared"]) or "-",
             len(r["restored"]), " ".join(r["restored"]) or "-", " ".join(r["restored_pharmacy"]) or "none", len(r["questions_one"]),
             " ".join(r["questions_one"]) or "-", len(r["person_kept"]), " ".join(r["person_kept"]) or "-"))
    d.close()
except Exception as e:
    print("the check on a copy did not run (%s)" % type(e).__name__)
PYEOF
)
rm -f "$SCR/copy2.db"
say "[5/6] the live papers: nothing changed by this kit. $(echo "$LS" | tail -1)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1101_<old pin> beside each file. Undo: bash $KDIR/undo_s1101.sh"
say "      The one-time pass waits for its own line (after the Sanjeevni chat has read the [5/6] list): bash $KDIR/pass_s1101.sh"
