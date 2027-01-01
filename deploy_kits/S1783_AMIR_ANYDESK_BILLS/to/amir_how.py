#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""amir_how.py -- how each Marg report Amir exports is made, step by step, with Marg's own screens (Sanjeevni S830, 1-Jan-2027; D1791).
The steps and the pictures are marg_flows.py's (the owner's settings, S714); here in Devanagari and with the very dates asked of him.
steps(kind, first, last) -> html.  kind: ITEMWISE . BILLWISE . BATCH . SALT . CATEGORY.  first / last: dd-mm-yyyy.  Fixed text only: no database."""
SAVE = ("ऊपर <b>%s</b> दिखे, तब <b>F3</b> दबाइए (Save)। File अपने आप clinic पहुँच जाती है।")
LIST = ("<b>Daily Reports</b> → <b>Inventory Reports</b> → <b>Various Types of Items List</b>", ("s1",))
H = {
    "BATCH": [("<b>Stocks</b> → <b>Batch Stock</b>", ("b1",)),
              ("<b>WHOLE</b> चुनिए → <b>Enter</b>", ("b2",)),
              ("Stock as on में <b>{last}</b> (आज की तारीख) होनी चाहिए। बाकी कुछ नहीं बदलना। <b>Accept</b>", ("b3",)),
              ("<b>Alt + P</b> → <b>A Stock Statement</b> → <b>Enter</b>", ("b4",)),
              ("<b>B Alphabatic</b> → <b>Enter</b>", ("b5",)),
              ("कुछ नहीं बदलना। <b>Enter 3 बार</b>", ("b6",)),
              ("<b>View</b> दबाइए। Print या Excel नहीं।", ("b7",)),
              (SAVE % "WHOLE STORES CLOSING STOCK AS ON {last}", ("b8a", "b8b"))],
    "SALT": [LIST, ("<b>D Salt Wise List</b> → <b>Enter</b>", ("s3",)),
             ("<b>*</b> दबाइए, सब salt पर tick लग जाएगा → <b>Enter</b>", ("s4",)),
             ("कुछ नहीं बदलना। <b>View</b>", ("s5",)),
             (SAVE % "SALT WISE ITEM LIST", ("s6a", "s6b"))],
    "CATEGORY": [(LIST[0], ("c1",)), ("<b>E Category Wise</b> → <b>Enter</b>", ("c2",)),
                 ("चारों category पर tick पहले से लगा है। <b>Enter</b>। Tick न हो तो <b>*</b> दबाइए।", ("c3",)),
                 ("कुछ नहीं बदलना। <b>View</b>", ("c4",)),
                 (SAVE % "CATEGORY WISE ITEM LIST", ("c5a", "c5b"))],
    "BILLWISE": [("<b>Daily Reports</b> → <b>Purchase Report</b> → <b>Bill Wise Summary</b>", ("p1",)),
                 ("Report For में <b>2 Purc-P/R-Brk</b> चुनिए। From <b>{first}</b>, To <b>{last}</b>। फिर <b>View</b>", ("p2",)),
                 ("चारों store पर tick पहले से लगा है। <b>Enter</b>", ("p3",)),
                 (SAVE % "BILL WISE PURCHASE STATEMENT", ("p4a", "p4b"))],
    "ITEMWISE": [("<b>Daily Reports</b> → <b>Purchase Report</b> → <b>Supplier/Item Wise Statement</b>", ("i1",)),
                 ("Report For में <b>2 Purc-P/R-Brk</b> चुनिए। From <b>{first}</b>, To <b>{last}</b>", ("i2",)),
                 ("M.R.P./Rate में <b>Purc. Rate</b> चुनिए (सबसे नीचे), M.R.P. नहीं। फिर <b>View</b>", ("i3b",)),
                 ("चारों store पर tick पहले से लगा है। <b>Enter</b>", ("i4",)),
                 ("<b>Shift</b> और <b>*</b> साथ दबाइए, सब supplier पर tick लग जाएगा → <b>Enter</b>", ("i5",)),
                 (SAVE % "SUPPLIER/ITEM WISE PURCHASE STATEMENT", ("i6a", "i6b"))],
}


def steps(kind, first="", last=""):
    if kind not in H:
        return ""
    li = "".join("<li><p>%s</p>%s</li>" % (t.replace("{first}", first).replace("{last}", last),
                                         "".join("<img loading=lazy alt='Marg की screen' src='/finance/flows/pic/%s.jpg'>" % p for p in P)) for t, P in H[kind])
    dated = any("{" in t for t, _P in H[kind])
    return "%s<ol class=how>%s</ol>" % ("<p class=m>चित्रों में तारीख पुरानी है। तारीख यहाँ लिखी हुई ही रखिए।</p>" if dated else "", li)
