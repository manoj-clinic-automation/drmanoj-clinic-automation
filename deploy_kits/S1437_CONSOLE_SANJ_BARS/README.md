# S1437_CONSOLE_SANJ_BARS (Sanjeevni, S718, 17-Dec-2026) -- the Command console's Sanjeevni section as coloured, collapsed bars
The owner: 13:14 (the section is bad and mixed), 13:38 (the Marg reports, daily and periodic, some refused or late, are missing; every line must land on its page),
14:17 (collapsed, a banner, colours by live importance, too long), 15:06 'go' on the second drawing.
**owner_console.py** (the parent's file; block S1437 before 'the cards and the header', one place each in _sanj_own, sec_sanj, _sanj_pages, sec_month, s1272_sanj):
section['bars'] = reports, stock, money, orders, amir, pages -- each a colour, a count, a one-line banner, its lines and a fold. Red: wrong or stops work; amber: waiting on
someone; green: in order; grey: information. The worst first. `lines` stays as before for a page without bars. Every report is one line: reports_tile's own states, the door's last
file of each kind, the late mornings from the server's own alerts. A line's own page (needs_you's href) is used before the target's. The statement not on the shelf and Shavez's
checklist go to The month. The approvals list unread is now said (it read as a green 'nothing to act on').
**owner_console.html:** barsIn() draws them: one open at a time, what is open stays open over the two-minute refresh. No other section changes.
**Not in this kit:** landing on the exact row of one dealer or item (three other pages).
**Proof:** walk_s1437.py 26/26, the old files 26 red; 26 mutants all red; the page walked in a browser at 390 and 1280 px.

**From the phone (Termius):**

    publish S1437
