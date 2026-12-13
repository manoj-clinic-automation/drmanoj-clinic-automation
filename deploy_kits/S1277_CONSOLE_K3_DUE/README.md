# S1277_CONSOLE_K3_DUE — the console's "Due soon" (the parent, S690, 13-Dec-2026)

K3 of the console build, on his FINAL mock-up https://claude.ai/artifact/Gf3dwM8bLqctqmjaw7ZrU5. Needs S1272, the revenue-tile kit (folder S1273_REVENUE_TILE_LINE, record number S1276) and the Scan App's S1270 (`/root/assetapp/due_door.py`).

**What changes (the parent's file)**
- `/root/finance/owner_console.py` e9916c95 — one appended block:
  - A new section **"Due soon — renewals, licences, machines"**, right under Yesterday at a glance and open on arrival. It reads the Scan App's own due list (licences, renewals, repair & maintenance upkeep, Sukhveer's jobs). Red first (overdue, or a licence inside 30 days), then amber (inside its reminder time), then the to-do lines (follow-ups, papers to upload). Each line opens its own Scan App page. A source that cannot be read is said in amber, never shown as nothing due; the installer requires all four sources read.
  - Jobs handed to staff (Sukhveer's) are one grey count line here; a late one already reaches Needs you.
  - The top bar gains **"Sources: N of 6 connected"**: the Scan App's four sources, plus GST and NK's lab lines, which are not connected yet.
- The page (`owner_console.html` b4ce267f) is unchanged. No restart, no crontab change.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1277_CONSOLE_K3_DUE/install_S1277_CONSOLE_K3_DUE.sh
```
**Undo:** the same script with `--undo`.

**Proof:** walk 11/11 twice; control on today's file 0/11 (red, as it must be); a whole reading built on the 13-Dec database copy; a cold review (its two must-fix items -- a failed source never shown as 'nothing due', the installer's check -- and its wording points applied); rehearsed on a made-up root. The installer builds a whole reading with the real due list before it places anything.
