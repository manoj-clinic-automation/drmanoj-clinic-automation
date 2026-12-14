# S1331_CASH_CARD_EMBED (the parent, S704, 14-Dec-2026)
Sanjeevni's one "Sanjeevni cash" card (kit S1328, served at /finance/darpan/kal/card) now sits:
1. on Dr Bhawna's home (/finance/mine) in place of the old "Sanjeevni cash -- receive" tile;
2. on the owner's console in place of the Needs-you line "Darpan's cash not marked received: N days".
The card sizes itself (its own s1328_height message, same origin only). If it does not load, the old line / a link to Kal ka hisaab shows instead.
Her green Portal home bar is kept off the card page (it is inside a frame on her home). The console's 2-minute refresh waits while he is typing in the card.
Files: bhawna_home.py 0cc1643c -> e4434819 . owner_console.html b4ce267f -> cf47117a (made by make_s1331.py from the live bytes, each edit matched once).
Proof offline: walk_s1331.py 9/9 (control 1/9) . S1321's walk 21/21 and S1326's 5/5 on the new module . browser walk (jsdom) 11/11, control red . the live card in his browser: title "Sanjeevni cash", height messages arrive.
Install (VPS): bash /root/deploy/repo/deploy_kits/S1331_CASH_CARD_EMBED/install_S1331_CASH_CARD_EMBED.sh

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1331_CASH_CARD_EMBED/install_S1331_CASH_CARD_EMBED.sh

**Rehearsed** on a made-up root: dry, red at 4, red at 5 (both put back), install, again, undo, reinstall, drift (stops at [2/5]).
