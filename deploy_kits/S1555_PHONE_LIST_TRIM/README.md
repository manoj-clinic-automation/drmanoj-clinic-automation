# S1555_PHONE_LIST_TRIM -- only the app names a card line needs (the parent, S757, 22-Dec-2026)

S1553's first run on the Fold (20:04) brought the names of all its apps; no line needs them.

| file | was | what |
|---|---|---|
| `/root/portal/phone_copy.py` | e838ac06 | every other app name is dropped as it arrives; the list already kept is cleared from the store and the file rewritten; a macro downloaded from now on does not send them at all; the Callback Tracker's line gone (his 20:00: retired) |
| `/root/finance/pc_kits.py` | 710cf76f | the Callback Tracker off the reception mobile's card |

- Proof: walk_s1555.py 85 green (also under busybox), control red, 3 of 4 mutants red (the VACUUM one: secure_delete already clears the page); installer rehearsed.
