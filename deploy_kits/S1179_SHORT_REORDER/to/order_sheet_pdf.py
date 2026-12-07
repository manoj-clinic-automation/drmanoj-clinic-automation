#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_sheet_pdf.py  ·  v1.1  ·  kit S454_BILL_REGISTER (part 1C)  ·  Session 283 (Sanjeevni)  ·  D666 / D669
#
#  "ORDER SHEET PRINT KARO" -- the A4 page the staff were given on 03-Oct, used and accepted (the S454 mock's screen 6 and the chat's
#  S454_ORDER_SHEET_PROTOTYPE): the head (the shop, ORDER SHEET, the page number; whose order, its date, what is on the page); ONE row of
#  column heads per page (Item · Pack · Qty · Order · Aaya · Kam aaya / nahi aaya); a shaded band per supplier with the phone book's
#  numbers, named -- "Call: <call> · WhatsApp: <wa>" (S605: porders_s454.nums_text, the one builder; a missing one says the screens' own
#  T["nonum"] sentence, S584: one copy) -- and three boxes (WhatsApp · Call · Bill scan); a row per medicine with its quantity in
#  bold; the old pending lines the staff still see, tagged "purana, dd-mm" with what the system knows and NO box under Order
#  (order.sheet_print_old = 0 leaves them off); a supplier with only old lines after the others, under "Sirf purane pending"; the foot's
#  instruction and "Order kisne kiya / Maal kisne liya / Tareekh". Written by hand (A4 portrait, Helvetica, uncompressed) -- the server
#  has no PDF library. The layout lives here, in one place: layout() is what build() draws and what the walk reads.
#
#  v1.1 (S454 17.1-17.3, 03-Oct-2026):
#    * THE PAGE CARRIES THE WHOLE OPEN ORDER: under its supplier, every line not yet closed -- still to be ordered; in the phone's
#      WhatsApp line; ordered and awaited (everything under "Maal aaya?": status sent, no bill scan tied; a line Marg has recorded has
#      left) -- then the old pending lines. A line leaves when its goods are recorded (the bill's scan, or Marg) or when it lapses.
#    * WHAT IS DONE IS DRAWN DONE: an ordered line has its Order box ticked; a supplier ordered by WhatsApp / by call has that band box
#      ticked (only when nothing of it is left to order); an order whose way is not known (the paper load of S454 3.5) ticks only its
#      lines. Aaya and Bill scan are always empty.
#    * The head line counts what is on the page: "Order: dd-mm-yyyy · Darpan (Marg) · N supplier · M dawa: A order karna hai, B ka maal
#      aana hai, C purane pending" (a part that is zero is left out).
#    * Nothing prints over another column: a long name wraps inside its cell, the old-pending tag stays after the name when it fits
#      inside the Item cell and otherwise has its own line there (the row grows to hold it), the phone numbers go to a second line of the band when they would reach the boxes, the foot
#      wraps to the page's width. A supplier's block is never split across pages (one longer than a whole page is continued, its
#      band repeated "(aage)").
#
#  S543_ORDER_SHEET_MARG (13-Oct-2026, D716): MARG'S LINES COME FROM MARG'S OWN OPEN ORDER (order_sheet.open_order), each exactly once:
#  to_order -> 'new' rows, in_line -> 'line' rows, ordered -> 'awaited' rows with the Order box ticked and the Aaya box ticked when its
#  order is tied to a bill scan, old -> 'old' rows ("purana, dd-mm · Marg mein baaki"). On order.source system / darpan Marg's to_order
#  and in_line lines are not printed (the head says how many). Lines outside Marg's sheet keep their place: the orthotic shortage and
#  proposal lines, a draft with no Marg entry numbers, and the awaited orders with no Marg entry numbers. The head names what it counts:
#  "Marg ka khula order: dd-mm-yyyy hh:mm · N supplier · M dawa: A order karna hai, D WhatsApp line mein, B order ho gaya, C purane
#  pending". Every quantity is order_sheet.qty_of (qty_words). _build takes the page size (marg_order_pdf prints A4 landscape).
#
#  S561_PRINT_FRESH (15-Oct-2026): every page's foot also says when it was printed -- "chhapa: dd-mm-yyyy hh:mm  ·  Sanjeevni", as
#  Marg's own PDF says it -- drawn inside the room the foot already keeps (the page count and the rows on a page do not change).
#  build(con, lay=None, now=None): now is the print's moment (the route's one clock; order_sheet.now() when not given).
#
#  S619_ORDER_TRACKER (22-Oct-2026): order.wa_delivery_line once in every page's foot (the FOOT lines, measured by _foot_h); a carried line (a
#  medicine that did not come, on its dealer's next card -- entries(), the same reader the screen uses) prints 'pichhle order se baaki (dd-mm)';
#  a line removed 'Dealer ke paas nahi hai' prints 'dealer ke paas nahi' with no Order box (never 'order karna hai').
# =============================================================================
import order_sheet as OS

MM = 72.0 / 25.4
W, H = 595.28, 841.89
LM, RM, TOP, BOT = 12 * MM, W - 12 * MM, H - 11 * MM, 11 * MM
COLS = (("Item", 66), ("Pack", 17), ("Qty", 25), ("Order", 17), ("Aaya", 17), ("Kam aaya / nahi aaya", 44))
ROW, BAND, GAP, BOX = 6.7 * MM, 7.4 * MM, 1.7 * MM, 3.6 * MM
PAD = 1.6 * MM
NAME_SZ, TAG_SZ, PACK_SZ, QTY_SZ = 10.2, 7.0, 9.2, 10.4
NAME_LH, TAG_LH = 4.0 * MM, 3.2 * MM
FIRST_BL = 4.7 * MM                                         # a row's first baseline below its top
BAND_NAME_SZ, BAND_PH_SZ, BAND_BOX_SZ = 10.6, 9.6, 8.8
FOOT1_SZ, FOOT2_SZ = 7.6, 9.5
HEAD_H = 14 * MM
COLHEAD_H = 6 * MM
ONLY_OLD_H = 5 * MM
SHOP = "SANJEEVNI MEDICOS"
FOOT1 = ("Order ho gaya to 'Order' mein tick.  Maal aaya to 'Aaya' mein tick.  Kam aaya to kitna aaya, likhiye.  Nahi aaya to X.  "
         "Purane pending: dobara order tabhi, jab zaroorat ho.")
FOOT2 = "Order kisne kiya: ____________________     Maal kisne liya: ____________________     Tareekh: ____________"
PRINTED = "chhapa: %s  ·  Sanjeevni"                     # S561: the words of marg_order_pdf's foot, size 8, on every page
BAND_LABELS = ("Bill scan", "Call", "WhatsApp")


def _xs():
    xs = [LM]
    for _t, w in COLS:
        xs.append(xs[-1] + w * MM)
    return xs


def _cdp():
    import clinic_day_pdf as cdp                              # noqa: PLC0415 -- the server's own PDF writer's fonts and widths (S224)
    return cdp


def width(s, size, bold=False):
    return _cdp()._width(_cdp()._latin(s), size, bold)


def wrap(s, size, maxw, bold=False):
    """Words into lines no wider than maxw; a single word wider than maxw is cut by characters (never past the cell)."""
    words = str(s or "").split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w) if cur else w
        if width(t, size, bold) <= maxw:
            cur = t
            continue
        if cur:
            lines.append(cur)
        cur = ""
        while width(w, size, bold) > maxw:
            k = len(w)
            while k > 1 and width(w[:k], size, bold) > maxw:
                k -= 1
            lines.append(w[:k])
            w = w[k:]
        cur = w
    if cur or not lines:
        lines.append(cur)
    return lines


def fit_size(s, size, maxw, bold=False, floor=6.5):
    while size > floor and width(s, size, bold) > maxw:
        size -= 0.2
    return round(size, 1)


