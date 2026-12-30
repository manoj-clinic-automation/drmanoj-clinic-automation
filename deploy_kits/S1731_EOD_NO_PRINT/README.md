# S1731_EOD_NO_PRINT — the evening sheet without printing; on Darpan's and Dr Manoj's home (Sanjeevni S819, 30-Dec-2026)

His 05:41: Darpan today notes on paper the first and last bill numbers, the home and procedure medicine bills with their amounts, the UPI, and works out the cash. The screen now shows all of that except the UPI bill list, so he copies it into his notebook — **printing is not compulsory**. The reception mobile is used with personal logins, so Darpan signs in as himself there (or on his phone). Dr Manoj has the same page and can type the UPI himself.

**Files (on S1730's live bytes).** `/root/finance/darpan_eod.py` ea276230 → a704431d: the home / procedure bills with their amounts under their lines (dark, 14 px); **Save** (the UPI, two taps) is the day's record; "✓ Save हो गया" or, after a newer report, "नई रिपोर्ट आई — Save फिर दबाएँ"; Print a plain, optional button; the extra-login switch `darpan_eod.extra_logins` now empty by default. `/root/portal/portal.py` a8e0779c → ed1de263 — **the parent's file** (board `planned_S819_portal_eod_tile`): S1730's block now gives the tile **दिन का हिसाब** to darpan and manoj (his Sanjeevni folder), no longer to the shared reception login; every other home byte for byte; `tile_grants.json` untouched.

**Proof.** `walk_s1730.py` 55/55 on the 30-Dec copy (control: S1730's live file, 48/55 red); `walk_s1730p.py` 8/8 on the real portal with made-up logins (control red). Rehearsal dry/install/again/undo/drift/red4/red5.

**Install.** `publish S1731`. PC fallback after `PUBLISH_ALL.bat`: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1731_EOD_NO_PRINT/install_S1731_EOD_NO_PRINT.sh`. Undo: `bash …/undo_s1731.sh`.

check: crawl.
