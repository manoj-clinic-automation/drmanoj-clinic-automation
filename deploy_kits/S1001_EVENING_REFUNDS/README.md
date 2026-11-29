# S1001_EVENING_REFUNDS — the evening push names the day's refunds (the parent, S562, 29-Nov-2026)

**His words (D1109, 28-Nov 13:10–13:42, "ok" on the six screens, FINAL) — screen 3:** the evening push goes to Shavez and reception, as now. It names every refund written on the desk that day — who, how much, Cash or UPI, and by whom. If Docterz still carries the bill, reception's one evening job is to cancel it, and the next export clears the line by itself. The all-clear push also states the refunds, so money going back is never silent.

**The screen:** the slip desk's evening box, `https://followup.dr-manoj.in/finance/slips/desk` — "↩ Aaj wapas diye": one card per refund (slip, name, ID, ₹ and Cash/UPI; "Shavez ne 11:42 par likha · limit mein, khud manzoor"; what Docterz shows). A whole refund of today's slip that the export still bills carries one tap, "Docterz mein radd kar diya", and the box's heading says "Shaam ki jaanch: N kaam baaki — refund ka radd Docterz mein".

**The push:** "<day>: N kaam baaki — N refund ka radd Docterz mein" / "Baaki sab theek. Tap karke dekhein." (with missing slips or money lines: "· N refund radd" added). The all-clear: "<day>: sab theek ✓ · aaj N refund ₹X (Docterz mein radd)". A refund written after an all-clear is told once at the next export. **A day with no refund reads exactly as before.**

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/evening_check.py | the parent | 530a23b4 (S999) | the day's refunds (clinic_register.desk_refunds, the register's own list) judged against the same export — patient by patient: OPD by the count of consultation rows, X-ray and procedure as one head, other live slips at rate − chhoot + cash given back; two refunds shared out in order; a patient with a radd today raises no money line of his own (one fault, one line — an approved radd's slip is 'cancelled'); the tap recorded against the export the box was drawn from |

**Asks nothing of Docterz tonight:** a part given back in cash (Docterz keeps the bill); a refund of an earlier day's slip; a name-only slip is named ("Docterz mein naam se dekh kar bill radd karein") but not counted as a job.

**Proof (device VM, the 29-Nov copy):** walk_s1001 37/37 on the TO (made-up slips on future days of a copy, IDs made at run time, the push caught by a stub; one radd through the desk's own write, add_cancel + own_ok); the control on the FROM red (1/9); shape_s1001: 36 real days read the same by FROM and TO; S999's walk 45/45 on the TO. Cold review + second look by sub-agents, every MUST fixed before placing. The installer repeats walk, control and shape on a copy of the live database before placing anything.

**Install (any hour; seconds of clinic-finance restart):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1001kit && \cp -rp /root/deploy/repo/deploy_kits/S1001_EVENING_REFUNDS /tmp/s1001kit && bash /tmp/s1001kit/install_S1001_EVENING_REFUNDS.sh`
**Undo:** `bash /tmp/s1001kit/install_S1001_EVENING_REFUNDS.sh --undo` (the column and the table stay, unread).
**Switch:** `EVCHK_REFUNDS=0` (portal config or the environment) — the S999 evening as it was.
**Adds on first write:** `evening_check_push.refunds` (keys adj_id:what, no names) and `evening_refund_ack` (adj_id, export_id, who, at).
**Not in this kit:** the owner's own evening summary line (screen 6, his revenue report); desk_money's words after a part refund still say "fix Docterz" (NIT for a later kit).
