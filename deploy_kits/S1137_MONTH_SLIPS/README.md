# S1137_MONTH_SLIPS — his month end: Yuvika's month bill read slip by slip

Kit S1137 · 06-Dec-2026 · the Scan App chat, session 635 · F-2029 · on his "final" (14:15 IST) to mock-up v2, section "The month bill":
https://claude.ai/artifact/NJhiayKGWox6Q3VQiD1f6i

## What he sees (his month end only: https://followup.dr-manoj.in/scanapp/procroom/month)
- Yuvika's WhatsApp month photo shows two or three handwritten estimate slips side by side. It is now **read slip by slip**: each
  slip keeps its own date and lines (October's photo is no longer one 06-10 slip with Gloster 4" merged into 12).
- The month table shows **one row per slip**, each joined to its scan by date and lines (the same day first, then a day either side).
  One scan never goes to two slips. "On the desk, not in these photos" lists only the scans that no slip took. The month total is the sum of the slips.
- Opening the photo shows **a block per slip**: its date, its scan (or "not scanned"), and the lines with quantity and rate. Below is
  **one "Save the month bill"**. For each slip, Save puts the rates on its scan's lines; if he changed the lines, they replace the scan's
  (the old ones are kept); a slip with no scan is kept as a slip from the bill. "Read the photo again" · "+ a slip the reader missed" ·
  "Photo total · slips total ✓".
- After the install, October's and November's photos are read again slip by slip (one paid reading each, printed by the installer).
  **Nothing is saved for him.** Each month waits on his page until he presses Save once. His earlier one-slip check stands until then.
- No staff screen and no desk screen changes. claude_reader.py is not edited (its own pieces are used).

## The file
`/root/assetapp/procroom.py` df82fa83 (S1133) → TO in `TO_PINS.md5` (make_s1137.py: four counted edits; block_s1137.py).
Reads (pinned): asset_register.py de3707e7 · sorting_desk.py ff415d21 · clinic_papers.py f65085aa · claude_reader.py fea4045f.
New tables: proc_photo_part (a part per slip) · proc_photo_reread (a photo's earlier reading, kept).

## Install (one server line)
    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1137kit && \cp -rp /root/deploy/repo/deploy_kits/S1137_MONTH_SLIPS /tmp/s1137kit && bash /tmp/s1137kit/install_S1137_MONTH_SLIPS.sh

[1/6] gates · [2/6] pins + rebuild on the box · [3/6] the walk (16) twice, the control (15 red; W13 green on both), S831's walk
(22/2: S6, G1 as at S1133), S913's (10/10), S1133's (13/13), the live shape on a copy of assets.db (which photos the data step WILL
read; nothing read) · [4/6] backups (file + database), place, restart, health, log · [5/6] the data step: each photo read before this
kit read slip by slip (printed) · [6/6] done.

## Undo
    bash /tmp/s1137kit/undo_s1137.sh
procroom.py back from `procroom.py.bak_S1137_df82fa83`. The tables stay. The readings stay too; the old file reads their flat keys as one slip. Every Save he made stands.
