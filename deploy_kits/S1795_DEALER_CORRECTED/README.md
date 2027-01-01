# S1795_DEALER_CORRECTED — a bill whose dealer is corrected in Marg takes its paper along (Sanjeevni S830, 01-Jan-2027; F-2574)

The owner moved bill 920 from Shraddha to Deepam in Marg and exported again. Marg's list was right at once, but the purchase check said "Deepam 920, no scan": for the system the Shraddha bill had "gone from Marg's report", and S1253 keeps the paper of such a bill on it. Amir would have been asked where the Shraddha bill went.

`scan_gayab.py`: when exactly one live bill has the gone bill's number and amount (Rs 1), within 45 days, and no paper of its own, the old entry was corrected: the paper goes to the new one in the same pass, and nobody is asked. A bill truly gone is kept and asked about, as before.
Walk 6/6 through the real matching pass, the file before it red. Undo: `undo_s1795.sh`.
