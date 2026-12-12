# S1227_RM_JOB_SIMPLE — "Job with a bill or estimate", the simpler form

Scan App, session 676, 12-Dec-2026. His words 06:46 IST: "Job with bill estimate - check and refine, very cumbersome and confusing";
mock-up v3 board 4 — https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR — and his "Final" 07:25. Board 4 is the specification.

**What changes — https://followup.dr-manoj.in/scanapp/rm/job/new** (the R&M page's "+ Job with a bill / estimate")
1. **Which machine or place?** — type a few letters (the quick log's list) or tap a recent one; its place and who pays follow
   ("change" opens the payer).
2. **The paper** — "Scan / upload it now" (the phone's camera or a file: it becomes a stamped paper on the desk, on this job's R&M place,
   read in the background like every scan) or "Already scanned (N waiting)" (the papers on R&M with no job yet). Choosing one fills
   its amount, its kind, its supplier and its date. "This paper is: Estimate / Bill / Receipt".
3. **What was done?** — the machine's own ticks, and "anything more".
4. **Done by** — recent people (the paper's supplier when known), "Someone else" (type to find), "+ New person" (name and mobile).
5. **Amount** — from the paper; change it only if the final differs (both kept, as before).
6. **Paid?** — Not yet / Cash / UPI / Bank.
- **More** (folded): date of work (a date picker; the paper's date, else today), repeat every … months, note.
- **Save** → the job card, as before. The desk's "make its entry" (?paper=), Recurring upkeep's "done again" (?again=) and a machine's
  "+ Repair / service" (?machine=) open the new form with that paper / job / machine chosen.
- **The form as it was** stays one tap away — "the full form (every field)" at the bottom (/rm/job/new?old=1).
- The same saves underneath (the job, its paper joined, Shavez's "to confirm" lines, Recurring upkeep on Renewals); nothing new is stored.
  Every check passes before the first write. Who: as before (Dr Manoj; Shavez while R&M is on for him).

**File:** `/root/assetapp/rm.py` 3861aa01 (S1226) → TO in `TO_PINS.md5`. One counted edit (`make_s1227.py`): `block_s1227.py` before the
run section; `init` re-bound at load (F-2038) to point /rm/job/new at the new form. K18 = "S1227".

**Proof (cloud workspace, a code-only pack, made-up 2031 rows):** walk 13/13 twice; control 11 red on S1226's file; 5 mutants killed
(a paper left off its job's R&M place; the paper's kind ignored; a Sanjeevni paper let through; the paper's date ignored; "done again"
not recorded). The form driven in a headless browser at desktop and phone width 8/8 (pick the machine → its ticks and payer; pick the
waiting paper → amount, Estimate, supplier, date; save → the job card with the estimate joined; scan a photo; a refusal keeps the
machine and marks the step to fix in red; the heading readable). The other kits' walks: as on S1226's file; S1213, S1059 and S1068 post the OLD form's fields, so they run from
`old_form_walks/` pointed at ?old=1 (the address only) — each exactly its own result as before. The live shape on a copy of the live
database at [3/6] (one made-up job saved on the copy). Rehearsal on a made-up root.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1227kit && \cp -rp /root/deploy/repo/deploy_kits/S1227_RM_JOB_SIMPLE /tmp/s1227kit && bash /tmp/s1227kit/install_S1227_RM_JOB_SIMPLE.sh`

**Undo:** `bash /tmp/s1227kit/undo_s1227.sh` — rm.py back from `rm.py.bak_S1227_3861aa01`; jobs already saved stay.

S1227_RM_JOB_SIMPLE · Scan App S676 · 12-Dec-2026
