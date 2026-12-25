# CLINIC DOCTOR — PROTOCOL v1 — one standard for every check, every finding, every project (the parent, S774, 25-Dec-2026)

*Binding. Written by the parent on the owner's ruling D1659 (25-Dec 13:08: all doctor work is the parent's) from NK's `CLINIC_DOCTOR_PROTOCOL_PROPOSAL_S770.md` (its shapes, ladder and allow-list kept; its per-project stages withdrawn) and the parent's `S772_ESTATE_REVIEW_AND_DOCTOR_PLAN.md` §6 (step D4). The owner's words: "a loop of automatic resolution as far as possible and automatic detection and escalation comes only when needed"; "for all the systems… comprehensive"; "at one place". A v2 is written only by the parent, when a rule changes.*

## 1 · What the doctor is, in one paragraph

One watcher over everything the four projects run. It **looks** (read-only checks on a cadence), **treats** only what is on the short allow-list in §5, and **escalates** the rest by the ladder in §4. There is **no new engine**: the eleven watchers that already exist (S772 §3 — `clinic-doctor --auto`, the watchman, the health mail, freshness, job pulse, cert doctor, attendance, data doctor, phone check, self-heal / escalate / owner notice, error watch) are its limbs, and each one's result is turned by a small adapter into a row of **one findings table**. The owner sees **one Doctor card** on his Command console and one morning line; his phone rings only for S1. Staff are told only in Hindi and only about their own work.

## 2 · The check — one shape

A check is **one named reader** of one thing. It lives in the parent's code (an adapter over a limb, or a reader of its own) and is listed once in `deploy_kits/KB_canon_all/DOCTOR_CHECKS.md` (the registry; no numbers of any series) with these columns:

`check · system (project §3 of the common prompt) · what it reads · cadence · green / amber / red rule · treat (one name from §5, or none) · tells whom · how fast (S1 / S2 / S3 by default) · since (kit)`

Rules a check obeys, always:
- **Read-only.** It never writes Labmate, Marg or Docterz, never a patient record, never a staff screen's data. The only thing it writes is its finding.
- **It names its evidence without patient data** — an address, a count, a time, a file name, a number's last 4. Never a name, a phone number, a clinic ID.
- **It cannot go red for a reason it does not name** (F-2430): a check whose red is "something is wrong" is not a check.
- **A walk posts through the page's own form or JS address, never straight to the route** (F-2428).
- **The doctor restarts only the clinic's own parts** — never his personal sites' services, never LiteSpeed for the website alone (S578).
- A check's name is stable; it is the key of every finding it raises.

## 3 · The finding — one shape, one table

