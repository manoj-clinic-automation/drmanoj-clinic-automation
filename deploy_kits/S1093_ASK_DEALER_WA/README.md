# S1093_ASK_DEALER_WA — row 7's "Ask the dealer" sends the dealer a WhatsApp, bill by bill (Sanjeevni S612, 04-Dec-2026)

**His word (13:44–13:47 IST):** a summary difference that is the dealer's own (our paper = Marg; only his summary differs — Mannat ₹24) goes back
to the dealer on our WhatsApp channel with our bill-wise details, and the dealer corrects it at his end. Wording approved: the firm's name
(no "ji"), "Kul antar (difference)".

**What changes (one appended block in `/root/finance/scan_register.py`, on S1092's bytes — installs AFTER S1092):**
1. His tap **Ask the dealer** on row 7 queues ONE WhatsApp (supplier_msg, kind `summary_diff`) for the reception phone, to the dealer's
   payment-message number in the phone book. Each differing bill on its own line; then "Kul antar (difference) ₹…", "— Sanjeevni Medicos".
2. Only inside the summary hours (`summary_wa.hhmm`–`summary_wa.until`, switch `summary_wa.on`); a tap outside them sends at the hour.
3. ONE reminder ("Yaad dilaana: …") 3 days after the first, while the ask stands and the dealer still differs; never a second.
4. Nothing goes when the difference is with Amir (explained), the ask is undone (unsent message withdrawn), or the corrected summary agrees.
5. Row 7 (and the month snapshot) says what happened: "WhatsApp sent dd-Mon hh:mm · waiting for their corrected summary" / waiting for the
   reception phone / no number in the phone book. No phone number is ever printed.
The reminders ride owner_notice's five-minute tick (through `s756_queue`); the summary reminders themselves are untouched.

**Install (after his publish, after S1092):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1093kit && \cp -rp /root/deploy/repo/deploy_kits/S1093_ASK_DEALER_WA /tmp/s1093kit && bash /tmp/s1093kit/install_S1093_ASK_DEALER_WA.sh`

**Undo:** `bash /tmp/s1093kit/undo_s1093.sh`. **Proven:** walk 9/9 on the 04-Dec copy (made-up Mannat paper in the real shape, a made-up
number in the copy's phone book only), control 8/9 red, 4 mutants killed, rehearsal on a made-up root.
