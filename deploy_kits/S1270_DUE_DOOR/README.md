# S1270_DUE_DOOR — the Scan App's due list, for your console (Scan App S689, 13-Dec-2026)

Your pick 16:4x IST: "Due list for console" — the answer to the main project's ask (K3 of the console build): a read-only door of
the Scan App's due items, which the console will read.

- **One new file:** `/root/assetapp/due_door.py`. No other file changes, nothing imports it, the scan app is **not** restarted, and
  the database is only ever opened read-only.
- **What it gives** (JSON, by the Scan App's own rules — its own functions are called, nothing is copied):
  - **Licences** inside their reminder time (red inside 30 days or past) — each with its own page; a follow-up note as its own line;
    one line "Licence papers to upload: N". A row Repair & maintenance made is never counted as a licence.
  - **Renewals** inside their reminder time (the 08:42 mail's own list) — vehicles open the Vehicles page.
  - **Repair & maintenance** upkeep due (the renewals R&M made), as its own source.
  - **Sukhveer's jobs** due now or late (only while your switch for him is ON) — marked as handed to staff; battery problems as yours.
  - Each line: what · due date · days left · red / amber · who (manoj / shavez / sukhveer) · the page to open.
  - Each of the four sources answers on its own: one that fails says so and the rest still show ("Sources: 4 of 4").
  - Shavez's view leaves out Personal and Vehicle rows, as the renewals page does; while his licences page is off, his licence
    rows come as renewals, as his renewals page shows them.
  - Every line's numbers are masked to their last 4.
- **How the console reads it** (the main project's work): `python3 /root/assetapp/due_door.py --json`, or loaded by path the S1079
  way and `due_items(db)` called with the asset database opened read-only.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1270kit && \cp -rp /root/deploy/repo/deploy_kits/S1270_DUE_DOOR /tmp/s1270kit && bash /tmp/s1270kit/install_S1270_DUE_DOOR.sh
```
**Undo:** `bash /tmp/s1270kit/undo_s1270.sh` (the file is moved aside; nothing else changes).

**Proof:** walk 25/25 twice on the real files with made-up rows dated 2099 (licences red/amber/absent, who, pages, the subscription
on the licences side, a vehicle row owner-only, R&M rows -- a "Lift AMC" kind of row too, never a licence -- the 45-day keep, the
follow-up with its digits masked, papers to upload = 3, Shavez's view with his licences page off and on, Sukhveer's switch
off/on, a battery problem, the order, the command line without -B writing no .pyc, one source down, no database, a WAL database
with a write held open, nothing written); the control (the box as it is, no door): 25 red as they must; five mutants (a licence
also on renewals · Shavez on a vehicle · a 'no paper' counted · an R&M row taken for a licence · no masking) each red; on the box
the same walk on the console's python, and the live shape on the live database read-only; rehearsed on a made-up root (dry · red
at 4 · red at 5 · install · again · undo · drift). Cold review: NOT SAFE on the first pass (an R&M service-log row without the
word "service" was taken for a licence -- the licences page's own test misses it); fixed in the door, every SHOULD applied. Second pass: with Shavez's licences page off, a
licence vanished from his list -- now it comes as a renewal, as his renewals page shows it; fixed and walked.
