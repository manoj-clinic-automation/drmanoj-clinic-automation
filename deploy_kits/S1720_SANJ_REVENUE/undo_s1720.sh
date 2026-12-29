#!/bin/bash
# undo_s1720.sh -- S1720_SANJ_REVENUE taken back: sanjeevni_day.py back to f3d7fae5, the Hub page back to 74424710, sanjeevni_revenue.py taken off,
# its crontab line out, the two FIGURE tables (sanj_rev_month, sanj_rev_line -- made again by the nightly) dropped, finance restarted.
# His own entries are KEPT: sanj_expense, sanj_expense_head, sanj_rev_setting and the papers in /root/finance/sanj_expense_papers/.
# Quicker without a restart: touch /root/finance/_off/S1720_SANJ_REVENUE (the nightly stops; the page stays).
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; FPY="${FPY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; MARK="# S1720_SANJ_REVENUE"
cr_read() { if [ -n "${CRONTAB_FILE:-}" ]; then cat "$CRONTAB_FILE" 2>/dev/null; else crontab -l 2>/dev/null; fi; }
cr_write() { if [ -n "${CRONTAB_FILE:-}" ]; then cat > "$CRONTAB_FILE"; else crontab -; fi; }
b="$FIN/sanjeevni_day.py.bak_S1720_f3d7fae5"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = f3d7fae5 ]; then cat "$b" > "$FIN/sanjeevni_day.py" && echo "sanjeevni_day.py back to f3d7fae5"
else echo "no S1720 backup of sanjeevni_day.py - left as it is ($(md5sum "$FIN/sanjeevni_day.py" | cut -c1-8))"; fi
b="$FIN/finance_ui/finance_approvals.html.bak_S1720_74424710"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 74424710 ]; then cat "$b" > "$FIN/finance_ui/finance_approvals.html" && echo "the Hub page back to 74424710"
else echo "no S1720 backup of the Hub page - left as it is ($(md5sum "$FIN/finance_ui/finance_approvals.html" | cut -c1-8))"; fi
if [ -f "$FIN/sanjeevni_revenue.py" ]; then mv -f "$FIN/sanjeevni_revenue.py" "$FIN/sanjeevni_revenue.py.off_S1720" && chmod 600 "$FIN/sanjeevni_revenue.py.off_S1720" \
  && echo "sanjeevni_revenue.py taken off (kept as sanjeevni_revenue.py.off_S1720)"; fi
CUR="$(cr_read)"
if echo "$CUR" | grep -qF "$MARK"; then echo "$CUR" | grep -vF "$MARK" | cr_write && echo "the crontab line $MARK removed"; else echo "no crontab line $MARK"; fi
if [ -f "$LIVE_DB" ]; then (cd /tmp && "$FPY" -B -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute('DROP TABLE IF EXISTS sanj_rev_line'); c.execute('DROP TABLE IF EXISTS sanj_rev_month'); c.commit(); print('sanj_rev_month and sanj_rev_line dropped (his expense entries kept)')" "$LIVE_DB"); fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
