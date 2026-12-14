# S1315_HUB_NEEDS_YOU_SAY — a Needs-you section that fails is said, never silently missing (Sanjeevni S687, 14-Dec-2026)

AF-48 of the 14-Dec weekly audit (the parent's S697 ask); his 'go' 07:38. `sanjeevni_approvals.needs_you` read eleven sources inside
`except Exception: pass` — a source that failed simply vanished from his Hub's Needs you (and the console's). Now each failure adds one grey
line in 'For your information' naming the section ("The stock watch could not be read just now") and one line in the service log.
The header count is not raised (S761's n_items); nothing else changes — N3 proves the plain reading equals the old file's, line for line.

- `finance/sanjeevni_approvals.py` 4943215d → TO (TO_PINS.md5).
- Walk 13 (N1 plain · N2 ×11, each section made to fail in turn · N3 = the old file's reading); old file 11 red; mutants m1 not returned ·
  m2 red not grey · m3 one section silent, each red. Live check 07:5x: the Hub's Needs you shows no 'could not be read' line today.
- Undo: `bash /root/deploy/repo/deploy_kits/S1315_HUB_NEEDS_YOU_SAY/undo_s1315.sh`
