# S1627_DOCTOR_WIDE — four more limbs for the doctor (the parent, S776, 25-Dec-2026; doctor plan D8 (b)(c)(e)(i) + the health page; his "NEXT BUILD CONTINUE CLUBBED IN THIS SERIES" 20:09)

**What he gets on the Doctor card** (each a check in `DOCTOR_CHECKS.md`):
- **health** — the finance health page (`/finance/health`) already watches the reception PC, the medical PC and its link, manojz's pipeline, the Marg report and backup, the backup, the outbox, the bank-statement road and the parts that load. But nothing turned its amber or red rows into findings. Now each system row that turns amber or red is one finding:
  - red **S1** for the backup, the Marg backup or a part not loaded;
  - otherwise **S2**;
  - the **lab PC's** row (from the Clinic PCs page) is included too.
  - His own rows (days to approve, the cash drawer, renewals, the cash/UPI notes) are his work, not faults, and are never findings.
- **phones** — the **lab mobile** asks the server for messages every minute. If it is silent 60 minutes or more inside the lab's hours (08:30–20:30), it is **S2** for NK Pathology.
- **sites** — every hour each clinic site (the portal, the register, the finance app, the scan app, attendance, the website and its www, GutLog, RxGuard) is asked over HTTPS by its public name, with the certificate checked. It must show its own page, because LiteSpeed answers 200 even when the app behind it is wrong.
  - Two wrong hours in a row give the site's own severity (**S1** for the four staff sites).
  - One wrong hour is S2 at most, so one blip never rings his phone.
  - **It finds a real fault on its first run:** `www.drmanojagarwal.com` carries a certificate for another name (browsers warn); `drmanojagarwal.com` is fine.
- **selftests** — every night (03:55) the staff ledger's own **342-check self-test** runs on a fixed clock (15-Nov-2026), which settles **F-2340**: it fails from December only by its own date arithmetic. The job pulse's self-test runs too. A failure is **S2**. Every path the ledger's test could touch is pointed at a temporary folder first. It runs with the ledger's neighbours off its path, because its check 85 still tests the advances page from before S1335 (a stale check, minted as its own fault at the close).

**How.**
- `doctor_core.py` gains the four checks and **one door**, `/finance/console/api/doctor/rows`. It hands the doctor's 15-minute run the health page's rows; **only the box's own cron token opens it** (no login does).
- NEW `doctor_probe.py` runs the sites hourly (:12) and the self-tests nightly (03:55). Both cron lines carry S1624's run mark.

**Files.** `/root/finance/doctor_core.py` 08bb0e80 (S1624) → TO_PINS · NEW `/root/finance/doctor_probe.py` · crontab +2 lines `# S1627_DOCTOR_WIDE`.

**Not in this kit, each its own:**
- (d) the Apps Script mails' expected list. The Janitor's own code is read first for its subjects.
- (f) the systemd drop-ins in the encrypted state backup (F-2331). That needs its restore drill read; the code bundle's `*.conf` wall is kept.
- (g) slowness (F-2227/F-2354). Its recorder runs to 28-Dec.
- (h) manojz's night pushed to the server. That needs a PC-side change.

**Proof.**
- `walk_s1627.py` **43/43**: today's 22 health rows read live give no finding; each row's rule; the door (token only); the lab mobile's hours; the sites' one-hour / two-hour rule, the certificate and no answer; the self-tests on the fixed clock with every path temporary.
- The REAL staff ledger passes **342** on the fixed clock.
- The control (the live files) goes red, and the mutants go red.
- S1624's walk passes 59/59, S1623's 22/22 and S1622's 31/31 on the new doctor_core.
- `rehearse_s1627.sh` covers the installer.

**Install:** `publish S1627_DOCTOR_WIDE` (needs S1624_JOB_PULSE in). Undo: `bash /root/deploy/repo/deploy_kits/S1627_DOCTOR_WIDE/install_S1627_DOCTOR_WIDE.sh --undo`.
**check:** health, phones, sites, selftests (new).
