# CLINIC DOCTOR — ONE PROTOCOL FOR EVERY SYSTEM, EVERY PROJECT — PROPOSAL (S770, 25-Dec-2026)

*Written by the NK Pathology chat at S770 on the owner's word (12:53, 25-Dec): "a clinic doctor like system for catching and resolving maximum issues, continuous monitoring, and escalating those required ... a build for all the systems across all the projects ... a standardized process ... in a staged manner ... a continuous process." A dated proposal (frozen snapshot, D202-exempt). The parent writes the binding version (Stage 1).*

## 1 · What the doctor is

One watcher over everything the four projects have built. It **looks** (read-only checks on a cadence), **treats** only what is on a short safe list, and **escalates** the rest — to the right person, at the right speed. The owner sees one morning line and is pinged only for what is urgent. Every project feeds the same doctor in the same shape; no project builds its own private monitor.

## 2 · Who owns what

| part | owner |
|---|---|
| The engine: scheduler, findings table, escalation, the owner's doctor page, the morning line | **the parent** (already has the health page, the 55 legs, the day page, S1616 error watch) |
| The checks for a system | **the project that owns that system** (§3 of the common prompt's table) |
| Fixing a finding | the owning project's backlog; a finding on another project's thing is told on the board |

## 3 · The one shape

**A check** (one row in a check registry kept in the repository, no numbers):
`id · owner project · system · what it reads · cadence · green / amber / red rule · auto-repair allowed (one name from the allow-list, or none) · who is told · how fast`.
A check is **read-only**. It never writes Labmate, Marg or Docterz, and never changes a patient record.

**A finding** (one row in one findings table on the VPS):
`id · check id · first seen · last seen · severity · evidence (no patient name; numbers last-4 only) · state: open / fixing / fixed / accepted · fixed by (kit)`.
A finding that clears by itself is closed by the next run; one that comes back is the same finding re-opened, not a new one.

## 4 · Severity and the escalation ladder

| severity | examples | who, how fast |
|---|---|---|
| **S1 — patient safety or money** | a critical value not delivered; a staff screen failing (HTTP 500); backup not made; a day's bills not reaching the server | phone ping (ntfy) to the owner within minutes + board line; the owning chat's next open starts there |
| **S2 — a workflow broken or slipping** | a job late; a report not made at 06:00; a device silent for hours; entries missing | the day page and the morning line; the owning chat's next open |
| **S3 — drift and hygiene** | pins drifting, stale settings, slow pages, false-alarm-prone checks | the weekly digest |

Staff are told only in their own language and only about their own work (as now).

## 5 · Self-repair — the allow-list

Only steps that are reversible and already proven: re-run a job that missed its slot; re-send a message that failed; restart one named service after a failed health read; re-make a day report. Anything else becomes a finding for a kit. Every auto-repair writes its own finding line ("treated").

## 6 · The stages

| stage | who | what | done when |
|---|---|---|---|
| **0** | NK (S770) | this proposal; a board message to every project | posted (v5172) |
| **1** | **the parent** | `CLINIC_DOCTOR_PROTOCOL_v1` into canon: the shapes, the ladder, the allow-list, the registry file, the findings table, the doctor page; S1616 error watch registered as check no. 1; OPEN_ROUTINE gains "read this project's open findings first" | the parent posts `doctor_v1_ready` on the board |
| **2** | **each project** | its system map (pages, roles, jobs, tables, devices, roads) + its first read-only checks in the shape | its checks show on the doctor page |
| **3** | the parent + each | the doctor runs all checks on cadence; escalation live; false alarms tuned for two weeks | two quiet weeks without a missed S1 |
| **4** | each project | the deep review (code read whole, role walks on real phone sizes, edge tests) — findings into the same table; fixes in batches. NK goes first (S771, Fable) | every finding has a state |
| **5** | everyone, always | **a kit is not done without its check line**; a monthly look at findings and false alarms; a cold review by a separate reader (Fable) each quarter | — continuous |

## 7 · First checks each project is expected to bring (Stage 2, indicative)

- **The parent:** server errors (S1616), backups and restore drills, the nightly bundle, crontab jobs ran, disk / memory / slowness, the reception PC agent.
- **NK Pathology:** every Labmate bill has a reception entry; every critical value delivered and acknowledged; reports handed over; the 06:00 day report made; slip numbers continuous; the lab PC and DTH laptop heartbeats; lab pages without 500s.
- **Sanjeevni:** Marg capture fresh; the medical PC heartbeat; the stock spine against Marg; order rules firing; Drive folders moving.
- **The Scan App:** scans not read (OCR failures); renewals due; the asset register's health; `scanner_widget.js` on its seven surfaces.

## 8 · Rules that do not change

Numbers from the board only · no patient data in the repository or the cloud workspace · nothing live rebuilt without his OK · the publish is his · owner screens English, staff screens Hindi · he is asked only for what only he can do.
