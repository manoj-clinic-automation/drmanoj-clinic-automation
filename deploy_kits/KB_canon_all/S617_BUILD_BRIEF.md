# S617 BUILD BRIEF — Sanjeevni, 05/06-Dec night (the review and the hunt)

**What changed for you**
- Nothing in the system. This session only read: the pharmacy's code and last night's database copy, and your Purchase orders page once.

**What was found**
- **The bill-name map already exists.** The pharmacy has learnt dealers' printed medicine names against Marg's items since 03-Oct (119 names, 18 dealers, no conflicts). The two names that broke the order book this week were in it. Only the bill check reads it; the order book and tracker never look. So the fix is smaller than planned: widen the existing map and make every matcher read it.
- **The learner was on a timer that ran out on 02-Dec.** It must ride the nightly job instead.
- **Friday's order was not in any record** — you told me Darpan ordered by phone. The first build (SJ-0) puts a phone order on the record the same day and tells you and Darpan at 17:00 when an order day has no order.
- When the Marg feeds died on 02-Dec, the watch did push to your phone; nobody acts on that push, and the morning page and the health mail show no freshness line — the parent's to fix.
- The Scan App's own plan is sound and agreed; six small points sent to it.

**What happens next**
- **The build starts in the next session (Opus): `S617_BUILD_SEQUENCE.md` — 15 steps for both projects, in order: SJ-0 (the phone order on the record), SJ-1 (the learner), SJ-2/SJ-3 (the map and its readers), then the Scan App's K2, then step 4's screens and K4c.**
- Your part across the whole sequence: the Scan App's desk mock-up "final"; a look at the step-4 board before SJ-5; one word on scan B-0100; the system-order restart word; a publish + one pasted line per kit.

**What waits on you**
- Open a new chat in this project on **Opus** and type `START` — session 618 builds SJ-0 first.
- Your publish when convenient (this session's records):
```
D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat
```
- Monday 07-Dec is an order day: Darpan's Marg sheet (or the phone order written on reception's card) before 17:00.
