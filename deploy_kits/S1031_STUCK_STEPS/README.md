# S1031_STUCK_STEPS — kit S1031 · 01-Dec-2026 · the parent's session 582 · his "clear fix steps for Shavez" (07:22 IST)

**What it does:** the red **filing stuck** item on Check karein (S1025: a photo planned for filing, re-planned once, still not filed a day
later — Shavez's and the doctors' only) now carries the steps that settle it, in Hindi, above its *Dekh liya* button:
1. Look for the photo named above in three places on the reception PC: the desktop **X-ray upload** folder, its **_filed**
   folder, and **My Drive › Clinic Records › X-ray check**.
2. **Directly in X-ray upload** (outside _filed): change nothing — tell Dr sahab at once (the filing run is not running).
3. **In _filed or in X-ray check:** do not put it in again (it would be a second copy) — tell Dr sahab.
4. **In none of the three:** take the photo again from the X-ray PC, put the clinic ID in its name, drop it into **X-ray upload**
   — it files itself.
Then *Dekh liya*.

(Cold review, S582: a photo still listed in the Drive inbox is re-planned on every run and so is never "stuck"; a paused Drive icon is
not the cause, and the first draft's "start Drive, it files within the hour" was dropped. Known, left for a later kit: after step 4 the
re-put photo files under a new Drive id, so the OLD stuck row stays on the doctors' list until marked *Dekh liya*.)

Words only: nothing else changes, nothing is written. Reception never sees a stuck filing (S1025's rule). Any fault: the item as before.

**File:** `/root/finance/records.py` b7773995 → see `TO_PINS.md5` (one appended block; `make_s1031.py` remakes it from the live bytes).

**Proof:** `walk_s1031.py` — the real modules on a copy of the database with a made-up stuck item (in the list only), counts only; the
7/7 GREEN (Shavez, reception, the doctor, every other kind byte-identical); the control on the live file RED at T01;
`rehearse_s1031.sh` on a made-up root 10/10.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1031kit && \cp -rp /root/deploy/repo/deploy_kits/S1031_STUCK_STEPS /tmp/s1031kit && bash /tmp/s1031kit/install_S1031_STUCK_STEPS.sh`
**Undo:** `bash /tmp/s1031kit/undo_s1031.sh`.
