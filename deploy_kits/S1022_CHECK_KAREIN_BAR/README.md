# S1022_CHECK_KAREIN_BAR — kit S1022 · 30-Nov-2026 · the parent's session 577 · D1182 K5 (the bold Check karein bar)

**What it does** (his ask 19:58 IST: "Check karein should boldly come up, opening directly where it is to be attended, additional to the
current flow"; mock-up https://claude.ai/artifact/XiEJTvN8ArKnrRkC94p5FH — "open newest first" 20:42, "approved, build now" 20:46 IST):
- **A red bar at the top of every staff page of the finance server** (`/finance/...`: Aaj ka kaam, the Parchi desk, Report baaki, the
  slips pages, the counter sheet …) when that login has Check karein work open: *Check karein: N kaam baaki*, the kinds below it
  (*X-ray photo 2 · Lab report 1 · X-ray parchi 1 · Aur sawaal 2*), and a white **Kholo ›** button that opens Check karein — which
  already shows the NEWEST item first. Doctors other than him read it in English (*Check karein: N open*, **Open ›**).
- The count is Check karein's whole list: the screens' items (the existing `api/mine`) plus reception's older items below them
  (`records.check_items`, without the X-ray files). The bar asks again every 90 s and whenever the page comes back into view; done items
  drop off, at nothing left the bar is gone. Drawn at once from the tab's last answer (no page jump); only the button is a link.
- **Never on:** his own logins (`desk_money.owner_logins`; nothing is counted for him), Check karein itself, his X-ray check page, a login
  with no Check karein door, a page inside a frame, paper (hidden when printed), pages sent as files (send_file). Not sticky.
- **Additional:** every present strip and line (the Parchi desk's own Check karein strip, Aaj ka kaam's line) stays as it is.
- **Switch:** records' setting `checks.bar` = `off` (table `record_setting`) hides it everywhere with no install.
- **Not in this kit** (with K1–K3 on the 01-Dec bundle): the portal home `/portal` (a separate app; `portal.py` changed today) and his
  console line; the pushes already open their pages.

**File** (FROM → TO in `TO_PINS.md5`): `/root/finance/check_screens.py` 31c1b203 → one appended block (the doors above it unchanged; the
block's `attach` calls the old one first). No table, no crontab line, no setting written.

**Proof:** `walk_s1022.py` 29/29 (a made-up records module: the tag on staff pages only, never twice, never on JSON / POST / HEAD / 404 /
gzip / text / Check karein / his pages; the words; his logins and the switch never count; reception's older items; faults serve the page
as before); the control on the live file RED; 10 mutants killed; `jswalk_s1022.js` 8/8 (drawn, words as text, red, not sticky, hidden on
paper, one bar, gone at zero, drawn at once from the kept answer and asked again); `rehearse_s1022.sh` 10/10 on a made-up root. Cold review SAFE TO
INSTALL (two should-fixes taken); second look (eight points: print, sticky, jump, the whole-bar link, reception's older items, the owner's
cost, the switch's table — taken; the desk's two lines kept as his mock-up shows).

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1022kit && \cp -rp /root/deploy/repo/deploy_kits/S1022_CHECK_KAREIN_BAR /tmp/s1022kit && bash /tmp/s1022kit/install_S1022_CHECK_KAREIN_BAR.sh`
**Undo:** `bash /tmp/s1022kit/undo_s1022.sh` (refused if a later kit changed the file).
