#!/bin/bash
# rehearse_s1658.sh -- the installer on a made-up root.   bash rehearse_s1658.sh <live job_marks.py 448c7758> <S1639 kit folder>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$(readlink -f "$1")"; K39="$(readlink -f "$2")"
R="$(mktemp -d /tmp/s1658_reh.XXXXXX)"; P=0; N=0
ok() { N=$((N+1)); if eval "$2"; then P=$((P+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
fresh() { rm -rf "$R/fin" "$R/lock"; mkdir -p "$R/fin/pulse"; \cp "$LIVE" "$R/fin/job_marks.py"; }
inst() { (FIN="$R/fin" PY="$(command -v python3)" LOCK="$R/lock" TMPROOT="$R" K39="$K39" bash "$KDIR/install_S1658_JOB_EXITS_AND_CAUSES.sh" "$@" 2>&1); }
TO="$(awk '$2=="job_marks.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { md5sum "$1" | awk '{print $1}'; }
fresh; O="$(DRY=1 inst)"; ok "R01 dry: green, nothing placed" '[[ "$O" == *"DRY ok"* ]] && [ "$(m5 "$R/fin/job_marks.py")" = "$(m5 "$LIVE")" ] && [ ! -e "$R/fin/pulse/rules.json" ]'
O="$(inst)"; ok "R02 install, no rules.json before: made with the two keys" '[[ "$O" == *"INSTALLED"* ]] && [ "$(m5 "$R/fin/job_marks.py")" = "$TO" ] && grep -q "bank_match.py.2" "$R/fin/pulse/rules.json"'
O="$(inst)"; ok "R03 again: ALREADY" '[[ "$O" == *"ALREADY"* ]]'
O="$(inst --undo)"; ok "R04 undo: the live file back, the file this kit made gone" '[[ "$O" == *"UNDONE"* ]] && [ "$(m5 "$R/fin/job_marks.py")" = "$(m5 "$LIVE")" ] && [ ! -e "$R/fin/pulse/rules.json" ]'
O="$(inst --undo)"; ok "R05 undo again: nothing to undo" '[[ "$O" == *"not installed"* ]]'
fresh; echo '{"s1": ["x.py"], "ok_exit": {"other.py": [2], "bank_match.py": [4]}}' > "$R/fin/pulse/rules.json"; O="$(inst)"
ok "R06 an existing rules.json: its keys kept, 3 added" 'python3 -c "import json,sys; x=json.load(open(sys.argv[1])); assert x[\"s1\"]==[\"x.py\"] and x[\"ok_exit\"][\"other.py\"]==[2] and x[\"ok_exit\"][\"bank_match.py\"]==[3,4] and x[\"ok_exit\"][\"bank_match.py.2\"]==[3]" "$R/fin/pulse/rules.json"'
O="$(inst --undo)"; ok "R07 undo: only the 3s taken out" 'python3 -c "import json,sys; x=json.load(open(sys.argv[1])); assert x[\"s1\"]==[\"x.py\"] and x[\"ok_exit\"]=={\"other.py\":[2],\"bank_match.py\":[4]}" "$R/fin/pulse/rules.json"'
fresh; O="$(FORCE_RED_AT=4 inst)"; ok "R08 red at [4/5]: put back" '[[ "$O" == *"back: 448c7758"* ]] && [ "$(m5 "$R/fin/job_marks.py")" = "$(m5 "$LIVE")" ] && [ ! -e "$R/fin/pulse/rules.json" ]'
fresh; O="$(FORCE_KILL_AT=4 inst)"; ok "R09 killed at [4/5]: put back, no lock" '[ "$(m5 "$R/fin/job_marks.py")" = "$(m5 "$LIVE")" ] && [ ! -d "$R/lock" ] && [ ! -e "$R/fin/pulse/rules.json" ]'
fresh; echo "# drift" >> "$R/fin/job_marks.py"; O="$(inst)"; ok "R10 a drifted live file: stop, untouched" '[[ "$O" == *"changed after this kit"* ]] && tail -1 "$R/fin/job_marks.py" | grep -q drift'
fresh; echo "not json" > "$R/fin/pulse/rules.json"; O="$(inst)"; ok "R11 a broken rules.json: stop, untouched" '[[ "$O" == *"not a readable JSON"* ]] && [ "$(cat "$R/fin/pulse/rules.json")" = "not json" ]'
fresh; mkdir "$R/lock"; O="$(inst)"; ok "R12 the lock held: stop" '[[ "$O" == *"another build holds"* ]]'; rmdir "$R/lock"
rm -rf "$R"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
echo "RESULT rehearse_s1658 $P/$N"
