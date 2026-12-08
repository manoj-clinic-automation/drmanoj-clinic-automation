# S1187_PACK_NEW_NAME — Sanjeevni S655, 08-Dec-2026 — S653_PACK_STRENGTH_PLAN kit E2, his "Go" 08:57

**What it does:** a new Marg name of the same medicine at a new pack — Amir's right way (LINVIZ 600, strips of 10 → LINVIZ 600 6T, strips of 6, Kedar bill 216 of 17-10) — is linked once, by itself, when the new name is the old name with words added, the packs differ, and the same dealer moved from the old name's bills to the new one's.

- **The cards** (`order_sheet.entries` — so Darpan's tab, the print, the dealer's WhatsApp and the order made) carry any line of the old name as the new name, the quantity turned into the new packs (rounded up), the rate per new pack; a quantity edited under the new name is kept. A draft (an order already) is never converted.
- **Him:** one information alert in his three places (S1185 road) — "LINVIZ 600 → LINVIZ 600 6T · Kedar — strip changed 10 → 6 from bill 216 (17-10)"; Noted, and **Undo link** (the cards use the old name again). No push. **Amir: nothing** (Marg is not edited).
- Today's cards are unchanged: Darpan's current Marg sheet already carries LINVIZ 600 6T (line 345); the link stops the old name coming back. No old 10-tablet strips left in Marg.

**Files:** NEW `finance/pack_newname.py`; `finance/order_sheet.py` b3c00c87 → d53a9b2a (one appended block wrapping `entries`). Setting `packname.on`; `pack_newname` added to `alert.kinds`. One crontab line `# S1187_PACK_NEW_NAME` (every 30 minutes). clinic-finance restarted.

**Proof:** walk 18/18 on the 08-Dec copy — the pair found alone; the alert words; today's cards from the live and the kit's order_sheet.py identical, with and without the link; 4 × 10 → 7 × 6 with the rate; the order lines and the WhatsApp text; edits and removals under the new name; switch off and a fault give the cards as before; his Undo. Control 4 of 4 mutants red. Rehearsal on a made-up root: forced red at [5/6] put back (file at its FROM pin, cron out), install again green, a third run "ALREADY INSTALLED".

Undo: `bash /root/deploy/repo/deploy_kits/S1187_PACK_NEW_NAME/undo_s1187.sh`
