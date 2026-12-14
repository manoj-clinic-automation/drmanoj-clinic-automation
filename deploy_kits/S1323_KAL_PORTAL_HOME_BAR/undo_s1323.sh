#!/bin/bash
# undo_s1323.sh -- S1323_KAL_PORTAL_HOME_BAR back out: darpan_kal.html from its backup (no restart: the page is read on every request).
ROOT="${ROOT:-/root}"
B="$ROOT/finance/darpan_kal.html.bak_S1323_3120d547"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/darpan_kal.html" && echo "darpan_kal.html restored ($(md5sum "$ROOT/finance/darpan_kal.html" | cut -c1-8))"
