#!/bin/bash
# rehearse_s1637.sh -- the installer on a made-up root (the parent, S779). bash rehearse_s1637.sh <kit dir> <deploy_kits dir> <live finance dir>
set -u
KD="$1"; DK="$2"; LIVE="$3"; R="$(mktemp -d /tmp/r1637.XXXXXX)"
mk() { rm -rf "$R/root" "$R/kits"; mkdir -p "$R/root/finance" "$R/deploy" "$R/kits"; \cp -p "$LIVE"/*.py "$LIVE"/pulse_mark.sh "$R/root/finance/" 2>/dev/null
  for k in S1636_NIGHTLY_PUSH S1632_DOCTOR_MAILS S1627_DOCTOR_WIDE S1623_DOCTOR_RING; do \cp -r "$DK/$k" "$R/kits/"; done; \cp -r "$KD" "$R/kits/S1637_DOCTOR_MESSAGES"; }
h200() { echo 200; }; export -f h200
lg() { echo "doctor_core mounted S1621"; }; export -f lg
run() { (cd "$R/kits/S1637_DOCTOR_MESSAGES" && env ROOT="$R/root" SPY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true HEALTH_CMD=h200 LOG_CMD=lg NAP=0 \
   TMPROOT="$R" "$@" bash install_S1637_DOCTOR_MESSAGES.sh ${ARG:-} 2>&1 | tail -3); }
c8() { md5sum "$R/root/finance/doctor_core.py" | cut -c1-8; }
mk; echo "== dry";   DRYOUT="$(run DRY=1)"; echo "$DRYOUT"; echo "   file $(c8)"
echo "== install"; run; echo "   file $(c8)"
echo "== again";   run; echo "   file $(c8)"
echo "== undo";    ARG=--undo run; echo "   file $(c8)"
echo "== undo2";   ARG=--undo run; echo "   file $(c8)"
echo "== red4";    run FORCE_RED_AT=4; echo "   file $(c8)"
echo "== red5";    run FORCE_RED_AT=5; echo "   file $(c8)"
echo "== kill4";   run FORCE_KILL_AT=4; echo "   file $(c8)"
echo "== reinstall"; run; echo "   file $(c8)"
echo "== drift";   mk; echo "# drift" >> "$R/root/finance/doctor_core.py"; run; echo "   file $(c8)"
echo "== corrupt kit"; mk; echo x >> "$R/kits/S1637_DOCTOR_MESSAGES/walk_s1637.py"; run; echo "   file $(c8)"
echo "== lock held"; mk; mkdir "$R/deploy/.lock"; run; echo "   file $(c8)"; ls "$R/deploy/.lock" >/dev/null 2>&1 && echo "   lock left as found"
rm -rf "$R"
