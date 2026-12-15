# S1353_SHAVEZ_HOME (the parent, S710, 15-Dec-2026)
Shavez's own home (his FINAL 16:40 14-Dec, D1423). Part 1.
- His login opening /portal goes to /finance/mine ('Saare tiles' keeps the old tile home: /portal?tiles=1).
- Top: the Check karein strip (its own door; each chip opens Check karein). Name . day . his first punch . 'x/y ho gaye'.
- Subah ki entries . Aaj ka kaam . Mahine ka kaam side by side ('+ N aur' opens in place; 'kholiye' goes to the page).
- My Call Console: net missed patients and missed calls today (his own card); 'poora console' opens it.
- OPD & X-ray/Proc Slips (today) . IPD cases (admitted) . Online booking (today) -- counted read-only.
- NK Pathology: Balance baaki . Adhoore kaam . Lab reception entry (NK's doors).
- Docterz & clinic day . Sanjeevni Medicos . Assets & papers . Staff -- a count where a door exists, else the page link.
- A sticky '<- Portal' bar (with the page's title) and an 'Upar' button on the finance and portal pages he opens.
- The owner's preview: /finance/mine?as=shavez.
Part 2 (later): the Call Console's per-patient rows with its icons (needs the console's own door); the bar on the register / ledger pages.
Off: /root/finance/_off/S1353 (his tile home, no bar). Files: NEW shavez_home.py; staff_home.py 0da754c3 -> TO; portal.py f6aa5cf2 -> remade
from its live bytes by make_s1353.py (one block before __main__; F-2170).
Proof offline: walk_s1353.py 16/16 (control 5/15); browser walk walk_s1353_js.js 10/10 (jsdom); S1332 13/14 (S6), S1321 19/21 (W4 W6b),
S1326 5/5, S1331 8/9 (W6) -- the reds by design (they used 'shavez' as the other login / the VERSION line).

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1353_SHAVEZ_HOME/install_S1353_SHAVEZ_HOME.sh
