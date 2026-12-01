

# ================================================================ S1031 (S582, 01-Dec-2026; his "clear fix steps for Shavez" 07:22): THE RED "FILING STUCK" ITEM
# SAYS WHAT TO DO. A stuck filing (S1025 K2: planned, re-planned once, still not filed a day later -- the photo vanished from the X-ray
# inbox, or the server was never told it was filed) now carries the steps on Check karein, in the order that settles it: where is the photo?
# Still in "X-ray upload" -> the filing run is not running: change nothing, tell Dr sahab (cold review: a photo still listed in the inbox is
# re-planned every run and is never "stuck", so a paused Drive icon is not the cause). In "_filed" -> it was copied but the server was not
# told: do not put it in again (a second copy), tell Dr sahab; the same for "X-ray check" (a parked photo given its ID on Check karein
# can stick too -- second look). Nowhere -> put it in again from the X-ray PC with the clinic ID in its name.
# Then "Dekh liya" as before. Words only: nothing else changes. A fault: the item as before.
S1031_STEPS = ('<div class="sm" style="margin:6px 0 2px;line-height:1.5"><b>Kya karein:</b><br>'
               '1. Reception PC par upar likhi photo teen jagah dhoondhiye: desktop ka <b>X-ray upload</b> folder, uske andar '
               'ka <b>_filed</b> folder, aur <b>My Drive &rsaquo; Clinic Records &rsaquo; X-ray check</b>.<br>'
               '2. <b>Seedhe X-ray upload mein hai</b> (_filed ke bahar): kuch mat badliye &mdash; Dr sahab ko turant bataiye '
               '(filing nahi chal rahi).<br>'
               '3. <b>_filed mein ya X-ray check mein hai:</b> photo dobara mat daaliye &mdash; Dr sahab ko bataiye.<br>'
               '4. <b>Teeno jagah nahi hai:</b> X-ray PC se yeh photo dobara nikaaliye, naam mein mareez ki clinic ID likhiye aur '
               '<b>X-ray upload</b> mein daaliye &mdash; photo apne aap file ho jayegi.<br>'
               'Dekhne ke baad <b>Dekh liya</b> dabaiye.</div>')
_s1031_old_item_html_before = _old_item_html


def _old_item_html(i):                                   # noqa: F811 -- S1031: the stuck filing's fix steps
    h = _s1031_old_item_html_before(i)
    try:
        if i.get("kind") == "xray_stuck":
            k = h.rfind('<div class="ckb">')
            if k <= 0:
                k = h.rfind('</form>')                    # no button bar: before the form's end
            if k > 0:
                h = h[:k] + S1031_STEPS + h[k:]
    except Exception:                                    # noqa: BLE001
        pass
    return h
