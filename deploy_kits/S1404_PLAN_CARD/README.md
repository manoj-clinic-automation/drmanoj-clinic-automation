# S1404_PLAN_CARD (the parent, S722, 16-Dec-2026) -- clean-up step 1b: the Clean-up plan card on his Command console
**What.** One card under 'Waiting on staff' (his 'card final' 11:52, mock-up board CleanupCard): every step of all four projects, what waits for him first, the next
in order, the later ones, the other projects', on hold and done folded; per project its line and when it was last updated. On a step: Do first . Hold . a note.
**The plan lives here from now (D202):** finance.db, plan_step / plan_project / plan_log. Its first content is CLEANUP_PLAN_AND_PROGRESS as of 16-Dec 11:05 and the
estate roadmap. A session reads it at its open and writes it at its close from his login (POST /finance/console/api/plan, the acts are in cleanup_plan.py's head);
an install marks its own step: `/root/wa/venv/bin/python3 /root/finance/cleanup_plan.py --done <step> --kit <KIT>`.
**The morning line:** 07:15, one notification of the Clinic app: done, today, what is needed from him, how many are left. Off: `touch /root/finance/_off/S1404_PUSH`
**Files.** NEW cleanup_plan.py . owner_console.py 6b2334de -> five lines more (the mount) . owner_console.html 2a5007ba -> two lines more.
**Proof:** walk_s1404.py 16/16; the card drawn at 390 and 1280 px, light and dark, read and not read. --undo leaves the plan's three tables.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1404_PLAN_CARD/install_S1404_PLAN_CARD.sh
