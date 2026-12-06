# S1138_MONTH_BILL_BUTTON — his month end: the button to check and save a month's bill

Kit S1138 · 06-Dec-2026 · the Scan App chat, session 635 · his words 15:40–15:42 IST, after S1137: the month bill's Save could not be found.

## What he sees (his month end only: https://followup.dr-manoj.in/scanapp/procroom/month)
- At the top of the month page, under "N photos added": a clear **Check and save this month's bill** button for each photo not yet
  saved. It opens that photo's screen with its slips and the Save. Once saved, the button becomes **Open the month bill · saved ✓**.
- On the photo's screen the totals line follows his Save: **Saved total ₹… ✓**. Before a Save it reads "Read from the photo ₹… ·
  slips total ₹…", with ✓ when they agree and "check the lines" when they don't. The old wording "Photo total … they differ"
  stayed after he had corrected a misread line.
- Nothing else changes. No data step.

## The file
`/root/assetapp/procroom.py` fe021a8a (S1137) → TO in `TO_PINS.md5` (make_s1138.py: three counted edits; block_s1138.py).
Reads (pinned): asset_register.py de3707e7 · sorting_desk.py ff415d21 · clinic_papers.py f65085aa · claude_reader.py fea4045f.

## Install (one server line)
    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1138kit && \cp -rp /root/deploy/repo/deploy_kits/S1138_MONTH_BILL_BUTTON /tmp/s1138kit && bash /tmp/s1138kit/install_S1138_MONTH_BILL_BUTTON.sh

[1/6] gates · [2/6] pins + rebuild on the box · [3/6] the walk (18) twice; the control (2 red: W16, W17; S1137's own W0–W15
green on both); S831's walk (22/2: S6, G1 as at S1133); S913's (10/10); S1133's (13/13); S1137's (16/16); the live shape on a copy
of assets.db (each month end and its buttons) · [4/6] backups (file + database), place, restart, health, log · [5/6] no data step ·
[6/6] done.

## Undo
    bash /tmp/s1138kit/undo_s1138.sh
procroom.py goes back from `procroom.py.bak_S1138_fe021a8a`. Nothing else needs undoing.
