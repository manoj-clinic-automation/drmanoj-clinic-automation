# S1479_PAGES_FIRST — the clinic's pages go first at the ten-minute marks (the parent, S736, 18-Dec-2026)

The owner's 'yes' 20:23. After S1477 a short stall was left: 20:10 the order page 14 s, 20:20 finance pages up to 5 s; the cause not proven.

- **The processor's share:** CPUWeight 500 for clinic-finance, clinic-portal, assetapp, staff-register; 20 for crond.service and user.slice. A share, not a limit. Six drop-ins `s1479.conf` under /etc/systemd/system.
- **The recorder:** NEW `/root/finance/mark_watch.py`, started once with systemd-run, ends by itself on 19-Dec 21:35. At each mark, 32 seconds: who uses the processor, who holds finance.db's write lock and how long, how long the finance app answers. Program names only, never arguments. Writes `/root/finance/mark_watch.json`.
- **The door:** `/finance/freshness?marks=1`, the doctors' login (`freshness_page.py` 5c38847e before).

Walk 9/9. Undo takes all three away.
