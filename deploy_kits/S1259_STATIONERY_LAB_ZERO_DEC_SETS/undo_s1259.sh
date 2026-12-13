#!/bin/bash
# undo_s1259.sh -- takes kit S1259's data change back exactly: the 0 counts deleted, the set-aside shelf counts the Lab's again,
# the three 'issued, no stock moved' December rows deleted. (A copy of assets.db taken before the step: assets.db.bak_S1259_*.)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
(cd /tmp && "$APY" -B "$KDIR/step_s1259.py" "$ADB" undo)
