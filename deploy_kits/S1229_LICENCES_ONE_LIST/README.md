# S1229_LICENCES_ONE_LIST — licences, agreements and certificates in one list (Scan App S677, 12-Dec-2026)

**His word:** 09:19 IST 12-Dec (Envirad had no reminder) · 09:38 (alerts to him and Shavez, vendors by WhatsApp / e-mail, renewal
logged, new document uploaded) · **10:43 "Final"** on the mock-up https://claude.ai/artifact/HERDuX2LXX9BLbjJCxiFW4 (boards 1–4) with
his answers: Nagar Nigam valid till 31-03-2027; Envirad two rows (NK Pathology 31-12-2026, Clinic 31-03-2027); Marg ERP licence valid
till 03-12-2027 under Sanjeevni; AERB, fire NOC and the pollution board not needed; GST and the drug licence — he adds the papers.

## What he sees
- **Licences & agreements** — https://followup.dr-manoj.in/scanapp/licences (Go to → *4 · Machines & renewals*; and *Licences &
  agreements ›* on top of the Renewals page). By place — Dr Manoj Clinic · NK Pathology · Civic (Nagar Nigam) · Sanjeevni · Software &
  web subscriptions — each row: what, issued by, valid till (red inside 30 days, amber inside its reminder time), the paper, the vendor
  message. **Still to add**: the two Labmate licences, the drug licence, GST registration (*Add it* opens Add with the name filled).
- **One licence** — the date, the issuer (phone ✓ / e-mail ✓ from the Vendors page), the number (last 4), its asset page, the current
  paper and *Add the paper* (scan / file / a scanned paper); **who is reminded** (Dr Manoj, Shavez) and *remind before*; **the vendor
  message** (Off · On my tap · Automatic; WhatsApp, e-mail); **Ask … to renew now** (WhatsApp or mail opens on the phone that taps,
  the message ready, the tap written in the history); **Renewed ✓** (renewed on · new valid till · paid · paid from · the paper now or
  to come) — the next period opens on its paper panel; **History** (each earlier period with its payment, account and paper; each ask).
- **Add a licence or agreement** — the paper first, what, the place, issued by, number, valid from / till, remind before, who, the
  vendor message.
- Shavez: switched OFF (`lic.on` absent); the owner's *Switch on* at the foot of the list. He never sees Personal or Vehicle rows.

## How
NEW `/root/assetapp/licences.py`; `/root/assetapp/scanapp_home.py` f88c1fec → b709ef05, ONE guarded block that mounts it (after
S1218's). ONE date per licence: the renewals list's own row (`renewal_item`), written only through `renewals_one`'s functions. At load
it re-binds `renewals_one.GROUPS` (+ Sanjeevni), `renewals_one.renew_item` (the settings follow to the next period, a Done on
/renewals too), the Renewals page's top (one link), `sorting_desk._s838_parts` (Go to). Its own tables (additive): lic_meta ·
lic_event · lic_pending · lic_done_acct. No other file edited; nothing deleted. `renewals_one` functions unchanged (planned_S641).
**Not yet (next kits of plan S677):** the push to his phone and Shavez's, Shavez's morning list, the automatic vendor message from the
reception phone — until then the 08:42 renewals mail and *Ask now*.

## Data step (once, guarded, one write lock)
Nagar Nigam (both) → 31-03-2027, linked to their assets; the 'x2' biomedical row closed (kept) and two rows opened — NK Pathology
31-12-2026 and Clinic 31-03-2027, ENVIRAD MEDICARE PVT LTD, remind 30, On my tap; Marg ERP licence → Sanjeevni, 03-12-2027; the four
assets' own warranty dates marked resolved (the licence row is the date now); vendors 'Envirad' and 'Fujifilm' → their full names on
the assets (the doubles marked 'merged into', not deleted); four 'still to add' lines. A second run changes nothing. On the live
shape every row his answers name must be found exactly once, or nothing is installed.

## Proof
`walk_s1229_app.py` 33/0 twice; the control on the live files 30 red as they must; mutants (no carry · no red at 30 days · no switch)
each red; S1219, S1218, S1217, S1216's own walks say the same today and with the new files; `live_s1229.py` on a copy of the live
database (the data step run on the COPY); `rehearse_s1229.sh` on a made-up root.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1229kit && \cp -rp /root/deploy/repo/deploy_kits/S1229_LICENCES_ONE_LIST /tmp/s1229kit && bash /tmp/s1229kit/install_S1229_LICENCES_ONE_LIST.sh
```
## Undo
```
bash /tmp/s1229kit/undo_s1229.sh
```
(His corrected dates and the two Envirad rows stay; rows under Sanjeevni go back under NK Pathology so the Renewals list shows them.)
