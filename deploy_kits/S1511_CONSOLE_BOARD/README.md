# S1511_CONSOLE_BOARD -- the Command console on one screen (the parent, S743, 20-Dec-2026)

His 'final' 11:32 on the mock-ups `https://claude.ai/artifact/QEcJBpk9LrawxivhJ6Dfp3`. Second half of S1509 (the home tile).

| file | was | is |
|---|---|---|
| `/root/finance/owner_console.html` | 4d008844 | 5e07f687 -- the page drawn anew; the reading (owner_console.py 6c9b2570) is untouched |
| `/root/finance/console_tile.py` | 3cbe09c9 | 89924a23 -- + X-rays, procedures, physiotherapy sessions, the lab's balance, how many Due-soon lines are the lab's |
| `/root/portal/home_feed.py` | 44df31d8 | 037563d2 -- + who calls each list, patients with staff, the day's calls by kind |
| `/root/portal/portal.py` | 48015ec8 | cc4a7994 -- the tile's 'for you' counts the lab's lines and the two request doors, so it says the page's number |

- Every amount on the page is four dots until the eye (or any hidden amount) is tapped; all hide again after a minute or on leaving the page; titles and labels never carry an amount. No rupee sign.
- Nothing of the reading is dropped: needs -> For you (older ones under a link), waiting -> Staff jobs late (the rest under a link), due -> Due soon (the lab's lines go to For you, NK Pathology), the other sections -> seven boxes;
  a section the page does not know gets a box 'Other'. What a short line leaves out (who, why, tables, second links) stands under its arrow.
- Kept: the five other doors (S1378, S1495), the acts and their five buttons, the two-tap switch, Sanjeevni's bars (S1437), Darpan's cash card (S1331; only while money is shown), the Clean-up plan's card (S1404, in System),
  the addresses '#w-<person>' and '#s-<part>', a fresh reading on opening, every two minutes and on coming back.
- No table, no crontab line, nothing written. Undo: the installer with `--undo`.

Proof: the page driven in a browser 70/70 (laptop, Fold open, closed, 360 px; every word, link, button and table of a marked reading found; failures; another login), 28/29 page mutants red (the last = a heading said twice, now checked);
readers 21/21 and 18/18 beside the pages' own words, 8/8 mutants red; the tile 19/19; the old and the new page side by side on one real reading (203 texts, 61 links: nothing lost); rehearsal dry / red4 / red5 / door 404 / log / install / again / undo / undo again / drift.
Papers: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S743\s1511\`.
