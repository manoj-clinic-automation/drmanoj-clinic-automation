# S1400_CALLS_CONSOLE_FAST (the parent, S722, 16-Dec-2026) -- clean-up step 1 (F-2228)
**Why.** /portal/console took about 0.9 s to its first byte whatever the days shown (S720). Read by a profile on made-up stores of live shape:
1. about half: for each call of the last 60 days the whole `recordings` table was searched (it has no index on join_key). Now its keys are read once.
2. the page's template was compiled again at every open. Now once per start of the portal.
3. the follow-up list built every call and WhatsApp of 60 days and then dropped those of other callers. Now they are dropped first.
**Changed:** `/root/portal/calls_console.py` alone (7315e5b4 -> 50b8ba61), made from the live bytes. The page does not change by one character.
**Not changed:** the console's data, its builder, the staff console, the 30-day page's size (its own step, on his eye).
**Proof:** walk_s1400.py 9/9 -- 25 answers of the old file and the new equal byte for byte (nine views, the staff console and its lists, his ?as= view; with and without
the newest calls; finance.db and the inbox away), four controls seen, no store written. On the server the installer also draws the REAL page read only with both
files, and installs only when they are equal; it prints the times.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1400_CALLS_CONSOLE_FAST/install_S1400_CALLS_CONSOLE_FAST.sh
