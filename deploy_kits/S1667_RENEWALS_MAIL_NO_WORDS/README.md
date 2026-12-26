# S1667_RENEWALS_MAIL_NO_WORDS — the Scan App, session 789, 26-Dec-2026

**D11's small item** (the parent's S791 review, `messages/parent_S791_to_scanapp_d11`). The Renewals page's **Found in your mail**
offered mails in which none of the renewal words was found ("words found: none"): read from the owner's page today, 9 of the 20
shown — Medscape CME alerts, BSE and NSDL alerts, a YES BANK mailer, an IMA circular and other mailers with no renewal in them.

## What changes
- `/root/assetapp/renewals_one.py` a5bc512f → **70ff84e2**, one counted edit in `intake_mail`: a mail whose words (renew, policy,
  licence, subscription, domain, valid till, expiry, due date, registration, insurance, premium, membership …) are all absent is
  stored as `no_words` — kept, never offered, never counted. A mail with any of the words is offered exactly as before.
- Data step (`data_s1667.py`, once): today's **open** mails with no renewal words are set to `no_words`; their ids are kept in
  `renewal_mail_s1667`. A mail someone already answered is never touched. `--undo` puts exactly those back to open.
- Not changed: the parent's read of `vehicle_rows` / `fix_expiry` / `add_vehicle_row` (planned_S641_S1156); the mail feed itself.
  Mailers that DO carry a renewal word (Kia marketing, Meditate Daily, Quartz) still come — "Not a renewal" answers them for good.

## Proof (`walk_s1667.py`)
The real app on a fresh made-up assets.db: a worded mail offered, a no-words mail kept as `no_words` and not on the page, the card's
count 1, a `no_words` mail cannot be answered as if offered, a duplicate stored once; the data step's dry run, its run (the worded and
the answered mails untouched), its re-run (nothing), its undo (exactly what it set aside). 12/12 green. Control (the live file): red.

## Install (the owner)
After the publish, on the phone: `publish S1667`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1667_RENEWALS_MAIL_NO_WORDS/install_S1667_RENEWALS_MAIL_NO_WORDS.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1667_RENEWALS_MAIL_NO_WORDS/undo_s1667.sh`

check: none -- no new door; the Renewals card shows fewer mails, which is the point.
