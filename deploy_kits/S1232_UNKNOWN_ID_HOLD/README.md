# S1232_UNKNOWN_ID_HOLD — Sanjeevni S670, 12-Dec-2026 — the parent's S663 message, item 2

**What went wrong.** A Marg bill of 26-Nov (Rs 408) carried a clinic ID with one digit wrong. When the day was ingested on 27-Nov, `finance_ingest.resolve_patient` created a patient for that ID, weeks before Docterz issued it. On 12-Dec a new patient registered under that ID, and slips and the patients page showed the other person's name. The parent fixed the data at 12:04; this kit stops it happening again.

**The change.** `finance/finance_ingest.py` e5853428 → 79ba701f. In `ingest_day`, just before the S220 name-check: a bill whose clinic ID the patient list (`patient_ref`) does not hold no longer creates a patient.
- First the existing ladder is tried (mobile, last four + name, same-day visit). If it names a patient, the line goes to that patient and the rung is recorded (`identity_resolution`), exactly as for an ID-less line.
- Otherwise the line rests on WALK-IN with its money unchanged, and one `identity_dispute` is opened under the bill's own ID, with the note *"(no such patient ID in the clinic's list)"*. That is the question for a person that the returns desk and the day panel already show. The S220 check's own question is held back for that line, so it is not asked twice.
- Switch: setting `ingest.unknown_id_hold` (absent or '1' = on; '0' = the old way). Any fault inside the block = the old way.

**Why "not in the list" and not "ahead of the highest ID".** Since August only four patients were ever created by a bill — all typos or junk (two of them two-digit IDs). Every real ID was already in the list when its bill was ingested, because the Docterz master is synced before the morning's sale export.

**Proof (device VM: the 12-Dec bundle's /root/finance, a copy of the 12-Dec database).** Walk, 6 cases on made-up 2030 days, each on its own copy:
- **A** a known ID attaches to it, with no patient created and no question opened.
- **B** an unknown ID creates no patient; the line is on WALK-IN with Rs 408 and there is one open question under its own ID.
- **C** with the switch off, the old way: a patient is created.
- **D** a bill with no ID and no name goes to WALK-IN, with no question.
- **E** the money stands.
- **F** no second question under WALK-IN.

New 6/6 twice; the live file fails B (the control). Mutants m1 (the guard never fires) → B, m2 (the second question not held) → F, m3 (the switch ignored) → C, each red. The installer was rehearsed on a made-up root. On the server, [3/6] runs the same walk, control and mutants on a copy of the live finance.db.

**Also needed (Darpan, in Marg):** that 26-Nov bill's clinic ID corrected in Marg (named in the parent's board message, not here). Until then, a re-export of 26-Nov puts the bill back on the newly registered patient (that ID now exists, so this guard does not stop it; the S220 name-check opens a question).

Install (one line; keeps running if the window closes; output also in `/root/deploy/S1232_install.log`):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1232kit && \cp -rp /root/deploy/repo/deploy_kits/S1232_UNKNOWN_ID_HOLD /tmp/s1232kit && : > /root/deploy/S1232_install.log && (setsid nohup bash /tmp/s1232kit/install_S1232_UNKNOWN_ID_HOLD.sh > /root/deploy/S1232_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1232_install.log)`

Undo: `bash /root/deploy/repo/deploy_kits/S1232_UNKNOWN_ID_HOLD/undo_s1232.sh`
