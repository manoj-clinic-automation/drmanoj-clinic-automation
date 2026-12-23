# S1575_OT_LIBRARY -- the OT order-set library, kit 1 (the parent, S765, 23-Dec-2026)

D1636: his screens OK'd 21:1x IST on `https://claude.ai/artifact/6oNfSN16hUVECUYHP9M7cM` (pages 5-8), his word: build. Seeded from his rulings page `https://claude.ai/artifact/AxH86VNpjhuxsmhrMbvjG4` (the master list and the 48 rulings, read 21:5x; no edits saved there).

| file | was | what |
|---|---|---|
| `/root/finance/ot_library.py` | -- | NEW: the store (tables `otl_*` in finance.db), his edit page `/finance/ot`, the Scan App's read door `/finance/ot/api/library` |
| `/root/finance/ot_library_seed.py` | -- | NEW: the first contents, read once at the first opening |
| `/root/finance/aaj_kaam.py` | abb410b8 | one guarded block at the end mounts ot_library (no finance_app.py edit) |
| `/root/portal/portal.py` | 3b9a5f4d | one guarded block before `__main__` (after S1563's): the 'OT library' tile in his Surgery folder, his login alone |

- His page: Brands in use . OT lists by operation . The kits . Before surgery . Ward after the operation . Discharge sets . Vendor sets . Emergency. Four kinds everywhere: TPA . Paying . Package . Ayushman. A brand changed once prints everywhere; every change kept in the history. Discharge sets, kits, vendor sets and operation lists can be made, copied and removed (two taps). The injury set's six Hindi lines are the ones he saw on screen 3; every other Hindi line is a draft from its frequency, marked 'to check' until he ticks it.
- The door (board: `scanapp_S763_to_parent_ot_sequence`, answered 21:5x): `{ok, version, updated_at, changed_ids, kits:[{id,name,used_for,updated_at,items:[{item_id,name,qty,unit,kind,updated_at}]}], brands:[{item_id,generic,name,kind,unit,brand_tpa_paying,brand_package,store_brand,updated_at}], vendor_sets:[{id,operation,vendor,updated_at,items}]}`; `?since=<version>`. Owner, Shavez and manager logins; read only.
- Nothing in the case pack changes (K2, K3 on his word after this is live). Restarts clinic-finance and clinic-portal (seconds).
- Off without an undo: `touch /root/finance/_off/S1575`. Undo: the installer with `--undo` (the otl_* tables stay, unread).

Proof: walk_s1575.py 40 checks (the real aaj_kaam mount, the seed against his rulings, the door field by field, who may open what, every edit, the version and changed ids, the off file, a copy of the 23-Dec database: only the six otl_ tables added, no other row changed), control red (0/40); 10 mutants, 10 red. walk_s1575p.py 8 checks on the real portal (his tile last in Surgery; every other home byte for byte), control red. The page driven in a browser 16/16 at 390, 1024 and 1366 px; screens looked at by a sub-agent. The installer rehearsed (rehearse_s1575.sh).
