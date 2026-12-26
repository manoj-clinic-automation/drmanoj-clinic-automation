#!/bin/bash
# rehearse_s1655.sh -- the installer of S1655_LOGIN_WALK on a made-up root (never the box): a fake crontab, a fake lock, a loopback web
# server for the probe, the given clinic_sso.py and doctor_core.py.   bash rehearse_s1655.sh <clinic_sso.py> <doctor_core.py>
# Prints one line per case and 'RESULT rehearse_s1655 n/m'.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; SSO="$(readlink -f "$1")"; DOC="$(readlink -f "$2")"
R="$(mktemp -d /tmp/s1655_reh.XXXXXX)"; P=0; N=0
ok() { N=$((N+1)); if eval "$2"; then P=$((P+1)); echo "PASS $1"; else echo "FAIL $1"; fi; }
cat > "$R/srv.py" <<'EOF'
import http.server, sys
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        code = int(sys.argv[2])
        b = ("<html><head><title>Portal</title></head><body><h1>Portal</h1><p>the owner's tiles, made up for the rehearsal</p>"
             "<a href='/finance/okpage'>o</a></body></html>").encode()
        self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
s = http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), H); s.serve_forever()
EOF
python3 "$R/srv.py" 18655 200 & S1=$!; python3 "$R/srv.py" 18656 403 & S2=$!; sleep 1
fresh() { rm -rf "$R/root"; mkdir -p "$R/root/portal" "$R/root/finance/logs" "$R/root/deploy"
  \cp "$SSO" "$R/root/portal/clinic_sso.py"; \cp "$DOC" "$R/root/finance/doctor_core.py"
  echo '{"epoch": 1, "users": {"manoj": {"role": "doctor", "active": true}}}' > "$R/root/portal/clinic_users.json"
  echo 'CLINIC_SSO_SECRET = "rehearsal"' > "$R/root/portal/portal_config.py"
  printf '#!/bin/sh\nexit 0\n' > "$R/root/finance/pulse_mark.sh"; chmod +x "$R/root/finance/pulse_mark.sh"
  printf '7 1 * * * echo one # A\n9 2 * * * echo two # B\n' > "$R/cron.txt"; rm -rf "$R/lock"; }
cat > "$R/crontab" <<EOF
#!/bin/sh
if [ "\${1:-}" = "-l" ]; then cat "$R/cron.txt"; else cat "\$1" > "$R/cron.txt"; fi
EOF
chmod +x "$R/crontab"
inst() { (PORTAL="$R/root/portal" FIN="$R/root/finance" PY="$(command -v python3)" LOCK="$R/lock" CRONTAB="$R/crontab" TMPROOT="$R" \
  WALK_TLS=0 WALK_CONNECT="127.0.0.1:${PORTN:-18655}" WALK_DBS="$R/none/*.db" DOCTOR_DB="$R/root/finance/finance.db" bash "$KDIR/install_S1655_LOGIN_WALK.sh" "$@" 2>&1); }
