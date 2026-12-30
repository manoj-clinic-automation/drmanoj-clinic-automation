# S820 — the scanner: what the staff do today, and what the scans show (30-Dec-2026, 06:3x IST)

Read-only. Sources: `scanner_widget.js` b936f0f3 (the 30-Dec bundle), `asset_register.py` intake (lines 3591–3625), and the stored
scans themselves read from the owner's login in the built-in browser — only each file's lane and the pixel shape of its first
picture came back; no paper's content.

## 1 · The page size — what the code does

- **Staff never choose a size.** The intake sets one thing from the lane: a pharmacy link carries `expectAspect 0.7048`
  ("half-A4 bill"); every other lane carries no size at all.
- **That number is a shape, not a size.** 0.705 is the ratio of every ISO sheet — A4 (210×297) and half-A4 / A5 (148×210) have the
  SAME ratio. `arOK()` accepts it portrait or landscape, ±15 %. So a full-A4 pharmacy bill passes exactly as a half sheet does.
  This is why the owner sees full-A4 pharmacy bills scanned correctly under the pharmacy lane.
- **The smart finder ignores it anyway.** With the Smart scanner ON (`scan.cv`, as it is), `cvFindQuad` finds the paper by its
  edges, then its brightness, then its colour — no ratio check. The ratio is used only when all three fail and the old light
  finder runs as a second opinion (it then refuses a box that is not page-shaped, so a block of printing is not taken for the
  bill), and for the faint guide rectangle drawn on the pharmacy camera.
- **Conclusion:** the new scanner keeps this exactly: no size on the staff screen; the lane's shape hint stays as the second
  opinion only. Nothing for the staff to pick.

## 2 · What the staff do today (the pharmacy intake, Smart scanner ON)

Whose paper is this (lane card) → Open camera (a box of about half the screen, under the page's bars) → **Capture** once per
page (the outline is found after the photo; when it is not found the whole photo is kept, or the corners dragged) → a small page
list under the camera → **Save** → the stamp number big on the same screen, the camera ready for the next paper.

## 3 · What the stored scans show — 485 scans, by lane

| lane | scans | of the recent ones read for shape | clean page shape | whole photo kept (edges missed) | odd crop (strip, square, in between) |
|---|---|---|---|---|---|
| pharmacy | 394 | 220 | **156 (71 %)** — 139 landscape half-sheets, 17 portrait | 7 (3 %) | 57 (26 %) |
| clinic | 56 | 30 | 10 (33 %) | **15 (50 %)** | 5 |
| lab_purchase (NK) | 28 | 25 | 11 (44 %) | **7 (28 %)** | 7 |
| other_doc | 6 | 4 | 2 | 0 | 2 |

"Clean page shape" = the picture's sides are in the ratio of a sheet (1.33–1.52 landscape or 0.66–0.74 portrait). "Whole photo" =
exactly the camera's 4:3 frame (1800×2400): the finder found nothing and the whole photo was saved — the paper's edges were
outside or on the frame.

What this says:

1. **Pharmacy bills are mostly landscape half-sheets** (139 of 156 clean ones lie sideways). The finder handles them well: 7 in
   10 come out clean. The owner's full-A4 pharmacy bills are among the 17 portrait ones.
2. **The A4 papers are where it fails** — the clinic and NK lanes: half of the clinic scans and a quarter of NK's are the whole
   photo. Shavez's report ("does not catch the edges of the A4 paper", the S21 FE) is what the data shows. The cause is in the
   code, not the phone: the finder needs desk visible all the way round the sheet (it fits the desk first, then the paper); an A4
   held close fills the frame and its edges run off it, so nothing is found and the whole photo is kept. Today's guide text says
   so — but only on the pharmacy lane, where it is least needed.
3. The "odd crops" (a quarter of the pharmacy scans) are the finder locking onto a block of printing or one edge: these are the
   cases a LIVE outline fixes, because the person sees a wrong outline before the shot, not after.

## 4 · What the new scanner must therefore do (and not do)

- Keep the staff's steps as they are (section 2), minus the Capture tap per page. No size choice. The lane's shape hint stays.
- The outline is drawn live on the full-screen camera. **When any corner of the paper is outside or on the frame, the outline
  goes red at that side and the screen says "Thoda peeche — poora kaagaz dikhao"; it does not capture.** When all four corners
  are inside with desk round them it goes green and captures. This alone addresses the whole-photo cases (clinic 50 %, NK 28 %).
- The finder works the same for a landscape half-sheet and a portrait A4 — it follows the paper, as today.
- Before any change goes live: the edge finder run on real photos of NK bills from Shavez's S21 FE, and the first week beside
  the old scanner with "Purana scanner" one tap away.

*S820 · the Scan App chat · Fable 5.1 · read-only analysis; nothing built.*
