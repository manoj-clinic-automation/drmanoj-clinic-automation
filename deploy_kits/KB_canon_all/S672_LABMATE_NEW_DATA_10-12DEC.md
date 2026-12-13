# S672 — Labmate since the S668 study (10–12 Dec 2026) and the lab PC → server road
*NK Pathology chat, 13-Dec-2026 ~08:4x IST. Read-only signed jobs `20261212T213401_j_today_S672` (12-Dec) and `20261213T082251_j_since_S672` (10–12 Dec + the agent's log), run on LABPC 08:20 / 08:25; counts only. Server side: /finance/lab/slips read as the owner (per-day table + slip books only, no names).*

## 1 · The road (lab PC → server → lab.db)
- Copies built and KEPT by the server: 08-Dec 6/6 · 09-Dec 19/19 · 10-Dec 15/15 · 11-Dec 21/21 · 12-Dec 17/17 · 13-Dec 1/1 — **79 of 79, none refused**. One heartbeat timeout (11-Dec), recovered by itself.
- Gaps between copies = hours with no Labmate change (a copy goes only when the file changed).
- **The server's tables match the lab PC exactly**: bills per day 08→12 Dec 10 · 15 · 8 · 22 · 8, and Req. No counts 1 · 3 · 3 · 13 · 6 — equal on both sides.
- PC on: 10-Dec 06:24 · 11-Dec 09:23 · 12-Dec 09:38 · 13-Dec 08:19; off ~20:50–21:00. The agent restarted 2–3 times on 09-Dec and 11-Dec (the PC restarted in the day).
- **The evening tail waits overnight**: on 12-Dec the last copy left at 20:49 but Labmate changed until 20:55 — those minutes reached the server at 08:24 next day; 4 log rows after 21:00 on 10/11-Dec the same. The 2-minute push (D1356) closes this.

## 2 · New patterns (38 bills, 10–12 Dec)
1. **The staff type the slip into Labmate's Req. No** — 08-Dec 1/10 → 11-Dec 13/22 → 12-Dec 6/8 (1 NKP 67 % over the three days). Books seen: counter 8200s, Renuka 8300s, Mehta 7900s, Bhatia 7500s, DTH OPD 7700s. The interim reception page shows 0 entries — **by his design**: no reception or staff login has been opened yet; he is collecting the raw feed first (13-Dec 08:35).
2. **DTH Ref. No now 100 %** on every DTH bill (Ayushman 5/5, IPD 3/3, OPD 3/3), all 4 digits, one form each (IPD-…; R… for OPD). In the study: Ayushman 49 %, IPD 86 %.
3. **DTH IPD bills carry a Req. No too** (2/2 on 12-Dec) — a 4-digit number in **no slip book**. By his ruling of 13-Dec (below) Req. No on an indoor DTH bill is a **wrong entry** — flagged by the monitor; the next read compares it with Ref. No to see what was typed.
4. One DTH OPD receipt number was seen in the last 60 days under another company — 4-digit receipt numbers can recur: the key must carry the date.
5. **The 8000 series in December: 78 entries, 3 under 1 NKP and 2 numbers used twice** — the kind of anomaly the monitor must flag (the series is the Ayushman sugar bulk). No bulk entries 10–12 Dec; the camp day was 05-Dec (87 bills).
6. **Labmate's urgent flag used once (12-Dec)** — never in the study's 60 days.
7. Clinic ID in the name: 1 NKP 48 % (study 38 %).
8. Activity: AAR only (no BHA / MGR rows), no deletions, 3 edits after first print (2 changed money), 14 reprints (DP), 6 receipt actions. Entry → print median 26 min; one 1 NKP next morning (20.9 h).
9. Pending: 5 bills 11–14 days old never printed (1 NKP 3, DTH OPD 1, DTH Ayushman 1); 1 reported-not-printed in the span.
10. Discounts: 19 of 27 1 NKP bills, two at 50–99 %.

## 3 · What changes in the plan (decisions)
- **Reception (v6): Labmate's Req. No is the first record of the slip.** The screen shows what Labmate already holds and asks reception only for what is missing or different; no second typing of a slip that is already in Labmate.
- **The DTH check button verifies Labmate's Ref. No against the slip** (already typed in Labmate 100 %), rather than asking for the number again.
- **The slips page stops crying wolf**: 186 "no slip anywhere" today, of which 87 are the 05-Dec bulk camp and the rest mostly indoor cases — the reception build excludes the 7000/8000 series and indoor cases from "no slip".
- **The monitor's checks gain**: 8000-series bills under a company other than Ayushman; a bulk number used twice in a month; Labmate's urgent flag shown on the lab's list.
- **The 2-minute push stays next after the reception + lab build** — the evening tail is the measured reason.

## 4 · His rulings of 13-Dec 08:35 (rules of record)
- **Req. No is reserved for the booking-slip number only** — nothing else is ever typed there.
- **DTH: the booking slip is used only for OPD patients.** A DTH OPD bill carries the **DTH receipt number in Ref. No** (the field where the IPD number goes) and the **booking-slip number in Req. No**.
- **DTH indoor (TPA · Ayushman · IPD cash): IPD number in Ref. No; Req. No stays empty** — a Req. No there is a wrong entry for the monitor.
- **No reception or staff login is opened yet, on purpose**: the raw Labmate feed is read first; the apps are built on the full picture. The DTH laptop is onboarded today (13-Dec).

## 5 · Done on his word (13-Dec)
- **Kit S1250_LAB_AGENT_SETTLE_COPY** — the lab agent S655.3 → S655.4: a copy ~1 minute after Labmate goes still after a change (at most one per 5 minutes, any hour); the 15-minute turn unchanged. Walk 22/22 ×2, mutants 3/3 red, S1205 10/10, S1209 7/8 (version, by design). Installed by the signed job `20261213T084021_j_agent_S1250` (Drive ToLab\jobs, 08:40).