# ------------------------------------------------------------------ what is open: the order book's awaited lines
def _awaited(con):
    """{supplier_norm: [(order, [open lines])]} -- the orders under "Maal aaya?" (status sent, no bill scan tied: the same rule as the
    screen) that carry no Marg entry numbers (S543: system, orthotic, darpan orders -- an order from Marg's sheet is printed through
    Marg's open order), each with the lines Marg has not yet recorded (supplied NULL)."""
    pa = OS._pa()
    tied = OS.ties(con)
    out = {}
    for o in con.execute("SELECT * FROM purchase_order WHERE status='sent' ORDER BY created_at, id"):
        o = dict(o)
        if o["id"] in tied or str(o.get("ext_ref") or "").strip():
            continue
        ls = [dict(l) for l in con.execute("SELECT * FROM purchase_order_line WHERE order_id=? AND supplied IS NULL ORDER BY id", (o["id"],))]
        if not ls:
            continue
        out.setdefault(o.get("supplier_norm") or pa.supplier_key(o["vendor"]), []).append((o, ls))
    return out


def _pack_of(size):
    size = int(size or 1)
    return ("1*%d" % size) if size > 1 else ""


def _old_row(l):
    """S543: an old line of Marg's open order -- Marg's pending quantity, its day and its one word."""
    if l.get("dealer_no"):                                    # S619: removed 'Dealer ke paas nahi hai' -- printed so, no Order box
        return dict(item=l["item"], pack=(l["packing"] or "").rstrip("."), qty=OS.qty_of(l), kind="dealer_no", ticked=False, aaya=False, marg=True,
                    tag="dealer ke paas nahi")
    return dict(item=l["item"], pack=(l["packing"] or "").rstrip("."), qty=OS.qty_of(l, pend=True), kind="old", ticked=False, aaya=False, marg=True,
                tag="purana, %s · %s" % (OS.ddmm(OS.old_day(l)), OS.old_word(l)))


def _marg_row(l, kind):
    """S543: a line of Marg's open order as a 'new', 'line' or 'awaited' row (awaited: Order ticked; Aaya ticked when its order is tied)."""
    return dict(item=l["item"], pack=(l["packing"] or "").rstrip("."), qty=OS.qty_of(l), kind=kind, ticked=(kind == "awaited"),
                aaya=(kind == "awaited" and bool(l.get("o_tied"))), marg=True, tag="")


def layout(con):
    """{line, date, blocks:[{name, call, wa, only_old, ticks:{whatsapp,call}, rows:[{item, pack, qty, kind, ticked, aaya, marg, tag}]}], counts, pages,
    first_only} -- kind: new (still to be ordered) · line (WhatsApp in the phone's line) · awaited (ordered) · old (old pending); marg: a
    line of Marg's open order (S543: each of them exactly once while order.sheet_print_old = 1 and ordering is not frozen)."""
    OS.ensure(con)
    import order_rules                                        # noqa: PLC0415
    src = OS.source(con)
    marg_src = src == "marg_sheet"
    print_old = OS.setting(con, "order.sheet_print_old") != "0"
    frozen = bool(order_rules._frozen(con))
    DELIVERY[0] = OS.setting(con, "order.wa_delivery_line")   # S619: the page foot, once
    oo = OS.open_order(con)
    G = oo["groups"]
    by = {}
    outside = 0

    def block(sn, vendor):
        return by.setdefault(sn, dict(sn=sn, name=vendor, rows=[], vias=set()))
    for e in OS.entries(con):                                 # lines outside Marg's sheet: orthotic shortage, proposals, a non-Marg draft
        d = e.get("draft")
        if d and str(d.get("ext_ref") or "").strip():
            continue                                          # a draft of Marg's lines: they are the in_line group, below
        k = "line" if e["state"] == "in_line" else "new"
        for l in e["lines"]:
            if l["src"] == "sheet":
                continue                                      # Marg's to_order lines: from open_order, below
            block(e["sn"], e["vendor"])["rows"].append(dict(item=l["item"], pack=(l.get("packing") or _pack_of(l["pack_size"])).rstrip("."),
                                                             qty=OS.qty_of(l), kind=k, ticked=False, aaya=False, marg=False,
                                                             tag=(("pichhle order se baaki (%s)" % OS.ddmm(l.get("carry_from"))) if l["src"] == "carry" else "")))
            outside += 1
    if marg_src and not frozen:
        for l in G["to_order"]:
            block(l["supplier_norm"], l["supplier"])["rows"].append(_marg_row(OS.edited(con, l), "new"))
        for l in G["in_line"]:
            block(l["supplier_norm"], l["supplier"])["rows"].append(_marg_row(l, "line"))
    for l in G["ordered"]:
        b = block(l["supplier_norm"], l["supplier"])
        b["vias"].add(str(l.get("o_via") or ""))
        b["rows"].append(_marg_row(l, "awaited"))
    for sn, orders in _awaited(con).items():
        for o, ls in orders:
            b = block(sn, o["vendor"])
            b["vias"].add(str(o.get("order_via") or ""))
            for l in ls:
                ps = int(l["pack_size"] or 1)
                b["rows"].append(dict(item=l["item"], pack=_pack_of(ps), kind="awaited", ticked=True, aaya=False, marg=False, tag="",
                                      qty=OS.qty_of(dict(item=l["item"], qty=int(l["packs"] or 0), loose=0, strip=1 if ps > 1 else 0, pack_size=ps))))
                outside += 1
    olds = G["old"] if print_old else [x for x in G["old"] if x.get("dealer_no")]   # S619: a dealer_no line prints whatever print_old says
    for l in olds:
        if l["supplier_norm"] in by:
            by[l["supplier_norm"]]["rows"].append(_old_row(l))
    rest = {}
    for l in olds:
        if l["supplier_norm"] not in by:
            rest.setdefault(l["supplier_norm"], []).append(l)
    blocks = []
    for sn, b in sorted(by.items(), key=lambda kv: kv[1]["name"]):
        if not b["rows"]:
            continue
        open_ = any(r["kind"] in ("new", "line") for r in b["rows"])
        v = b["vias"]
        ticks = dict(whatsapp=(not open_ and any(x.startswith("whatsapp") for x in v)), call=(not open_ and any(x.endswith("call") for x in v)))
        call, wa = OS.book_card(con, b["name"])[:2]               # S605: the Calls number and the Order WhatsApp number, named on the band
        blocks.append(dict(name=b["name"], call=call, wa=wa, only_old=False, ticks=ticks, rows=b["rows"]))
    first_only = None
    for sn, ls in sorted(rest.items(), key=lambda kv: kv[1][0]["supplier"]):
        call, wa = OS.book_card(con, ls[0]["supplier"])[:2]      # S574: the one reader; S605: both numbers, named
        if first_only is None:
            first_only = len(blocks)
        blocks.append(dict(name=ls[0]["supplier"], call=call, wa=wa, only_old=True, ticks=dict(whatsapp=False, call=False),
                           rows=[_old_row(l) for l in ls]))
    a = sum(1 for b in blocks for r in b["rows"] if r["kind"] in ("new", "line"))
    bb = sum(1 for b in blocks for r in b["rows"] if r["kind"] == "awaited")
    c = sum(1 for b in blocks for r in b["rows"] if r["kind"] == "old")
    ga, gd, gb = (len(G[k]) for k in ("to_order", "in_line", "ordered"))
    gn = sum(1 for x in G["old"] if x.get("dealer_no"))       # S619: 'dealer ke paas nahi' is not old pending
    gc = len(G["old"]) - gn
    if oo["sheet"]:                                           # S543: the head names what it counts -- Marg's open order, its four groups
        date = oo["stamp_full"][:10]
        parts = [p for n, p in ((ga, "%d order karna hai" % ga), (gd, "%d WhatsApp line mein" % gd), (gb, "%d order ho gaya" % gb),
                                (gc, "%d purane pending" % gc), (gn, "%d dealer ke paas nahi" % gn)) if n]
        line = "Marg ka khula order: %s  ·  %d supplier  ·  %d dawa" % (oo["stamp_full"], oo["suppliers"], oo["count"])
        if parts:
            line += ": " + ", ".join(parts)
    else:
        date = OS.today().strftime("%d-%m-%Y")
        line = "Marg ka khula order: abhi koi sheet nahi"
    if outside:
        line += "  ·  aur %d (Marg ke order ke bahar)" % outside
    if not marg_src and (ga + gd):
        line += "  (Marg ke order karne wale %d dawa is source par nahi chhape)" % (ga + gd)
    if not print_old and gc:
        line += "  (purane pending chhape nahi)"
    lay = dict(line=line, date=date, blocks=blocks, first_only=first_only, print_old=print_old, counts=dict(to_order=a, awaited=bb, old=c),
               marg=dict(to_order=ga, in_line=gd, ordered=gb, old=gc, count=oo["count"], suppliers=oo["suppliers"], outside=outside))
    _measure(lay)
    return lay


