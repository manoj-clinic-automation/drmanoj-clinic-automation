# S1133_PROC_SLIP_INPLACE — his Procedure room page: Yuvika's slips filled in place

Kit S1133 · 06-Dec-2026 · the Scan App chat, session 633 · on his "final" (14:15 IST) to mock-up v2:
https://claude.ai/artifact/NJhiayKGWox6Q3VQiD1f6i

## What he sees (his page only: https://followup.dr-manoj.in/scanapp/procroom)
- A Yuvika slip waiting on the desk (in Procedure room, no lines saved) now **opens in place** under its month: each line as read,
  the product from his list (pre-chosen where the reading matches), brand, quantity, unit, **a rate box**, where it goes; two spare
  lines for anything the reader missed. **Save this slip** saves the lines (the desk's own Save) and the rates he typed. A blank rate
  is left for the month bill. Start here, step 2, says "fill it here" beside each waiting slip; a month with a waiting slip opens.
- Every counted line of a month has its **rate in a box**; **Save the rates** saves them (a blank goes back to the paper's own rate).
- **Stockinette is counted in 10 m rolls** (once, by the data step): the product is renamed "Stockinette 3" (10 m roll)", unit roll;
  its lines kept in metres become rolls (a per-metre rate under Rs 100 ×10, its quantity ÷10), its shelf counts and used ÷10, its
  reorder level ÷10 (when 10 or more). The reader's spellings "glostar" / "glaster" are added to each Fibrecast size.
- No staff screen, no desk screen changes. The month-end photo (slip by slip) is the NEXT kit.

## The file
`/root/assetapp/procroom.py` 3344e279 (S913) → TO in `TO_PINS.md5` (make_s1133.py: eight counted edits; block_s1133.py; tpl_s1133.txt).
Reads (pinned): asset_register.py de3707e7 · sorting_desk.py ff415d21 · clinic_papers.py f65085aa.

## Install (one server line)
    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1133kit && \cp -rp /root/deploy/repo/deploy_kits/S1133_PROC_SLIP_INPLACE /tmp/s1133kit && bash /tmp/s1133kit/install_S1133_PROC_SLIP_INPLACE.sh

[1/6] gates · [2/6] pins + rebuild on the box · [3/6] the walk (13) twice, the control (10 red), S831's walk (22/2: S6 by design,
G1 red since S913), S913's walk (10/10), the live shape on a copy of assets.db (prints what the data step WILL change) · [4/6]
backups (file + database), place, restart, health, log · [5/6] the data step (printed) · [6/6] done.

## Undo
    bash /tmp/s1133kit/undo_s1133.sh
procroom.py back from `procroom.py.bak_S1133_3344e279`; the data step's changes stay (the old file reads them); slips already saved stand.
