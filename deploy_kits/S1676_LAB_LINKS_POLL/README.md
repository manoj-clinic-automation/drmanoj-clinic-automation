# S1676_LAB_LINKS_POLL — the parent, S792, 26-Dec-2026 — NK PATHOLOGY'S FILES (board `planned_S792_nk_day_report_msg`)

- `/root/finance/lab_day_report.py` 1e441825 → TO: a staff row's link — the reminder that rings the person's phone — goes by **job**, as
  `lab_collect`'s own lists say who may open which page: DTH staff `/finance/lab/dth`, collectors and centre staff `/finance/lab/c`,
  NK lab staff `/finance/lab/pending`. It went by the DTH morning list (NK S790's answer), so Sukhveer was sent pages that refuse him.
- `/root/finance/lab_msg.py` dd939863 → TO: the lab mobile's poll writes `seen` / `battery` to lab.db **at most once a minute** (D9 fix 3);
  every poll still answers; the doctor's `phones` check keeps its minute.

**A lab kit: installs only 21:30 – 07:30 IST** (it stops, nothing changed, outside those hours).
**Proof:** walk_s1676 9/9 on made-up lab and finance databases; the live files red (3/9); rehearsal 14 cases. Restarts clinic-finance (healthz 200).
**Install (after 21:30):** `publish S1676` — or after the double-click:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1676_LAB_LINKS_POLL/install_S1676_LAB_LINKS_POLL.sh`
**check: phones, logins.**
