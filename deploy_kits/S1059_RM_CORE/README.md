# S1059_RM_CORE — kit S1059 · 02-Dec-2026 · Scan App session 597 · K1 of S595_RM_FINAL_PLAN (D1217, D1219)

**What it is.** The Repair & Maintenance section his mock-up v2 FINAL (08:22 IST 02-Dec, `https://claude.ai/artifact/XPY4Y86vpGoiugAZaJ8pu5`)
specifies — K1 of four: jobs, their papers, contractors & technicians with several contacts and Call / WhatsApp taps, his view, the
bar's tile, and ONE new choice on the sorting desk. Construction work is unchanged; R&M is never Clinic equipment (no asset is made
from an R&M paper). Upkeep on Renewals is K2; the genset diesel log K3; the pack hand-off and his console line K4 (a board note to the
parent — the parent's files are never edited here).

**What he sees.**
- *Scan app bar:* **Repair & maintenance**, beside Batteries. The section: open jobs (unpaid · a field still to fill · a figure to
  confirm), papers put on R&M with no job yet, every job by month, recurring upkeep with *Done again — new job*.
- *A job's card:* trade, place, what was done, date, who attended, machine, for whom (Clinic / Dr MK personal / NK Pathology), the
  **final amount beside the paper's printed total** (both kept; the paper is never changed), paid (mode + date), repeat every N
  months, note; its papers with their scans and read lines; the contractor's Call and four ready WhatsApp messages; the history.
- *Contractors & technicians:* one list for every trade, several contacts each; WhatsApp only for a ten-digit mobile, Call only for a
  landline (the films supplier's rules); every tap recorded (who, when, which message) — **nothing is sent by the server**.
- *His view* (owner only): this FY / last 12 months / last month; spend by month, trade, person, machine, place; unpaid; overdue.
- *The sorting desk:* under Clinic expense, **Repair & maintenance** — a short form (trade, where, who attended — or add the paper's
  supplier to the list with one tick — machine, final amount, for whom, paid?, or join an open job). **For whom must be chosen**
  (never guessed); an empty field stays empty and shows on the job as "to fill". Save makes **RM-####** and opens its card. The paper
  goes where For whom says: Clinic → the clinic lane, group R&M (accepted as a clinic group is); Dr MK personal → his expense lane;
  NK Pathology → the lab lane. The Month gains a **Repair & maintenance** section for the clinic's R&M papers.
- *Shavez:* nothing until Dr Manoj taps **Repair & maintenance for Shavez** on the Switches card (`rm.on`, installed OFF). Then the
  section, the desk's choice and the cards — **never a Dr MK personal job** (refused server-side). A final amount he types that
  differs from the paper, or a For whom he changes, carries "to confirm" until Dr Manoj saves the card.
- *The first entries* (the data step, once): machine record **Genset — Eicher 15 kVA**; **RM-0001** from **B-0368** through the
  desk's own Save (estimate slip · Machines & equipment · Generator room · Agarwal Associates · final Rs 5,200 beside printed
  Rs 5,593 · Clinic · not yet paid · repeat every 6 months → next 28-05-2027); Agarwal Associates on the list **with no contact
  number** — he types them. Made only when B-0368 is exactly as read on 02-Dec; otherwise nothing is written and the reason printed.

**Files** (FROM → TO in `TO_PINS.md5`): NEW `/root/assetapp/rm.py` · `/root/assetapp/asset_register.py` 1c0883b0 (the bar's tile; one
guarded block at the foot) · `/root/assetapp/sorting_desk.py` 2eeb8b39 (the choice, its form, The month's section, the switch) ·
`/root/assetapp/clinic_papers.py` 91305fe0 (`rm` kept apart from the consumables; an R&M supplier counts as its own group so no later
paper of theirs is auto-grouped as a consumable; `rm` is a clinic-lane group). Read only, pinned: `claude_reader.py` 4a66ee35. All
four are the Scan App's own. Built by `make_s1059.py` — exact, counted edits on the 02-Dec bundle's bytes; the installer rebuilds
them on the box and refuses if they differ. `clinic_papers.py` (drift 5) was read whole first.

**Proof.** `walk_s1059_app.py` 55/55 on the REAL scan app (its own made-up database, rows dated 2031, made-up names and numbers built at
run time): the first entries refused while B-0368 is placed, then made through the desk's Save, then not twice; the desk's choice
after Construction; Save refused without For whom (paper unchanged — control); Clinic / Dr MK / NK placement; the final never
overwrites the printed total (control); an estimate + its bill counted once; a Construction paper never in R&M (control); a
consumable stays one (control); The month's R&M section; Shavez with the switch OFF — no section, no choice, Save refused; ON — the
section without the Dr MK job, its card refused (control); "to confirm" set by Shavez, cleared by the owner; several contacts; the tap
recorded then wa.me / tel: (a landline's WhatsApp refused — control); upkeep moved forward once by *Done again*; a receipt (and a credit note) for an R&M bill filed with its job (no job of its own, never spend; the job
reads paid); a paper put elsewhere by a person leaves its job (desk) or is no longer counted (papers page); For whom changed on a card
moves only the papers still on R&M; the owner's void; the first entries refused when B-0368 was put on another lane; every page 200.
**Control on the live files: 45 of 45 red as they must.** Mutants: the 'placed elsewhere' filter dropped — killed (R6); For whom made
optional at the desk — equivalent (the job's own field check refuses it too). Neighbours on the new files: S973 26/26 · S1052 14/14 · S838 9/9 · S841
20/20 · S835 29/30 (its one red, R1 — the reader's prompt — is the same on the live files). `live_s1059.py` on a copy of the live
database (counts only): The month's every section for 13 months unchanged with the new files, the first entries, then every R&M page,
the desk and both month pages 200. `rehearse_s1059.sh` 9/9 on a made-up root (dry run · red at [4/6] and [5/6] put back · install ·
already installed · undo · reinstall without a second RM-0001 · undo refused after a later change · a wrong FROM refused).

**Reviews.** Cold review: NOT SAFE (3 MUST — a receipt for an R&M bill could not be saved; a card's For whom moved papers placed
elsewhere; the first entries' lane check — all built in, with 8 SHOULD and the small ones). Not built, backlog: the R&M *Paid?* does not
write the desk's own payment record (the job reads the desk's payments; not the reverse) — a later kit.

**Install** (his publish + one line):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1059kit && \cp -rp /root/deploy/repo/deploy_kits/S1059_RM_CORE /tmp/s1059kit && bash /tmp/s1059kit/install_S1059_RM_CORE.sh`
[3/6] prints the live shape (counts); [5/6] the first entries and Shavez's switch state.

**Undo:** `bash /tmp/s1059kit/undo_s1059.sh` — the three files back from `*.bak_S1059_*`, `rm.py` moved aside, every paper on the R&M
group put back to "not sorted" (audited `server (S1059 undo)`); the R&M tables and rows are kept, unused. The database before the
data step: `assets.db.bak_S1059_<time>`.
