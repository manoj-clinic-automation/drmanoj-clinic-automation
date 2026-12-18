# START HERE — SESSION 734 — written at the S732 close (the NK Pathology chat), 18-Dec-2026, morning

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.** It may open the same day: then the live files are ahead of the bundle (point 2).

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections; **session 734 is RESERVED for the NK Pathology chat** (a pinned write on `board/_numbers` as the first act). First line of every reply: **NK PATHOLOGY chat · S734**. Never run `git` in the device shell. (733 is the parent's, open in parallel: its files are `/root/portal/calls_*`, `/root/wa/`.)
2. **The live bytes (DECLARED-PENDING to the 19-Dec bundle; until then take them from the kits' `to/` folders, S1443 – S1446):** `lab_journey` **201f46af** (S1443) · `lab_journey_web` **5ac3d9e2** (S1443) · `lab_door` **d9f6fc78** (S1446, 18 mounts) · `lab_bhawna_pages` **5832a51e** (S1446) · `lab_bhawna_more` **96161558** (S1446) · `lab_master` **e9c1d6e4** (S1446) · `lab_test_list` **2fc532c5** (S1446) · `lab_costs` **ad2177dd** (S1445) · the parent's `bhawna_home` **32119a74** (S1443). Unchanged: the Register's §S732 list.
3. **Read first:** the Runbook §2N · the Book **v18** §1, §2, §5 · `claude/S730_TESTS_PACKAGES_MODULE_LIST.md` parts B3, B4, C4, C5, C6 (the rulings of this build). **Then `lab_journey_web.py`'s Estimate and home booking** (`/r/estimate`, `/r/home`, `est_model`, `book`) whole, before any change.

## 4 · The work (D1522; his words 09:04 – 09:08, 18-Dec)

*"is it possible to build few today, such as your second point, third point, at least?"* · *"These builds should be also modular so that they can be added to any staff. Right now, I would like them for Alicia and Chavez also."* He had already said yes to the plan below by asking for it; **begin, ask nothing the drawing answers.**

**The drawing:** `https://claude.ai/artifact/QCLs37HnppmLXpRdS7Am15`; source `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S732\S732_test_master_drawing_source.zip` (`cv/root/project/`: RateStaff, RatePatient if there, Settings, HomeAsk, Messages, LabPhone, the Hindi pages "what to tell the patient" and "send to the patient").

**First — modular.** Each piece is a module with its OWN list of logins (a finance setting each, like `lab.reception.logins`) and **one page for him, "Who has what"**: the modules down, the staff across, one tap gives or takes. The first filling: Shivani, Alisha, Shavez. A module given to a person puts its button on that person's home (F-2281: not delivered until it does). Their homes are the parent's (`staff_home.py`, the portal): they place from `/finance/lab/api/modules`; see whether a new entry is enough, else a PLANNED line. Never add anyone to `lab.staff.logins` or `lab.reception.logins` for this: the phone alerts and the homes read them.

**Kit 1 — the staff's price tools:**
- *The A4 rate list*, his present layout, the vial beside each test (staff copy); a patient copy without vials. From `lab_master.master()`; no cost ever on it; a test without a rate is left out; old Labmate entries left out.
- *Home collection in the Estimate (C6, D1507):* Screens 1 – 4 always free · above ₹1,500 payable free · else ₹100 once a visit, inside the area · a locality marked "ask first" or not on the list: the booking waits "to be confirmed" on his and Dr Bhawna's pages, the first answer stands, who approves sets the charge. Limit, charge, free packages and localities = settings he changes on screen. The list of localities stands in C6.
- *"Why NK" card*, Hindi, the points of D0 round 2 and C4: never NABL, never what other labs do, no "automated" biochemistry, enzymatic creatinine or direct LDL (switches, off until the EM200 comes).
- Shivani's Estimate keeps working as it does today: compared before and after, the new parts beside it.

**Kit 2 — WhatsApp from the lab phone, first stage (C5):** type the number, tick what to share (a package, rates of chosen tests, an estimate, the preparation note, the location), see the message, WhatsApp opens on the lab phone with it written, **the staff press Send**. Nothing installed on the phone. Each one logged: who, when, what, the number's last four on the page. One at a time, to a patient who asked. **The phone pressing Send by itself (Sanjeevni's macro pattern) is a later stage, only if pressing Send becomes a burden; told to him so.**

**Check on the way:** 31 tests have no confirmed sample, fasting or report time. Dr Bhawna's prices page says "Not confirmed yet"; **does reception's Estimate and its print still say "fasting not needed" for them?** Put it right there too.

**The template for a kit:** `deploy_kits\S1446_BHAWNA_CHANGES_PRICES_DTH` (installer, `live_look.py`, 22 earlier walks; `walk_s1399` counts the mounts: 18 → 19). The VM's rehearsal root may be gone: `mkroot.py`, `reh5.sh`, `seq5.sh` are in `03_WORKING_PAPERS\S732\k5\`. A `.json` in a kit needs its exact-path line in `.gitignore` AND a scratch git that shows it tracked (F-2289). A live check names a test by code or full name (F-2290).

5. **First, what he or Dr Bhawna found in using the new pages** — it comes before the build. Waiting on him: 27 rates (ten suggestions are from the 2021 DTH list, told to him) · his real salaries and internet on `/finance/lab/tests/expenses`.
6. **Waiting on people:** 14-Dec Lab No. 7 (synovial culture, MDC) · 16-Dec Lab No. 2 (culture in our lab, 18-Dec) · 16-Dec Lab No. 10 (PAP) · 17-Dec Lab No. 6 (FSH, LH, E2 not marked sent) · the PS given to the lab never entered (in hand −16) · the DTH laptop's Drive (F-2263) · F-2287 (PSDTH has no "used" tap).
7. **After this:** the patients' page with QR and the lists for Labmate and the website · his own five modules · reception's enquiry page (explained to him 09:03; to be drawn first).
8. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace; no name in the repository; a staff login is used to READ only; staff screens Hindi, his and Dr Bhawna's English; costs only on his and Dr Bhawna's pages; nothing on the parent's files without a PLANNED line; keep chat short; no technical questions to him. One kit at a time, two steps in separate blocks: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then `publish S####` in Termius.

*Written at the S732 close, 18-Dec-2026, 09:3x IST.*
