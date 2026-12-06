# S1135_PHYSIO_SAVE_GOOD — the parent, S632, 06-Dec-2026

**Why.** Bhati entered his 1–5 December physio slips on the day sheet; each sheet had at least one line the sheet could not take
(e.g. a new patient's name without a mobile), and the S1066 sheet then refused the WHOLE sheet ("Kuch lines theek kijiye — kuch bhi
save nahi hua"). Nothing was kept; his December register stayed empty (his screen, 14:44 IST).

**Cold review (sub-agent):** MUST 1 (the gate) -- the login check is inside the handler, proven by W18; MUST 2 -- the part-save words never say "kuch bhi save nahi hua", W02 red if the green box is lost. SHOULD 1 built in: a reload / second Save of a line already kept (same day, patient, amount, cash/UPI) is "pehle se save", never an error, never saved twice (W15-W17).

**What.** `/root/finance/physio_book.py` ef6a4688 (S1066's TO) → TO (`TO_PINS.md5`), one appended block (`blk_physio_s1135.py`):
the sheet's door `/finance/physio/book/sheet` saves the good lines and shows only the wrong ones again (renumbered, each with its
reason) under a green "✓ N slip save ho gayi". All S1066 checks unchanged; an all-good sheet and an all-wrong sheet behave as before;
a slip number taken by another tap in the same moment still refuses the save whole. No table, no setting, no other file.

**Proof.** `walk_s1135.py` 19/19 on a copy of the 06-Dec database through the real door (maker 'bhati'); the control (live code)
5/19 red (a mutant dropping the green box: 18/19). Rehearsal on a made-up root: dry · install · again · undo · install · undo · red at [5/6] · kill at [4/6] · a traceback in
the log · no mount line · a drifted FROM.

**Install (one server line):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1135kit && \cp -rp /root/deploy/repo/deploy_kits/S1135_PHYSIO_SAVE_GOOD /tmp/s1135kit && bash /tmp/s1135kit/install_S1135_PHYSIO_SAVE_GOOD.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1135_PHYSIO_SAVE_GOOD/install_S1135_PHYSIO_SAVE_GOOD.sh --undo`
