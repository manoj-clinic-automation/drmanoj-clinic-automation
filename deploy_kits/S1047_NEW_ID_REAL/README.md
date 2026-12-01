# S1047_NEW_ID_REAL — kit S1047 · 01-Dec-2026 · the parent's session 588 · found on the live read after S1042 (15:2x IST)

**What it does:** S1042 counted a clinic ID as a patient's only when the patient list or a Docterz line held it. A patient registered
TODAY is on neither until the Docterz export and the nightly list arrive, so today's X-ray cards said *"Parchi par ID … yeh kisi marij
ki ID nahi"* and offered the ID box. Now an ID of digits (not all zeros) is also real when a parchi carries it on a day Docterz has not
yet reported. A word, "0000", or a number that Docterz's own day does not know stay as before.

**File:** `/root/finance/records.py` be46edc5 → `TO_PINS.md5` (one appended block; `make_s1047.py` remakes it from the live bytes).

**Proof:** `walk_s1047.py` (7 checks) on a copy of the database; the control (the live S1042 file) RED at N01; `rehearse_s1047.sh` on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1047kit && \cp -rp /root/deploy/repo/deploy_kits/S1047_NEW_ID_REAL /tmp/s1047kit && bash /tmp/s1047kit/install_S1047_NEW_ID_REAL.sh`
**Undo:** `bash /tmp/s1047kit/undo_s1047.sh` (refused if a later kit changed the file).
