# S1000_STOCK_RETURN_NAME — the STOCK return's name read apart from the mobile field

**29-Nov-2026 · Sanjeevni session 558 · the owner's fault of 29-Nov (the approvals page, day 28-Nov).**

**What went wrong.** A batch swap is ONE non-cash sale and ONE sale return under the name STOCK / STOK. On 28-Nov the sale A005078
(Rs 599, typed "STOK") was taken as STOCK; the return CN00313 (Rs 599, the same three medicines on newer batches) was not. Darpan had
typed "1" in Marg's MOBILE NUMBER field. Marg prints the mobile field and the name in ONE cell — in the real 28-Nov report the cell is
"1", ten spaces, "STOK". Our reader squeezes the spaces and only peels off a full ten-digit mobile, so the name was stored as
**"1 STOK"** (review queue: patient_name = guess_name = "1 STOK", phone_last4 empty, clinic ID empty). S982 matches the WHOLE name, so
"1 STOK" counted as an ordinary counter return: Cash received Rs 599 low, counter returns one too many — on the Hub's day, Darpan's
Kal ka hisaab and card, Bhati's sale check, the Hub's month, the month table and the returns check.

**The fix.**
1. STOCK is decided on the **name field alone**. A value in the mobile field — real or junk ("1", a 9-digit slip, a mobile typed with
   a space) — never stops a match. A clinic ID on the bill still blocks STOCK. Stored data is read, never changed.
   *When the digits are taken off:* text that still holds Marg's own layout (columns 1-10 no letter, column 11 a space) is split at
   column 12. No stored row holds that layout today (the reader squeezes the spaces before anything is stored), so every stored row
   takes the fallback: the leading words that are digits through and through are taken off, provided a word is left. A word with a
   letter is never touched and nothing is taken off the end — "STOKIST", "RAM STOCK" and "STOK 1" are never STOCK.
   The same rule is used by every reader of stock_adj's matcher (day_resync, the returns check, the bank match, the batch-swap judge).
2. The **STOCK line on the approvals page opens** to its bills and each bill to its medicines, exactly as "Without cash" does. No other
   visual change.
3. **One re-sync at install** of every pharmacy day from 01-Nov whose bills now newly match, through day_resync's own path, one audit
   row per day, undone by the undo. A day the owner has **approved or locked** (day_entry.status) is never touched — it is listed.
4. Setting **stock.name_field** (default 1). 0 = S982's behaviour exactly.

| file | FROM → TO | what |
|---|---|---|
| `/root/finance/stock_adj.py` | 834b7c66 → 33e5b9db | the name field, the clinic-ID block, the setting, `bill_is_stock`; its own test 13 + 27 |
| `/root/finance/day_resync.py` | 2786a17b → cc53c356 | STOCK by the name-field rule (review queue and both identity tables); home / procedure read as before; the setting seeded |
| `/root/finance/returns_kinds.py` | 4f085370 → b9357a46 | the returns check asks stock_adj by the bill (the same rule) |
| `/root/finance/sanjeevni_day.py` | af5f979c → f3d7fae5 | the Hub's STOCK list carries each bill's item lines and the text as typed |
| `/root/finance/finance_ui/finance_approvals.html` | 34141b06 → a1a855bb | the STOCK line opens like "Without cash" |

**Cold review: SAFE, 4 SHOULDs, all built in.** (S1) the half-hourly day_resync may book CN00313 itself between the files being
placed and the one-time re-sync: the re-sync then still re-decides Darpan's stored day (whenever its stored expected figure is not the
books' own) and claims those rows in its audit row, so the undo sees them. No lock exists that the cron honours (only the ALL_OFF
switch, which would stop every Sanjeevni job), so the re-sync is made race-proof instead. (S2) the approval status is read again inside
the re-sync's transaction. (S3) the installer refuses, in plain words, when the box's STOCK names do not include STOK. (S4) the undo
takes the installer's lock, puts the files back FIRST, then takes the rows out; the installer's red path does the same.

**Proof.** `walk_s1000.py` 37/37, twice, on made-up 2099 days over a copy of the live database; the control on the live (S982) files
WALK 12/37 — 25 checks red by behaviour (Cash received Rs 599 low, the return a counter return, the STOCK line with no return and no
medicines). S982's, S979's, S927's and S939's walks the same on old and new files; S982's 45-day read the same. The live shape on a copy
with the REAL 28-Nov sale report pushed through the real door: only 28-Nov moves — Cash received +Rs 599, the STOCK line sale 599 ·
return 599 · net 0 with 6 medicine lines, the returns check's counter returns 2 → 1 (Rs 490), Darpan's expected cash +Rs 599, the
month's cash income +Rs 599; 01-27 Nov: no figure moves (also with STOK among the names). The same day APPROVED: listed, not changed. The race (the half-hourly
re-sync run between placing and the re-sync, on the same copy): every figure the same as without it, Darpan's stored day re-decided;
its undo gives every figure of the original back.
Undo: every figure back. Rehearsal on a made-up root (dry, red at three steps puts back, the race during the install, again,
undo refused while the lock is held, undo, install, undo, wrong FROM refused, no STOK refused, a moved read pin refused, the lock, a
corrupt kit). No ten-digit number in the kit.

    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1000kit && \cp -rp /root/deploy/repo/deploy_kits/S1000_STOCK_RETURN_NAME /tmp/s1000kit && bash /tmp/s1000kit/install_S1000_STOCK_RETURN_NAME.sh

Undo: `bash /root/deploy/repo/deploy_kits/S1000_STOCK_RETURN_NAME/undo_s1000.sh` (under the build lock: the five files back to S982
first, then the re-sync's rows out on days still unapproved, Darpan's stored handover as it was).

S1000_STOCK_RETURN_NAME · 29-Nov-2026 · Sanjeevni session 558