# ------------------------------------------------------------------ measuring: every row's and band's height, then the pages
def _row_geom(r):
    xs = _xs()
    cw = xs[1] - xs[0] - 2 * PAD
    names = wrap(r["item"], NAME_SZ, cw)
    inline = ""
    if r["tag"] and width(names[-1], NAME_SZ) + 2 * MM + width(r["tag"], TAG_SZ) <= cw:
        inline = r["tag"]                                     # the tag fits after the name, inside the Item cell
    tags = wrap(r["tag"], TAG_SZ, cw) if (r["tag"] and not inline) else []
    h = max(ROW, FIRST_BL + (len(names) - 1) * NAME_LH + len(tags) * TAG_LH + 1.6 * MM)
    return dict(names=names, tags=tags, inline=inline, h=h,
                pack_sz=fit_size(r["pack"], PACK_SZ, xs[2] - xs[1] - 2 * PAD),
                qty_sz=fit_size(r["qty"], QTY_SZ, xs[3] - xs[2] - 2 * PAD, True))


def _band_boxes_w():
    w = 1.6 * MM
    for lab in BAND_LABELS:
        w += width(lab, BAND_BOX_SZ) + 1.3 * MM + BOX + 4.2 * MM
    return w


def _band_geom(b, cont=False):
    room = (RM - LM) - _band_boxes_w() - 2 * PAD
    name = b["name"] + (" (aage)" if cont else "")
    nsz = fit_size(name, BAND_NAME_SZ, room, True)
    import porders_s454                                       # noqa: PLC0415 -- S584 (F-915): the screens' words, one copy (a top-level import would be a cycle)
    ph = porders_s454.nums_text(b.get("call"), b.get("wa"), missing=porders_s454.T["nonum"][0])   # S605: "Call: … · WhatsApp: …" ("Ph." retired)
    one = width(name, nsz, True) + 4 * MM + width(ph, BAND_PH_SZ) <= room
    if one:
        return dict(name=name, nsz=nsz, ph=[ph], h=BAND, one=True)
    phl = wrap(ph, BAND_PH_SZ, room)
    return dict(name=name, nsz=nsz, ph=phl, h=BAND + len(phl) * 4.2 * MM, one=False)


DELIVERY = [""]                                             # S619: order.wa_delivery_line, set by layout() (once in every page's foot)


def _foot_lines():
    f1 = wrap(FOOT1, FOOT1_SZ, RM - LM)
    if DELIVERY[0]:
        f1 = f1 + wrap(DELIVERY[0], FOOT1_SZ, RM - LM)
    return f1, wrap(FOOT2, FOOT2_SZ, RM - LM)


def _foot_h():
    f1, f2 = _foot_lines()
    return 3.4 * MM + len(f1) * 3.3 * MM + 2.4 * MM + len(f2) * 4.2 * MM + 1.0 * MM


def _measure(lay):
    """Each block's pieces with their heights; pages of pieces, a block never split (one taller than a page is continued)."""
    avail = (TOP - HEAD_H - COLHEAD_H - GAP) - (BOT + _foot_h())
    pages, used = [[]], 0.0
    for bi, b in enumerate(lay["blocks"]):
        rows = [_row_geom(r) for r in b["rows"]]
        b["geom"] = rows
        band = _band_geom(b)
        extra = ONLY_OLD_H if bi == lay["first_only"] else 0.0
        need = extra + band["h"] + sum(g["h"] for g in rows) + GAP
        if need <= avail:
            if used + need > avail and pages[-1]:
                pages.append([])
                used = 0.0
            pages[-1].append(dict(block=bi, rows=list(range(len(rows))), band=band, only_old_head=bool(extra), cont=False))
            used += need
            continue
        i, first = 0, True                                    # longer than a page: continued, the band repeated "(aage)"
        while i < len(rows):
            if pages[-1]:
                pages.append([])
                used = 0.0
            bg = band if first else _band_geom(b, cont=True)
            room = avail - bg["h"] - GAP - (extra if first else 0.0)
            take = []
            while i < len(rows) and (not take or sum(rows[j]["h"] for j in take) + rows[i]["h"] <= room):
                take.append(i)
                i += 1
            pages[-1].append(dict(block=bi, rows=take, band=bg, only_old_head=bool(extra and first), cont=not first))
            used = avail
            first = False
    lay["pages"] = pages
    lay["avail"] = avail


def rows_per_page():
    """How many one-line medicine rows one page holds under one supplier band (for the report)."""
    avail = (TOP - HEAD_H - COLHEAD_H - GAP) - (BOT + _foot_h())
    return int((avail - BAND - GAP) // ROW)


# ------------------------------------------------------------------ drawing
class _Page(object):
    def __init__(self):
        self.ops = []

    def text(self, x, y, s, size, font="F1", align="l"):
        cdp = _cdp()
        s = cdp._latin(s)
        if align == "r":
            x -= cdp._width(s, size, font == "F2")
        elif align == "c":
            x -= cdp._width(s, size, font == "F2") / 2.0
        self.ops.append(b"BT /%s %.1f Tf 0 g %.2f %.2f Td (%s) Tj ET" % (font.encode(), size, x, y, cdp._PDF._pdfstr(s)))

    def line(self, x1, y1, x2, y2, w=0.6, gray=0.0):
        self.ops.append(b"%.2f w %.3f G %.2f %.2f m %.2f %.2f l S" % (w, gray, x1, y1, x2, y2))

    def fill(self, x, y, w, h, gray):
        self.ops.append(b"%.3f g %.2f %.2f %.2f %.2f re f 0 g" % (gray, x, y, w, h))

    def box(self, x, y, w, h, lw=0.8, gray=0.0, tag=b""):
        self.ops.append(b"%.2f w %.3f G %.2f %.2f %.2f %.2f re S%s" % (lw, gray, x, y, w, h, (b" % " + tag) if tag else b""))

    def tick(self, x, y, s, tag):
        """A tick mark inside the box at (x, y) of side s."""
        self.ops.append(b"1.30 w 0.000 G %.2f %.2f m %.2f %.2f l %.2f %.2f l S %% tick-%s" % (
            x + 0.18 * s, y + 0.52 * s, x + 0.42 * s, y + 0.2 * s, x + 0.85 * s, y + 0.85 * s, tag.encode()))


def _build(pages, title, size=(W, H)):
    objs = []

    def add(body):
        objs.append(body)
        return len(objs)
    cat = add(None)
    pg = add(None)
    f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    f3 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>")
    kids = []
    for p in pages:
        stream = b"\n".join(p.ops)
        c = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        kids.append(add(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 %d 0 R /F2 %d 0 R /F3 %d 0 R >> >> /Contents %d 0 R >>"
                        % (pg, size[0], size[1], f1, f2, f3, c)))
    objs[cat - 1] = b"<< /Type /Catalog /Pages %d 0 R >>" % pg
    objs[pg - 1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % k for k in kids), len(kids))
    info = add(b"<< /Title (%s) /Producer (order_sheet_pdf S454 v1.1) >>" % _cdp()._PDF._pdfstr(title))
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offs = []
    for i, body in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, cat, info, xref)
    return bytes(out)


