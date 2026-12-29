# S1728_DARPAN_EOD_TAB — Darpan's door to his end-of-day sheet (Sanjeevni S819, 29-Dec-2026)

S1726 put the sheet live at `https://followup.dr-manoj.in/finance/darpan/eod`, but Darpan had no way to it from his own screen (his rule: staff are never handed a link). This kit adds a third tab **आज का हिसाब** on Kal ka hisaab, after "आज का ऑर्डर", opening the sheet. The owner's and Dr Bhawna's views of Kal ka hisaab hide the tabs, so only Darpan sees it.

**File.** `/root/finance/darpan_eod.py` 1c30ac5d → TO (re-binds `darpan_kal.page_kal` at mount and adds the tab only when its anchor is there once; otherwise the page exactly as it was). `darpan_kal.py` (82c674c4) and `darpan_kal.html` NOT changed.

**Proof.** `walk_s1728.py`: 44/44 on the 29-Dec copy (S1726's 42 + the tab is there once, and the page is byte-for-byte the old one apart from the tab). Control on the live S1726 files: red at the tab. Rehearsal: dry/install/again/undo/drift/red4/red5.

**Install.** `publish S1728`. PC fallback after `PUBLISH_ALL.bat`: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1728_DARPAN_EOD_TAB/install_S1728_DARPAN_EOD_TAB.sh`. Undo: `bash …/undo_s1728.sh` (the sheet stays).

check: crawl.
