# S1339_HUB_SECTION_LINES — the last silent Needs-you sources say themselves (Sanjeevni S703, 14-Dec-2026)

AF-48 of the 14-Dec weekly audit, finished; his 'Do 1 and 2 now' 17:01. S1315 (S687, live 14-Dec morning) made the eleven sections of
`sanjeevni_approvals.needs_you` say themselves when their source fails. Four later add-ons still swallowed a failure in `except: pass`:
S837 (the Stock Register ask), S849 (pharmacy scans not found in Marg), S855 (the month's open asks), S1185 (pharmacy alerts). Each now
adds one grey line in 'For your information' ("Pharmacy alerts could not be read just now") and one service-log line. The header (n_items)
is not raised; a plain reading is the old file's, line for line (N3). The two formatting passes (S927 decorate, S1237) already keep the
lines when they fail, so they are left as they are.

- `finance/sanjeevni_approvals.py` a475de39 → TO (TO_PINS.md5).
- Walk 8 (N1 plain · N3 = the old file · N2 ×4, each add-on made to fail · N4a/N4b the helper); the old file 6 red of 7; mutants m1–m6,
  each with a case only it turns red. S1315's own walk 13/13 green on the new file.
- Undo: `bash /root/deploy/repo/deploy_kits/S1339_HUB_SECTION_LINES/undo_s1339.sh`
