# S1185_ALERT_ROAD — Sanjeevni S654, 08-Dec-2026 — S653_PACK_STRENGTH_PLAN kit E1 (the alert road)

His word: "All ok" 06:42 IST on the mock-up https://claude.ai/artifact/PzM685iq93kSFB5g6ks6Zg, his rulings 06:42–06:48 (a same-name pack edit that corrects a new medicine's first entry to the dealer's bill is accepted and only told to him; an established medicine's pack edited in place is the wrong way — him + Amir, the LINVIZ way; an edit that matches no bill — him only), "proceed" 06:48.

**What it is:** one road for every pharmacy alert. One alert = one row (`pharm_alert`, audited in `pharm_alert_log`), one step per staff member concerned (`pharm_alert_step`). **No alert kind is in this kit** — nothing shows anywhere until E3 (PACK_EDITED) raises the first one.

- **Him, three places at once, the same alert:** a red box at the top of his Purchase orders page (`/finance/porders/flow`, above the S1134 order-book section); one red line in the Sanjeevni Hub's Needs you (group Orders); one line in his command console's Needs you. **Noted** clears all three together; so does the alert settling. His phone: one `owner_notice` row (`pharm_alert:<id>`) for its five-minute tick.
- **Darpan / Amir / reception:** one line first on their own Aaj ka kaam until their step is done (read from `/finance/sanjeevni/alerts/api/line` with their own login), a phone push once (08–21 IST), and their own page `/finance/sanjeevni/alerts` (Hinglish, action lines only). Amir's Marg-correction steps have no button: they close only when the kind's checker reads Marg right.
- Buttons beside Noted on the red box (Undo link, Put in the return box …) are two-tap and belong to the kinds (E2, E4).

**Files:** NEW `finance/pharm_alert.py`; `finance/porders.py` 0dd465c5 → TO (one block: mounted after S1134); `finance/sanjeevni_approvals.py` 4629f569 → TO (one block: the Hub line). **The parent's** (PLANNED on `board/_numbers` planned_S654_S1185): `finance/aaj_duties.json` e25e91ef → TO (+4 `extra` rows, nothing else) and `finance/aaj_seed.py` 3fe6b45a → TO (one block: the three list lines). One crontab line `# S1185_PHARM_ALERT` (every 5 minutes). Switch: setting `alert.on`.

**Proof:** walk 27/27 on the 08-Dec copy — side by side with the live files: the Hub's 29 Needs-you lines and all 97 Aaj ka kaam items identical with no alert; a made-up alert walked through every place, door, refusal, tap, the Marg checker, the pushes (once, 08–21 only), Noted, settling and the switch. Control 4/8 red, 2 mutants killed (Noted not clearing; another's step tappable).

Undo: `bash /root/deploy/repo/deploy_kits/S1185_ALERT_ROAD/undo_s1185.sh` (the tables stay as the record).
