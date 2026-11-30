# S1017_RETURNS_PICKED — kit S1017 · 30-Nov-2026 · Sanjeevni session 572 · D1167 (purchase returns, part 2)

**What it does** (mock-up v1 https://claude.ai/artifact/NiDXtGiVqDn8AbxTTwZhLZ, his "all good, proceed" 15:50 with choice **B**; his "Yes" 16:50 to build part 2):
- **Picked up** — the signed A5 slip (R-nnnn) scanned on the pharmacy lane with the evening bills: the Scan App's reader reads it as a
  stock voucher of type RETURN (filed kind *Stock voucher* by S973, never a dealer's bill); the returns desk picks it up by itself (no tap).
  Taken as picked up only when the slip was printed, the scan is not older than the print and a medicine read on it is one of the
  return's lines; otherwise a note on his section (and, where the medicines were misread, a **Take scan … as R-nnnn picked up** button).
  A slip printed and not scanned in 3 days is red on his section only.
- **Amir's card** — *Wapsi baaki* names the slip: *"Wapsi parchi R-nnnn · Maal gaya: dd-mm-yyyy · ₹x"* and its lines, *"Marg mein <dealer> ka
  purchase return banaiye"*. Proved by his next purchase export (S740's claim: the slip's main item in about that quantity, else about the value).
- **The credit** — S740's own roads close it (the credit note scanned and agreeing, or the dealer taking it off a later bill). His section
  *Returns to dealers* gains **Picked up — until the dealer's credit** (where each stands) and, after 30 days without the credit, red with
  **Ask the dealer** (reception's fold: *"Credit note maangiye"*, *Poochh liya* clears it) · **Wait 15 days** (two taps each). No
  loss road (his word 18:03 IST: the dealer has to send credit against every return): a return stays open, red when late, until its credit is in.
- **Month rule B** — a credit still awaited from the dealer no longer holds the month's NEFT: the hold counts leave it out, the words say
  *"N credit(s) awaited from dealers (not holding)"*, the step view names them under the strip, and the **payment sheet** carries it on that
  dealer's line (*"Credit awaited from this dealer: …"*) every month until it settles. From 1st November only (his word 17:49 IST: October
  is settled and paid; setting `preturn.month_rule_from` = 2026-11): on the 30-Nov copy October holds exactly as before, and the one
  October return still waiting for its dealer's paper no longer holds November -- it rides that dealer's line of the payment sheet.
- **F-1843** — (a) a line added in the same moment as a print lands on a new return, never on the printed one (the add re-checks under the
  write lock; the print stamps first and reads the lines after); (b) printed returns leave the lists once picked up; (c) the slip's Back
  goes to Purchase orders when opened directly.

**Files** (FROM → TO in `TO_PINS.md5`): `/root/finance/purchase_return.py` 5357922d (v1.1) · `scan_register.py` f1c09a41 · `amir_day.py`
1a12d412 · `purchase_app.py` 4d6caf98 (each an appended block) · `voucher_scan.py` 9c5ff7ef (one line) · the Scan App's
`/root/assetapp/claude_reader.py` 12c9d6c8 (an appended block; PLANNED v2768, D646). Read only, pinned: `order_flow.py` 2fa61006 ·
`porders.py` 13552087 · `asset_register.py` 9cd00d72. Columns added to `preturn` at the first request (scan_id, own_id, ask_at, asked_at,
asked_by, wait_until, loss_at, loss_by); settings `preturn.month_rule` (B) and `preturn.credit_days` (30). No crontab line.

**Reviews:** cold review NOT SAFE (2 MUST: a pick from any scan with the number; the reader knocking a Marg voucher called RETURN
off its road) + second look NOT SAFE (1 MUST: the Scan App's time has no seconds -- every real slip would have been refused); all built
in, with the SHOULDs (once per request, rule B's words only when its filter ran, the owner's Take button). Rule B also
lets the lock gate pass an awaited credit; a dealer's summary can still hold the NEFT (S750, unchanged).

**Proof:** `walk_s1017.py` 38/38 on a copy of the database with a made-up assets.db (control red at A0 on the FROM files); part 1's
`walk_s1014.py` 55/55 on the new files; the Scan App's `walk_s973_app.py` 26 green with the new reader; `live_s1017.py` on the 30-Nov copy
(every month the same but the one awaited return); `rehearse_s1017.sh` 9/9 on a made-up root.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1017kit && \cp -rp /root/deploy/repo/deploy_kits/S1017_RETURNS_PICKED /tmp/s1017kit && bash /tmp/s1017kit/install_S1017_RETURNS_PICKED.sh`
**Undo:** `bash undo_s1017.sh` (the six files back) · the month rule alone: `preturn.month_rule = A`.
