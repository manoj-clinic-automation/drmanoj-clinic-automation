# S1733_AMIR_MARG_PAY — step 5 of Amir's pack: "Entered in Marg by Amir" (Sanjeevni S819, 30-Dec-2026)

The parent's packs page shows Amir's pack per month in five steps; step 5 "Entered in Marg by Amir" had nothing to read (messages/parent_S809_to_sanjeevni_amir_marg). No Marg report that reaches the server carries supplier payment entries (only the STOCK ISSUE / RECEIVE vouchers), so Amir says it on his own page.

**What it does.** On Amir's Marg sudhar step (`https://followup.dr-manoj.in/finance/amir/step/6`) a line for every month from November 2026 whose NEFT payments the bank has confirmed and that is not yet marked: "November का payment — Marg में entry · ₹3,48,681 · bank 17-Dec", two taps "Marg में entry कर दी" → "हाँ, कर दी". Amir's login or Dr Manoj's. Step 6 waits for it as for his other Marg jobs.

**Record.** NEW table `amir_marg_pay` (month 'YYYY-MM', done_at, done_by, note) in finance.db — the packs page's step 5 reads it (the parent told).

**File.** `/root/finance/amir_day.py` 41ffab10 → f1365c0b (one appended block, the house layering; off by `/root/finance/_off/S1733_OFF`).

**Proof.** `walk_s1733.py` 20/20 on the 30-Dec copy (the line, its amount, the two taps, the page otherwise byte for byte as with the line off, another login refused, one tap writes nothing, recorded once, a month not confirmed shows nothing, every step still opens); control on the live file 11/20 red. Rehearsal dry/install/again/undo/drift/red4/red5.

**Install.** `publish S1733`. PC fallback after `PUBLISH_ALL.bat`: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1733_AMIR_MARG_PAY/install_S1733_AMIR_MARG_PAY.sh`. Undo: `bash …/undo_s1733.sh`.

check: crawl.
