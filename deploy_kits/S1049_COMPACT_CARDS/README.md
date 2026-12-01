# S1049_COMPACT_CARDS — kit S1049 · 01-Dec-2026 · the parent's session 588 · his 15:36 on the live cards, the mock-up he passed at 15:45 (https://claude.ai/artifact/Pa1DLryXNyaVKmsRDv5J6c), his 15:43 on X-ray-only patients

**What it does (Check karein, the X-ray and lab cards):**
- **Compact cards, as on the mock-up:** ID · name and the age; the mobile (tap to call); "X-ray hua · date shift · Parchi N" and the studies with their sides; one red line "Photo nahi aayi"; buttons **Photo daal di · X-ray nahi hua · Baad mein**.
- **Only X-ray parchis.** A parchi that carries only a procedure is never shown on an X-ray card. A card from Docterz alone says "Docterz mein X-ray Rs .. · X-ray parchi nahi bani".
- **Today's X-rays are not asked about** — their photos come the next afternoon.
- **A photo only on strong proof:** the file name names this patient and carries an ID one digit off his, filed under that other ID (his 11-Nov rule) — or, for a parchi with only a name, a picture in X-ray check carrying that name, no ID, from the X-ray day to 3 days after. "Shayad yeh photo" is gone.
- **A parchi with only a name** (an X-ray-only patient, not in Docterz): **Sirf X-ray — Docterz mein nahi** settles it in one tap; its named pictures in X-ray check are marked Free X-ray and linked in the answer (audited). The ID box stays for one who is in Docterz.
- **"Photo daal di"** is noted; the card leaves and comes back on the re-ask day only if no photo has come.
- **A new patient's ID** (a parchi of the last 3 days, Docterz not yet in) is a real ID — the shelved kit's fix, folded in; that kit is never installed.
- **The lab card:** the lab's name and date, the ID box first, the likely patient one tap away, "ID sahi hai".

**File:** `/root/finance/records.py` be46edc5 → `TO_PINS.md5` (one appended block; `make_s1049.py` remakes it from the live bytes). New door: `POST /finance/checks/answer49` (anything it does not own goes on to answer42 / the old answer unchanged).

**Proof:** `walk_s1049.py` (18 checks) on a copy of the database through the real view functions; the control (the live S1042 file) RED at Z01; `rehearse_s1049.sh` on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1049kit && \cp -rp /root/deploy/repo/deploy_kits/S1049_COMPACT_CARDS /tmp/s1049kit && bash /tmp/s1049kit/install_S1049_COMPACT_CARDS.sh`
**Undo:** `bash /tmp/s1049kit/undo_s1049.sh` (refused if a later kit changed the file). Answers given on the new cards stay (each in record_check / audit_log).
