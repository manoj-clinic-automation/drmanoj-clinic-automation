# S1203_LAB_GO_LIVE — the lab staff app switched on for Ranjit and Sukhveer (NK Pathology, session 664, 09-Dec-2026)

**Why.** K3's go-live (S658 plan; S1198 installed the app with the staff switched off). His word 05:50: "Ranjit login done,
stamp number set". First read: `drill_S1199.txt` PASS 03:20 (the lab's record restores from the encrypted nightly).

**What.**
- **The parent's portal (PLANNED `planned_S661_k3`).** `/root/portal/portal.py` cde012ce → TO: one block before `__main__` —
  a **Lab** tile (opens `/finance/lab/subah`: the morning list, the discharge with its stamp number), in Patients beside Report
  baaki; no role carries it, granted by name to **ranjit** and **sukhveer** (and in the fallback dict); drawn ONLY while the
  finance setting `lab.staff.on` = 1, read read-only from finance.db — unreadable = not drawn (a tile that only refuses is a
  trap, S223/S497). `tile_grants.json` v52 151c1bad → v53: sukhveer's `extra` + Lab; a new entry **ranjit** with sukhveer's mask
  (Attendance, Staff Register — the clinic's, not the lab's) + Lab. Every other login's home byte-equal.
- **Data.** Finance settings `lab.staff.logins` → `ranjit,sukhveer` (the login he made is **ranjit**, read on /portal/users —
  S1198 had `ranjeet`) and `lab.staff.on` → 1; the values before kept in `/root/finance/lab_staff_settings.bak_S1203.json`,
  put back by any red and by `--undo`.

**Proof.** `walk_s1203.py` 13/13 on the real portal (09-Dec bundle bytes; eleven made-up logins; switch on, off, unreadable; a
lost grants file); the control (the live code) 8/13; 2 mutants killed (no switch guard; a doctor role on the tile). TOs remade
from the live bytes by `make_s1203.py` on the server before anything is placed. Rehearsal on a made-up root: dry · install ·
again · undo · install · undo · red at [5/6] · kill at [4/6] · a traceback in the log · a drifted FROM.

**Install (one server line):** in the installer's header. **Undo:** `bash …/S1203_LAB_GO_LIVE/install_S1203_LAB_GO_LIVE.sh --undo`.
