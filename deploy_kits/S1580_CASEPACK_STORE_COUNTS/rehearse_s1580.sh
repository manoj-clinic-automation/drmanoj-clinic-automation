#!/bin/bash
# rehearse_s1580.sh <kit dir> <live casepack_page.html at the FROM> <scratch> -- the installer on a MADE-UP root (the device VM), walks stubbed.
set -u
K0="$1"; P="$2"; S="$3"; R="$S/rehearse_root"; K="$S/kitcopy"; rm -rf "$K"; \cp -rp "$K0" "$K"; rm -rf "$R"; mkdir -p "$R/wa/casepack" "$R/wa/venv/bin" "$R/finance" "$R/deploy"
\cp -p "$P" "$R/wa/casepack/casepack_page.html"; printf 'x' > "$R/finance/ot_library.py"; : > "$R/finance/finance.db"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
OTL=$(md5sum "$R/finance/ot_library.py" | cut -c1-8)
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$1" = new ]; then echo "RESULT S1580 8/8"; else echo "RESULT S1580 3/8"; fi; }; export -f walk_ok
sed -i "s/^FROM=8dfb1ede; OTL=16dd9657/FROM=8dfb1ede; OTL=$OTL/" "$K/install_S1580_CASEPACK_STORE_COUNTS.sh"; (cd "$K" && md5sum KIT_ID.txt README.md TO_PINS.md5 install_S1580_CASEPACK_STORE_COUNTS.sh make_s1580.py block_casepack_s1580.html walk_s1580.py walk_s1580_browser.py srv_s1580.py rehearse_s1580.sh to/casepack_page.html > SUMS.md5)
E=(ROOT="$R" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" WALK_CMD=walk_ok HEALTH_CMD=ok200 NAP=0 TMPDIR="$S" TMPROOT="$S")
run() { env "${E[@]}" LOG_CMD="${LOGC:-true}" "$@" bash "$K/install_S1580_CASEPACK_STORE_COUNTS.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { md5sum "$R/wa/casepack/casepack_page.html" | cut -c1-8; }
echo "0 ground   : $(m8)"
echo "1 dry      : $(run DRY=1) -> $(m8)"
echo "2 install  : $(run) -> $(m8)"
echo "3 again    : $(run) -> $(m8)"
echo "4 undo     : $(ARG=--undo run) -> $(m8)"
echo "5 red at 4 : $(run FORCE_RED_AT=4) -> $(m8)"
echo "6 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "7 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "8 bad log  : $(LOGC='echo Traceback casepack error' run) -> $(m8)"
mv "$R/finance/ot_library.py" "$R/finance/x"; echo "9 no S1575 : $(run) -> $(m8)"; mv "$R/finance/x" "$R/finance/ot_library.py"
echo "x" >> "$R/wa/casepack/casepack_page.html"; echo "10 drifted : $(run) -> $(m8)"
rm -rf "$R" "$K"
