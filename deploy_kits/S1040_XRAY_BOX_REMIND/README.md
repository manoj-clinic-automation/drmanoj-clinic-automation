# S1040_XRAY_BOX_REMIND — the X-ray name box comes back (S587, 01-Dec-2026; the owner's YES 12:14 IST)

**Why:** S1030 shows the reception screen a Hindi box when an X-ray photo in the X-ray inbox has no / two clinic IDs in its name —
once per name. A box closed by a stray Enter was never shown again (S582's review note).

**What changes:** one file on the reception PC, `C:\ClinicAgent\reception_agent.py`, S1030.1 (f289bedb) → S1040.1 (TO_PINS.md5).
While the same photo still sits in the inbox with the same bad name, the box comes back **2 minutes after it was closed** (config
`xray_name_remind_seconds`, 120), **at most 5 times** (`xray_name_remind_max`), never while a box is open, with one line on top:
"Yaad dila rahe hain -- yeh photo abhi bhi theek nahi hui". Renaming the photo, or the mailbox moving it out of the inbox, ends it.
The log keeps counts only. `"xray_name_flag": false` still turns the whole flag off. Nothing on the server.

**How it reaches the PC:** a signed job through the agent's own update path (as S1030): `jobs/j_send_S1040_1.py` writes
`reception_agent.py.new` only if S1030.1 runs and nothing waits; `.prev` kept; the guard puts S1030.1 back if the new one dies.
Read-back `jobs/j_read_S1040.py`; undo `jobs/j_undo_S1040.py`. Sent only on the owner's YES (given 12:14).

**Proof (VM, made-up roots):** `python walk_s1040.py to/reception_agent.py <the server's records.py>` (A05 needs it) — 37/37 GREEN (S1030's 23 checks + 14 on
the reminders: back after two minutes from the close, never while open, counted from the close, at most five, renamed / moved
out / switched off → none, the settings read and cleaned, a failing box still marks the close, the Drive offline, the sister rule by day). CONTROL on S1030.1 → RED (A01, R01).
The S448 agent suite on S1040.1: 158/158. The jobs on a made-up `C:\ClinicAgent`: unknown → nothing written; S1030.1 → .new
(md5 right); twice → refused; already S1040.1 → nothing; undo writes S1030.1 back.

Files: `from/` S1030.1 · `blocks/agent_remind.block.py` · `make_s1040.py` · `to/` · `make_jobs_s1040.py` · `jobs/` · `walk_s1040.py` ·
TO_PINS.md5 · SUMS.md5.
