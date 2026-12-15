#!/bin/bash
# undo_s1380.sh -- the Vaapsi Desk page as it was before S1380. No restart needed. (The duty map's two rows stay retired until told.)
L="${ROOT:-/root}/finance/returns_desk.html"; B="$L.bak_S1380_4d6f2161"
[ -s "$B" ] && \cp -p "$B" "$L" && echo "returns_desk.html restored ($(md5sum "$L" | cut -c1-8))"
