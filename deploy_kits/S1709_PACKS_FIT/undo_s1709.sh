#!/bin/bash
# undo_s1709.sh -- S1709_PACKS_FIT back out: packs.html from its backup (S1708's 7c6e0b30), clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/packs.html.bak_S1709_7c6e0b30"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/packs.html" && echo "packs.html restored ($(md5sum "$ROOT/finance/packs.html" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
