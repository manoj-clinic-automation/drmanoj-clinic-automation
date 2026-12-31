# S1779_MACHINES_ONLY — the Scan App, session 826, 1-Jan-2027

**Why.** His "Yes" 05:13: eight entries on the Machines page are papers or licences, not machines (two suppliers' consumables bills and one more,
two Envirad papers, two Nagar Nigam licences, a driving licence).

**What changes.** `/scanapp/assets` lists the machines. The entries of the category "Document / Licence" and the consumables purchases stand behind
one line at its foot ("8 entries are papers or licences, not machines — see them", `?papers=1`). A search or a filter still finds them.
Nothing is deleted or re-labelled: the Licences page keeps opening the papers from the same entries.

**File.** `/root/assetapp/asset_register.py` 83c23b8c → TO.

**Proof.** `walk_s1779.py` 7/7 (43 other pages of three logins byte for byte), the live file red 5.

## Install (the owner, in Termius)
`publish S1779`

## Undo
`bash /root/deploy/repo/deploy_kits/S1779_MACHINES_ONLY/undo_s1779.sh`

check: crawl -- the same address; ?papers=1 reached from its foot.
