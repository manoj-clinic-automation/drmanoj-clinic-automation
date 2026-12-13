# S1273_LICENCE_PAPER_SETS — the papers kept with a licence (Scan App S689, 13-Dec-2026)

Your 'go' 17:10 IST on part 2 (D1392), built on your approved mock-up screen 2 ("A CMO licence — one page").

- `/root/assetapp/licences.py` e56b8f85 → 4616e064 (one block added at the end; nothing above it changes):
  - On a licence's page, under its own box: **View the certificate** · **Open the CMO portal**, then **Papers submitted in 2025 (16)**,
    folded — each paper by name (its file one tap away), **fresh in 2030** on the ones that need a new copy at the next renewal, the
    line *"Nothing to do now. At the next renewal (2030), get a fresh copy of the papers marked 'fresh in 2030'. The rest go again as
    they are."*, and **+ Add papers** (name · fresh or not · the file, which can come later).
  - A paper with no file yet says so, with **add the file** beside it.
  - **+ Keep a set of papers with this licence** starts a set on any other licence.
  - Only you add; Shavez sees the sets (while his licences page is on). The sets go with the licence when it is renewed.
  - New tables `lic_set`, `lic_set_paper`.
- **Data step** (once; a second run changes nothing): the clinic's and NK Pathology's CMO registrations each get "Papers submitted
  in 2025" — 16 papers by name (8 and 9 marked fresh), from `D:\Downloads\Clinic-Admin\CMO_2025_INVENTORY.md`. **No files yet** —
  they are added through the page next.
- The portal button opens **janhit.dgmhup.in/online**, as on the mock-up (your word 17:41: up-health.in is no longer current).
- The scan app restarted. The database is backed up before the data step.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1273kit && \cp -rp /root/deploy/repo/deploy_kits/S1273_LICENCE_PAPER_SETS /tmp/s1273kit && bash /tmp/s1273kit/install_S1273_LICENCE_PAPER_SETS.sh
```
**Undo:** `bash /tmp/s1273kit/undo_s1273.sh` (the pages as before; the two tables stay, unread).

**Proof:** walk 17/17 twice on the real app (made-up licences dated 2099, a made-up file); the control on the live file: 16 red as
they must, the list green; three mutants (Shavez could add · sets left behind at a renewal · a set of another licence) each red;
S1229's (33), S1246's (6), S1265's (12) and S1270's (25) walks the same with the new file; the live shape on a copy of the database;
rehearsed on a made-up root.