def _draw_band(p, y, b, bg):
    h = bg["h"]
    p.fill(LM, y - h, RM - LM, h, 0.93)
    p.box(LM, y - h, RM - LM, h, 0.9)
    p.text(LM + PAD, y - 5.1 * MM, bg["name"], bg["nsz"], "F2")
    if bg["one"]:
        p.text(LM + PAD + width(bg["name"], bg["nsz"], True) + 4 * MM, y - 5.1 * MM, bg["ph"][0], BAND_PH_SZ)
    else:
        for i, s in enumerate(bg["ph"]):
            p.text(LM + PAD, y - 5.1 * MM - (i + 1) * 4.2 * MM, s, BAND_PH_SZ)
    x = RM - PAD
    for lab in BAND_LABELS:
        w = width(lab, BAND_BOX_SZ)
        x -= w
        p.text(x, y - 5.0 * MM, lab, BAND_BOX_SZ)
        x -= 1.3 * MM + BOX
        key = lab.split()[0].lower()
        by_ = y - BAND + (BAND - BOX) / 2
        p.box(x, by_, BOX, BOX, 0.9, tag=b"band-" + key.encode())
        if not bg["name"].endswith(" (aage)") and b["ticks"].get(key):
            p.tick(x, by_, BOX, "band-" + key)
        x -= 4.2 * MM


def build(con, lay=None, now=None):
    lay = lay or layout(con)
    now = now or OS.now()                                     # S561: the print's moment
    xs = _xs()
    out = []
    np_ = len(lay["pages"])
    f1, f2 = _foot_lines()
    for pi, pieces in enumerate(lay["pages"], 1):
        p = _Page()
        y = TOP
        p.text(LM, y - 5 * MM, SHOP, 15, "F2")
        p.text(LM + 62 * MM, y - 5 * MM, "ORDER SHEET", 12.5, "F2")
        p.text(RM, y - 5 * MM, "Page %d / %d" % (pi, np_), 9.5, "F1", "r")
        p.text(LM, y - 10.2 * MM, lay["line"], fit_size(lay["line"], 9.5, RM - LM))
        p.line(LM, y - 12.2 * MM, RM, y - 12.2 * MM, 1.2)
        y -= HEAD_H
        p.fill(LM, y - COLHEAD_H, RM - LM, COLHEAD_H, 0.86)
        p.box(LM, y - COLHEAD_H, RM - LM, COLHEAD_H, 0.6)
        for i, (t, _w) in enumerate(COLS):
            sz = fit_size(t, 8.6, xs[i + 1] - xs[i] - 2 * PAD, True)
            if i in (3, 4):
                p.text((xs[i] + xs[i + 1]) / 2, y - 4.2 * MM, t, sz, "F2", "c")
            else:
                p.text(xs[i] + PAD, y - 4.2 * MM, t, sz, "F2")
            if i:
                p.line(xs[i], y - COLHEAD_H, xs[i], y)
        y -= COLHEAD_H + GAP
        for pc in pieces:
            b = lay["blocks"][pc["block"]]
            if pc["only_old_head"]:
                p.text(LM, y - 3.6 * MM, "Sirf purane pending", 10, "F2")
                y -= ONLY_OLD_H
            _draw_band(p, y, b, pc["band"])
            y -= pc["band"]["h"]
            for ri in pc["rows"]:
                r, g = b["rows"][ri], b["geom"][ri]
                h = g["h"]
                p.box(LM, y - h, RM - LM, h, 0.5, 0.25)
                for i in range(1, len(COLS)):
                    p.line(xs[i], y - h, xs[i], y, 0.5, 0.25)
                ty = y - FIRST_BL
                for k, s in enumerate(g["names"]):
                    p.text(xs[0] + PAD, ty - k * NAME_LH, s, NAME_SZ)
                ty -= (len(g["names"]) - 1) * NAME_LH
                if g["inline"]:
                    p.text(xs[0] + PAD + width(g["names"][-1], NAME_SZ) + 2 * MM, ty + 0.1 * MM, g["inline"], TAG_SZ, "F3")
                for k, s in enumerate(g["tags"], 1):
                    p.text(xs[0] + PAD, ty - k * TAG_LH, s, TAG_SZ, "F3")
                p.text(xs[1] + PAD, y - FIRST_BL, r["pack"], g["pack_sz"])
                p.text(xs[2] + PAD, y - FIRST_BL, r["qty"], g["qty_sz"], "F2")
                by_ = y - ROW + (ROW - BOX) / 2
                for i in ((4,) if r["kind"] in ("old", "dealer_no") else (3, 4)):
                    bx = (xs[i] + xs[i + 1]) / 2 - BOX / 2
                    p.box(bx, by_, BOX, BOX, 0.8, tag=b"col-" + COLS[i][0].lower().encode())
                    if i == 3 and r["ticked"]:
                        p.tick(bx, by_, BOX, "col-order")
                    if i == 4 and r.get("aaya"):              # S543: its order is tied to a bill scan -- the goods came
                        p.tick(bx, by_, BOX, "col-aaya")
                y -= h
            y -= GAP
        fy = BOT + _foot_h()
        p.line(LM, fy - 0.2 * MM, RM, fy - 0.2 * MM, 0.6)
        ty = fy - 3.4 * MM
        for k, s in enumerate(f1):
            p.text(LM, ty - k * 3.3 * MM, s, FOOT1_SZ)
        ty -= (len(f1) - 1) * 3.3 * MM + 6.0 * MM
        for k, s in enumerate(f2):
            p.text(LM, ty - k * 4.2 * MM, s, FOOT2_SZ)
        p.text(LM, ty - (len(f2) - 1) * 4.2 * MM - 3.6 * MM, PRINTED % now.strftime("%d-%m-%Y %H:%M"), 8)   # S561: inside _foot_h's room
        out.append(p)
    if not out:
        out.append(_Page())
    return _build(out, "Sanjeevni order sheet %s" % lay["date"])


