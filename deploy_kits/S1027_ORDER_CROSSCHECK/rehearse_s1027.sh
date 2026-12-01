#!/bin/bash
# rehearse_s1027.sh -- kit S1027: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo (settings back, files back) · reinstall · undo refused while today's OK is in · undo refused after a
# later change · a wrong FROM refused · an order_road.py already there refused.
# usage: [ONLY="1 2 .."] bash rehearse_s1027.sh <app dir: the FROM finance files (with spine/)> <finance.db copy> <spine.db>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"; SPC="$3"
R=$(mktemp -d /tmp/s1027_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/spine" "$R/root/deploy" "$R/root/shared"
  cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/order_road.py"; cp "$DBC" "$R/root/finance/finance.db"; cp "$SPC" "$R/root/finance/spine/spine.db"; }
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
I="$KDIR/install_S1027_ORDER_CROSSCHECK.sh"; U="$KDIR/undo_s1027.sh"
sv() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); r=c.execute(\"SELECT value FROM setting WHERE key=?\", (sys.argv[2],)).fetchone(); print(r[0] if r else '-')" "$R/root/finance/finance.db" "$1"; }
same() { for f in order_sheet.py order_d1053.py order_today.py darpan_kal.py darpan_kal.html order_rules.py; do cmp -s "$APPF/$f" "$R/root/finance/$f" || return 1; done
  [ ! -e "$R/root/finance/order_road.py" ] && [ "$(sv sysorder.road_on)" = - ] && [ "$(sv sysorder.s1027_was)" = - ] && [ "$(sv sysorder.push_to)" = "$P0" ]; }
P0=$(python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); r=c.execute(\"SELECT value FROM setting WHERE key='sysorder.push_to'\").fetchone(); print(r[0] if r else '-')" "$DBC")
st() { case " ${ONLY:-1 2 3 4 5 6} " in *" $1 "*) return 0;; *) return 1;; esac; }
if st 1; then mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"; fi
if st 2; then mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [4/6]: everything put back"; fi
if st 3; then mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [5/6]: everything put back (files, settings)"; fi
if st 4; then mk; out=$(bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "INSTALLED" && ! same && [ "$(sv sysorder.road_on)" = 1 ] && [ "$(sv sysorder.ready_at)" = 09:30 ]
  ok $? "install (files placed, the settings set)"
  out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
  out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: files back, order_road.py gone, the settings back"; fi
if st 5; then mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
  python3 -c "import sqlite3,sys,datetime as d; c=sqlite3.connect(sys.argv[1]); c.execute(\"INSERT INTO order_day_road (day, road, by, at, note) VALUES (?,?,?,?,?)\", (d.date.today().isoformat(),'darpan','darpan',d.datetime.now().isoformat(),'{}')); c.commit()" "$R/root/finance/finance.db"
  out=$(bash "$U" 2>&1); echo "$out" | grep -q "unset refused" && [ -e "$R/root/finance/order_road.py" ]; ok $? "undo refused while today's OK is in, nothing undone"
  python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"DELETE FROM order_day_road\"); c.commit()" "$R/root/finance/finance.db"
  echo "# a later kit" >> "$R/root/finance/order_today.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"; fi
if st 6; then mk; echo "# drift" >> "$R/root/finance/order_sheet.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/finance/order_road.py" ]; ok $? "a wrong FROM refused, nothing placed"
  mk; echo "# someone's" > "$R/root/finance/order_road.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "already exists"; ok $? "an order_road.py already there refused"; fi
rm -rf "$R"
echo "S1027 rehearsal $PASS/$((PASS+FAILN))"
