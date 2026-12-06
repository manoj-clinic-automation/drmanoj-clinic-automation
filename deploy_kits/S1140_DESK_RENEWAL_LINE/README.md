# S1140_DESK_RENEWAL_LINE — the sorting desk's "This looks like the X renewal" line (V4b-2)

Scan App, session 637, 06-Dec-2026. V4b-2 of `S624_VEHICLES_RENEWALS_PLAN` — board 4 of the FINAL mock-up v2
(https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7): "The scan finds the renewal by itself".

**What changes, on https://followup.dr-manoj.in/scanapp/desk:** when a paper opened on the desk was READ and speaks like a renewal (a
policy, insurance, a PUC, a licence, an AMC, a subscription, a validity …) and names ONE open row of the Renewals list — its last 4, or
two words of its name at least — a green line shows at the top of the card: *This looks like the **TVS Star City insurance** renewal —
new expiry 05-12-2027 read on the paper.* **Yes, mark it done** opens https://followup.dr-manoj.in/scanapp/renewals at that row's Done ✓
form, "Already scanned — pick it" chosen and the paper's stamp filled (and the new expiry, when one was read): nothing is saved until
that form's Save (A-D234). **Not this** hides the line for that paper for good (kept in the new table `renewal_desk_no`).
Never a line for a paper not read (A-D226), a pharmacy paper, a patient's paper, a set-aside or joined page, a paper already kept with
a renewal row; never a guess between two rows (a tie names nothing); the clinic's own words never count. A Personal / Vehicle row is
named to the owner only — Shavez sees lines for Clinic / NK Pathology / Civic rows (renewals_one.may_edit, as on the Renewals page).

**Files:** `/root/assetapp/sorting_desk.py` ff415d21 (S1106; read WHOLE at S637) → `fda55ebe` · `/root/assetapp/renewals_one.py`
146fb889 (S1131) → `4c8bd090` (`TO_PINS.md5`). Counted edits (`make_s1140.py`): the desk — the box `#rn1140`, `paint()` calls
`s1140paint`, the painter + Not this, the block `block_s1140_desk.py` (paper_json wrapped); renewals_one — `init()` mounts
POST `/renewals/one/desk/no`, a SECOND DOMContentLoaded handler fills the pick (the S1130 handler kept byte for byte), the block
`block_s1140_renewals.py` (the table, `desk_offer`, the door) before the CLI.

**Readers walked (Rule 0), today = with the kit:** S1106 34/34 · S1130 20/20 · S1131 5/5 · S890 27/28 (its B4, as before) · S739 20/20 ·
S732 11/11 · S835 29/30 (as before) — the installer runs each on today's files and on the kit's and stops on any difference.

**Proof:** walk 21/21 in the VM (18 on the box: the three browser checks J01–J03 need jsdom), twice; control 11 red on the live
files (A0 · N1–N7 · D04 · D07 green on both, by design); 7 mutants killed (the tie, the owner-only rows, the renewal words, a paper
already kept, the pharmacy lane, the two-words rule, Not this); rehearsal 11/11 on a made-up root (3 parts); the live shape at [3/6]
opens every desk paper on a COPY of the live database as the owner and as a manager, names each line, taps one Not this on the copy.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1140kit && \cp -rp /root/deploy/repo/deploy_kits/S1140_DESK_RENEWAL_LINE /tmp/s1140kit && bash /tmp/s1140kit/install_S1140_DESK_RENEWAL_LINE.sh`

**Undo:** `bash /tmp/s1140kit/undo_s1140.sh` — both files back from their `.bak_S1140_*`; the table stays (the old files never read it).
