# S1275_CMO_SET_SPLIT — the CMO papers one per line (Scan App S689, 13-Dec-2026)

Your word 18:03 IST. Data only — no code changes, no restart; the database is backed up first.

- The two CMO "Papers submitted in 2025" sets, one paper per line:
  - Photo and signature → **Photo** · **Signature** (both sets)
  - MBBS degree and registration → **MBBS degree** · **MBBS registration (UPMC)** (NK)
  - Aadhaar and HPR card → **Aadhaar** · **HPR card** (NK)
  - Paramedic Parvesh Kumari: 8 certificates → one line each: Aadhaar · high school · intermediate · internship completion ·
    provisional registration · SMF registration · AHPR details · signature
- Taken off their lines (the files stay on the server, only unlinked): the **typed draft affidavits** (owner's and doctor's in both
  sets, and NK's paramedic affidavit) — the signed, stamped copies go on when scanned; NK's **2 KB HFR stub** — the real certificate goes on.
- The clinic's set becomes 17 lines, NK Pathology's 26. Each new line then gets its own file through the page.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1275kit && \cp -rp /root/deploy/repo/deploy_kits/S1275_CMO_SET_SPLIT /tmp/s1275kit && bash /tmp/s1275kit/install_S1275_CMO_SET_SPLIT.sh
```
**Proof:** walk 13/13 twice on a made-up database seeded by the box's own S1273 data step; the control (no script): 13 red; the
run on a copy of the live database before the real one, its count matched by the live run; a second run changes nothing; a set in
neither shape is refused; a signed paper put on after 18:03 is never taken off. Cold review SAFE WITH SHOULDS (all three applied).
