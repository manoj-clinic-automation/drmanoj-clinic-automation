# S1654_AMC_JOINED_NAME — Scan App S786, 26-Dec-2026 — F-2237

**What it does.** The AMC form (`/scanapp/bills/<id>/cover`, "File as a machine's AMC") picks the machine itself when the
paper writes the machine's name **joined**: B-0448 reads "VIS-MiniVIDAS", the machine is "Lab (NK) — Mini VIDAS", and the
form picked nothing (he chose it by hand). Two or more of the name's words written together (six letters or more, every
space and sign taken out) now count as those words. One name word inside a longer word still counts for nothing, and a tie
still picks none — as before.

**File:** `/root/assetapp/asset_machine.py` 52d10586 → two counted edits (`s1415_joined` added before `s1415_machines`;
the score line). No data step, no switch, no new door. Not in this kit (his word 10:19, "this fix only"): the contract
dates on such a paper, and F-2106(a).

**Install:** `publish S1654` — or after the PC's publish:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1654_AMC_JOINED_NAME/install_S1654_AMC_JOINED_NAME.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1654_AMC_JOINED_NAME/undo_s1654.sh`

**Proof:** `walk_s1654.py` = S1415's walk whole (25 checks, green) + J1–J4: 29/29 with the new file; the live file (the
control) J1, J2 red. Mutants: a single word inside another counted (J3 red), joining never seen (J1, J2 red); keeping the
signs is an equivalent mutant (whole-word matching already splits on them). Live shape read from his login: B-0448's line
"VIS-MiniVIDAS · s/n IVD5207316"; its form today picks nothing.

**check:** none — no new door; the AMC form is under the doctor's errors and crawl checks.
