#!/bin/bash
# install_S1013_PULL_LOCK_AGE.sh -- S1013 (the parent, S569, 30-Nov-2026; F-1834): the server's half-hourly repository pull
#   (S822) clears a build lock left by an installer that died (its process gone and the lock 30 min old, or any lock 3 hours old),
#   says so in its log, and writes /root/deploy/repo_pull_s822.state.json every run; the health page gains ONE leg,
#   "repository pull", red when a pull failed or none reached GitHub for three hours.
#   FILES (the parent's; TO_PINS.md5): /root/deploy/repo_pull_s822.sh 17ce188f -> TO . /root/finance/freshness_legs.json
#   355d8d3c -> TO (48 legs + 1). The cron line # S822_REPO_PULL is not touched. No service restart (both read fresh each run).
#   [1/6] kit sums  [2/6] the ground (both FROMs, the cron line)  [3/6] walk_s1013 on a MADE-UP root (a stand-in git, nothing of
#   the box): green with the TO, RED with the live script (the control); the TO legs file loaded by the live freshness.py, no leg bad
#   [4/6] backups, place, read back  [5/6] the placed pull run once (a real pull, as cron does); its state file read; the leg read
#   by the live freshness.py  [6/6] ON.  Any red in [4/6]-[5/6]: both files put back.  DRY=1: [1]-[3].  --undo.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1013kit && \cp -rp /root/deploy/repo/deploy_kits/S1013_PULL_LOCK_AGE /tmp/s1013kit && bash /tmp/s1013kit/install_S1013_PULL_LOCK_AGE.sh
set -u
KIT="S1013_PULL_LOCK_AGE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
DD="${DD:-/root/deploy}"; FD="${FD:-/root/finance}"
VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-$DD/.claude_code_build.lock}"
CRONTAB="${CRONTAB:-crontab}"
P="$DD/repo_pull_s822.sh"; P8="17ce188f"; P5="17ce188f2c1af50704822021f22ee6a8"; PB="$P.bak_S1013_$P8"
L="$FD/freshness_legs.json"; L8="355d8d3c"; L5="355d8d3c0e54f58b647d1c219a898f50"; LB="$L.bak_S1013_$L8"
STATE="${STATE:-$DD/repo_pull_s822.state.json}"
PT5="$(awk '$2=="to/repo_pull_s822.sh"{print $1}' "$KDIR/TO_PINS.md5")"; LT5="$(awk '$2=="to/freshness_legs.json"{print $1}' "$KDIR/TO_PINS.md5")"
SCR="$(mktemp -d /tmp/s1013_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $$" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1013"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
back1() { [ "$(m8 "$1")" = "$2" ] && return 0
  if [ "$(m8 "$3")" = "$2" ] && swap_in "$1" "$3" && [ "$(m8 "$1")" = "$2" ]; then say "   $(basename "$1") back: $2"; return 0; fi
  say "   !! $(basename "$1") NOT back: $(m8 "$1")"; return 1; }
put_back() { local r=0; back1 "$P" "$P8" "$PB" || r=1; back1 "$L" "$L8" "$LB" || r=1; rm -f "$STATE" "$STATE.tmp"; [ "$r" = 0 ] && CHANGED=0; return $r; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; [ "$TOOK_LOCK" = 1 ] || { mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; echo "$KIT $$" > "$LOCK/owner"; }; }; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"
    [ "$TOOK_LOCK" = 1 ] || { mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; echo "$KIT $$" > "$LOCK/owner"; }; }; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$DD/.repo_pull_s822.sh.s1013" "$FD/.freshness_legs.json.s1013"; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
legcheck() { (cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 timeout 60 "$VPY" -B - "$FD/freshness.py" "$1" "${2:-}" <<'PY'
import sys, importlib.util, time
sp = importlib.util.spec_from_file_location("fr", sys.argv[1]); fr = importlib.util.module_from_spec(sp); sp.loader.exec_module(fr)
legs = fr.load_legs(sys.argv[2], {})
bad = [l["name"] for l in legs if l.get("bad")]
mine = [l for l in legs if l["name"] == "repository pull"]
if bad or len(mine) != 1:
    print("LEGS BAD %d mine %d" % (len(bad), len(mine))); sys.exit(1)
out = "LEGS OK %d" % len(legs)
if sys.argv[3]:
    leg = dict(mine[0]); leg["target"] = sys.argv[3]
    ts, nev, d = fr.read_state_json(leg); ft = fr.read_fail_ts(leg, "last_fail_iso")
    out += " . leg " + ("RED" if (ts is None or (ft is not None and ft > ts) or time.time() - ts > leg["max_age_h"] * 3600) else "GREEN")
print(out)
PY
) 2>&1; }

if [ "${1:-}" = "--undo" ]; then
  if [ "$(m8 "$P")" = "$P8" ] && [ "$(m8 "$L")" = "$L8" ]; then say "-- $KIT is not installed; nothing to undo"; exit 0; fi
  for x in "$P:$PT5:$P8" "$L:$LT5:$L8"; do f="${x%%:*}"; r="${x#*:}"; t="${r%%:*}"; o="${r#*:}"; h="$(m5 "$f")"
    [ "$h" = "$t" ] || [ "${h:0:8}" = "$o" ] || stop "!! --undo: $(basename "$f") ${h:0:8} is neither S1013's nor its FROM (a later change?) - not undoing. Tell Claude."; done
  [ "$(m8 "$PB")" = "$P8" ] && [ "$(m8 "$LB")" = "$L8" ] || stop "!! --undo: a backup is not its FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (the pull script $P8, the legs $L8; the state file removed; no restart needed)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$PT5" ] && [ "$(m5 to/repo_pull_s822.sh)" = "$PT5" ] && [ -n "$LT5" ] && [ "$(m5 to/freshness_legs.json)" = "$LT5" ] || stop "!! [1/6] the kit's files are not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$VPY" ] && [ -f "$FD/freshness.py" ] || stop "!! [2/6] $VPY or freshness.py is missing - STOP. Tell Claude."
