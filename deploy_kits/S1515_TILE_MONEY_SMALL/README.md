# S1515_TILE_MONEY_SMALL -- the money small, and hidden on the home tile too (the parent, S743, 20-Dec-2026)

His 18:17: the clinic, pharmacy and lab amounts are too big on the portal tile and on the Command console; on the portal tile they must be hidden when he opens it.

| file | was | is |
|---|---|---|
| `/root/finance/owner_console.html` | ca09293a | e2fca582 -- the top boxes on small lines: amount, counts, what is to be done (Fold open 150 -> 78 px high, laptop 103 -> 61) |
| `/root/portal/portal.py` | acb84d2e | 93311847 -- the Command console tile alone: amounts 17 px beside their count, four dots until its own eye is tapped |

- The tile's eye opens nothing; a minute later, or on leaving the page, the amounts hide again. Until then no amount stands anywhere in the tile's page.
- Proof: tile 23/23 (a control that shows the money at once: 3 red), page 70/70, no text over another at 15 and 17 widths x 3 letter sizes; rehearsal dry / red4 / red5 / door / log / install / again / undo / drift.
  Papers: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S743\s1515\`. Undo: the installer with `--undo`.
