# S1265_LICENCES_UPLOAD_BOX — "Papers to upload" on your licences page (Scan App S686, 13-Dec-2026)

His word 15:59 IST: "okay to build now", on mock-up QqcpfkUppgWynD382EeBPr (screen 1).

- `/root/assetapp/licences.py` afb59173 → e56b8f85 (one counted edit in `init` + one appended block):
  - **Papers to upload**, a box at the top of the list: every licence with no paper (**Add the paper** · **No paper**) and every "still to add" row (**Add it** · **No paper**). Shavez sees the box without the No paper button.
  - **No paper — kept so**, folded under the box, with **Undo**. A licence kept without paper shows "no paper · kept so" in its Paper column, and stays so when renewed.
  - **Follow up**: an orange line on a licence's page with **Done ✓**, and "Follow up" beside its name on the list; "+ Add a follow-up note" on any licence (you only).
  - New tables `lic_nopaper` and `lic_followup` (an undo or a Done marks the row; nothing is deleted).
- **Data step** (once; a second run changes nothing): the NK Pathology cylinder gets its own fire-extinguisher row (same date as the clinic's); Marg ERP, Webuzo and the DTH laptop's Labmate kept without paper; NK's CMO note moves from its "Issued by" line into a follow-up line, and "Issued by" goes back to "CMO Bareilly".
- The scan app restarted. The database is backed up before the data step.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1265kit && \cp -rp /root/deploy/repo/deploy_kits/S1265_LICENCES_UPLOAD_BOX /tmp/s1265kit && bash /tmp/s1265kit/install_S1265_LICENCES_UPLOAD_BOX.sh
```
**Undo:** `bash /tmp/s1265kit/undo_s1265.sh` (the list as before; the two new tables stay, unread).

**Proof:** walk 12/12 twice on the real app (made-up licences dated 2099); the control on the live file: 10 red as they must, the app and the list green; S1229's walk (33) and S1246's walk (6) the same with the new file; the live shape on a copy of the database; rehearsed on a made-up root.
