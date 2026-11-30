#!/bin/bash
# walk_s1013.sh -- S1013_PULL_LOCK_AGE (F-1834). Walks repo_pull_s822.sh on a MADE-UP root with a stand-in for git (no real
#   repository, no network, nothing of the box touched). Usage: bash walk_s1013.sh <pull script> <freshness.py> <legs FROM> <legs TO> [python]
#   One line per check (PASS/FAIL), last line "WALK S1013 n/m". The control (the S822 file as it is) must FAIL.
set -u
S="$1"; FR="$2"; LF="$3"; LT="$4"; PY="${5:-python3}"
T="$(mktemp -d /tmp/w1013.XXXXXX)"; trap 'kill $SLP 2>/dev/null; rm -rf "$T"' EXIT; SLP=0
mkdir -p "$T/bin" "$T/fg" "$T/repo/.git"
cat > "$T/bin/git" <<'G'
#!/bin/bash
# stand-in: HEAD in $FG/head; pull: $FG/fail -> error, $FG/next -> HEAD moves
case "$1" in
  rev-parse) cat "$FG/head";;
  pull) [ -f "$FG/fail" ] && { echo "fatal: unable to access the remote" >&2; exit 1; }
        [ -f "$FG/next" ] && mv -f "$FG/next" "$FG/head"; exit 0;;
  *) exit 2;;
esac
G
chmod +x "$T/bin/git"; echo aaaa1111 > "$T/fg/head"
export FG="$T/fg" PATH="$T/bin:$PATH" S822_REPO="$T/repo" S822_LOG="$T/pull.log" S822_LOCK="$T/pull.lock" \
       S822_INSTALL_LOCK="$T/build.lock" S822_STATE="$T/state.json"
