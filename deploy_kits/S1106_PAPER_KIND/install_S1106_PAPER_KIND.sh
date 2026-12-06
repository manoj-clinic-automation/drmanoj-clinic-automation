#!/bin/bash
# =============================================================================
#  install_S1106_PAPER_KIND.sh · kit S1106 (06-Dec-2026, the Scan App chat's session 619) · plan S616 v1.3 K2, mock-up v1.1 FINAL --
#  THE PAPER'S KIND, IN EVERY LANE.
#   /root/assetapp/asset_register.py   6c3fae9d : one appended block -- the reading's estimate / quotation written on the paper in every
#                                                 lane ('Estimate' on the pharmacy lane); a Marg dealer's month summary recognised on
#                                                 any lane and moved to Pharmacy by itself; s1106_heal / s1106_undo
#   /root/assetapp/sorting_desk.py     b099bd36 : the desk -- not-read papers first ("not read — look at the paper", no suggestion,
#                                                 Read it again, the fallback door "Dealer's month summary → Pharmacy"); estimates
#                                                 "estimate slip — not a bill", no covers box (one appended block + exact edits)
#   /root/shared/scan_checks_s441.py   30bd84d2 : the lane question only for a BILL of a Marg dealer (one exact edit)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1106kit && \cp -rp /root/deploy/repo/deploy_kits/S1106_PAPER_KIND /tmp/s1106kit && bash /tmp/s1106kit/install_S1106_PAPER_KIND.sh
#  (DRY=1 before bash: every gate, the walks and the check on a copy; NOTHING written.)
#  The heal of the papers already read is NOT run here: [5/6] prints its list. Its own line, after the board: bash /tmp/s1106kit/pass_s1106.sh
# =============================================================================
set -u
KIT="S1106_PAPER_KIND"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/asset_register.py 6c3fae9d" "assetapp/sorting_desk.py b099bd36" "shared/scan_checks_s441.py 30bd84d2")
WALK_N="${WALK_N:-34}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1106_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1106"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting the three files back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1106_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: scan app $(wait200 "$A_PORT" /healthz). No paper was changed by this kit. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { apy "$KDIR/walk_s1106_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$1" "${@:2}"; }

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
say "[2/6] the three files at their FROM pins; the kit's three compile"
# [3/6] the walk on the REAL scan app (a made-up database it makes itself) -- twice; the control on the live files (red);
#       the walks of S1091, S973, S1052, S754 and S826 on the new files; the one-time pass on a COPY of the live database
mkdir -p "$SCR/to" "$SCR/from" && for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/to/" && \cp -p "$ROOT/$n" "$SCR/from/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
for x in claude_reader.py rm.py asset_machine.py; do \cp -p "$ROOT/assetapp/$x" "$SCR/to/" && \cp -p "$ROOT/assetapp/$x" "$SCR/from/" || stop "!! [3/6] could not lay out $x - nothing installed"; done
\cp -rp "$ROOT/shared" "$SCR/sh" && \cp -p "$KDIR/scan_checks_s441.py" "$SCR/sh/" || stop "!! [3/6] could not lay out the shared folder - nothing installed"
W1=$(walk "$SCR/to" | tail -1); [ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(walk "$SCR/to" | tail -1); [ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(walk "$SCR/from" --expect-red | tail -1); case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
for w in "S1101_ONE_DUP_RULE/walk_s1101_app.py:56" "S1091_STATEMENT_NOT_BILL/walk_s1091_app.py:23" "S973_VOUCHER_SCANS/walk_s973_app.py:26" "S1052_RETURN_SLIP_FILED/walk_s1052_app.py:14" "S1059_RM_CORE/walk_s1059_app.py:55"; do p="${w%%:*}"; n="${w##*:}"
  [ -f "$REPO/deploy_kits/$p" ] || { say "   (the walk $p is not in the repository here - skipped)"; continue; }
  A1=$(apy "$REPO/deploy_kits/$p" --live "$ROOT/assetapp" --shared "$SCR/sh" --finance "$ROOT/finance" --files "$SCR/to" | tail -1)
  [ "$A1" = "WALK: $n green, 0 red" ] || stop "!! [3/6] $(basename "$p") on the new files: $A1 - nothing installed"; done
if [ -f "$REPO/deploy_kits/S754_SUMMARY_RECOGNISE/walk_s754.py" ]; then
  A2=$(apy "$REPO/deploy_kits/S754_SUMMARY_RECOGNISE/walk_s754.py" --live "$ROOT/assetapp" --files "$SCR/to" | tail -1)
  [ "$A2" = "walk_s754: 0 check(s) failed (0 of them S754 checks)" ] || stop "!! [3/6] walk_s754 on the new files: $A2 - nothing installed"; fi
if [ -f "$REPO/deploy_kits/S826_TWIN_AMOUNT_RESTORE/walk_s826.py" ]; then
  A3=$(apy "$REPO/deploy_kits/S826_TWIN_AMOUNT_RESTORE/walk_s826.py" --live "$ROOT/assetapp" --files "$SCR/to" | tail -1)
  [ "$A3" = "WALK S826 GREEN" ] || stop "!! [3/6] walk_s826 on the new files: $A3 - nothing installed"; fi
CP=$(apy "$KDIR/check_s1106.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$KDIR" --db "$ADB" --fin "$ROOT/finance/finance.db" --apply-copy | tail -1)
case "$CP" in "S1106 check:"*) ;; *) stop "!! [3/6] the check on a copy of the live database: $CP - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live files: $W0; S1101's, S1091's, S973's, S1052's, S1059's, S754's and S826's walks green"
say "      what the heal WOULD do, on a COPY of today's database (NOT run on the live one): $CP"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the copy pass green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1106_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1091 start settle failed|S1101 (held|sweep)|S1106 (recognise|estimate)" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[4/6] three files placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the new server's log clean"
LS=$(apy "$KDIR/check_s1106.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$KDIR" --db "$ADB" --fin "$ROOT/finance/finance.db" | tail -1)
say "[5/6] the live papers: nothing changed by this kit (new readings follow the new rule from now). $LS"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1106_<old pin> beside each file. Undo: bash $KDIR/undo_s1106.sh"
say "      The heal of the papers already read waits for its own line (after the [5/6] list is on the board): bash $KDIR/pass_s1106.sh"
