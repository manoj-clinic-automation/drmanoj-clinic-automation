# S1152_BWS_NAMED_RECHECK — reception told WHICH bills changed, not the whole month again

**Sanjeevni session 636 · 07-Dec-2026 · F-2040 (the parent's S638 message) · the owner's "start" 05:52 IST.**

When Marg's list for a month changes after reception has finished the paper check, the server sends the month back to reception (`back_by = 'server'`) and already knows which bills changed. But reception's Aaj ka kaam showed the whole month again: *"November ke bill ki list print kijiye — 78 bill"* and *"Bill milan (November) … 78 bill (wapas aaya: list badli)"*. The owner saw it as stuck work.

Now, **in that case only**, the print line goes away and the milan line names the bills:

> Bill milan (November): list badli — sirf yeh 1 bill kagaz se milaiye: SAISUN PHARMA PVT. LTD IP009290 · 27-11 · ₹4,774 — phir 'Milan poora' dabaiye

Up to three bills are named (dealer · bill no. · date · amount), then "+N aur". A bill Marg no longer carries reads "Marg se hata: …". If the change went away: "list badli thi, ab koi bill alag nahi — sirf 'Milan poora' dabaiye". The statement page (https://followup.dr-manoj.in/finance/porders/bws) opens on those bills alone (its own "सिर्फ़" view) the first time it loads in that case.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/purchase_statement.py` | 41784e7d | `TO_PINS` | one appended block (72 lines, nothing else changed): `s1152_changed` · `s1152_text` · `s1041_line` wrapped · the page's load line |

**Unchanged:** the first check of a month, a month Darpan sent back, Darpan's, Amir's and the owner's lines, every write. Any fault: the lines as before. No setting changes.

**Proof:** walk 11/11 twice on copies of the 07-Dec database; control on the live file 6/11 red (the kit's own checks); a mutant killed (the server-only condition); the page's script checked by node (syntax + the first-load logic, 4 cases); rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1152_BWS_NAMED_RECHECK/undo_s1152.sh` (purchase_statement.py back, restart).
