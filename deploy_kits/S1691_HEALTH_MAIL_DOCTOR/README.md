# S1691_HEALTH_MAIL_DOCTOR — the parent, S804, 27-Dec-2026

**His ask (27-Dec 11:34):** the doctor section in the morning mail needs better formatting.

**What changes:** one file, `/root/wa/clinic_health_report.py` (7af21432 → ba55ee8e). The 08:00 "Clinic health" mail
(its own systemd timer; the 27-Dec mail went at 08:00 IST) now opens with a laid-out section:

- `DOCTOR — N open (S1 urgent · S2 · S3 minor)` and the console's address on its own line;
- **NEEDS YOU** — numbered, S1 first then oldest; each item: what it is, the action, and its page address whole on a line of its own (ten printed, the rest counted);
- **BEING WATCHED** — S1 / S2 findings that need nothing from him;
- **BY PROJECT** — Clinic, Sanjeevni, NK Pathology, Scan App, one line each;
- the count put right by itself.

It replaces `doctor_core.line()`'s one sentence, which was cut at 300 characters (the 27-Dec mail ended mid-address).
`doctor_core.py` is not touched — its line stays the console card's. The timer-job lines now read in IST (they printed UTC).

**Install:** his publish, then `publish S1691` in Termius. No restart; tomorrow's 08:00 mail shows it.
**Proof on the box:** [5/5] renders the section from the live `finance.db` opened read-only — no mail is sent.
**Undo:** `bash /root/deploy/repo/deploy_kits/S1691_HEALTH_MAIL_DOCTOR/install_S1691_HEALTH_MAIL_DOCTOR.sh --undo`
