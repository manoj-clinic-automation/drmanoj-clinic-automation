# S1285_NN_PROPERTIES — Scan App S689, 13-Dec-2026 (part 3 of D1392)

His 21:25: the two current Nagar Nigam receipts; bills are not needed.

**What changes** — `/root/assetapp/licences.py` 7e368524 → one appended block (nothing above it changes). On the Nagar Nigam taxes
licence: **Your properties** — each property (number as printed, ward, address) with its receipts year by year (tax, rebate, paid,
date, View receipt) and whether this year's is paid; **Pay on the Nagar Nigam portal**; **+ Add a receipt** — the PDF is read from its
own text (pypdf; a photo is left for him to type), what was read is shown before anything is saved, Save keeps it (a new property
number makes the property). When every property has its receipt for the year due, the licence moves to the next 30 June by itself.
Tables `lic_prop`, `lic_prop_rcpt` (made at the restart). No number of any kind in the kit (F-185).

**Install** — one line on the server:
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1285kit && \cp -rp /root/deploy/repo/deploy_kits/S1285_NN_PROPERTIES /tmp/s1285kit && bash /tmp/s1285kit/install_S1285_NN_PROPERTIES.sh`

**Undo** — `bash /root/deploy/repo/deploy_kits/S1285_NN_PROPERTIES/undo_s1285.sh` (licences.py back; the tables and receipts stay, unread).

**Proof** — the reader tested on his two real receipts' text (every field right, in scratch only); walk 21/21 (+ earlier years unpaid shown as overdue, and they hold the licence back) twice on made-up
receipts (incl. a late receipt kept when the licence cannot move on, a property removed, a file from elsewhere refused, the receipt
number and date read beside their labels); control 20 red; 9 of 10 mutants red (the duplicate check is also held by the database's
unique index); the earlier kits' walks (S1229, S1246, S1265, S1270, S1273, S1279) the same; live shape on a copy of the live
database; rehearsal on a made-up root. Cold review NOT SAFE (one MUST: a late receipt was refused with the renew) -> fixed, with the
SHOULDs applied (sqlite errors caught, unique year index, state file after renew, refused uploads dropped, files only from this
reading, label-anchored reading, a time limit on reading, Remove a property, 'overdue' wording, the undo path in the repository).