n=0; ok=0
chk() { n=$((n+1)); if eval "$2"; then ok=$((ok+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
run() { bash "$S" >/dev/null 2>&1; }
st() { sed -n "s/.*\"$1\": \"\([^\"]*\)\".*/\1/p" "$T/state.json" 2>/dev/null; }
mklock() { mkdir -p "$T/build.lock"; [ -n "$1" ] && echo "$1" > "$T/build.lock/owner"; touch -d "$2 minutes ago" "$T/build.lock"; }
dead_pid() { local p; bash -c 'exit 0' & p=$!; wait $p; echo $p; }
# W1 no lock, nothing new: a state file with last_ok_iso, quiet log
run
chk "W1 a plain run writes the state (ok, up to date) and logs nothing" '[ -n "$(st last_ok_iso)" ] && [ "$(st last_result)" = "up to date" ] && [ ! -s "$T/pull.log" ]'
# W2 the remote moved
echo bbbb2222 > "$T/fg/next"; run
chk "W2 a moved clone: logged 'pulled', state head bbbb2222" 'grep -q "pulled aaaa1111 -> bbbb2222" "$T/pull.log" && [ "$(st head)" = bbbb2222 ]'
OK2="$(st last_ok_iso)"; sleep 1
# W3 a LIVE installer holds the lock (fresh): skipped, lock kept, ok not moved
sleep 300 & SLP=$!; mklock "S9999_TEST $SLP" 0; run
chk "W3 a live install's lock: skipped, kept, last_ok unchanged" '[ -d "$T/build.lock" ] && case "$(st last_result)" in skipped*) true;; *) false;; esac && [ "$(st last_ok_iso)" = "$OK2" ]'
# W4 a live installer at 100 min: still skipped
touch -d "100 minutes ago" "$T/build.lock"; run
chk "W4 a live install's lock at 100 min: still kept" '[ -d "$T/build.lock" ]'
# W5 a dead owner, 10 min: kept (it may be a slow undo's leftover being cleaned)
rm -rf "$T/build.lock"; DP="$(dead_pid)"; mklock "S9999_TEST $DP" 10; run
chk "W5 a dead owner's lock at 10 min: kept" '[ -d "$T/build.lock" ]'
# W6 a dead owner, 40 min: cleared, said, pulled
touch -d "40 minutes ago" "$T/build.lock"; echo cccc3333 > "$T/fg/next"; run
chk "W6 a dead owner's lock at 40 min: CLEARED, said in the log, pulled" '[ ! -d "$T/build.lock" ] && grep -q "CLEARED a left-over build lock" "$T/pull.log" && [ "$(st head)" = cccc3333 ]'
# W6b the commonest owner line, "KIT pid date time": a dead owner at 40 min cleared; a live one kept
DP="$(dead_pid)"; mklock "S9999_TEST $DP 30-11-2026 15:10:02 IST" 40; run
chk "W6b 'KIT pid date time' with its process gone at 40 min: CLEARED" '[ ! -d "$T/build.lock" ]'
mklock "S9999_TEST $SLP 2026-11-30 15:10:02" 40; run
chk "W6c 'KIT pid date time' with its process alive at 40 min: kept" '[ -d "$T/build.lock" ]'
rm -rf "$T/build.lock"; mklock "S9999_TEST 20261130_151002" 40; run
chk "W6d 'KIT date' (no process number) at 40 min: kept" '[ -d "$T/build.lock" ]'
rm -rf "$T/build.lock"; mkdir -p "$T/build.lock"; echo "S9999_TEST $SLP" > "$T/build.lock/owner"; touch -d "30 minutes" "$T/build.lock"; run
chk "W6e a lock dated in the future: cleared (it cannot age)" '[ ! -d "$T/build.lock" ]'
rm -rf "$T/build.lock"; mklock "S9999_TEST 20261130 1000" 40; run
chk "W6f a compact date 'KIT 20261130 1000' is not a process number: kept at 40 min" '[ -d "$T/build.lock" ]'
rm -rf "$T/build.lock"; S0="$(cat "$T/state.json")"; printf '%s' "$S0" | sed 's/"fails_in_row": "[0-9]*"/"fails_in_row": "08"/' > "$T/state.json"; touch "$T/fg/fail"; run; rm -f "$T/fg/fail"
chk "W6g a counter written '08' still counts (base 10): 9 in a row" '[ "$(st fails_in_row)" = 9 ]'
run
# W7 no owner file (an undo's 'KIT undo' has no number either), 40 min: kept; 200 min: cleared
mklock "S9999_TEST undo" 40; run
chk "W7a an owner with no process number at 40 min: kept" '[ -d "$T/build.lock" ]'
touch -d "200 minutes ago" "$T/build.lock"; run
chk "W7b any lock at 200 min: cleared" '[ ! -d "$T/build.lock" ]'
# W8 a live owner at 200 min: cleared (no install runs three hours)
mklock "S9999_TEST $SLP" 200; run
chk "W8 a live owner's lock at 200 min: cleared" '[ ! -d "$T/build.lock" ]'
leg() { "$PY" - "$FR" "$T/state.json" <<'P'
import sys, importlib.util, time
sp = importlib.util.spec_from_file_location("fr", sys.argv[1]); fr = importlib.util.module_from_spec(sp); sp.loader.exec_module(fr)
leg = {"name": "repository pull", "kind": "state_json", "target": sys.argv[2], "field": "last_ok_iso", "fail_field": "last_fail_iso", "max_age_h": 3}
ts, nev, d = fr.read_state_json(leg); ft = fr.read_fail_ts(leg, "last_fail_iso")
print("RED" if (ts is None or (ft is not None and ft > ts) or time.time() - ts > 3 * 3600) else "GREEN")
P
}
# W9 the pull fails once: logged, the leg not yet red; twice running: last_fail_iso newer than last_ok_iso
OK9="$(st last_ok_iso)"; F9="$(st last_fail_iso)"; sleep 1; touch "$T/fg/fail"; run
chk "W9a one failed pull: FAILED logged, last_fail not moved, last_ok kept" 'grep -q "FAILED rc=" "$T/pull.log" && [ "$(st last_ok_iso)" = "$OK9" ] && [ "$(st last_fail_iso)" = "$F9" ] && [ "$(st fails_in_row)" = 1 ]'
chk "W9b the leg is still GREEN after one passing failure" '[ "$(leg)" = GREEN ]'
sleep 1; run; rm -f "$T/fg/fail"
chk "W9c a second failure in a row: last_fail newer than last_ok" '[ "$(st last_ok_iso)" = "$OK9" ] && [[ "$(st last_fail_iso)" > "$OK9" ]] && [ "$(st fails_in_row)" = 2 ]'
# W10 the leg as the health page judges it: STALE after the failure, OK after the next good run
chk "W10a the leg is RED right after a failed pull" '[ "$(leg)" = RED ]'
sleep 1; run
chk "W10b the leg is GREEN after the next good run, the count of failures back to 0" '[ "$(leg)" = GREEN ] && [ "$(st fails_in_row)" = 0 ]'
# W11 not a clone: failed recorded
mv "$T/repo/.git" "$T/repo/.gitx"; run; mv "$T/repo/.gitx" "$T/repo/.git"
chk "W11 not a git clone: 'failed' recorded" 'case "$(st last_result)" in failed*) true;; *) false;; esac'
# W12 a state file that is rubbish is rewritten whole
echo 'garbage{' > "$T/state.json"; run
chk "W12 a broken state file is rewritten as JSON" '"$PY" -c "import json,sys; json.load(open(sys.argv[1]))" "$T/state.json"'
# W13 another pull already running (its own flock): this one leaves without a word
exec 8>"$T/pull.lock"; flock -n 8; M="$(md5sum "$T/state.json")"; run; flock -u 8; exec 8>&-
chk "W13 a second pull at the same time leaves at once" '[ "$(md5sum "$T/state.json")" = "$M" ]'
# W14 the legs file: exactly one leg added, the 48 others and the head unchanged, same shape
chk "W14 legs TO = FROM + the one leg 'repository pull', written in the file's own shape" '"$PY" - "$LF" "$LT" <<P
import json, sys
f = open(sys.argv[1], encoding="utf-8").read(); t = open(sys.argv[2], encoding="utf-8").read(); a = json.loads(f); b = json.loads(t)
assert json.dumps(b, indent=1, ensure_ascii=False) == t
assert {k: v for k, v in a.items() if k != "legs"} == {k: v for k, v in b.items() if k != "legs"}
assert b["legs"][:-1] == a["legs"] and len(b["legs"]) == len(a["legs"]) + 1
L = b["legs"][-1]; assert L["name"] == "repository pull" and L["kind"] == "state_json" and L["target"] == "/root/deploy/repo_pull_s822.state.json"
assert len({x["name"] for x in b["legs"]}) == len(b["legs"])
P'
echo "WALK S1013 $ok/$n"
