# S1007_BILLWISE_STATEMENT — kit S1007 · 30-Nov-2026 · Sanjeevni session 564

**What it does.** The system makes Marg's **BILL WISE PURCHASE STATEMENT** for every ended month (from `bws.from_month` = 2026-11) from the
bills it already holds — date-wise, BILL NO. · PARTY NAME · AMOUNT, no item lines, no grand total — so staff no longer print it from Marg.
The owner's screens (`https://claude.ai/artifact/C6ynKK3e7wojVxjNcUuG63`, his "Looks ok" 09:28 and "Ok, proceed" 09:29, 30-Nov):

- **Ready** once the month has ended and Marg's statement covering the WHOLE month (Amir's month-end bill-wise — or supplier-wise — export,
  TAKEN after the month's last day) is on the server. A new version after reception has finished sends the bills it did not see back to
  reception, named ("नया / बदला — मिलाएँ"); a Marg correction of a marked bill does not.
  Returns print as their own minus group; pharmacy scans with no Marg bill print as "स्कैन हुआ, Marg में अभी नहीं". Every change in the
  bills makes a new **version**; when every mark is closed the newest version prints as the **FINAL LIST**.
- **Reception** (`/finance/porders/bws`, Hindi, phone and PC): prints the A4 list, ticks it with a pen against the month's file, and on
  the screen SEARCHES only the bills that differ and marks them (रकम · बिल नंबर · तारीख़ · डीलर · कागज़ फ़ाइल में नहीं मिला), adds a
  paper that is in the file but not on the list, sees and changes its marks, and taps **मिलान पूरा** (two taps): every bill not marked
  counts as matched. On a PC the whole list shows beside the marks, with "सिर्फ़ अलग वाले".
- **Darpan** supervises on the same page: the counts and every mark, **✓ देख लिया** or **Reception को लौटाएँ** with a note.
- **The marks go out**: a Marg entry → **Amir's card** (`/finance/amir`, "Bill-wise milaan: Marg mein theek karein"), closed ONLY when a
  bill-wise export that came after the mark shows the paper's figure; his "Marg sahi hai, kaagaz alag hai" sends it to the owner. A paper
  missing → reception ("कागज़ मिल गया"). The owner: **Accept · Ask dealer · Carry · Undo** on his card.
- **His purchase check** (`/finance/purchase/page/check`) opens with **Step 1 · Our entries vs the paper bills**, above the rows, with the
  print and reception's screen linked. **The ONE month lock waits for step 1** (and so the NEFT): ready + reception finished + Darpan's
  देख लिया + no open mark. Its reason comes first on every lock line. The dealer summaries (step 2) and the rest follow as today.
- One Hindi line at the top of the **Purchase orders** page for reception / Darpan when a month waits for them.

**Switches** (setting): `bws.on` (1; 0 = no page, no card, no gate) · `bws.gate` (1; 0 = the lock does not wait) · `bws.from_month`
(2026-11) · `bws.reception_logins` (reception, shavez, shivani, alisha) · `bws.darpan_logins` (darpan) · `bws.amir_logins` (amir).
Tables (new, its own): `bws_month` · `bws_version` · `bws_mark` · `bws_audit`. Nothing else is written.

**Files** (FROM → TO in `TO_PINS.md5`): NEW `/root/finance/purchase_statement.py` · `porders.py` daf6f92b · `purchase_app.py` 9a5d5cd7 ·
`scan_register.py` 60969945 · `amir_day.py` 164dbceb — each an appended block (`blocks/`), the file whole in the kit.

**Install** (his publish, then one server line):

    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1007kit && \cp -rp /root/deploy/repo/deploy_kits/S1007_BILLWISE_STATEMENT /tmp/s1007kit && bash /tmp/s1007kit/install_S1007_BILLWISE_STATEMENT.sh

[1/6] kit gates · [2/6] FROM pins, compile on both pythons · [3/6] the walk on a copy of the live database twice + the control on the live
files (must go red) · [4/6] backups `*.bak_S1007_*`, staged then renamed, read back, finance restarted, modules load, log clean · [5/6] the
walk on the installed files · [6/6] INSTALLED. Any red after placing puts everything back. Undo: `bash /tmp/s1007kit/undo_s1007.sh`.