if [ "$(m5 "$P")" = "$PT5" ] && [ "$(m5 "$L")" = "$LT5" ]; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
h="$(m5 "$P")"; [ "$h" = "$P5" ] || stop "!! [2/6] $P is ${h:0:8}, not $P8 - it changed after this kit was built: STOP. Tell Claude."
h="$(m5 "$L")"; [ "$h" = "$L5" ] || stop "!! [2/6] $L is ${h:0:8}, not $L8 - it changed after this kit was built: STOP. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -F "$P" | grep -q "S822_REPO_PULL" || stop "!! [2/6] the cron line # S822_REPO_PULL is not there - STOP. Tell Claude."
say "   [2/6] the ground: repo_pull_s822.sh $P8 . freshness_legs.json $L8 . the cron line there"
\cp -p "$P" "$SCR/from_pull.sh" || stop "!! [3/6] could not read the live script - nothing installed"
W="$(bash "$KDIR/walk_s1013.sh" "$KDIR/to/repo_pull_s822.sh" "$FD/freshness.py" "$L" "$KDIR/to/freshness_legs.json" "$VPY" 2>&1)"
WC="$(bash "$KDIR/walk_s1013.sh" "$SCR/from_pull.sh" "$FD/freshness.py" "$L" "$L" "$VPY" 2>&1)"
echo "$W" | grep -q "^FAIL" && { echo "$W" | grep FAIL | head -8; stop "!! [3/6] walk_s1013 is not all green here - nothing installed. Send a photo to Claude."; }
echo "$W" | tail -1 | grep -q "^WALK S1013 " || { echo "$W" | tail -5; stop "!! [3/6] walk_s1013 did not finish - nothing installed. Send a photo to Claude."; }
echo "$WC" | grep -q "^FAIL" || stop "!! [3/6] the control (the walk on the live script as it is) did not go red - nothing installed"
LC="$(legcheck "$KDIR/to/freshness_legs.json")"; echo "$LC" | grep -q "^LEGS OK 49" || stop "!! [3/6] the live freshness.py does not read the new legs file: $LC - nothing installed"
say "   [3/6] $(echo "$W" | tail -1) on a made-up root; control red ($(echo "$WC" | tail -1)); $LC"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
\cp -p "$P" "$PB" && chmod 600 "$PB" && [ "$(m8 "$PB")" = "$P8" ] || stop "!! [4/6] the backup of the pull script did not read back - nothing placed"
\cp -p "$L" "$LB" && chmod 600 "$LB" && [ "$(m8 "$LB")" = "$L8" ] || stop "!! [4/6] the backup of the legs did not read back - nothing placed"
CHANGED=1
swap_in "$P" "$KDIR/to/repo_pull_s822.sh" && [ "$(m5 "$P")" = "$PT5" ] || restore "[4/6] the pull script did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
swap_in "$L" "$KDIR/to/freshness_legs.json" && [ "$(m5 "$L")" = "$LT5" ] || restore "[4/6] the legs did not read back"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: repo_pull_s822.sh $(m8 "$P") . freshness_legs.json $(m8 "$L") (backups .bak_S1013_*)"
release
ownrun() { local t0; t0="$(date +%s)"; timeout 200 bash "$P" >/dev/null 2>&1
  local lr; lr="$(sed -n 's/.*"last_run_iso": "\([^"]*\)".*/\1/p' "$STATE" 2>/dev/null)"; [ -n "$lr" ] || return 1
  [ "$(date -d "$lr" +%s 2>/dev/null || echo 0)" -ge "$t0" ]; }
# a cron pull at 7 or 37 past may hold the pull's own lock: then this run leaves at once -- wait it out and run once more
ownrun || { say "   [5/6] a scheduled pull was running - waiting for it"; sleep "${WAIT_S:-160}"; ownrun; } || restore "[5/6] the placed pull wrote no state file of its own run"
LC2="$(legcheck "$L" "$STATE")"; echo "$LC2" | grep -q "^LEGS OK 49" || restore "[5/6] the placed legs: $LC2"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
res="$(sed -n 's/.*"last_result": "\([^"]*\)".*/\1/p' "$STATE")"
say "   [5/6] the placed pull ran once: $res; $LC2"
FINISHED=1; CHANGED=0
case "$res" in skipped*) say "   !! the pull was skipped behind another build lock - not yet proven; the leg shows it at the next 7 or 37 past. Tell Claude.";;
  failed*) say "   !! the pull itself failed just now ($res) - the kit stays in; the leg shows it red until a pull succeeds. Tell Claude.";; esac
say "   [6/6] ON: the leg 'repository pull' on https://followup.dr-manoj.in/finance/health at its next reading"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1013_PULL_LOCK_AGE.sh --undo"
