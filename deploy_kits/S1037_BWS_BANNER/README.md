# S1037_BWS_BANNER — the November bill-wise statement shows for reception and Darpan again

**Kit S1037 · 01-Dec-2026 · Sanjeevni session 585 · the owner's report 11:03 IST ("Shivani could not find the system-generated November bill-wise statement anywhere")**

## The fault
The bill-wise statement (kits S1007 / S1009) reaches staff through one banner on their Purchase orders page. The banner's wrapper asked the
login check (porders `_auth`) for its connection; that check's own bookkeeping (`ensure_schema`, an `INSERT OR IGNORE INTO setting`) leaves a
write open, and `settle()` deliberately writes nothing on a connection a caller holds mid-write — so the new month's list (version 1) was
never made and the banner never showed, for every reception login (reception, shavez, shivani, alisha) and for Darpan after them. Every
other door of the module closes that write first; this one did not. S1007's walk missed it: its earlier steps had already made the list.

## The fix
`/root/finance/purchase_statement.py` 0c0db85e → see TO_PINS.md5: one `if con.in_transaction: con.commit()` before the banner's check, as
every other door does. Nothing else changes; no setting, no table.

## Install (one server line)

```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1037kit && \cp -rp /root/deploy/repo/deploy_kits/S1037_BWS_BANNER /tmp/s1037kit && bash /tmp/s1037kit/install_S1037_BWS_BANNER.sh
```

Undo: `bash /root/deploy/repo/deploy_kits/S1037_BWS_BANNER/undo_s1037.sh`.

## Proof (offline, the 01-Dec bundle and database copy)
walk_s1037.py 4/4 (the 1st of a month with no list yet: the banner for shivani and reception, version 1 made, none for amir); control red
(the live file: no banner, no list). Rehearsal on a made-up root.

**Next (not in this kit):** the statement as a line in reception's and Darpan's own *Aaj ka kaam* on the 1st (the owner's 01-Oct rule) —
`aaj_duties.json` is the parent's: a PLANNED line first.
