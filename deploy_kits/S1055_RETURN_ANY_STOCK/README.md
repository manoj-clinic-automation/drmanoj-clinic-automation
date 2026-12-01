# S1055_RETURN_ANY_STOCK — kit S1055 · 01-Dec-2026 · Sanjeevni session 589 · his "YES" 20:55 IST

**Why.** His own live check of S1053_RETURN_BOX (20:43, his login, the built-in browser): Add to return worked where the system holds the
medicine's purchase bill — but 4 of 11 Near expiry and 28 of 50 Dump items have **no purchase bill since the system's history began
(1-Apr)**: the form said so and sent him to "+ Record a return", which uses the same lookup — a dead end, on exactly the old stock he
would return. And 4 of the 7 near batches are **on no bill**: the form fell back to the newest bill's batch, so the slip would have
printed a batch that is not the one going back.

**What it does** (two Sanjeevni files, one appended block each; the plain add and every other action exactly as before):
* `purchase_return.py` 9aacc09a → d92393c5: two more kinds of add on the same door (`do=add`), into the same open return per dealer —
  **shelf** (`shelf_batch`, `shelf_expiry`, `bill_batch`, `sup`): the line carries the shelf's own batch and expiry; the dealer, rate
  and bill reference from that dealer's bill of the item; **no bill** (`nobill`, `sup` from every dealer on a purchase bill, `packing`):
  no rate, no value (NULL). The returns lists read a dash for such a line (Amir's card not changed: it may show ₹0 there); the A5 slip prints a dash in rate and value and its total
  as a dash (or "lines with a rate … + —"). `dealers(con)` lists every dealer. New message *Pick the dealer from the list.*
* `expiry_watch.py` 85d505f7 → d84bb61e: the form's three cases — the bill holds the shelf's batch (as S1053) · the batch is on no bill
  (one option per dealer, "rate from bill …", the note names the shelf's batch) · no bill at all (a dealer search over the whole dealer
  list; Add refuses until a dealer is picked; the note says the slip shows no value). The page's data gains each row's expiry (mm/yy),
  packing and the dealer list.

**Proof:** `walk_s1055.py` 21/21 on the 01-Dec database copy (15/15 without node, as on the server): shelf add (batch, expiry, rate,
bill ref), a wrong bill batch refused, no-bill add (dealer, NULL rate/value, packing), an unknown dealer refused, the quantity and
viewer rules, the plain add as before, the dash in the lists and on the slip (all and mixed), the return box holds the no-bill line,
the page's data; **the form in a real DOM** (`js_s1055.js`, jsdom: the three cases, the posts, the search, the chip); **same-check**:
a priced slip byte-equal to S1053's. Control on S1053's files: 10/10 red. S1053's own walk on the new files: green but J6 (the old
dead end, replaced by design). `rehearse_s1055.sh` on a made-up root.

**Install** (his publish + one line):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1055kit && \cp -rp /root/deploy/repo/deploy_kits/S1055_RETURN_ANY_STOCK /tmp/s1055kit && bash /tmp/s1055kit/install_S1055_RETURN_ANY_STOCK.sh`
**Undo:** `bash undo_s1055.sh` (the two files back to S1053's).
