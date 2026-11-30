#!/bin/bash
# rehearse_s1024.sh -- kit S1024: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo (row out, files back) · reinstall · undo refused after a later change · a wrong FROM refused ·
# an ortho_par.py already there refused.
# usage: [ONLY="1 2 .."] bash rehearse_s1024.sh <app dir: the FROM finance files> <finance.db copy> <spine.db>   (steps 1-6, each on its own root)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"; SPC="$3"
R=$(mktemp -d /tmp/s1024_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/spine" "$R/root/deploy" "$R/root/shared"
  cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/ortho_par.py"; cp "$DBC" "$R/root/finance/finance.db"; cp "$SPC" "$R/root/finance/spine/spine.db"; }
cat > "$R/fsys" <<'C'
#!/bin/bash
echo "$@" >> "$SYSLOG"; exit 0
C
cat > "$R/fhz" <<'C'
#!/bin/bash
echo 200
C
cat > "$R/fdoor" <<'C'
#!/bin/bash
echo 302
C
cat > "$R/flog" <<'C'
#!/bin/bash
true
C
chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1024_ORTHO_PAR.sh"; U="$KDIR/undo_s1024.sh"
rows() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute(\"SELECT COUNT(*) FROM order_supplier_rule WHERE note LIKE 'S1024%'\").fetchone()[0] if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='order_supplier_rule'\").fetchone() else 0)" "$R/root/finance/finance.db"; }
same() { cmp -s "$APPF/order_rules.py" "$R/root/finance/order_rules.py" && [ ! -e "$R/root/finance/ortho_par.py" ] && [ "$(rows)" = 0 ]; }
st() { case " ${ONLY:-1 2 3 4 5 6} " in *" $1 "*) return 0;; *) return 1;; esac; }
if st 1; then mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"; fi
if st 2; then mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [4/6]: everything put back"; fi
if st 3; then mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [5/6]: everything put back (files, row)"; fi
if st 4; then mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && ! same && [ "$(rows)" = 1 ]; ok $? "install (files placed, the row made)"
  out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
  out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: files back, ortho_par.py gone, the row out"; fi
if st 5; then mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(rows)" = 1 ]; ok $? "reinstall"
  echo "# a later kit" >> "$R/root/finance/order_rules.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"; fi
if st 6; then mk; echo "# drift" >> "$R/root/finance/order_rules.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/finance/ortho_par.py" ]; ok $? "a wrong FROM refused, nothing placed"
  mk; echo "# someone's" > "$R/root/finance/ortho_par.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "already exists"; ok $? "an ortho_par.py already there refused"; fi
rm -rf "$R"
echo "S1024 rehearsal $PASS/$((PASS+FAILN))"
