# S1320_LAB_GO_LIVE — the new lab pages go live, with everyone's portal tile (NK Pathology, session 701, 14-Dec-2026)

**Why.** His "PORTAL TILES ?" (08:09 14-Dec): only Ranjit and Sukhveer had a lab tile, and the new pages were still in preview.

**What changes.**
1. **Finance settings.** `lab.journey.on = 1` (`golive_s1281.sh on`; it also sets reception logins shivani, alisha, shavez and the desk login bhawna if not set) and `lab.collect.on = 1` (`golive_s1304.sh on`). No restart is needed.
2. **The parent's `/root/portal/tile_grants.json`, v57 c873df9a → v58** (PLANNED line `planned_S701_tiles`). The **Lab** tile is granted to vikky, shavez, surendra, shivani, alisha, sandeep, bhawna and manoj. `portal.py` is not changed. The tile already sends each login to its own page:
   - shivani, alisha, shavez → the lab reception pages;
   - bhawna → her desk;
   - vikky, surendra → the collection app (Surendra also gets a DTH tab);
   - sandeep → the DTH app;
   - manoj → the lab home with every tab;
   - ranjit and sukhveer → the morning list, as before.

**Proof.**
- `walk_s1320.py` 5/5 on a copy of the live grants file; the mutants nodedupe and extrauser are red.
- The real `portal.py` (14-Dec bundle) reading the new file gives Lab to the eight logins and not to others.
- Rehearsal: dry, install, again, undo, red4, red5, drift.

**Undo:** `bash undo_s1320.sh` turns both switches off and puts grants v57 back.
