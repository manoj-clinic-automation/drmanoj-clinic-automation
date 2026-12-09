#!/bin/bash
# install_S1203_LAB_GO_LIVE.sh -- S1203 (NK Pathology, S664, 09-Dec-2026; K3's go-live, his word 05:50 'Ranjit login done, stamp
#   number set'; drill_S1199 PASS 03:20). The lab staff app (/finance/lab/subah -- the morning list, the discharge with its stamp
#   number; lab_staff.py, S1198) is switched ON for the lab staff, and their portal gets a 'Lab' tile.
#   FILES (THE PARENT'S, under PLANNED planned_S661_k3): /root/portal/portal.py cde012ce -> TO (one block before __main__: the tile, granted
#   by name, drawn only while lab.staff.on = 1, read read-only from finance.db, fail closed) . /root/portal/tile_grants.json v52
#   151c1bad -> v53 (sukhveer's extra + Lab; a new entry ranjit with sukhveer's mask + Lab). clinic-portal restarted (seconds).
#   DATA: finance settings lab.staff.logins -> ranjit,sukhveer (the login is RANJIT) . lab.staff.on -> 1; the values before kept in
#   /root/finance/lab_staff_settings.bak_S1203.json and put back by any red and by --undo.
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1203.py remakes both TOs from the live bytes; walk_s1203 green on the real portal
#   (a made-up user store and finance setting; switch on, off, unreadable), RED on the live code (the control)  [4/6] backups, place,
#   read back; the two settings  [5/6] restart, health, the doors, the log, the settings read back  [6/6] ON. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1203_LAB_GO_LIVE/install_S1203_LAB_GO_LIVE.sh --undo
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1203kit && \cp -rp /root/deploy/repo/deploy_kits/S1203_LAB_GO_LIVE /tmp/s1203kit && bash /tmp/s1203kit/install_S1203_LAB_GO_LIVE.sh
set -u
KIT="S1203_LAB_GO_LIVE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; PD="${PD:-$ROOT/portal}"; WD="${WD:-$ROOT/wa}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; FPY="${FPY:-/usr/bin/python3}"
FIN="${FIN:-$ROOT/finance}"; FDB="${FDB:-$FIN/finance.db}"; SBAK="$FIN/lab_staff_settings.bak_S1203.json"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="portal.py tile_grants.json"
declare -A FROM=( [portal.py]=cde012ce [tile_grants.json]=151c1bad )
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1203_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "$PD/$1"; }
bak() { echo "$PD/$1.bak_S1203_${FROM[$1]}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
BADRE='/portal\.py", line|portal S1203|ungrouped tile'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1203"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
sets() { "$FPY" -B - "$FDB" "$@" <<'PY'
import json, sqlite3, sys, time
db, act = sys.argv[1], sys.argv[2]
c = sqlite3.connect(db, timeout=30, isolation_level=None)
K = ("lab.staff.on", "lab.staff.logins")
def now():
    return dict((k, (c.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone() or [None])[0]) for k in K)
if act == "read":
    print(json.dumps(now(), sort_keys=True)); sys.exit(0)
c.execute("BEGIN IMMEDIATE")
if act == "save":
    open(sys.argv[3], "w").write(json.dumps(now(), sort_keys=True)); c.execute("COMMIT"); print("saved"); sys.exit(0)
if act == "on":
    for k, v in (("lab.staff.logins", "ranjit,sukhveer"), ("lab.staff.on", "1")):
        if c.execute("UPDATE setting SET value=? WHERE key=?", (v, k)).rowcount == 0:
            c.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?)", (k, v, "S1203 (NK Pathology)"))
elif act == "back":
    old = json.load(open(sys.argv[3]))
    for k in K:
        if old.get(k) is None:
            c.execute("DELETE FROM setting WHERE key=?", (k,))
        else:
            c.execute("UPDATE setting SET value=? WHERE key=?", (old[k], k))
c.execute("COMMIT")
print(json.dumps(now(), sort_keys=True))
PY
}
SET_CHANGED=0
set_back() { [ "$SET_CHANGED" = 1 ] || return 0; [ -s "$SBAK" ] && sets back "$SBAK" >/dev/null 2>&1 && SET_CHANGED=0 && say "   settings back: $(sets read)"; }
put_back() { local ok=0 f
  for f in $FILES; do
    [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(live "$f")" "$(bak "$f")" && [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(live "$f")")"; ok=1; fi
  done; [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restart() { "$SYSTEMCTL" restart "$PSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; set_back; restart || true
  say "   restarted: portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && { [ "$CHANGED" = 1 ] || [ "$SET_CHANGED" = 1 ]; }; then say "!! the run ended before its proof - putting back"; put_back; set_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$PD/.portal.py.s1203" "$PD/.tile_grants.json.s1203"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { mkdir -p "$1/portal" "$1/wa"; \cp -p "$PD"/*.py "$PD"/*.html "$PD"/*.js "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' -o -name 'clinic_users.json' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$(live portal.py)")" = "${FROM[portal.py]}" ] && [ "$(m8 "$(live tile_grants.json)")" = "${FROM[tile_grants.json]}" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for f in $FILES; do h="$(m5 "$(live "$f")")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1203's (a later change?) - not undoing. Tell Claude."
    [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  if [ -s "$SBAK" ]; then SET_CHANGED=1; set_back; fi
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$PPORT" /portal/health)"; sleep "${NAP:-3}"
  bad=$(flog | grep -E "$BADRE" | head -1); FINISHED=1; release
  [ "$h1" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but portal $h1 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (portal restarted, health $h1, the log clean; lab settings $(sets read)). The lab staff app is off again."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - STOP. Tell Claude."
[ -s "$FDB" ] || stop "!! [2/6] $FDB is not there - STOP. Tell Claude."
S0="$(sets read 2>&1)" || stop "!! [2/6] the finance settings cannot be read ($S0) - STOP. Tell Claude."
[ "$(m5 "$(live portal.py)")" = "$(pin to/portal.py)" ] && [ "$(m5 "$(live tile_grants.json)")" = "$(pin to/tile_grants.json)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$(live "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(live "$f") is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: portal.py ${FROM[portal.py]} . tile_grants.json ${FROM[tile_grants.json]} (v52) . lab settings $S0"
py "$VPY" "$KDIR/make_s1203.py" "$(live portal.py)" "$(live tile_grants.json)" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1203.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new"; lay "$SCR/old"
[ -f "$SCR/old/portal/portal.py" ] && [ -f "$SCR/old/portal/tile_grants.json" ] || stop "!! [3/6] could not lay out the walk - nothing installed"
\cp "$KDIR/to/portal.py" "$KDIR/to/tile_grants.json" "$SCR/new/portal/"
(cd "$SCR" && "$VPY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/portal/portal.py") || stop "!! [3/6] portal.py does not compile - nothing installed"
"$VPY" -c 'import json,sys; json.load(open(sys.argv[1]))' "$KDIR/to/tile_grants.json" || stop "!! [3/6] the kit's tile_grants.json does not read - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s1203.py" "$SCR/new" "$SCR/old" "$SCR/wn")"
  WC="$(py "$VPY" "$KDIR/walk_s1203.py" "$SCR/old" "$SCR/old" "$SCR/wo")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error|HALF" | head -8; stop "!! [3/6] walk_s1203 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); both TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
p0=$(hz "$PPORT" /portal/health); [ "$p0" = 200 ] || stop "!! [4/6] before the install portal health $p0 - nothing installed"
for f in $FILES; do \cp -p "$(live "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
sets save "$SBAK" >/dev/null && chmod 600 "$SBAK" && [ -s "$SBAK" ] || stop "!! [4/6] the lab settings could not be kept - nothing placed"
CHANGED=1
for f in tile_grants.json portal.py; do swap_in "$(live "$f")" "$KDIR/to/$f" && [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
SET_CHANGED=1; S1="$(sets on 2>&1)" || restore "[4/6] the lab settings: $S1"
say "   [4/6] placed and read back: portal.py $(m8 "$(live portal.py)") . tile_grants.json $(m8 "$(live tile_grants.json)") (v53) (backups kept); lab settings $S1 (before kept)"
T0="$(date +%s)"; restart || restore "the restart of $PSVC"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "portal health $c2 after the restart"
for u in /portal /portal/login; do d=$(door "$PPORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -E "$BADRE" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
S2="$(sets read)"; [ "$S2" = '{"lab.staff.logins": "ranjit,sukhveer", "lab.staff.on": "1"}' ] || restore "[5/6] the lab settings read back $S2"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): health $c2 . the portal and its sign-in answer . the log clean"
FINISHED=1; CHANGED=0; SET_CHANGED=0; release
say "   [6/6] ON: the lab staff app for ranjit and sukhveer -- their portal's Lab tile (https://followup.dr-manoj.in/finance/lab/subah)"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1203_LAB_GO_LIVE.sh --undo"