def text_of(pdf):
    """Every string drawn, in order -- what the walk reads back."""
    import re                                                 # noqa: PLC0415
    return [m.decode("cp1252").replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\") for m in re.findall(rb"\((.*?)(?<!\\)\) Tj", pdf)]


def _main():
    import sqlite3                                            # noqa: PLC0415
    import sys                                                # noqa: PLC0415
    con = sqlite3.connect(sys.argv[1])
    con.row_factory = sqlite3.Row
    sys.stdout.buffer.write(build(con))



# ---- S1159 (kit S1159_PRINT_ON_BOOK · Sanjeevni S643 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 8, K4b-1 'Darpan's print sheet';
#  his 'ok' 07:58 IST on the mock-up https://claude.ai/artifact/PmHgaZNF2YcoRZ7us1Sx7Y, with his changes of 07:39-07:55) ----------------------
#  When setting book.pages names 'print', the sheet's ordered-and-awaited lines and its old pending lines come from the ORDER BOOK
#  (order_book.lines, open states -- the one reader of Darpan's tab), never from Marg's ordered / old groups, _awaited() or the
#  'dealer ke paas nahi' lines (an out-of-stock line is closed in the book, as on Darpan's tab):
#    * a line ordered TODAY and still open: under its dealer, Order ticked ("N of M came" when part came);
#    * a line ordered BEFORE today and still open: under its dealer after the new lines, in a DASHED box, a black PURANA label before
#      the name and "Ordered on dd-mm -- not yet received" (or "N of M came, rest not yet received") in bold italic, no Order box;
#      a dealer with only such lines goes last, under "Sirf purane pending".
#  The new lines (order karna hai / WhatsApp line mein) are untouched. The page's look for a monochrome laser (his 07:55): the top line
#  carries "chhapa: dd-mm-yyyy hh:mm" beside ORDER SHEET; the second line is two boxes -- NAYA (solid) "Marg ka order: ... order karna
#  hai" and PURANA (dashed, bold italic) "dd-mm-yyyy ke order se N aana baaki"; the foot says Date (was Tareekh). No colour anywhere.
#  Off ('print' not in book.pages), no book table, or any fault: the sheet exactly as before. marg_order_pdf (Marg's own PDF) untouched.
import re                                                     # noqa: E402 -- S1159
KIT_S1159 = "S1159_PRINT_ON_BOOK"
S1159_PAGE = "print"
_layout_before_s1159 = layout
_build_page_before_s1159 = build
_row_geom_before_s1159 = _row_geom
_foot_lines_before_s1159 = _foot_lines
S1159_DRAW = [False]                                         # True only while the S1159 sheet is being measured / drawn
PILL_SZ, OLDTAG_SZ, OLDTAG_LH = 7.2, 8.2, 3.7 * MM


def s1159_on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()
        return bool(r) and S1159_PAGE in [x.strip().lower() for x in str(r[0] or "").split(",")]
    except Exception:                                         # noqa: BLE001
        return False


def _s1159_dm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else ""


def _s1159_dmy(iso):
    s = str(iso or "")[:10]
    return "%s-%s-%s" % (s[8:10], s[5:7], s[0:4]) if len(s) == 10 else ""


def _s1159_qty(l):
    ps = max(1, int(l.get("pack_size") or 1))
    left = max(0.0, float(l.get("packs") or 0) - float(l.get("came_packs") or 0))
    return OS.qty_of(dict(item=l["item"], qty=int(round(left)), loose=0, strip=1 if ps > 1 else 0, pack_size=ps))


def _s1159_came(l):
    c = float(l.get("came_packs") or 0)
    return ("%g of %d came" % (c, int(l.get("packs") or 0))) if c > 0 else ""


def s1159_layout(con):
    """The S1159 sheet's layout: layout()'s new lines kept, its awaited / old / dealer_no rows replaced by the book's open lines."""
    import order_book as OB                                   # noqa: PLC0415 -- beside this file
    if not OB._has(con, "order_book_line"):
        raise RuntimeError("no order_book_line table")
    c = OB.counts(con) or {}                                  # a book not built in the last 6 hours: the sheet as before (S1125's rule)
    at = __import__("datetime").datetime.fromisoformat(str(c.get("at") or "")[:19]) if c.get("at") else None
    if at is None or (OS.now() - at).total_seconds() > 3600 * int(getattr(OS, "S1125_BOOK_FRESH_H", 6)):
        raise RuntimeError("the order book is not fresh (built %s)" % (c.get("at") or "never"))
    lay = _layout_before_s1159(con)
    pa = OS._pa()
    today = OS.today().isoformat()
    keep = []
    for b in lay["blocks"]:
        rows = [r for r in b["rows"] if r["kind"] in ("new", "line")]
        keep.append(dict(b, rows=rows, sn=pa.supplier_key(b["name"]), only_old=False))
    by = {b["sn"]: b for b in keep}
    book = sorted(OB.lines(con, OB.OPEN), key=lambda l: (str(l.get("day") or ""), int(l.get("line_id") or 0)))
    old_days = {}
    for l in book:
        sn = str(l.get("sn") or "") or pa.supplier_key(l.get("vendor") or "")
        b = by.get(sn)
        if b is None:
            call, wa = OS.book_card(con, l.get("vendor") or "")[:2]
            b = by[sn] = dict(name=l.get("vendor") or sn, call=call, wa=wa, only_old=False, ticks=dict(whatsapp=False, call=False),
                              rows=[], sn=sn)
            keep.append(b)
        day = str(l.get("day") or "")[:10]
        ps = max(1, int(l.get("pack_size") or 1))
        if day == today:
            b["rows"].append(dict(item=l["item"], pack=_pack_of(ps), qty=_s1159_qty(l), kind="awaited", ticked=True, aaya=False,
                                  marg=False, tag=_s1159_came(l), line_id=l.get("line_id")))
        else:
            came = _s1159_came(l)
            tag = "Ordered on %s — %s" % (_s1159_dm(day), (came + ", rest not yet received") if came else "not yet received")
            b["rows"].append(dict(item=l["item"], pack=_pack_of(ps), qty=_s1159_qty(l), kind="old", ticked=False, aaya=False, marg=False,
                                  tag=tag, purana=True, line_id=l.get("line_id"), day=day))
            old_days[day] = old_days.get(day, 0) + 1
    for b in keep:                                            # a dealer's new lines first, then its old ones, each kept in order
        b["rows"] = [r for r in b["rows"] if not r.get("purana")] + [r for r in b["rows"] if r.get("purana")]
        b["only_old"] = bool(b["rows"]) and all(r.get("purana") for r in b["rows"])
        if b["only_old"]:
            b["ticks"] = dict(whatsapp=False, call=False)
    keep = [b for b in keep if b["rows"]]
    lead = sorted([b for b in keep if not b["only_old"]], key=lambda b: b["name"])
    rest = sorted([b for b in keep if b["only_old"]], key=lambda b: b["name"])
    blocks = lead + rest
    a = sum(1 for b in blocks for r in b["rows"] if r["kind"] in ("new", "line"))
    bb = sum(1 for b in blocks for r in b["rows"] if r["kind"] == "awaited")
    c = sum(1 for b in blocks for r in b["rows"] if r["kind"] == "old")
    sups = sum(1 for b in lead)
    m = lay.get("marg") or {}
    stamp = re.sub(r"^Marg ka khula order: ", "", str(lay["line"]).split("  ·  ")[0])
    head = "Marg ka order: %s" % stamp
    if OS.source(con) not in ("marg_sheet",):
        head = "System ka order: %s" % _s1159_dmy(today)
    parts = []
    if a:
        parts.append("%d supplier · %d dawa order karna hai" % (sups, a))
    else:
        parts.append("0 order karna hai")
    if m.get("in_line"):
        parts.append("%d WhatsApp line mein" % m["in_line"])
    if bb:
        parts.append("%d order ho gaya" % bb)
    new_txt = head + " · " + " · ".join(parts)
    old_txt = " · ".join("%s ke order se %d aana baaki" % (_s1159_dmy(d), n) for d, n in sorted(old_days.items()))
    out = dict(lay, blocks=blocks, first_only=(len(lead) if rest else None), counts=dict(to_order=a, awaited=bb, old=c),
               line=new_txt + ((" · " + old_txt) if old_txt else ""), line_new=new_txt, line_old=old_txt, s1159=True)
    S1159_DRAW[0] = True
    try:
        _measure(out)
    finally:
        S1159_DRAW[0] = False
    return out


def layout(con):                                              # noqa: F811 -- S1159: the book's open lines when 'print' is on
    try:
        if s1159_on(con):
            return s1159_layout(con)
    except Exception as e:                                    # noqa: BLE001
        S1159_DRAW[0] = False
        print("S1159 print sheet from the book failed, the sheet as before: %r" % (e,), file=__import__("sys").stderr)
    return _layout_before_s1159(con)


def _pill_w():
    return width("PURANA", PILL_SZ, True) + 2.4 * MM


def _row_geom(r):                                             # noqa: F811 -- S1159: an old line's own geometry (label, own tag line)
    if not (S1159_DRAW[0] and r.get("purana")):
        return _row_geom_before_s1159(r)
    xs = _xs()
    cw = xs[1] - xs[0] - 2 * PAD
    names = wrap(r["item"], NAME_SZ, cw - _pill_w() - 1.5 * MM)
    tags = wrap(r["tag"], OLDTAG_SZ, xs[3] - xs[0] - 2 * PAD, True)   # under the name, across Item, Pack and Qty (both drawn on line 1)
    h = max(ROW, FIRST_BL + (len(names) - 1) * NAME_LH + len(tags) * OLDTAG_LH + 2.2 * MM)
    return dict(names=names, tags=tags, inline="", h=h, purana=True,
                pack_sz=fit_size(r["pack"], PACK_SZ, xs[2] - xs[1] - 2 * PAD),
                qty_sz=fit_size(r["qty"], QTY_SZ, xs[3] - xs[2] - 2 * PAD, True))


def _foot_lines():                                            # noqa: F811 -- S1159: 'Date' (was Tareekh) on the S1159 sheet
    f1, f2 = _foot_lines_before_s1159()
    if S1159_DRAW[0]:
        f2 = [x.replace("Tareekh:", "Date:") for x in f2]
    return f1, f2


def _s1159_dash(p, x, y, w, h, lw=1.1):
    p.ops.append(b"[2.2 1.6] 0 d %.2f w 0 G %.2f %.2f %.2f %.2f re S [] 0 d" % (lw, x, y, w, h))


def _s1159_pill(p, x, y, size=PILL_SZ, word="PURANA"):
    """A black label with white letters, baseline y; returns its width."""
    w = width(word, size, True) + 2.4 * MM
    p.fill(x, y - 1.1 * MM, w, size * 0.36 * MM + 2.0 * MM, 0.0)
    cdp = _cdp()
    p.ops.append(b"BT /F2 %.1f Tf 1 g %.2f %.2f Td (%s) Tj ET 0 g" % (size, x + 1.2 * MM, y, cdp._PDF._pdfstr(cdp._latin(word))))
    return w


def _s1159_text4(p, x, y, s, size):
    """Bold italic (Helvetica-BoldOblique, font F4 of _s1159_pdf)."""
    cdp = _cdp()
    p.ops.append(b"BT /F4 %.1f Tf 0 g %.2f %.2f Td (%s) Tj ET" % (size, x, y, cdp._PDF._pdfstr(cdp._latin(s))))


def _s1159_pdf(pages, title, size=(W, H)):
    """_build with a fourth font (Helvetica-BoldOblique as F4); _build itself is untouched (marg_order_pdf uses it)."""
    font_obj = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-BoldOblique /Encoding /WinAnsiEncoding >>"
    # rebuild: same objects plus F4, the page resources naming it
    objs = []

    def add(body):
        objs.append(body)
        return len(objs)
    cat = add(None)
    pg = add(None)
    f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    f3 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>")
    f4 = add(font_obj)
    kids = []
    for p in pages:
        stream = b"\n".join(p.ops)
        c = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        kids.append(add(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 %d 0 R /F2 %d 0 R /F3 %d 0 R /F4 %d 0 R >> >> /Contents %d 0 R >>"
                        % (pg, size[0], size[1], f1, f2, f3, f4, c)))
    objs[cat - 1] = b"<< /Type /Catalog /Pages %d 0 R >>" % pg
    objs[pg - 1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % k for k in kids), len(kids))
    info = add(b"<< /Title (%s) /Producer (order_sheet_pdf S1159) >>" % _cdp()._PDF._pdfstr(title))
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offs = []
    for i, body in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, cat, info, xref)
    return bytes(out)


