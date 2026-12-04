# S1092_SUMMARY_HALVES — the purchase check's row 7 (dealer summaries), three readings put right (Sanjeevni S612, 04-Dec-2026)

**His word (13:16 IST):** Nov summaries "3 differ — yours": bill differences go to Amir and are raised at the bill check, not at the summary;
L.K. gives two summaries a month (halves) — the first is in, the second pending; L.K.'s paper carries no name — know it from its contents.

**What changes (one appended block in `/root/finance/scan_register.py`, read only):**
1. A summary that ends by the 20th of its month covers its half: compared with that half's Marg bills; the later bills "wait for the dealer's
   second summary". L.K. Nov: first half (to 15-Nov) ₹7,700 = Marg ₹7,700 → **awaited** (second half: 3 bills ₹5,299), not "₹5,299 short".
2. A summary's dealer by its own bills (S753's test) also when a printed/read name names another dealer whose bills are not on it.
3. `YS/0803/2026-27` = Marg `803` (the financial year is not part of the number); an amount the staff paper check already gave Amir
   (bws_mark open, paper = summary) reads **with Amir** (explained), not yours. Yuvika ₹30 → explained.
Mannat (₹24: paper = Marg ₹3,528, only the dealer's summary says ₹3,520) stays his — nothing for Amir.

**Install (after his publish):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1092kit && \cp -rp /root/deploy/repo/deploy_kits/S1092_SUMMARY_HALVES /tmp/s1092kit && bash /tmp/s1092kit/install_S1092_SUMMARY_HALVES.sh`

**Undo:** `bash /tmp/s1092kit/undo_s1092.sh`. **Proven:** walk 9/9 on the 04-Dec copy (made-up summaries in the real papers' shape), control 6/9
red, 4 mutants killed, rehearsal on a made-up root; the server's walk reads the real summaries (W09).
