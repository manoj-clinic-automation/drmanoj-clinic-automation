#!/bin/bash
# install_S1560_LAB_HEALTH_LEGS.sh -- S1560 (the parent, S758, 23-Dec-2026; clean-up step p13, F-2185; NK's S744 ask):
#   /root/finance/freshness_legs.json -- the health page's configuration, no code -- gains two legs:
#   the DTH laptop's heartbeat (50 h) and the lab journey tick (30 min). Nothing restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] the new file reads as legs  [4/5] placed, read back, the health check run once
#   [5/5] the two legs on the page, the plan card's step p13 marked done.
#   DRY=1: [1]-[3].   Undo: bash /root/deploy/repo/deploy_kits/S1560_LAB_HEALTH_LEGS/install_S1560_LAB_HEALTH_LEGS.sh --undo
set -u
KIT="S1560_LAB_HEALTH_LEGS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FD="${FD:-/root/finance}"; SPY="${SPY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
F="$FD/freshness_legs.json"; WAS="1af9d5a5bce7c7c42acbac920c2125c0"; NOW="d774446c26d632176193015ac577ed08"; B="$F.bak_S1560_1af9d5a5"
FRESH="${FRESH:-$FD/freshness.py}"; OUTJ="${OUTJ:-$FD/freshness.json}"
PLAN_CMD="${PLAN_CMD:-/root/wa/venv/bin/python3 /root/finance/cleanup_plan.py --done p13 --kit $KIT}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1560_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
say() { echo "$@"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1560"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m5 "$F")" = "$WAS" ] && { CHANGED=0; return 0; }
  if [ "$(m5 "$B")" = "$WAS" ] && swap_in "$F" "$B" "$B" && [ "$(m5 "$F")" = "$WAS" ]; then say "   freshness_legs.json back: ${WAS:0:8}"; CHANGED=0; return 0; fi
  say "   !! freshness_legs.json NOT back: $(m5 "$F" | cut -c1-8)"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$(dirname "$F")/.$(basename "$F").s1560"; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
legs_ok() { (cd "$SCR" && "$SPY" -B -c 'import json,sys
j=json.load(open(sys.argv[1],encoding="utf-8")); L=j["legs"]; n=[l["name"] for l in L]
assert len(n)==len(set(n)), "two legs share a name"
for k in ("DTH laptop heartbeat","lab journey tick"): assert k in n, k+" missing"
print(len(L))' "$1" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$F")"; [ "$h" = "$WAS" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$NOW" ] || stop "!! --undo: freshness_legs.json is ${h:0:8}, neither S1560's nor the one before it - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (freshness_legs.json back; the page shows the old legs from its next run)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing changed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing changed"
[ "$(m5 "$KDIR/freshness_legs.json")" = "$NOW" ] || stop "!! [1/5] the kit's freshness_legs.json is not as built - nothing changed"
say "   [1/5] kit sums ok"
h="$(m5 "$F")"; [ "$h" = "$NOW" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$h" = "$WAS" ] || stop "!! [2/5] freshness_legs.json is ${h:0:8}, not ${WAS:0:8} - it changed after this kit was built. Nothing changed. Tell Claude."
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - nothing changed. Tell Claude."
say "   [2/5] the ground: freshness_legs.json at ${WAS:0:8}"
n="$(legs_ok "$KDIR/freshness_legs.json")"; [ "$n" = 56 ] || stop "!! [3/5] the new file does not read as 56 legs: ${n:0:120} - nothing changed"
say "   [3/5] the new file reads as 56 legs, every name once"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$F" "$B" && chmod 600 "$B" && [ "$(m5 "$B")" = "$WAS" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$F" "$KDIR/freshness_legs.json" "$F" && [ "$(m5 "$F")" = "$NOW" ] || restore "[4/5] the file did not read back"
L="$(cd "$SCR" && TZ=Asia/Kolkata "$SPY" -B "$FRESH" list 2>&1)"; echo "$L" | grep -q "56 leg(s) declared" || restore "[4/5] freshness.py list: $(echo "$L" | tail -1 | cut -c1-120)"
(cd "$SCR" && TZ=Asia/Kolkata "$SPY" -B "$FRESH" check >/dev/null 2>&1); R=$?
[ $R -le 1 ] || restore "[4/5] freshness.py check ended with code $R"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: freshness_legs.json ${NOW:0:8} (backup .bak_S1560_1af9d5a5); the health check ran"
V="$("$SPY" -B -c 'import json,sys
R=json.load(open(sys.argv[1]))["legs"]
print(" . ".join("%s %s (%s)" % (r["name"], r["verdict"], r.get("age_words") or "-") for r in R if r["name"] in ("DTH laptop heartbeat","lab journey tick")))' "$OUTJ" 2>&1)"
echo "$V" | grep -q "DTH laptop heartbeat" && echo "$V" | grep -q "lab journey tick" || restore "[5/5] the two legs are not on the page: ${V:0:120}"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
P="$($PLAN_CMD 2>&1 | tail -1)"
say "   [5/5] on the page: $V . the plan card: ${P:0:80}"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