def _s1159_head(p, y, lay, now):
    p.text(LM, y - 5 * MM, SHOP, 15, "F2")
    p.text(LM + 62 * MM, y - 5 * MM, "ORDER SHEET", 12.5, "F2")
    p.text(LM + 62 * MM + width("ORDER SHEET", 12.5, True) + 5 * MM, y - 5 * MM, "chhapa: " + now.strftime("%d-%m-%Y %H:%M"), 9)
    by0, bh = y - 12.9 * MM, 5.9 * MM                           # the two boxes: bottom, height
    room = RM - LM
    new_t, old_t = lay.get("line_new") or "", lay.get("line_old") or ""
    lw_new, lw_old = width("NAYA", PILL_SZ, True) + 2.4 * MM, _pill_w()
    sz = 9.0
    while sz > 6.5:
        need = (2 * MM + lw_new + 1.6 * MM + width(new_t, sz, True) + 2 * MM) + \
               ((3 * MM + 2 * MM + lw_old + 1.6 * MM + width(old_t, sz, True) + 2 * MM) if old_t else 0)
        if need <= room:
            break
        sz -= 0.2
    x = LM
    w_new = 2 * MM + lw_new + 1.6 * MM + width(new_t, sz, True) + 2 * MM
    p.box(x, by0, min(w_new, room), bh, 1.1)
    _s1159_pill(p, x + 2 * MM, by0 + 2.0 * MM, PILL_SZ, "NAYA")
    p.text(x + 2 * MM + lw_new + 1.6 * MM, by0 + 2.0 * MM, new_t, sz, "F2")
    if old_t:
        x += w_new + 3 * MM
        w_old = 2 * MM + lw_old + 1.6 * MM + width(old_t, sz, True) + 2 * MM
        _s1159_dash(p, x, by0, min(w_old, RM - x), bh)
        _s1159_pill(p, x + 2 * MM, by0 + 2.0 * MM)
        _s1159_text4(p, x + 2 * MM + lw_old + 1.6 * MM, by0 + 2.0 * MM, old_t, sz)


def s1159_build(con, lay, now):
    xs = _xs()
    out = []
    np_ = len(lay["pages"])
    S1159_DRAW[0] = True
    try:
        f1, f2 = _foot_lines()
    finally:
        S1159_DRAW[0] = False
    for pi, pieces in enumerate(lay["pages"], 1):
        p = _Page()
        y = TOP
        _s1159_head(p, y, lay, now)
        p.text(RM, y - 5 * MM, "Page %d / %d" % (pi, np_), 9.5, "F1", "r")
        y -= HEAD_H
        p.fill(LM, y - COLHEAD_H, RM - LM, COLHEAD_H, 0.86)
        p.box(LM, y - COLHEAD_H, RM - LM, COLHEAD_H, 0.6)
        for i, (t, _w) in enumerate(COLS):
            sz = fit_size(t, 8.6, xs[i + 1] - xs[i] - 2 * PAD, True)
            if i in (3, 4):
                p.text((xs[i] + xs[i + 1]) / 2, y - 4.2 * MM, t, sz, "F2", "c")
            else:
                p.text(xs[i] + PAD, y - 4.2 * MM, t, sz, "F2")
            if i:
                p.line(xs[i], y - COLHEAD_H, xs[i], y)
        y -= COLHEAD_H + GAP
        for pc in pieces:
            b = lay["blocks"][pc["block"]]
            if pc["only_old_head"]:
                p.text(LM, y - 3.6 * MM, "Sirf purane pending", 10, "F2")
                y -= ONLY_OLD_H
            _draw_band(p, y, b, pc["band"])
            y -= pc["band"]["h"]
            for ri in pc["rows"]:
                r, g = b["rows"][ri], b["geom"][ri]
                h = g["h"]
                if g.get("purana"):
                    _s1159_dash(p, LM + 0.4, y - h + 0.6, RM - LM - 0.8, h - 1.2, 1.2)
                else:
                    p.box(LM, y - h, RM - LM, h, 0.5, 0.25)
                    for i in range(1, len(COLS)):
                        p.line(xs[i], y - h, xs[i], y, 0.5, 0.25)
                ty = y - FIRST_BL
                nx = xs[0] + PAD
                if g.get("purana"):
                    nx += _s1159_pill(p, nx, ty) + 1.5 * MM
                for k, s in enumerate(g["names"]):
                    p.text(nx, ty - k * NAME_LH, s, NAME_SZ, "F2" if g.get("purana") else "F1")
                ty -= (len(g["names"]) - 1) * NAME_LH
                if g["inline"]:
                    p.text(xs[0] + PAD + width(g["names"][-1], NAME_SZ) + 2 * MM, ty + 0.1 * MM, g["inline"], TAG_SZ, "F3")
                for k, s in enumerate(g["tags"], 1):
                    if g.get("purana"):
                        _s1159_text4(p, xs[0] + PAD, ty - k * OLDTAG_LH, s, OLDTAG_SZ)
                    else:
                        p.text(xs[0] + PAD, ty - k * TAG_LH, s, TAG_SZ, "F3")
                p.text(xs[1] + PAD, y - FIRST_BL, r["pack"], g["pack_sz"])
                p.text(xs[2] + PAD, y - FIRST_BL, r["qty"], g["qty_sz"], "F2")
                by_ = y - ROW + (ROW - BOX) / 2
                for i in ((4,) if r["kind"] == "old" else (3, 4)):
                    bx = (xs[i] + xs[i + 1]) / 2 - BOX / 2
                    p.box(bx, by_, BOX, BOX, 0.8, tag=b"col-" + COLS[i][0].split()[0].lower().encode())
                    if i == 3 and r["ticked"]:
                        p.tick(bx, by_, BOX, "col-order")
                y -= h
            y -= GAP
        fy = BOT + _foot_h()
        p.line(LM, fy - 0.2 * MM, RM, fy - 0.2 * MM, 0.6)
        ty = fy - 3.4 * MM
        for k, s in enumerate(f1):
            p.text(LM, ty - k * 3.3 * MM, s, FOOT1_SZ)
        ty -= (len(f1) - 1) * 3.3 * MM + 6.0 * MM
        for k, s in enumerate(f2):
            p.text(LM, ty - k * 4.2 * MM, s, FOOT2_SZ)
        out.append(p)
    if not out:
        out.append(_Page())
    return _s1159_pdf(out, "Sanjeevni order sheet %s" % lay["date"])


