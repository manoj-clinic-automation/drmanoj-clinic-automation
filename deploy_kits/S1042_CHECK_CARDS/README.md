# S1042_CHECK_CARDS — kit S1042 · 01-Dec-2026 · the parent's session 588 · his 13:10 + 13:22 IST ("Shavez Check karein — you check"; "clinic ID, name, date, study on each card; the photos carry name, date, ID — the system was taught to read them against the slips and Docterz"), his OK 13:29

**What it does (Check karein, the "Aur sawaal" list):**
- **Newest first.** The questions are listed newest first (a red item — a stuck filing, a list fault — stays on top); the red bar's *Kholo* opens at the newest.
- **One count.** The badge at the top counts the photos and reports AND the questions, so it agrees with the red bar (it said "0 baaki" beside "18 kaam baaki").
- **Who and what on every X-ray card:** the patient's mobile, the X-ray's date and shift, each parchi's number and time with its studies and side — or, from Docterz only, the Docterz line (Docterz does not name the study).
- **The reverse photo check.** Before a card asks for a file, every photo of the window (3 days before to 14 after) whose file name carries this patient's name or ID — or whose film printed his ID — but which is filed under ANOTHER ID or parked in X-ray check, is shown on the card: *"Shayad yeh photo: … — abhi ID … par file hai"* with one tap for Shavez and the doctors, **Haan, yeh isi ki photo hai** (a filed photo: its record moves, as the doctors' Move does — the Drive copy keeps its first name; a parked one: its ID is given and the next filing run files it).
- **His 11-Nov rule settles the clear ones by itself** (the kit's one audited step, `s1042_refile.py`): the file name names this patient and nobody else, carries one ID — the one it was filed under — one digit off his, and the patient it went to keeps a photo for every film of his. On the 01-Dec copy: **3 photos, 2 cards** (the 10-Nov and 13-Nov ones). Each move is in `audit_log`, the Move trail (`mv:`), and `/root/finance/logs/xray_refile_S1042.json`; the undo puts every one back.
- **A parchi with a word or an unknown number for an ID** ("NO", "0000", a name): the card shows that day's likely patients (name match; Docterz X-ray with no parchi) and an ID box; the answer puts the right ID on the parchi (audited, `slip_id_fixed` via "Check karein S1042"), and the X-ray then follows the real patient.
- **A lab report whose ID the clinic does not know:** the name and date the lab wrote, the likely patients (one digit too many in the ID; the name, with a visit near the report) one tap away; two copies of one report are one card, and one answer settles both.

**Files** (FROM → TO in `TO_PINS.md5`; `make_s1042.py` remakes each from the live bytes): `/root/finance/records.py` e3e04fb9 · `/root/finance/check_screens.py` f2809795 (one appended block each) · `s1042_refile.py` runs from the kit only (--dry / --apply / --undo). The new door: `POST /finance/checks/answer42` (anything it does not own goes on to the old answer, unchanged).

**Proof:** `walk_s1042.py` (26 checks) on a copy of the database through the real view functions; on the build's 01-Dec copy with `S1042_WALK_STRICT=1` every shape present; the control on the live files RED at W01; `rehearse_s1042.sh` on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1042kit && \cp -rp /root/deploy/repo/deploy_kits/S1042_CHECK_CARDS /tmp/s1042kit && bash /tmp/s1042kit/install_S1042_CHECK_CARDS.sh`
**Undo:** `bash /tmp/s1042kit/undo_s1042.sh` — or, after a reboot, `bash /root/deploy/repo/deploy_kits/S1042_CHECK_CARDS/undo_s1042.sh` (refused if a later kit changed a file).

**To know:** the photo tap and the ID box are staff work Shavez already does on parked pictures; a photo moved to its patient leaves the patient it was filed under with his own photos (the strict rule never takes the last); a non-strict hint is only a hint until tapped.