cronlines() { grep -c "S1655_LOGIN_WALK" "$R/cron.txt"; }
fresh; O="$(DRY=1 inst)"; ok "R01 dry: green, nothing placed" '[[ "$O" == *"DRY ok"* ]] && [ ! -e "$R/root/portal/login_walk.py" ] && [ "$(cronlines)" = 0 ]'
O="$(inst)"; ok "R02 install: file, config, one cron line, the probe ok" '[[ "$O" == *"INSTALLED"* ]] && [[ "$O" == *"PROBE ok 200"* ]] && [ -f "$R/root/portal/login_walk.py" ] && [ -f "$R/root/portal/login_walk_config.json" ] && [ "$(cronlines)" = 1 ] && [ "$(wc -l < "$R/cron.txt")" = 3 ]'
ok "R03 the cron line carries the run mark and the timeout" 'grep -q "timeout 1800 .*login_walk.py --run .*pulse_mark.sh login_walk.py \$? # S1655_LOGIN_WALK" "$R/cron.txt"'
O="$(inst)"; ok "R04 again: ALREADY, nothing doubled" '[[ "$O" == *"ALREADY"* ]] && [ "$(cronlines)" = 1 ]'
O="$(inst --undo)"; ok "R05 undo: no file, no line, the others kept" '[[ "$O" == *"UNDONE"* ]] && [ ! -e "$R/root/portal/login_walk.py" ] && [ "$(cronlines)" = 0 ] && [ "$(wc -l < "$R/cron.txt")" = 2 ]'
O="$(inst --undo)"; ok "R06 undo again: nothing to undo" '[[ "$O" == *"not installed"* ]]'
fresh; O="$(FORCE_RED_AT=4 inst)"; ok "R07 red at [4/5]: put back" '[[ "$O" == *"put back"* ]] && [ ! -e "$R/root/portal/login_walk.py" ] && [ "$(cronlines)" = 0 ] && [ ! -e "$R/root/portal/login_walk_config.json" ]'
fresh; O="$(FORCE_KILL_AT=4 inst)"; ok "R08 killed at [4/5]: put back" '[ ! -e "$R/root/portal/login_walk.py" ] && [ "$(cronlines)" = 0 ] && [ ! -d "$R/lock" ]'
fresh; O="$(PORTN=18656 inst)"; ok "R09 the probe refused (403): put back" '[[ "$O" == *"[5/5] the probe did not open"* ]] && [ ! -e "$R/root/portal/login_walk.py" ] && [ "$(cronlines)" = 0 ]'
fresh; O="$(PORTN=18657 inst)"; ok "R10 no web server: put back" '[[ "$O" == *"RED"* ]] && [ ! -e "$R/root/portal/login_walk.py" ] && [ "$(cronlines)" = 0 ]'
fresh; rm "$R/root/portal/portal_config.py"; O="$(inst)"; ok "R11 no portal_config.py: stop, nothing changed" '[[ "$O" == *"[2/5]"*"not there"* ]] && [ ! -e "$R/root/portal/login_walk.py" ]'
fresh; echo "x" > "$R/root/portal/login_walk.py"; O="$(inst)"; ok "R12 a foreign login_walk.py: stop, untouched" '[[ "$O" == *"is not this kit"* ]] && [ "$(cat "$R/root/portal/login_walk.py")" = x ]'
fresh; sed -i 's/^def reconcile(con, check, items/def reconcile_old(con, check, items/' "$R/root/finance/doctor_core.py"; O="$(inst)"; ok "R13 doctor_core without reconcile(): stop" '[[ "$O" == *"no reconcile()"* ]] && [ ! -e "$R/root/portal/login_walk.py" ]'
fresh; mkdir "$R/lock"; O="$(inst)"; ok "R14 the build lock held: stop, nothing changed" '[[ "$O" == *"another build holds"* ]] && [ ! -e "$R/root/portal/login_walk.py" ]'; rmdir "$R/lock"
fresh; echo '{"keep": 1}' > "$R/root/portal/login_walk_config.json"; O="$(inst)"; ok "R15 an existing config is kept" '[[ "$O" == *"config kept"* ]] && grep -q keep "$R/root/portal/login_walk_config.json"'
fresh; \cp -r "$KDIR" "$R/kitcopy"; echo "# x" >> "$R/kitcopy/to/login_walk.py"
O="$(PORTAL="$R/root/portal" FIN="$R/root/finance" PY="$(command -v python3)" LOCK="$R/lock" CRONTAB="$R/crontab" TMPROOT="$R" bash "$R/kitcopy/install_S1655_LOGIN_WALK.sh" 2>&1)"
ok "R16 a changed kit file: the sums gate stops it" '[[ "$O" == *"SUMS.md5 gate failed"* ]] && [ ! -e "$R/root/portal/login_walk.py" ]'
kill $S1 $S2 2>/dev/null; wait 2>/dev/null; rm -rf "$R"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
echo "RESULT rehearse_s1655 $P/$N"
