# S616 — BUILD BRIEF for Dr. Agarwal (the Scan App chat, Fable 5.1, 06-Dec-2026, 00:06 → 06:3x IST) — nothing built; the plan is final

**What this session did.** Read the scan app's duplicate checks, the desk and the reader in the live code, read the papers you and Sanjeevni named in your own login (read only), and wrote the correction plan. You asked two things on the way and both changed it: the summary recognition becomes lane-free (the system moves a dealer's summary to Pharmacy by itself — today it only recognises one on the Pharmacy lane, so B-0403 scanned on Clinic was read as a bill), and the plan was put to Sanjeevni and the parent before any build. Sanjeevni reviewed it within the hour, agreed, and gave six small corrections — all in. You said *final* to the mock-up and *move to sorting desk* for B-0100.

**What was found, in plain words.**
- Whether two scans are the same paper is decided in five places with four different tests. The plan makes it ONE rule, and holds the "looks like a second scan" flag until the paper is actually read.
- The Yuvika and Saisun "second scan" mistakes were Sanjeevni's pass, not the scan app — proven in the code. Sanjeevni fixes that side.
- The reader already knows an estimate from a bill, but the scan app never writes that down — so an estimate is a bill to everyone (B-0402). The plan writes the kind in every lane.
- The 29-Sep first-day scans left two junk lines (B-0086) and a 2023 electrical bill (B-0100) on the pharmacy lane; B-0100 goes to your sorting desk, as you said.
- The scan app's database IS backed up to Drive every night (02:30). Only the PC copy the other chats test on is missing — a small nightly file fixes that, with one line from the parent.

**What happens next.** Opus builds in a fresh Scan App chat, in this order: K1 the one duplicate rule → K2 the paper's kind in every lane (your final mock-up is the specification) → K3 the 29-Sep readings → K4 the nightly copy. Each kit: your publish and one pasted line. Nothing else is yours.

**Still yours (unchanged):** the R&M switches for Shavez when you want them; the diesel refill log; the Procedure room shelf count; B-0176 / B-0318 lines; October's photo and statement. Two notes you left on the board (the bike & scooty like the Genset; a way to say a renewal is done) come after K1–K4, each with a mock-up first.

**The publish (this close's papers; nothing follows it):**

```
D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat
```

The plan: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S616\S616_SCANAPP_CORRECTION_PLAN.md` (also in canon and project knowledge). The mock-up: `https://claude.ai/artifact/2fmQDGMSjdW5Qe7sedoVXS`.
