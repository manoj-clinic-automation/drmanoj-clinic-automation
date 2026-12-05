# S1099_PACK_TABLES — the accountant pack as the mock-up's table; bank and card statements ticked by default (the parent, S606, 06-Dec-2026)

**His words (06-Dec, 00:18 IST):** "Bank and card statements to be sent by default, and the page doesn't look like your mockup."

**What changes:** on https://followup.dr-manoj.in/finance/packs:

- The accountant pack is one table, as in part 1 of the mock-up: **# · Item · Status · What is left · Send**. Missing lines come first in red, then waiting lines in amber, then ready lines. Ready / Waiting / Missing counts sit at the top, and the section is open.
- The 12 bank statements are one line, and the card statements with the cards' sheet are one line. Each opens with *Show the N* and has a *send all* box.
- The bank statements, card statements and cards' sheet are **ticked by default** every month. Unticking one holds for that month only. Every other item still goes only when you tick it (S1098). *Clear all ticks* unticks everything, statements included.

Parts 2–4 of the mock-up (statements on their own cadence, Marg and GST, every bill lane) are not in this kit.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/packs.py | the parent | c011ce0a (S1098) | TO_PINS.md5. One appended block: `pack_rows` with the default ticks ('nosend:<key>' holds an untick); `send_pack` refuses only when nothing would go; the route `/finance/packs/api/sendpick` (owner only; some keys, or all). |
| /root/finance/packs.html | the parent | 3347f9ed (S1098) | TO_PINS.md5. The rows table drawn by `s1099Rows()`; colours; the section open; `sendPick()` and `sendPickAll()`. |

**Proof (device VM, the 05-Dec copy, November's real pack):** walk_s1099 passed 15/15:

- a fresh month ticks only the statements;
- *clear all ticks* followed by Send is refused;
- one tick sends only that item, and the mail names only it;
- a statement untick holds for the month, and re-ticking it works;
- a bundle keeps its own tick;
- *tick every ready item* works;
- a bad key is refused;
- the hand-over lines are untouched and S1097 is intact;
- the page script parses, and node draws the table with pending lines first and the 12 statements on one line.

The control on the FROM goes red (4/15). 4 mutants were killed; 1 is equivalent (the clear-all delete, which is also done line by line). The installer repeats the walk and the control on a copy of the live database before it places anything. **S1098 must be installed first.**

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1099kit && \cp -rp /root/deploy/repo/deploy_kits/S1099_PACK_TABLES /tmp/s1099kit && bash /tmp/s1099kit/install_S1099_PACK_TABLES.sh` · **Undo:** `bash /tmp/s1099kit/install_S1099_PACK_TABLES.sh --undo`
