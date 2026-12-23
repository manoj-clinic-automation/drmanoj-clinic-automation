# S1571_OTHERDOC_READ — a bill filed under Other document is read and put right by itself (the Scan App, session 763, 23-Dec-2026)

**His word:** 18:32 IST ("today's Jugnu bill … it is said supplier not read, why"), 18:41 ("such errors can also happen in future … what
is the way out … so that automatic rectification is possible?"), "Proceed" 18:50.

**The cause:** B-0470 (Jugnu Medicos, X-ray film, 23-Dec) was scanned on the **Other document** lane. That lane is never put to the
reader (D747 — a person's papers stay private), so nothing was read; the list said *Read failed — scan again*, which was untrue.
B-0234 (27-Oct) the same. (B-0470 was moved to Clinic by hand at 18:3x–18:5x and S731's read-after-move filled it.)

**What it places**
- NEW `/root/assetapp/otherdoc_read.py` (pin in the installer) + ONE crontab line `# S1571_OTHERDOC_READ` (every 10 minutes). For each
  Other document paper never read and not in a person's section (Personal, Résumés, a patient's paper):
  1. **our own server reads its text** (tesseract, else RapidOCR in `/root/xray_ocr/venv`; a PDF's pages by pdftoppm, else its own
     JPEG pictures) — nothing leaves the server at this step;
  2. a verdict, kept in table `otherdoc_gate`: *private* (patient / CV / ID / a person's record — never sent), *bill* (a GSTIN or a known
     supplier with a bill word, or three bill words with a total), *not a bill*, or *cannot* (too little text);
  3. a *bill* is read through the app's own reading step; when it is still unsorted and its supplier's papers go to one lane (two or
     more, 80 %), it is moved there first — the same change and audit line as the lane button (`relane`, via S1571); then the app's
     own filling step (only what is empty, the after-checks, the way home). A reading that fails is tried at most three times.
- `/root/assetapp/asset_register.py` 172539ef → one guarded block appended (rebuilt on the box from its own bytes): the S601/S731 test
  lets a *bill* verdict be read; *where it sits* says *Other document — being checked / not a bill / kept private* instead of the false
  *Read failed — scan again*; switch **odr.on** on the Switches card (ON when absent).

**Off:** odr.on OFF on the Switches card, or `/root/finance/_off/ALL_OFF`. The reader stopped or near its day's limit: nothing read.

**Proved:** walk_s1571 40/40 on the real app with a made-up database (the reader and the text reading stood in; 10 made-up papers:
Jugnu read and moved, a patient's paper never sent, a note not a bill, a person's section never judged, an unknown supplier read and
left in place, a sorted paper read and never moved, a just-scanned paper waits, one already tried left alone, one set aside left alone,
one unreadable tried three times); the old file (the control) 18 red; 5 mutants each red; S1562's and S1564's walks unchanged on the
new file; the text reading proved on a made-up bill by both engines (tesseract + pdftoppm, RapidOCR + the PDF's own JPEG) — and again
on the box by the installer's selftest before anything is placed; installer rehearsed on a made-up root: dry, red at 4 and 5 (put back,
the crontab line out, other lines kept), install, again (ALREADY), undo, drift (STOP).

**Install (after the publish):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1571_OTHERDOC_READ/install_S1571_OTHERDOC_READ.sh
```
**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1571_OTHERDOC_READ/undo_s1571.sh
```
