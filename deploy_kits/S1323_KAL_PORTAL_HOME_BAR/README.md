# S1323_KAL_PORTAL_HOME_BAR (S687, Sanjeevni, 14-Dec-2026)
The parent's ask (board message parent_S697_bhawna_home_sanjeevni), his word 09:39: Kal ka hisaab (/finance/darpan/kal) carries the fixed
green "Portal home" bar at the top, as on his FINAL mock-up M2RCeCApPEmLUaUe96GUxZ (board "Inside any page"), so Dr Bhawna can always get back home.
- finance/darpan_kal.html 3120d547 -> 6857d462: one style block (bar fixed at top, z-index 9 -- under the order sheet 10 and the message line 20;
  body padded 74 px) + one bar line after <body> (house icon, "Portal home" -> /portal/, "Kal ka hisaab"). Nothing else changes.
- Shown to every login (Darpan, Dr Bhawna, him). No floating bottom button: the page already has fixed bottom bars.
- No restart: darpan_kal.py serves the file from disk on every request.
- Walk 7/7; old page 1/7 (6 red, the control); mutants m1-m4 each red. Preview injected live in his browser: bar 0-64 px, title clears it, stays at 0 after a scroll.
- Undo: undo_s1323.sh (backup .bak_S1323_3120d547).
