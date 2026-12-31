# S1769_SPINE_RETURNS_KEPT — the parent, session 831, 31-Dec-2026 — F-2557

**What went wrong.** On 31-Dec December's bill list was exported from Marg twice: at 09:14 (81 bills, with the two purchase returns: Ess Kay 9 of 2-Dec, Shivaaz 39 of 6-Dec) and at 09:37 (79 bills, no return at all). The newest list is in charge, so the two return lines the 09:14 item list still prints belonged to no bill. The stock spine failed its gate (11/13) at every build after 09:42, and its last good build stayed in place: the stock figures stood still.

**The change.** `finance/spine/spine_build.py` 2df1d361 → the TO pin, ONE block. When the bill list in charge of a day carries no return at all, a return that the last older list with returns shows for that day is kept, but only while the item list in charge still prints that bill's lines. The next item list without them (the return truly taken out of Marg) drops it. Purchases always come from the newest list. One information line names what was kept. No table, no setting, no restart.

**Proof** (device VM: the 31-Dec bundle's code, the evidence store rebuilt from MargArchive, the 31-Dec database copy). The live failure was reproduced word for word first. Walk, 5 cases: A the store as it stood passes, both returns held, purchases from one list · B a later item list without them drops them · C before the 09:37 list the old file and the new build the same spine (one digest) · D the stock equals C's, 14 tables row for row · E with no older list to read, the gate stays red. The old file fails A and D; four mutants are each red.

On the server [3/6] runs the same walk, control and mutants on copies (about 6 minutes); [5/6] builds the spine once, live, and puts the old file back unless the gate passes.

Install, in Termius (the whole name: NK Pathology also has a kit S1769): `publish S1769_SPINE_RETURNS_KEPT`

Undo: `bash /root/deploy/repo/deploy_kits/S1769_SPINE_RETURNS_KEPT/undo_s1769.sh`

check: none — the existing `spine-compare` check already names a held spine.
