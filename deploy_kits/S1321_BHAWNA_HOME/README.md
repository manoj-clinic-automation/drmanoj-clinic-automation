# S1321_BHAWNA_HOME — Dr Bhawna's own portal home, and a "Portal home" bar on her pages

**His word:** review Dr Bhawna's portal page — only the tiles she needs; the lab first, then attendance, Bhati's petty book, and the
Sanjeevni cash she receives; a Scan a paper tile; colour-coded tiles; a large button back to her home from every page.
FINAL 09:28 IST 14-Dec-2026 on mock-up https://claude.ai/artifact/M2RCeCApPEmLUaUe96GUxZ (rev 6); PROCEED 09:34.

**What she gets (login bhawna):**
- Opening the portal takes her to **https://followup.dr-manoj.in/finance/mine**, her home on one phone screen:
  - **NK Lab — today** (green): today's counts, critical values with a "Called ✓" tap, URGENT and PENDING TODAY (patient, lab number,
    tests, doctor, DTH, promised-by time, the step it is at), reports to sign, samples at Agilus, yesterday's lab money, and
    (PS: Lab n · DTH n). **This data is NK Pathology's** (their route `/finance/lab/api/bhawna_home`, asked for on the board,
    messages/parent_S697_bhawna_home_nkpath). Until it answers, the tile reads "Lab data coming — open the lab desk".
  - **Attendance** (blue): who has punched in and when, in two columns; tap for the full list (who is not in yet).
  - **Bhati petty book** (amber): the cash in hand and the date of the last entry. **Scan a paper** (purple) beside it.
  - **Sanjeevni cash — receive** (green): the days Darpan handed to her and not yet marked received, with amounts.
  - "All my tiles" at the bottom opens her old home (`/portal?tiles=1`) — nothing of it is removed.
- A fixed green bar with **Portal home** at the top of every page of the finance app she opens from there (petty book, Kal ka hisaab,
  the lab pages, her attendance page). For her login only; display only. The Scan App is another app — its bar is the Scan App's.

**Files:** NEW `/root/finance/bhawna_home.py` · `/root/finance/finance_app.py` 21bfc135 → one mount block after S1280's ·
`/root/portal/portal.py` cde93b06 → one block before `__main__` (her login → /finance/mine). Both made from the live bytes by
`make_s1321.py`; finance_app.py's result is checked against its pin in TO_PINS.md5 (the file itself is not shipped: its old
self-test lines carry long figures the publish gate refuses). Read only: att_core's files, `petty_book.figures`, `darpan_kal_day`. No data written, no cron.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1321_BHAWNA_HOME/install_S1321_BHAWNA_HOME.sh

`DRY=1` before `bash`: steps 1–3 only. `--undo`: both files back, the new module taken out, both services restarted.
**Off at once without undo:** `touch /root/finance/_off/S1321` — her old home comes back and the bar goes; no restart.
If the module ever fails to mount at a later restart (her home would not open), the same off file brings her old home back.

**Cold review (sub-agent): SAFE WITH SHOULDs, no MUST** — applied: lab links and the Called tap accept only this site's own paths;
/finance/mine* checked by login (identity-only at the front gate, so no redirect loop); the Sanjeevni count/total over every open day;
the bar hook's cheap checks first; --undo checks each file against its own pins.

**Proved before placing:** `walk_s1321.py` 21/21 on a made-up root (her home, the owner's preview, any other login sent to the tiles,
the JSON's three parts, the petty figure equal to the book's own, only her unreceived Sanjeevni days, the bar on her pages only and
never on JSON or other pages, never a second one on a page that already has its own (Sanjeevni added one to Kal ka hisaab), the off file, unreadable punches, the portal block on a made-up app) + a live-shape read of the database
copy; CONTROL on today's files 0/14. Rehearsal on a made-up root: dry, install, again, undo, reinstall, red at 4, red at 5, drift.