One table in `finance.db`: **`doctor_finding`** (built at D5; until then the eleven limbs' own files stand in for it and this shape is what the card will show):

| column | meaning |
|---|---|
| `id` | the row |
| `check` | the check's name (§2) |
| `key` | what, within the check, this finding is about (an address + code, a leg name, a service, a job) — **check + key is unique among open findings**: the same thing seen again is the **same finding re-opened or touched, never a new row** |
| `first_seen` · `last_seen` | IST stamps |
| `count` | how many times seen since first_seen |
| `severity` | **S1 / S2 / S3** (§4) |
| `state` | **open** (seen, nothing done) · **treated** (the doctor did an allow-list step; the finding stays until the next run proves it clear) · **fixed** (a kit, named) · **accepted** (the owner or the parent said it stays; a reason kept) |
| `evidence` | one line, no patient data (§2) |
| `kit` | the kit that fixed it, when `state=fixed`; empty otherwise |
| `project` | the owning project of the system (the common prompt §3), so the card and the entry points can filter |

Life of a finding: a check that no longer sees its thing **closes the finding on that run** (`state=fixed` with `kit=''` and a closing stamp when nothing was built — "cleared by itself"); a thing that comes back **re-opens the same row** (count +1, last_seen moved, state back to open), so a flapping check shows as one row with a history, not a hundred rows. An `accepted` finding is never re-opened by the check; it is re-opened only by hand.

## 4 · Severity and the ladder

| severity | what it means | examples | who is told, how fast |
|---|---|---|---|
| **S1 — patient safety or money, today** | a staff login reaches a broken thing **today**, or money / a critical value / a backup is at risk | a staff page answers 5xx; a critical value's road dead; the day's bills not reaching the server; a backup not made | **his phone once** (ntfy) within the check's cadence + the card's top line; the parent's next open starts there |
| **S2 — a workflow broken or slipping** | the work goes on, wrongly or late | a job late; the 06:00 report not made; a device silent for hours; entries missing; a designed refusal repeating all day | the card and the morning line; the parent's next open |
| **S3 — drift and hygiene** | nothing is wrong today | pins drifting; a stale setting; a slow page; a check that cries wolf | the weekly line (the Monday auditor reads the table) |

A severity is set by the check's rule, not by the reader of the card. A check may raise S2 and promote to S1 on its own rule (e.g. "the same 5xx on a staff address twice in one day → S1").

## 5 · Self-repair — the allow-list (v1)

The doctor may do these, each **at most once per thing per hour**, and every one writes its own finding `state=treated` with what it did:

1. restart one named clinic service after a failed health read (exists: `clinic-doctor --auto`, S578; off-switch `DOCTOR_AUTO_OFF`);
2. re-run one cron job that missed its slot, once;
3. re-send one queued message that failed, once (the WhatsApp ladder's own re-queue);
4. re-make one day report that was not made at its hour;
5. renew / re-land one certificate, once a night (exists: cert doctor, S983);
6. a refused staff save: the common frame (`home_frame.py`'s fetch) keeps the entry on the phone, shows the Hindi line, replays it once when the address answers again (D7).

**Everything else is a finding for a kit.** Nothing on this list touches data; nothing is added to it except by a v2 of this protocol.

## 6 · The rule for kits — a build is not finished without its check (D13)

- **Every kit's close names the check line it brought or extended** — in the close report's kit line and in the Fault Register's row: "check: `<name>`" — or says in one line why no check applies (a wording change, a document). `CLOSE_ROUTINE_v1_1` carries this.
- **Every project's open reads the doctor's open findings for its systems first** — from the card's data (the table) once D5 is live; until then from `/finance/packs/errors/api` and the day page. `OPEN_ROUTINE_v1_5` carries this.
- A finding on another project's system is **fixed by the parent** under a PLANNED line on `board/_numbers`, built on the newest bundle's bytes, the owning chat told at the close (D1659). The owning project keeps building its own features and never builds a check, a watcher or a self-repair of its own.
- Numbers from the board only; no patient data in a finding, in canon or in the repository (D656, F-185).

## 7 · Check no. 1 — the error watch (S1616 + S1618), fitted to this shape

The error watch (nightly 06:40, `/root/finance/error_watch.py`, page `/finance/packs/errors`, data `/finance/packs/errors/api`) is the first check. Its rows map to findings so:

| what S1618's row says (`verdict` / `why`) | finding `key` | severity | state at D5 |
|---|---|---|---|
| **5xx with `verdict: cause`** — a traceback read in the service's journal (e.g. `database is locked at finance/lab_msg_watch.py:43`) | `<method> <page> 5xx` | **S1** if a staff login reaches the page today, else S2 | open; `fixed` with the kit when the kit lands (F-2427 → S1620) |
| **5xx with `verdict: no trace`** — no traceback in the journals (a restart, or the log gone) | `<method> <page> 5xx` | S2; S1 on a second day | open |
| **400 `verdict: designed`** — a `refused <addr> <message>` line in the refusal log for every count | `<method> <page> 400` | **S3** (a page saying its Hindi line is not a fault); **S2** when the same designed refusal repeats > 20 times in a day (staff are fighting the screen) | open, then `accepted` by rule once read |
| **400 `verdict: crash`** — a count with no refusal line while the log was running | `<method> <page> 400` | S1 if staff reach the page today, else S2 | open |
| **400 `verdict: not known`** — counts from before the refusal log began (17:04 25-Dec) | `<method> <page> 400` | S3 | `accepted` by rule ("before the log") — the next run with counts after 17:04 decides |
| **405 / POST 404** — a form posting to an address that refuses or does not exist | `<method> <page> <code>` | **S1** (a staff form that cannot save; the petrol page's 405 was 41 lost saves) | open |
| **413** | `<method> <page> 413` | S2 | open; treated by the Hindi hint (D7 §5.6) |
| **503 by design** (S1620's BUSY answer, logged `BUSY lab.db …`) | `<page> BUSY` | S2; S1 when > 5 in an hour (the lock holder is the fault — F-2432) | open |
| a page/code **gone** from the next look-back | the same key | — | fixed, `kit=''` ("cleared by itself") or the kit named by the close |

**What the page already does** (and stays): it counts by page + code, says the cause from the journal, says designed / crash from the refusal log, and pings ntfy on a NEW page + code. **What D5 adds:** the rows above become `doctor_finding` rows with a state, and the card shows them; the ntfy line becomes the S1 rung of the ladder.

## 8 · The other ten limbs, in one line each (adapters at D5)

freshness STALE / NEVER / ERROR leg → `freshness` / `<leg>` S1 (a device road or backup) or S2 · `clinic-doctor --auto` restart → `services` / `<unit>` **treated** · the watchman's failure line → `services` / `<unit>` S1 · cert doctor DUE / failed → `certs` / `<vhost>` S2 · attendance silence → `attendance` / `machine` S2 (S1 past 14:00) · phone check FAILED → `phone` / `<phone>` S1 · data doctor's red counts → `pharmacy-data` / `<rule>` one finding per rule, S2 · job pulse → `jobs` / `<job>` only once D8a makes it honest (a run file at each job's end), S2 · self-heal / escalate / owner notice → `money` / `<record>` as they already write, S2 · the health mail stays a mail (its lines are the card's morning line).

*CLINIC_DOCTOR_PROTOCOL_v1 · the parent · S774 · 25-Dec-2026 · the registry `DOCTOR_CHECKS.md` begins with check no. 1 at D5; D5 builds the table and the card; D6 the nightly crawl; D7 the ladder's phone rung and allow-list items 2–4 and 6; D8 widens to every system.*