def build(con, lay=None, now=None):                           # noqa: F811 -- S1159: the S1159 sheet when its layout is drawn
    lay = lay or layout(con)
    if not lay.get("s1159"):
        return _build_page_before_s1159(con, lay=lay, now=now)
    try:
        return s1159_build(con, lay, now or OS.now())
    except Exception as e:                                    # noqa: BLE001
        print("S1159 print sheet drawing failed, the sheet as before: %r" % (e,), file=__import__("sys").stderr)
        return _build_page_before_s1159(con, lay=_layout_before_s1159(con), now=now)
# ---- S1159 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1163 (kit S1163_PRINT_FROM_CARDS · Sanjeevni S646 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10, K4c "no page reads the raw order
#  columns"; the owner's "proceed with sj7" 10:34 after Monday 07-Dec's print carried 38 dawa where Darpan's final, reception's cards
#  and the WhatsApp texts carried 36) ------------------------------------------------------------------------------------------------
#  THE PRINT'S 'NEW' ROWS ARE THE CARDS' LINES. The S543 layout drew Marg's raw to_order group as the 'new' rows; the cards
#  (order_sheet.entries -- what reception orders from, what Darpan's tab shows, what the WhatsApp text carries) apply Darpan's removals,
#  S1033's holds, the drafts and the day's add-ins. Now every 'new' row, and every 'line' row of a card that is not a draft of Marg's
#  lines, comes from entries() -- the one reader; the in_line rows of a Marg-lines draft, the awaited and old rows, the bands, the foot
#  and every measure are as before. The head's "N order karna hai" counts the sheet rows drawn. _layout_before_s1159 is rebound, so the
#  S1159 sheet (page 'print') and the sheet as before both read the cards. Only on the Marg-sheet source and while ordering is not
#  frozen (the only case the old layout drew to_order rows). Setting order.print_from_cards = 0: the rows as before. Any fault: the
#  layout as before. why(con): what keeps each to_order line off the cards (the install's [5/6] reads it; never a page).
KIT_S1163 = "S1163_PRINT_FROM_CARDS"
_layout_before_s1163 = _layout_before_s1159


def _s1163_on(con):
    try:
        return str(OS.setting(con, "order.print_from_cards") or "1").strip() != "0"
    except Exception:                                         # noqa: BLE001
        return True


def _s1163_card_rows(con):
    """{supplier_norm: (vendor, [rows])} -- every line of every card that is not a draft of Marg's lines, as a 'new' row ('line' when the
    card's WhatsApp is in the phone's line), through order_sheet.entries."""
    out = {}
    for e in OS.entries(con):
        d = e.get("draft")
        if d and str(d.get("ext_ref") or "").strip():
            continue                                          # a draft of Marg's lines: its rows are the in_line group, as before
        k = "line" if e.get("state") == "in_line" else "new"
        rows = []
        for l in e["lines"]:
            ps = int(l.get("pack_size") or 1)
            rows.append(dict(item=l["item"], pack=(l.get("packing") or _pack_of(ps)).rstrip("."), qty=OS.qty_of(l), kind=k,
                             ticked=False, aaya=False, marg=(l.get("src") == "sheet"),
                             tag=(("pichhle order se baaki (%s)" % OS.ddmm(l.get("carry_from"))) if l.get("src") == "carry" else "")))
        if rows:
            out[e["sn"]] = (e["vendor"], rows)
    return out


def _s1163_vias(con, G):
    """{supplier_norm: {via}} of the awaited orders -- the same two readers the S543 layout ticks a band from."""
    v = {}
    for l in G["ordered"]:
        v.setdefault(l["supplier_norm"], set()).add(str(l.get("o_via") or ""))
    for sn, orders in _awaited(con).items():
        for o, _ls in orders:
            v.setdefault(sn, set()).add(str(o.get("order_via") or ""))
    return v


def _s1163_head(line, m, ga, gn):
    """The S543 head line with its parts rebuilt around the new 'order karna hai' count (the same words, the same order)."""
    gd, gb, gc = int(m.get("in_line") or 0), int(m.get("ordered") or 0), int(m.get("old") or 0)
    parts = [p for n, p in ((ga, "%d order karna hai" % ga), (gd, "%d WhatsApp line mein" % gd), (gb, "%d order ho gaya" % gb),
                            (gc, "%d purane pending" % gc), (gn, "%d dealer ke paas nahi" % gn)) if n]
    anchor = "%d dawa" % int(m.get("count") or 0)
    i = line.find(anchor)
    if i < 0:
        return line
    j = line.find("  ·", i)
    rest = line[j:] if j >= 0 else ""
    return line[:i] + anchor + ((": " + ", ".join(parts)) if parts else "") + rest


