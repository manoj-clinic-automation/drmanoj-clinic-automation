# S1278_CONSOLE_GST_DUE — GST in the console's "Due soon" (the parent, S690, 13-Dec-2026)

His word "gst first" (18:57 IST). K3 of the console build, on his FINAL mock-up https://claude.ai/artifact/Gf3dwM8bLqctqmjaw7ZrU5. Needs S1277.

**What changes (the parent's file)**
- `/root/finance/owner_console.py` 051b94fc — one appended block. Sanjeevni's GST joins "Due soon" as a fifth source. The CMP-08 (each quarter, due on the 18th) and the GSTR-4 (each year, due 30 June) are read exactly as the GST box on the month-end packs page reads them, so packs.py is not changed:
  - overdue: red
  - due (from the 7th of its month) or open: amber
  - not open yet but due within 45 days: amber ("opens 01-Jan")
  - marked done: not shown
  - Each line opens the packs page's GST box. If Hemant's number is not set there, the line says he is not being reminded.
- The section is now named "Due soon — renewals, licences, tax, machines". The top bar reads "Sources: 5 of 6 connected" (NK's lab lines are still to come).
- The page (`owner_console.html` b4ce267f) is unchanged. No restart, no crontab change.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1278_CONSOLE_GST_DUE/install_S1278_CONSOLE_GST_DUE.sh
```
**Undo:** the same script with `--undo`.

**Proof:** walk 10/10 twice; control on today's file 2/10 (red, as it must be); a whole reading built on the 13-Dec database copy (CMP-08 Oct–Dec, due 18-Jan, shown amber); a cold review (SAFE; its suggestion applied: the GST box's own tables made on the reading's copy first); rehearsed on a made-up root. The installer builds a whole reading with all five sources read before it places anything.