def _s1163_layout(con):
    lay = _layout_before_s1163(con)
    try:
        if not _s1163_on(con):
            return lay
        import order_rules                                    # noqa: PLC0415
        if OS.source(con) != "marg_sheet" or order_rules._frozen(con):
            return lay
        oo = OS.open_order(con)
        if not oo["sheet"]:
            return lay
        cards = _s1163_card_rows(con)
        vias = _s1163_vias(con, oo["groups"])
        pa = OS._pa()
        by, order = {}, []
        for b in lay["blocks"]:
            sn = pa.supplier_key(b["name"])
            keep = [r for r in b["rows"] if not (r["kind"] == "new" or (r["kind"] == "line" and not r.get("marg")))]
            by[sn] = dict(b, rows=keep)
            order.append(sn)
        for sn, (vendor, rows) in cards.items():
            b = by.get(sn)
            if b is None:
                call, wa = OS.book_card(con, vendor)[:2]
                b = by[sn] = dict(name=vendor, call=call, wa=wa, only_old=False, ticks=dict(whatsapp=False, call=False), rows=[])
                order.append(sn)
            b["rows"] = rows + b["rows"]
        blocks = []
        for sn in order:
            b = by[sn]
            if not b["rows"]:
                continue
            b["only_old"] = all(r["kind"] in ("old", "dealer_no") for r in b["rows"])
            if b["only_old"]:
                b["ticks"] = dict(whatsapp=False, call=False)
            else:
                open_ = any(r["kind"] in ("new", "line") for r in b["rows"])
                v = vias.get(sn, set())
                b["ticks"] = dict(whatsapp=(not open_ and any(x.startswith("whatsapp") for x in v)),
                                  call=(not open_ and any(x.endswith("call") for x in v)))
            b.pop("geom", None)
            blocks.append(b)
        lead = sorted([b for b in blocks if not b["only_old"]], key=lambda b: b["name"])
        rest = sorted([b for b in blocks if b["only_old"]], key=lambda b: b["name"])
        blocks = lead + rest
        a = sum(1 for b in blocks for r in b["rows"] if r["kind"] in ("new", "line"))
        bb = sum(1 for b in blocks for r in b["rows"] if r["kind"] == "awaited")
        c = sum(1 for b in blocks for r in b["rows"] if r["kind"] == "old")
        gn = sum(1 for b in blocks for r in b["rows"] if r["kind"] == "dealer_no")
        ga = sum(1 for b in blocks for r in b["rows"] if r["kind"] == "new" and r.get("marg"))
        m = dict(lay.get("marg") or {})
        line = _s1163_head(str(lay["line"]), m, ga, gn) if ga != int(m.get("to_order") or 0) else lay["line"]
        m["to_order"] = ga
        out = dict(lay, blocks=blocks, first_only=(len(lead) if rest else None), counts=dict(to_order=a, awaited=bb, old=c), marg=m,
                   line=line, s1163=True)
        _measure(out)
        return out
    except Exception as e:                                    # noqa: BLE001
        print("S1163 print from the cards failed, the rows as before: %r" % (e,), file=__import__("sys").stderr)
        return lay


def _s1163_stopped(con, item, sn):
    """'stopped dd-mm by X' / 'asked dd-mm (X)' / 'dead name' when the order screen's hold (order_s778: Ab nahi milta -> Stop it everywhere;
    S926 a name Marg no longer prints) keeps the medicine off every card; '' otherwise."""
    try:
        import order_s778 as S778                             # noqa: PLC0415 -- beside this file
        fs = S778.forms(con, item, sn)
        hid = S778.hidden(con)
        if not (fs & hid):
            return ""
        for r in S778.na_rows(con):
            if r["item_norm"] in fs:
                d = str(r.get("answered_at") or r.get("at") or "")[:10]
                dm = "%s-%s" % (d[8:10], d[5:7]) if len(d) == 10 else d
                return "%s %s by %s" % (r.get("status"), dm, r.get("answered_by") or r.get("by"))
        return "dead name (S926)"
    except Exception as e:                                    # noqa: BLE001
        return "hold? %r" % (e,)


def s1163_why(con):
    """READ ONLY, for the install's [5/6] and the walk: for each to_order line of Marg's open order not on any card, the first reason the
    cards' reader leaves it off -- draft (its dealer's WhatsApp is drafted) · stopped/asked dd-mm by X (the order screen's hold, order_s778)
    · removed:<reason>@<when> (s454_line_edit) · held:<day> (S1033 defer) · unknown. [] when every to_order line is on a card."""
    out = []
    try:
        pa = OS._pa()
        oo = OS.open_order(con)
        on = {(e["sn"], pa.norm(l["item"])) for e in OS.entries(con) for l in e["lines"]}
        drafts = OS._drafts(con)
        for l in oo["groups"]["to_order"]:
            if (l["supplier_norm"], pa.norm(l["item"])) in on:
                continue
            why = "unknown"
            if l["supplier_norm"] in drafts:
                why = "draft"
            elif _s1163_stopped(con, l["item"], l["supplier_norm"]):
                why = _s1163_stopped(con, l["item"], l["supplier_norm"])
            else:
                r = con.execute("SELECT removed, reason, at, by FROM s454_line_edit WHERE src='sheet' AND ref=? AND item=?",
                                (str(l["id"]), l["item"])).fetchone()
                if r and int(r[0] or 0):
                    why = "removed:%s@%s by %s" % (r[1], str(r[2] or "")[:16], r[3])
                else:
                    try:
                        d = con.execute("SELECT until_day FROM order_s1033_defer WHERE line_id=? AND lifted_at IS NULL", (int(l["id"]),)).fetchone()
                    except Exception:                         # noqa: BLE001
                        d = None
                    if d:
                        why = "held:%s" % d[0]
            out.append(dict(line_id=int(l["id"]), item=l["item"], dealer=l["supplier"], entry=l.get("entry_no"), line_date=l.get("line_date"), why=why))
    except Exception as e:                                    # noqa: BLE001
        out.append(dict(error=repr(e)))
    return out


_layout_before_s1159 = _s1163_layout                           # the S1159 sheet and the sheet as before both read the cards
# ---- S1163 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1179 (kit S1179_SHORT_REORDER · Sanjeevni S652 · 07-Dec-2026 · S651_SHORT_SUPPLY_PLAN kit B, mock-up DB84UMMEmw6pv5vgUDJVZs) ---------
#  A card line the system re-ordered for a short supply (order_s778_again by 'system:short') prints as a PURANA row -- the dashed box and
#  label, "dd-mm ko N kam aaye" (N = what came short, from the order book) -- with the engine's quantity and its Order box. _s1163_card_rows' own text, one addition. Only when book.pages names 'short'; any fault: the rows as before.
KIT_S1179 = "S1179_SHORT_REORDER"
_s1163_card_rows_before_s1179 = _s1163_card_rows


def _s1179_card_rows(con):
    import order_short as SH                                  # noqa: PLC0415 -- beside this file
    sys_rows = {str(r[0]): r for r in con.execute("SELECT a.id, a.src_day, b.packs - b.came_packs, b.pack_size, a.item FROM order_s778_again a LEFT JOIN order_book_line b "
                                                  "ON b.line_id = CAST(substr(a.ref, instr(a.ref, ':') + 1) AS INTEGER) WHERE a.by=? AND a.done_at IS NULL "
                                                  "AND a.cleared_at IS NULL", (SH.WHO,))}
    out = {}
    for e in OS.entries(con):
        d = e.get("draft")
        if d and str(d.get("ext_ref") or "").strip():
            continue
        k = "line" if e.get("state") == "in_line" else "new"
        rows = []
        for l in e["lines"]:
            ps = int(l.get("pack_size") or 1)
            row = dict(item=l["item"], pack=(l.get("packing") or _pack_of(ps)).rstrip("."), qty=OS.qty_of(l), kind=k,
                       ticked=False, aaya=False, marg=(l.get("src") == "sheet"),
                       tag=(("pichhle order se baaki (%s)" % OS.ddmm(l.get("carry_from"))) if l.get("src") == "carry" else ""))
            a = sys_rows.get(str(l.get("ref") or "")) if l.get("src") == "s778" else None
            if a is not None:
                n = int(round(float(a[2]))) if a[2] is not None else None
                q = OS.qty_of(dict(item=a[4], qty=n, loose=0, strip=(1 if int(a[3] or 1) > 1 else 0), pack_size=int(a[3] or 1))) if n else ""
                row["tag"] = ("%s ko %s kam aaye" % (OS.ddmm(a[1]), q)) if q else ("%s ka order kam aaya" % OS.ddmm(a[1]))
                row["purana"] = True
            rows.append(row)
        if rows:
            out[e["sn"]] = (e["vendor"], rows)
    return out


def _s1163_card_rows(con):                                    # noqa: F811 -- S1179
    try:
        import order_short as SH                              # noqa: PLC0415
        if SH.on(con):
            return _s1179_card_rows(con)
    except Exception as e:                                    # noqa: BLE001
        print("S1179 print rows failed, the rows as before: %r" % (e,), file=__import__("sys").stderr)
    return _s1163_card_rows_before_s1179(con)
# ---- S1179 end --------------------------------------------------------------------------------------------------------------------------


if __name__ == "__main__":
    _main()
