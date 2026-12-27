#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ot_store.py -- S1564_OT_STORE (the Scan App chat, session 745, 23-Dec-2026). Module 2 of the OT system at Dhanwantari Tomar
Hospital: the OT store and the package kits. The owner's 'proceed' 09:54 IST on mock-up v4
(https://claude.ai/artifact/Uu1Wr6Wttx8VjtiUFwd7BJ) and 'proceed with remaining builds' 11:07 IST.

HIS WORDS (23-Dec)
    07:13  the medicines kept in the operation theatre: a list that is maintained -- items added, items used, an initial count and a
           periodical count, the short items flagged, and from where each is normally bought; kept by his assistants, his oversight.
    07:21  the store is shelves: one main store and one rack apart; an emergency injection box for the anaesthetist. The kits are for
           package patients. The list has not been kept since long: a fresh count is needed. Two ways to see it -- by shelf (left,
           middle, right; top, middle, lower) and by category -- so whoever goes knows which shelf and which side to look.
    07:44  the OT kit, the first day and second day kits are kept ready in advance.
    08:07  all kits, the admission kit too, one each kept prepared; the drums are a separate person's module; the iron almirah's two
           lower shelves also hold instruments and implants; 'second day kit'; he can add kits and edit their items.
    08:41  a laptop version of his card, as the procedure room and X-ray pages have.
    09:54  Shavez, he, Awdhesh, Bhati use it ('Bhati: stock only -- he can check the iron almirah when needed').

WHAT THIS FILE IS
    A part of the asset app (asset_register.py), mounted by ONE guarded block at its foot (S1564 block): absent or failing, the app
    runs exactly as before. Its tables are its own (ensure_at_mount, additive, idempotent), seeded once from his Drive sheets:
    OT MEDICIN DTH.xlsx (the maintain list, 85 lines, last counted 26-Jul-2026, suppliers from its first list; the kits sheet; the
    sutures sheet), ALL TYPS WIRE.xlsx (Nov-2025: K-wires, screws, pins), ot emergency injection box.xlsx (19 lines), and ORTHO PACK
    2023.xlsx (offered to him as kit lists he may adopt -- never applied by themselves):
        ots_item      a store line -- name, category, supplier, place (iron almirah / OT almirah / injection box), shelf, how many,
                      minimum, nearest expiry (YYYY-MM), when counted
        ots_move      every change of a count -- in (a paper came), out (used in a case), count (the weekly count), kit (a kit made)
        ots_receipt   the photo of a supplier's paper
        ots_kit       a package kit -- name, how many kept ready, how many ready now, used for
        ots_kit_item  a kit's line -- name, its store line (or none yet), how many
        ots_kit_log   a kit made / given to a case
        ots_tpl       his old sheets' lists, offered as kits
        ots_people    the staff logins he allows (Awdhesh, Bhati; he adds and removes)
    Settings: ots.on (the staff's switch, OFF at install), ots.count_days (7), ots.expiry_days (60).
    The OT medicines for surgical patients (ORTHO PACK, the Ayushman list...) are the parent project's surgical case pack's; this
    module keeps the STORE and the KITS, and only offers his old lists to copy from.

WHO OPENS WHAT
    the owner        everything, always; his page /ot/store/admin (English; laptop and phone)
    a manager        (Shavez) the store and kits while ots.on is on
    a staff login    on his list (Awdhesh, Bhati) the store and kits while ots.on is on
    anyone else      403. Nothing here touches the reception allow-list: this module checks its own door.
No rupee anywhere. No patient number anywhere (a kit given to a case carries only the words staff type).

S1689_OT_STORE_PAGE_V2 (the Scan App chat, session 805, 27-Dec-2026) -- his FINAL 09:35 on mock-up v2
(https://claude.ai/artifact/9MNBBgE8Nf3XvyW12GNjzH), plan S803_OT_STORE_PAGE_V2_PLAN:
    his page /ot/store/admin rebuilt: the tax page's band, six small status cells, the store's contents as the page (by category /
    by place, every group folded on open, filters all / to order / expiry due / not counted / no shelf, a search), a row opens its
    whole history and its edit form; drums, kits, DTH pharmacy, master list, settings, people and the last 40 changes one line each.
    ONE new read-only door: GET /ot/store/admin/item/<id>/history (his login only), the whole ots_move list of a line as JSON.
    The OT almirah takes the iron almirah's three shelves x left / middle / right on his page (stored as the count page stores the
    iron almirah's: 'L-T' ... 'R-L'); every stored form stays readable. The staff's pages, their shelf walk and every other door as before.
S1693_OT_OPENING_STOCK (S805, his 12:37-12:41 27-Dec: 'the numbers counted today are the opening stock; disregard the old numbers'):
    on his page a line's first count in the one-time count (its last re-type within the minute) reads 'opening stock: N' with no plus
    or minus against the old figure, and every row before it is folded under 'before the opening count'. Display only.
"""
import datetime
import functools
import json
import os
import re
import sqlite3
import sys

from flask import abort, flash, g, jsonify, redirect, request, send_file, url_for

VERSION = "S1693"
KIT = "S1564_OT_STORE"
AR = None
MOUNTED = False
TODAY = None                       # a walk may pin the day
PHOTO_MAX = 8 * 1024 * 1024
_IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

# ------------------------------------------------------------------------------------------------- the places
PLACES = [
    ("main", "लोहे वाली अलमारी", "Iron almirah", ["L-T", "M-T", "R-T", "L-M", "M-M", "R-M", "L-L", "M-L", "R-L"]),
    ("rack", "OT वाली अलमारी", "OT almirah", ["T", "M", "L"]),
    ("box", "Injection बॉक्स", "Injection box", ["B"]),
]
_SIDE = {"L": "बायाँ", "M": "बीच", "R": "दायाँ"}
_LEVEL = {"T": "ऊपर", "M": "बीच", "L": "नीचे"}
_SIDE_EN = {"L": "left", "M": "middle", "R": "right"}
_LEVEL_EN = {"T": "top", "M": "middle", "L": "lower"}
CELLS = [(p, c) for p, _n, _e, cs in PLACES for c in cs]       # 13 shelves, in the order the count walks them
# S1689: the OT almirah's three shelves x left / middle / right, set from his page (the staff's shelf walk above is unchanged)
GRID = ["L-T", "M-T", "R-T", "L-M", "M-M", "R-M", "L-L", "M-L", "R-L"]
SHELF_CELLS = CELLS + [("rack", c) for c in GRID if ("rack", c) not in CELLS]
_SNUM = {"T": 1, "M": 2, "L": 3, "S1": 1, "S2": 2, "S3": 3}


def shelf_parts(p, c):
    """(shelf 1/2/3 or None, side 'L'/'M'/'R' or None) of a stored place and cell, in every form the pages have written."""
    c = c or ""
    if p not in ("main", "rack") or not c:
        return None, None
    if "-" in c:
        s, l = c.split("-", 1)
        return _SNUM.get(l), (s if s in _SIDE else None)
    return _SNUM.get(c), None


def shelf_en(p, c):
    """His page's words for a place: 'Iron almirah · shelf 1 · left', 'OT almirah · shelf 2', 'Suture box', 'no shelf yet'."""
    if not p:
        return "no shelf yet"
    if p == "sbox":
        return "Suture box"
    if p == "box":
        return "Injection box"
    if p not in ("main", "rack"):
        return place_name(p, en=True) or p
    n, s = shelf_parts(p, c)
    a = "Iron almirah" if p == "main" else "OT almirah"
    if not n:
        return a
    return "%s · shelf %d%s" % (a, n, (" · " + _SIDE_EN[s]) if s else "")


def place_name(p, en=False):
    for k, n, e, _cs in PLACES:
        if k == p:
            return e if en else n
    return "" if en else ""


def cell_name(p, c, en=False):
    if not p or not c:
        return ""
    if p == "main" and "-" in c:
        s, l = c.split("-", 1)
        return ("%s %s" % (_SIDE_EN.get(s, s), _LEVEL_EN.get(l, l))) if en else ("%s %s" % (_SIDE.get(s, s), _LEVEL.get(l, l)))
    if p == "rack":
        if "-" in c:                                                 # S1689: the OT almirah's 3 x 3 cells, as the iron almirah's
            s, l = c.split("-", 1)
            return ("%s %s" % (_SIDE_EN.get(s, s), _LEVEL_EN.get(l, l))) if en else ("%s %s" % (_SIDE.get(s, s), _LEVEL.get(l, l)))
        return _LEVEL_EN.get(c, c) if en else _LEVEL.get(c, c)
    return ""


def where(p, c, en=False):
    if not p:
        return "location not recorded" if en else "जगह दर्ज नहीं"
    a, b = place_name(p, en), cell_name(p, c, en)
    return ("%s · %s" % (a, b)) if b else a


# ------------------------------------------------------------------------------------------------- the seed (his sheets)
# [name, category, supplier, qty, counted (YYYY-MM-DD), expiry (YYYY-MM), place, shelf]
SEED_ITEMS = [
    ["CRX 1GM", "एंटीबायोटिक इंजेक्शन", "Nandan", 5, "2026-07-26", "2027-12", "", ""],
    ["QBACT 1.5 GM", "एंटीबायोटिक इंजेक्शन", "Nandan", 23, "2026-07-26", "2027-07", "", ""],
    ["QMOL 1000 GM", "दवा और इंजेक्शन", "Nandan", 5, "2026-07-26", "2027-10", "", ""],
    ["THEMICAINE AD 30ML", "दवा और इंजेक्शन", "Agarwal", 1, "2026-07-26", "2026-01", "", ""],
    ["NEUROF 20ML", "दवा और इंजेक्शन", "DTH", 12, "2026-07-26", "2027-06", "", ""],
    ["VINTAZ P 4.5GM", "एंटीबायोटिक इंजेक्शन", "Kirti", 6, "2026-07-26", "2027-06", "", ""],
    ["VIMVECTUM DS 1.5GM", "एंटीबायोटिक इंजेक्शन", "Kirti", 0, "2026-07-26", "2026-09", "", ""],
    ["PREMACORT 1000MG", "दवा और इंजेक्शन", "DTH", 11, "2026-07-26", "2027-12", "", ""],
    ["ZOLE IV 40MG", "दवा और इंजेक्शन", "Nandan", 0, "2026-07-26", "2026-06", "", ""],
    ["ANAWIN 0.5MG", "दवा और इंजेक्शन", "Agarwal", 5, "2026-07-26", "2028-10", "", ""],
    ["MIZOLAM 5MG", "दवा और इंजेक्शन", "DTH", 10, "2026-07-26", "2027-12", "", ""],
    ["MEDZOLE", "दवा और इंजेक्शन", "DTH", 0, "2026-07-26", "2026-02", "", ""],
    ["TARMIN BO MG", "दवा और इंजेक्शन", "DTH", 3, "2026-07-26", "2028-12", "", ""],
    ["NICKCIN 500MG", "एंटीबायोटिक इंजेक्शन", "Nandan", 0, "2026-07-26", "2026-11", "", ""],
    ["MIKKA BEE 500MG", "एंटीबायोटिक इंजेक्शन", "Nandan", 13, "2026-07-26", "2027-08", "", ""],
    ["KITAPILL", "दवा और इंजेक्शन", "Animesh", None, None, "2026-12", "", ""],
    ["MIKAROL 5MG", "दवा और इंजेक्शन", "Nandan", 0, "2026-07-26", "2026-02", "", ""],
    ["DINREST AQUA/lonac INJ", "दवा और इंजेक्शन", "Vinay", 30, "2026-07-26", "2027-07", "", ""],
    ["RANINZ 2ML/patopan", "दवा और इंजेक्शन", "Ravi", 30, "2026-07-26", "2027-07", "", ""],
    ["ANAWIN HAVY INJ", "दवा और इंजेक्शन", "Agarwal", 5, "2026-07-26", "2028-02", "", ""],
    ["BITADINE", "सफ़ाई", "DTH", 0, "2026-07-26", "2027-04", "", ""],
    ["BITADINE SCARVE", "सफ़ाई", "DTH", 2, "2026-07-26", None, "", ""],
    ["SCEPTRE", "दवा और इंजेक्शन", None, 0, "2026-07-26", None, "", ""],
    ["VOMIKIND INJ", "दवा और इंजेक्शन", "DTH", 14, "2026-07-26", "2026-08", "", ""],
    ["AVIL INJ", "दवा और इंजेक्शन", "DTH", 9, "2026-07-26", "2028-07", "", ""],
    ["DYNAPAR INJ", "दवा और इंजेक्शन", "DTH", 0, "2026-07-26", "2026-08", "", ""],
    ["TRAMAZAK INJ", "दवा और इंजेक्शन", "DTH", 0, "2026-07-26", "2026-08", "", ""],
    ["TRAMA ROD INJ", "दवा और इंजेक्शन", "DTH", 0, "2026-07-26", None, "", ""],
    ["PAUSE INJ", "दवा और इंजेक्शन", "DTH", 0, "2026-07-26", None, "", ""],
    ["BUTRUM INJ", "दवा और इंजेक्शन", "DTH", 0, "2026-07-26", "2026-11", "", ""],
    ["N S 1000ML", "IV फ़्लूइड", "Agarwal", 0, "2026-07-26", None, "", ""],
    ["DISTIL WATER", "IV फ़्लूइड", "DTH", None, None, None, "", ""],
    ["DISTIL WATER 5 ML", "IV फ़्लूइड", "DTH", None, None, None, "", ""],
    ["BETADINE 500ML", "सफ़ाई", "Agarwal", 0, "2026-07-26", None, "", ""],
    ["BETADINE SCRUB 500ML", "सफ़ाई", "Agarwal", 2, "2025-09-14", None, "", ""],
    ["STERILIUM", "सफ़ाई", "DTH", 7, "2026-07-26", None, "", ""],
    ["MASK", "दस्ताने, मास्क, कैप", "Agarwal", 0, "2026-07-26", None, "", ""],
    ["EXAMINATION GLOVES", "दस्ताने, मास्क, कैप", "Yuvika", 20, "2025-09-14", None, "", ""],
    ["SURGICAL CAP", "दस्ताने, मास्क, कैप", "Yuvika", None, None, None, "", ""],
    ["NEEDLE 18 NO", "सुई, सिरिंज, कैथ", "Agarwal", 0, "2026-07-26", None, "", ""],
    ["SYRINGE 3ML", "सुई, सिरिंज, कैथ", "Lab", None, None, None, "", ""],
    ["DNS 500 ML", "IV फ़्लूइड", "Agarwal", 5, "2026-07-26", None, "", ""],
    ["N S 500ML", "IV फ़्लूइड", "Agarwal", 7, "2026-07-26", None, "", ""],
    ["SYRINGE 10ML", "सुई, सिरिंज, कैथ", "Lab", 0, "2026-07-26", None, "", ""],
    ["EPIDURAL CATHETAR", "सुई, सिरिंज, कैथ", "Agarwal", 5, "2026-07-26", None, "", ""],
    ["GLOVES OR D 500 ORTHO", "दस्ताने, मास्क, कैप", "Agarwal", None, None, None, "", ""],
    ["EPIDURAL MINI PACK", "सुई, सिरिंज, कैथ", "Agarwal", 3, "2026-07-26", None, "", ""],
    ["STAPLER ETHICON", "ड्रेप, स्टेपलर, OT सामान", "Agarwal", 5, "2026-07-26", "2029-12", "", ""],
    ["GLOVES 7 NO WHITE", "दस्ताने, मास्क, कैप", "Agarwal", None, None, None, "", ""],
    ["SURGICAL MARKER", "ड्रेप, स्टेपलर, OT सामान", None, None, None, None, "", ""],
    ["IV SET", "सुई, सिरिंज, कैथ", "Agarwal", 11, "2025-10-25", None, "", ""],
    ["IO DRAPE LARGE", "ड्रेप, स्टेपलर, OT सामान", "DTH", 0, "2025-10-25", None, "", ""],
    ["NIPRO CATH", "सुई, सिरिंज, कैथ", "Agarwal", 0, "2025-10-25", None, "", ""],
    ["FIXO SET", "सुई, सिरिंज, कैथ", "Agarwal", 16, "2025-10-25", None, "", ""],
    ["VINMERO S", "एंटीबायोटिक इंजेक्शन", None, 3, "2026-07-26", "2027-04", "", ""],
    ["PYROLATE", "दवा और इंजेक्शन", None, 10, "2025-10-25", "2027-05", "", ""],
    ["TROPIN", "दवा और इंजेक्शन", None, 5, "2025-10-25", "2026-04", "", ""],
    ["RL 1000", "IV फ़्लूइड", None, 0, "2026-07-26", None, "", ""],
    ["DNS1000", "IV फ़्लूइड", None, 0, "2026-07-26", None, "", ""],
    ["VINTOB 80", "एंटीबायोटिक इंजेक्शन", None, 0, "2026-07-26", "2027-07", "", ""],
    ["PERINORM", "दवा और इंजेक्शन", None, 2, "2026-07-26", "2027-04", "", ""],
    ["CATH 18", "सुई, सिरिंज, कैथ", None, 5, "2025-10-25", None, "", ""],
    ["CATH 20", "सुई, सिरिंज, कैथ", None, 11, "2025-10-25", None, "", ""],
    ["CATH 22", "सुई, सिरिंज, कैथ", None, 2, "2025-10-25", None, "", ""],
    ["FIBER CAST 4\"", "पट्टी और कास्ट", None, 3, "2025-10-25", None, "", ""],
    ["FIBER CAST 5\"", "पट्टी और कास्ट", None, 1, "2025-10-25", None, "", ""],
    ["FIBER CAST 3\"", "पट्टी और कास्ट", None, 2, "2025-10-25", None, "", ""],
    ["FIBER CAST2\"", "पट्टी और कास्ट", None, 1, "2025-10-25", None, "", ""],
    ["CLONEON INJ", "एंटीबायोटिक इंजेक्शन", None, 3, "2025-10-25", "2026-12", "", ""],
    ["DEPOCEF S", "एंटीबायोटिक इंजेक्शन", None, 15, "2025-10-25", "2027-03", "", ""],
    ["ROMOVAC SET", "ड्रेप, स्टेपलर, OT सामान", None, 7, "2025-10-25", None, "", ""],
    ["PLAIN SHEET LARGE SURGICARE", "ड्रेप, स्टेपलर, OT सामान", None, 14, "2025-10-25", None, "", ""],
    ["GYPSONA 6\"", "पट्टी और कास्ट", None, 31, "2025-10-25", None, "", ""],
    ["GYPSONA 4\"", "पट्टी और कास्ट", None, 4, "2025-10-25", None, "", ""],
    ["GYPSONA 3\"", "पट्टी और कास्ट", None, 1, "2025-10-25", None, "", ""],
    ["PRIME FIXO 6\"", "पट्टी और कास्ट", None, 5, "2025-10-25", None, "", ""],
    ["PRIME FIXO PAD3\"", "पट्टी और कास्ट", None, 2, "2025-10-25", None, "", ""],
    ["CAUTERY ELECTRA", "ड्रेप, स्टेपलर, OT सामान", None, 5, "2026-07-26", None, "", ""],
    ["SPONGE", "ड्रेप, स्टेपलर, OT सामान", None, 15, "2025-10-25", None, "", ""],
    ["VACCUSUCTION ROMSONS", "ड्रेप, स्टेपलर, OT सामान", None, 3, "2026-07-26", None, "", ""],
    ["CLING DROPE", "ड्रेप, स्टेपलर, OT सामान", None, 1, "2025-10-25", None, "", ""],
    ["GLOVES 7.5 NO WHITE", "दस्ताने, मास्क, कैप", None, None, None, None, "", ""],
    ["LOX ADR", "दवा और इंजेक्शन", None, None, None, None, "", ""],
    ["TRANSPORE 2INCH", "पट्टी और कास्ट", None, None, None, None, "", ""],
    ["BANDAGE 6 INCH", "पट्टी और कास्ट", None, None, None, None, "", ""],
    ["Ethibond W4846 (5)", "टाँके", None, 4, "2026-07-26", None, "", ""],
    ["Vicryl 2352 (1)", "टाँके", None, 12, "2026-07-26", None, "", ""],
    ["Ethilon 3338P (1)", "टाँके", None, 7, "2026-07-26", "2029-04", "", ""],
    ["Ethilon 3336 (2)", "टाँके", None, 20, "2026-07-26", None, "", ""],
    ["Ethilon 3328 (3)", "टाँके", None, 1, "2026-07-26", "2029-11", "", ""],
    ["Ethilon 3319 (4)", "टाँके", None, 1, "2026-07-26", "2029-07", "", ""],
    ["Chromic 4246 (0)", "टाँके", None, 2, "2026-07-26", "2025-11", "", ""],
    ["Chromic 4259 (1)", "टाँके", None, 18, "2026-07-26", "2027-12", "", ""],
    ["Chromic 4237 (3)", "टाँके", None, 1, "2026-07-26", "2029-12", "", ""],
    ["Qualgut QNW4242 (0)", "टाँके", None, 2, "2026-07-26", "2026-12", "", ""],
    ["Bonwax W31 (2.5G)", "टाँके", None, 5, "2026-07-26", "2029-12", "", ""],
    ["Prolene NW870 (4)", "टाँके", None, 1, "2026-07-26", "2028-12", "", ""],
    ["Prolene NW843 (1)", "टाँके", None, 1, "2026-07-26", "2026-12", "", ""],
    ["Prolene NW807 (2)", "टाँके", None, 1, "2026-07-26", "2026-12", "", ""],
    ["Catgut Chromic SFN4259 (1)", "टाँके", None, 1, "2026-07-26", "2026-12", "", ""],
    ["Cortical screw 4.5 mm", "इम्प्लांट और K-wire", None, 3, "2025-11-04", None, "main", ""],
    ["Schanz screw 3 mm", "इम्प्लांट और K-wire", None, 3, "2025-11-04", None, "main", ""],
    ["Drill bit 3.2 mm", "इम्प्लांट और K-wire", None, 1, "2025-11-04", None, "main", ""],
    ["Schanz screw 2 mm", "इम्प्लांट और K-wire", None, 4, "2025-11-04", None, "main", ""],
    ["Steinmann pin 4.5 mm", "इम्प्लांट और K-wire", None, 2, "2025-11-04", None, "main", ""],
    ["Locking screw 3.5 mm", "इम्प्लांट और K-wire", None, 6, "2025-11-04", None, "main", ""],
    ["K-wire SS 2.5 mm", "इम्प्लांट और K-wire", None, 15, "2025-11-04", None, "main", ""],
    ["K-wire SS 1.0 mm", "इम्प्लांट और K-wire", None, 38, "2025-11-04", None, "main", ""],
    ["K-wire SS 1.5 mm", "इम्प्लांट और K-wire", None, 12, "2025-11-04", None, "main", ""],
    ["K-wire SS 1.2 mm", "इम्प्लांट और K-wire", None, 6, "2025-11-04", None, "main", ""],
    ["K-wire SS 2.0 mm", "इम्प्लांट और K-wire", None, 14, "2025-11-04", None, "main", ""],
    ["K-wire titanium 1.0 mm", "इम्प्लांट और K-wire", None, 5, "2025-11-04", None, "main", ""],
    ["K-wire titanium 2.5 mm", "इम्प्लांट और K-wire", None, 11, "2025-11-04", None, "main", ""],
    ["K-wire titanium 2.0 mm", "इम्प्लांट और K-wire", None, 2, "2025-11-04", None, "main", ""],
    ["K-wire titanium 3.5 mm", "इम्प्लांट और K-wire", None, 2, "2025-11-04", None, "main", ""],
    ["K-wire titanium 4.0 mm", "इम्प्लांट और K-wire", None, 2, "2025-11-04", None, "main", ""],
    ["K-wire titanium 1.5 mm", "इम्प्लांट और K-wire", None, 2, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 2.0 mm", "इम्प्लांट और K-wire", None, 10, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 1.0 mm", "इम्प्लांट और K-wire", None, 7, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 3.0 mm", "इम्प्लांट और K-wire", None, 6, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 2.5 mm", "इम्प्लांट और K-wire", None, 12, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 4.5 mm", "इम्प्लांट और K-wire", None, 3, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 6.9 mm", "इम्प्लांट और K-wire", None, 2, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 3.5 mm", "इम्प्लांट और K-wire", None, 9, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 3.2 mm", "इम्प्लांट और K-wire", None, 4, "2025-11-04", None, "main", ""],
    ["Steinmann K-wire 2.3 mm", "इम्प्लांट और K-wire", None, 2, "2025-11-04", None, "main", ""],
    ["DHS locking plate", "इम्प्लांट और K-wire", None, None, "2025-11-04", None, "main", ""],
    ["Adrenaline (box)", "Injection बॉक्स", None, 7, "2025-04-13", None, "box", "B"],
    ["Atropine (box)", "Injection बॉक्स", None, 4, "2025-04-13", None, "box", "B"],
    ["Avil (box)", "Injection बॉक्स", None, 0, "2025-04-13", None, "box", "B"],
    ["Butrum (box)", "Injection बॉक्स", None, 0, "2025-04-13", None, "box", "B"],
    ["Cort (box)", "Injection बॉक्स", None, 0, "2025-04-13", None, "box", "B"],
    ["Dexona (box)", "Injection बॉक्स", None, 1, "2025-04-13", None, "box", "B"],
    ["Dynapar (box)", "Injection बॉक्स", None, 5, "2025-04-13", None, "box", "B"],
    ["Glycopyrrolate (box)", "Injection बॉक्स", None, 1, "2025-04-13", None, "box", "B"],
    ["Lasix (box)", "Injection बॉक्स", None, 0, "2025-04-13", None, "box", "B"],
    ["Mezolam (box)", "Injection बॉक्स", None, 2, "2025-04-13", None, "box", "B"],
    ["Nirfol (box)", "Injection बॉक्स", None, 1, "2025-04-13", None, "box", "B"],
    ["Ondem (box)", "Injection बॉक्स", None, 2, "2025-04-13", None, "box", "B"],
    ["Perinorm (box)", "Injection बॉक्स", None, 5, "2025-04-13", None, "box", "B"],
    ["Scoline (box)", "Injection बॉक्स", None, 1, "2025-04-13", None, "box", "B"],
    ["Termin (box)", "Injection बॉक्स", None, 1, "2025-04-13", None, "box", "B"],
    ["Tramadol (box)", "Injection बॉक्स", None, 4, "2025-04-13", None, "box", "B"],
    ["Norad (box)", "Injection बॉक्स", None, None, "2025-04-13", None, "box", "B"],
    ["Dopamine (box)", "Injection बॉक्स", None, None, "2025-04-13", None, "box", "B"],
    ["Soda bicarb (box)", "Injection बॉक्स", None, None, "2025-04-13", None, "box", "B"],
]

# kits: (name, used for, [(line, store line name or None, qty)])
SEED_KITS = [
    ("Admission kit", "Package patient, at admission", [
        ("IV CATH NO.20", "CATH 20", 1), ("IV SET", "IV SET", 1), ("CATH FIX", None, 1), ("NS", None, 1),
        ("CRX 1GM", "CRX 1GM", 1), ("DICLOFENAC 1ML", None, 1), ("ACILOC", None, 1)]),
    ("OT kit", "Package patient, in the OT", [
        ("IV CATH NO.20", "CATH 20", 1), ("IV SET", "IV SET", 1), ("CATH FIX", None, 1), ("NS", None, 1),
        ("QBACT / VINB DS", "QBACT 1.5 GM", 1), ("AMIKACIN 500", None, 1), ("LOX ADR", "LOX ADR", 1), ("ANAWIN VIAL", None, 1),
        ("ANAWIN HEAVY", "ANAWIN HAVY INJ", 1), ("DISPO 10 ML", "SYRINGE 10ML", 2), ("DISPO 5 ML", None, 5),
        ("BETADINE LOTION", "BETADINE 500ML", 1), ("BETADINE SCRUB", "BETADINE SCRUB 500ML", 1)]),
    ("First day kit", "Package patient, the day of surgery (post-op)", [
        ("ACILOC", None, 2), ("DICLOFENAC 1ML", None, 3), ("QBACT", "QBACT 1.5 GM", 2), ("AMIKACIN", None, 2),
        ("SYRINGE 10 ML", "SYRINGE 10ML", 2), ("SYRINGE 3 ML", "SYRINGE 3ML", 5), ("BUTRUM 2", "BUTRUM INJ", 1),
        ("PCM 100 ML", None, 1), ("NS", None, 1)]),
    ("Second day kit", "Package patient, the second day", [
        ("ACILOC", None, 2), ("DICLOFENAC 1ML", None, 3), ("QBACT", "QBACT 1.5 GM", 2), ("AMIKACIN", None, 2),
        ("SYRINGE 10 ML", "SYRINGE 10ML", 2), ("SYRINGE 3 ML", "SYRINGE 3ML", 5)]),
]
SEED_TPL = [
    ["Ortho pack (2023 sheet)", [["NS 1 LTR. PLASTIC", 1], ["DNS 1 LTR.", 1], ["VIGGO 20 NO", 1], ["CANOFIX", 1], ["IV SET", 1], ["INJ. AMIKACIN 500MG", 1], ["TAZAR 4.5 GRAM", 1], ["INJ. BUTRUM 2 MG", 1], ["INJ. MIZOLAM", 1], ["INJ. TRAMAZAC 2 ML", 1], ["DW 5ML", 1], ["INJ. PERISET", 1], ["SYRINGE 10 ML", 1], ["SYRINGE 5 ML", 1], ["TRANSPORE 2\"", 1], ["GLOVES 7 NO.", 1], ["BETADINE SCRUB", 1], ["BETADINE LOTION", 1], ["ETHILON 3336", 1], ["BANDAGE 6 INCH", 1], ["CHROMIC 1 (RB) SN4249", 1], ["CHROMIC 1 0 NO (RB) SN 4246", 1], ["ANAWIN HEAVY", 1], ["LP NEEDLE 26 NO.", 1], ["ANAWIN VIAL", 1], ["LOX ADR VIAL", 1], ["Iodrape Surgiwear 60X45", 1], ["VICRYL VP 2352", 1], ["ROMOVAC - 16 NO", 1], ["G DRESS NO. -20", 1], ["INJ. TERMIN", 1], ["Glycopyrrolate", 1], ["Atropine", 1], ["Primacort 100", 1], ["Avil", 1]]],
    ["Ortho OT drugs (2023 sheet)", [["NS 1 LTR. PLASTIC", 2], ["RL 1 LTR.", 2], ["VIGGO 20 NO", 1], ["CANOFIX", 1], ["IV SET", 1], ["LP NEEDLE 26 NO.", 1], ["BUTRUM 2 MG", 1], ["MIZOLAM", 1], ["PERISET INJ.", 1], ["SYRINGE 10 ML", 5], ["SYRINGE 5 ML", 5], ["DW 5ML", 5], ["GLOVES 7 NO. ORTHO", 10], ["ROMOVAC - 16 NO", 1], ["BETADINE SCRUB", 2], ["BETADINE LOTION", 1], ["AMIKACIN 500MG", 1], ["INJ. VINTAZ P", 1], ["ANAWIN HEAVY", 1], ["LOX 2% ADR", 1], ["ANAWIN VIAL", 1], ["TRANSPORE 2\"", 1], ["STERILIUM 500 ML", 1], ["CHROMIC 1 (RB) SN4249", 2], ["CHROMIC 1 0 NO (RB) SN 4246", 2], ["ETHILON 3336", 3], ["BANDAGE 6 INCH", 6], ["VICRYL VP 2352", 1], ["INJ. DICLOTROY", 1], ["INJ. TRAMAZAC 2 ML", 1], ["PROFOL", 2], ["Termin", 1], ["Mephentine", 1], ["Glycopyrrolate", 5], ["Atropine", 5], ["Primacort 100", 2], ["Avil", 2], ["Iodrape Surgiwear 60X45", 1]]],
    ["Ayushman OT list (2023 sheet)", [["SYRINGE 10 ML", 2], ["SYRINGE 5 ML", 5], ["GLOVES 7 WHITE", 4], ["BETADINE SCRUB", 1], ["BETADINE LOTION", 1], ["BANDAGE 6 INCH", 2], ["INJ. DICLOFENAC 1 ML", 1], ["INJ. TRAMASURE 2 ML", 1], ["NS 1 LTR. PLASTIC", 1], ["VIGGO 20 NO.", 1], ["CANOFIX NO. 20", 1], ["IV SET", 1], ["AMIKACIN 500MG", 1], ["Zonamax ES", 1], ["ANAWIN HEAVY", 1], ["LOX 2% ADR", 1], ["ANAWIN VIAL", 1], ["ETHILON 3336", 1], ["CHROMIC 1 (RB) SN 4249", 1], ["butrum 2", 1], ["distil water", 5], ["VICRYL VP 2352", 1], ["ROMOVAC - 16 NO", 1], ["CHROMIC 1 0 NO (RB) SN 4246", 1], ["SYRINGE 10 ML", 2], ["SYRINGE 5 ML", 5], ["GLOVES 7 WHITE", 4], ["BETADINE SCRUB", 1], ["BETADINE LOTION", 1], ["BANDAGE 6 INCH", 2], ["INJ. DICLOFENAC 1 ML", 1], ["INJ. TRAMASURE 2 ML", 1], ["NS 1 LTR. PLASTIC", 1], ["VIGGO 20 NO.", 1], ["CANOFIX NO. 20", 1], ["IV SET", 1], ["AMIKACIN 500MG", 1], ["Zonamax ES", 1], ["ANAWIN HEAVY", 1], ["LOX 2% ADR", 1], ["ANAWIN VIAL", 1], ["ETHILON 3336", 1], ["CHROMIC 1 (RB) SN 4249", 1], ["butrum 2", 1], ["distil water", 5], ["VICRYL VP 2352", 1], ["ROMOVAC - 16 NO", 1], ["CHROMIC 1 0 NO (RB) SN 4246", 1]]],
    ["TKR (2023 sheet)", [["NS 1 LTR", 1], ["DNS 1 LTR.", 1], ["VIGGO 20 NO", 1], ["CANOFIX", 1], ["RL 1 LTR", 1], ["EPIDURAL KIT 18", 1], ["IO DRAPE LARGE", 1], ["IV SET", 1], ["SYRINGE 10 ML", 5], ["SYRINGE 5 ML", 5], ["NULIFE SUGICAL GLOVES NO. 7", 10], ["AMIKACAN 500 MG", 1], ["TAZOTER 4.5 MG", 1], ["ANAWIN HEAVY", 1], ["ETHILON 3336", 2], ["BANDAGE 6\"", 6], ["ROMOVAC 16", 1], ["SKIN STAPLER", 1], ["DW 5 ML", 5], ["VACCU SUCTION", 1], ["BETADINE LOTION", 1], ["BETADINE SCRUB", 2], ["VICRYL VP 2352", 1], ["TRANSPORE 2\"", 1], ["INJ. DYNAPAR", 1], ["INJ. TRAMAZAC", 1], ["BUTRUM 2", 1], ["MEZOLAM", 1]]],
    ["THR (2023 sheet)", [["NS 1 LTR. PLASTIC", 1], ["DNS 1 LTR.", 1], ["VIGGO 20 NO", 1], ["CANOFIX", 1], ["IV SET", 1], ["LP NEEDLE 26 NO.", 1], ["INJ. ACROVIN 500MG", 1], ["INJ. VINTAZ P", 1], ["INJ. BUTRUM 2 MG", 1], ["INJ. MIZOLAM", 1], ["INJ. DICLOTROY", 1], ["INJ. TRAMAZAC 2 ML", 1], ["DW 5ML", 1], ["INJ. PERISET .", 1], ["INJ. CLONION", 1], ["INJ. ANAWIN HEAVY", 1], ["SYRINGE 10 ML", 1], ["SYRINGE 5 ML", 1], ["TRANSPORE 2\"", 1], ["GLOVES 7 NO. ORTHO", 1], ["BETADINE SCRUB", 1], ["BETADINE LOTION", 1], ["ETHILON 3336", 1], ["BANDAGE 6 INCH", 1], ["ROMOVAC - 16 NO", 1], ["STERILIUM 500 ML", 1], ["CHROMIC 1 (RB) SN4249", 1], ["CHROMIC 1 0 NO (RB) SN 4246", 1], ["VICRYL VP 2352", 1], ["INJ. PAUSE", 1], ["INJ. SUPACEF 750 MG", 1], ["NS 100 ML", 1], ["ANAWIN .5", 1], ["50 ML SYRINGE", 1], ["INJ. ROPICAINE (THEMIS)", 1], ["HYDROGEN PEROXIDE", 1]]],
    ["Spinal list (OT MEDICIN DTH)", [["NS 1 LTR. PLASTIC", 2], ["RL 1 LTR", 2], ["VIGGO 20 NO.", 1], ["CANOFIX", 1], ["IV SET", 1], ["LP NEEDLE 26 NO.", 1], ["BUTRUM 2 MG", 2], ["MIZOLAM", 1], ["GLOVES 7 NO. WHITE", 8], ["BETADINE SCRUB", 1], ["BETADINE LOTION", 1], ["ANAWIN HEAVY", 1], ["CHROMIC 1 (RB)SN4249", 1], ["ETHILON NO.1 CUTTING NEEDLE", 2], ["BANDAGE 6 INCH", 6], ["INJ DICLOTROY", 1], ["INJ TRAMAZAC 2ML", 2], ["VICRYL VP 2352", 1], ["LOX ADR", 1], ["ANAVIN VAIL", 1]]],
]
SEED_PEOPLE = [("awdhesh", "Awdhesh"), ("bhati", "Bhati")]   # his word 09:54; Shavez opens it as a manager


# ------------------------------------------------------------------------------------------------- the tables
DDL = """
CREATE TABLE IF NOT EXISTS ots_item(id INTEGER PRIMARY KEY, name TEXT NOT NULL, cat TEXT, supplier TEXT, place TEXT, cell TEXT,
    qty INTEGER, minq INTEGER, expiry TEXT, counted_at TEXT, sort INTEGER DEFAULT 0, active INTEGER DEFAULT 1,
    updated_at TEXT, updated_by TEXT);
CREATE TABLE IF NOT EXISTS ots_move(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, at TEXT NOT NULL, who TEXT, kind TEXT NOT NULL,
    delta INTEGER, qty_after INTEGER, ref TEXT);
CREATE TABLE IF NOT EXISTS ots_receipt(id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, photo TEXT, note TEXT, lines_n INTEGER);
CREATE TABLE IF NOT EXISTS ots_kit(id INTEGER PRIMARY KEY, name TEXT NOT NULL, keep INTEGER DEFAULT 1, ready INTEGER DEFAULT 0,
    used_for TEXT, sort INTEGER DEFAULT 0, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS ots_kit_item(id INTEGER PRIMARY KEY, kit_id INTEGER NOT NULL, name TEXT NOT NULL, item_id INTEGER,
    qty INTEGER DEFAULT 1, sort INTEGER DEFAULT 0, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS ots_kit_log(id INTEGER PRIMARY KEY, kit_id INTEGER NOT NULL, at TEXT NOT NULL, who TEXT, act TEXT NOT NULL,
    note TEXT);
CREATE TABLE IF NOT EXISTS ots_tpl(id INTEGER PRIMARY KEY, name TEXT NOT NULL, lines TEXT, used INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS ots_people(username TEXT PRIMARY KEY, display TEXT, active INTEGER DEFAULT 1, added_at TEXT, added_by TEXT);
CREATE INDEX IF NOT EXISTS ots_item_place ON ots_item(place, cell);
CREATE INDEX IF NOT EXISTS ots_move_item ON ots_move(item_id, at);
CREATE INDEX IF NOT EXISTS ots_kit_item_kit ON ots_kit_item(kit_id, sort);
"""


def ensure(db):
    db.executescript(DDL)
    if db.execute("SELECT COUNT(*) FROM ots_item").fetchone()[0] == 0:
        now = _now()
        ids = {}
        for i, (nm, cat, sup, q, when, ex, place, cell) in enumerate(SEED_ITEMS):
            cur = db.execute("INSERT INTO ots_item(name, cat, supplier, place, cell, qty, minq, expiry, counted_at, sort, "
                             "updated_at, updated_by) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                             (nm, cat, sup, place or None, cell or None, q, 1 if place == "box" else None, ex,
                              when if q is not None else None, i + 1, now, KIT))
            ids.setdefault(nm, cur.lastrowid)
        for ki, (kn, uf, lines) in enumerate(SEED_KITS):
            cur = db.execute("INSERT INTO ots_kit(name, keep, ready, used_for, sort) VALUES(?,?,?,?,?)", (kn, 1, 1, uf, ki + 1))
            for li, (ln, sn, q) in enumerate(lines):
                db.execute("INSERT INTO ots_kit_item(kit_id, name, item_id, qty, sort) VALUES(?,?,?,?,?)",
                           (cur.lastrowid, ln, ids.get(sn) if sn else None, q, li + 1))
        for tn, lines in SEED_TPL:
            db.execute("INSERT INTO ots_tpl(name, lines) VALUES(?,?)", (tn, json.dumps(lines, ensure_ascii=False)))
        for u, d in SEED_PEOPLE:
            db.execute("INSERT OR IGNORE INTO ots_people(username, display, added_at, added_by) VALUES(?,?,?,?)", (u, d, now, KIT))
    db.commit()


def ensure_at_mount(path):
    con = sqlite3.connect(path, timeout=30)
    try:
        ensure(con)
    finally:
        con.close()


# ------------------------------------------------------------------------------------------------- small helpers
def _now():
    try:
        return AR._now_ist()
    except Exception:                                                # noqa: BLE001
        return datetime.datetime.now(_IST).strftime("%Y-%m-%d %H:%M:%S")


def _today():
    return TODAY or datetime.datetime.now(_IST).date()


def _setting(db, key, default=None):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if (r and r[0] is not None) else default
    except sqlite3.Error:
        return default


def _set(db, key, value):
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (key, str(value)))


def staff_on(db):
    return str(_setting(db, "ots.on", "off")).strip().lower() in ("on", "1", "yes", "true")


def _int_setting(db, key, default, lo, hi):
    try:
        n = int(_setting(db, key, str(default)))
        return n if lo <= n <= hi else default
    except (TypeError, ValueError):
        return default


def count_days(db):
    return _int_setting(db, "ots.count_days", 7, 1, 365)


def expiry_days(db):
    return _int_setting(db, "ots.expiry_days", 60, 1, 730)


def _who():
    try:
        return g.user["display_name"] or g.user["username"]
    except Exception:                                                # noqa: BLE001
        return ""


def _role():
    try:
        return g.user["role"] or ""
    except Exception:                                                # noqa: BLE001
        return ""


def _int(v, lo, hi, default=None):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def _month(v):
    """'2027-03' from '2027-03', '03/27', '3-2027', '2027-03-01'; None when it is not a month."""
    s = str(v or "").strip()
    if not s:
        return None
    m = re.match(r"^(\d{4})-(\d{1,2})", s)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
    else:
        m = re.match(r"^(\d{1,2})\s*[/\-.]\s*(\d{2}|\d{4})$", s)
        if not m:
            return None
        mo, y = int(m.group(1)), int(m.group(2))
        y = y + 2000 if y < 100 else y
    if not (1 <= mo <= 12 and 2000 <= y <= 2100):
        return None
    return "%04d-%02d" % (y, mo)


def _month_end(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
    return nxt - datetime.timedelta(days=1)


def exp_state(ym, warn_days):
    """'' / 'soon' / 'expired' for an expiry month."""
    if not ym:
        return ""
    try:
        end = _month_end(ym)
    except (ValueError, TypeError):
        return ""
    t = _today()
    if end < t:
        return "expired"
    if end <= t + datetime.timedelta(days=warn_days):
        return "soon"
    return ""


def _mon_label(ym):
    if not ym:
        return ""
    try:
        return datetime.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%b-%y")
    except ValueError:
        return ym


# ------------------------------------------------------------------------------------------------- the door
def people(db, active_only=True):
    q = "SELECT username, display, active, added_at, added_by FROM ots_people" + (" WHERE active=1" if active_only else "")
    return [dict(zip(("username", "display", "active", "added_at", "added_by"), r)) for r in db.execute(q + " ORDER BY display")]


def _listed(db, user):
    uname = (user["username"] or "").strip().lower()
    return bool(uname) and db.execute("SELECT 1 FROM ots_people WHERE username=? AND active=1", (uname,)).fetchone() is not None


def may_open(db, user):
    """The module's own door: the owner always; a manager or a listed staff login while the staff's switch is on."""
    if not user:
        return False
    if user["role"] == "owner":
        return True
    if not staff_on(db):
        return False
    return user["role"] == "manager" or _listed(db, user)


def _gate(owner_only=False):
    def deco(f):
        @functools.wraps(f)
        def w(*a, **k):
            u = AR.current_user()
            if not u:
                return redirect(url_for("login", next=request.path))
            g.user = u
            db = AR.get_db()
            if owner_only and u["role"] != "owner":
                abort(403)
            if not may_open(db, u):
                if u["role"] == "manager" or _listed(db, u):
                    return AR.page(OFF_TPL, flow=AR._flow("OT स्टोर"))
                abort(403)
            return f(*a, **k)
        return w
    return deco


# ------------------------------------------------------------------------------------------------- reading
_COLS = ("id", "name", "cat", "supplier", "place", "cell", "qty", "minq", "expiry", "counted_at", "sort")


def all_items(db):
    warn = expiry_days(db)
    out = []
    for r in db.execute("SELECT %s FROM ots_item WHERE active=1 ORDER BY sort, id" % ", ".join(_COLS)):
        it = dict(zip(_COLS, r))
        q, mn = it["qty"], it["minq"]
        it["exp"] = exp_state(it["expiry"], warn)
        it["exp_l"] = _mon_label(it["expiry"])
        it["where"] = where(it["place"], it["cell"])
        it["where_en"] = where(it["place"], it["cell"], en=True)
        if it["exp"] == "expired":
            st = "expired"
        elif q == 0:
            st = "out"
        elif q is None:
            st = "uncounted"
        elif mn and q < mn:
            st = "low"
        elif it["exp"] == "soon":
            st = "soon"
        else:
            st = "ok"
        it["st"] = st
        out.append(it)
    return out


ST_HI = {"expired": "एक्सपायर", "out": "ख़त्म", "uncounted": "गिनती नहीं", "low": "कम", "soon": "एक्सपायरी पास", "ok": "ठीक"}
ST_EN = {"expired": "expired", "out": "out", "uncounted": "not counted", "low": "below minimum", "soon": "expires soon", "ok": "ok"}


def kits(db):
    out = []
    for kid, name, keep, ready, uf in db.execute(
            "SELECT id, name, keep, ready, used_for FROM ots_kit WHERE active=1 ORDER BY sort, id").fetchall():
        lines = [dict(zip(("id", "name", "item_id", "qty", "sort", "sname", "place", "cell", "have"), r)) for r in db.execute(
            "SELECT k.id, k.name, k.item_id, k.qty, k.sort, i.name, i.place, i.cell, i.qty FROM ots_kit_item k "
            "LEFT JOIN ots_item i ON i.id=k.item_id AND i.active=1 WHERE k.kit_id=? AND k.active=1 ORDER BY k.sort, k.id", (kid,))]
        for ln in lines:
            ln["where"] = where(ln["place"], ln["cell"]) if ln["sname"] else "स्टोर लिस्ट में नहीं जुड़ा"
            ln["where_en"] = where(ln["place"], ln["cell"], en=True) if ln["sname"] else "not linked to a store line"
        last = db.execute("SELECT act, at, who, note FROM ots_kit_log WHERE kit_id=? ORDER BY at DESC, id DESC LIMIT 1", (kid,)).fetchone()
        out.append({"id": kid, "name": name, "keep": keep or 0, "ready": ready or 0, "used_for": uf or "", "lines": lines,
                    "n": len(lines), "todo": max(0, (keep or 0) - (ready or 0)),
                    "last": dict(zip(("act", "at", "who", "note"), last)) if last else None})
    return out


def count_status(db, its=None):
    its = its if its is not None else all_items(db)
    days = count_days(db)
    dates = [it["counted_at"][:10] for it in its if it["counted_at"]]
    never = sum(1 for it in its if not it["counted_at"])
    oldest = min(dates) if dates else None
    age = None
    if oldest:
        try:
            age = (_today() - datetime.date.fromisoformat(oldest)).days
        except ValueError:
            age = None
    return {"oldest": oldest, "age": age, "never": never, "days": days,
            "due": bool(never) or age is None or age > days, "unplaced": sum(1 for it in its if not it["place"])}


def summary(db):
    its = all_items(db)
    ks = kits(db)
    cs = count_status(db, its)
    box = [it for it in its if it["place"] == "box"]
    return {"ok": True, "kit": KIT, "items": len(its), "out": sum(1 for it in its if it["st"] == "out"),
            "below_min": sum(1 for it in its if it["st"] == "low"),
            "expired": sum(1 for it in its if it["exp"] == "expired"), "expiring": sum(1 for it in its if it["exp"] == "soon"),
            "box_nil": sum(1 for it in box if (it["qty"] or 0) == 0), "box": len(box),
            "count_due": cs["due"], "last_full_count": cs["oldest"], "never_counted": cs["never"], "unplaced": cs["unplaced"],
            "kits_to_make": [k["name"] for k in ks if k["todo"]], "staff_on": staff_on(db)}


def to_order(its):
    """By supplier: out, below the minimum, or expired."""
    groups = {}
    for it in its:
        if it["st"] in ("out", "low", "expired"):
            groups.setdefault(it["supplier"] or "", []).append(it)
    return sorted(groups.items(), key=lambda kv: (kv[0] == "", kv[0]))


# ------------------------------------------------------------------------------------------------- writing
def _move(db, iid, kind, new_qty, old_qty, who, ref=None):
    db.execute("INSERT INTO ots_move(item_id, at, who, kind, delta, qty_after, ref) VALUES(?,?,?,?,?,?,?)",
               (iid, _now(), who, kind, (new_qty or 0) - (old_qty or 0), new_qty, ref))


def _item(db, iid):
    return db.execute("SELECT id, qty, expiry, place, cell FROM ots_item WHERE id=? AND active=1", (iid,)).fetchone()


def _new_item(db, name, who, place=None, cell=None):
    name = re.sub(r"\s+", " ", (name or "")).strip()[:120]
    if not name:
        raise ValueError("नाम लिखें")
    r = db.execute("SELECT id FROM ots_item WHERE active=1 AND lower(name)=lower(?)", (name,)).fetchone()
    if r:
        return r[0]
    mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM ots_item").fetchone()[0]
    return db.execute("INSERT INTO ots_item(name, cat, place, cell, sort, updated_at, updated_by) VALUES(?,?,?,?,?,?,?)",
                      (name, "नया (डॉ. साहब देखेंगे)", place, cell, mx + 1, _now(), who)).lastrowid


def save_count(db, place, cell, lines, who):
    """One shelf counted: every line set to the number seen, its nearest expiry, and its place recorded on this shelf."""
    if (place, cell) not in CELLS:
        raise ValueError("यह शेल्फ नहीं है")
    if not isinstance(lines, list):
        raise ValueError("गिनती नहीं मिली")
    now = _now()
    n = 0
    for ln in lines:
        if not isinstance(ln, dict):
            continue
        q = _int(ln.get("q"), 0, 99999)
        if q is None:
            continue
        iid = _int(ln.get("id"), 1, 10 ** 9)
        if not iid:
            iid = _new_item(db, ln.get("name"), who, place, cell)
        r = _item(db, iid)
        if not r:
            continue
        ex = _month(ln.get("exp")) if ln.get("exp") not in (None, "") else (r[2] if q else None)
        if ln.get("exp") not in (None, "") and ex is None:
            raise ValueError("एक्सपायरी ऐसे लिखें: 03/27")
        db.execute("UPDATE ots_item SET qty=?, expiry=?, place=?, cell=?, counted_at=?, updated_at=?, updated_by=? WHERE id=?",
                   (q, ex, place, cell, now, now, who, iid))
        _move(db, iid, "count", q, r[1], who, "%s %s" % (place, cell))
        n += 1
    for iid in [x for x in (_int(y, 1, 10 ** 9) for y in lines_gone(lines)) if x]:
        db.execute("UPDATE ots_item SET place=NULL, cell=NULL, updated_at=?, updated_by=? WHERE id=? AND place=? AND cell=?",
                   (now, who, iid, place, cell))
    return n


def lines_gone(lines):
    return [ln.get("id") for ln in lines if isinstance(ln, dict) and ln.get("gone")]


def save_in(db, lines, who, photo=None, note=None):
    """A supplier's paper: each line's count goes up; the nearer expiry is kept while old stock remains."""
    if not isinstance(lines, list) or not lines:
        raise ValueError("कम से कम एक चीज़ लिखें")
    rid = db.execute("INSERT INTO ots_receipt(at, who, photo, note, lines_n) VALUES(?,?,?,?,?)",
                     (_now(), who, photo, (note or "")[:200], 0)).lastrowid
    n = 0
    for ln in lines:
        q = _int(ln.get("q"), 1, 99999)
        if not q:
            continue
        iid = _int(ln.get("id"), 1, 10 ** 9) or _new_item(db, ln.get("name"), who)
        r = _item(db, iid)
        if not r:
            continue
        ex_new = _month(ln.get("exp"))
        if ln.get("exp") not in (None, "") and ex_new is None:
            raise ValueError("एक्सपायरी ऐसे लिखें: 03/27")
        old_q, old_ex = r[1], r[2]
        ex = old_ex
        if ex_new and ((old_q or 0) <= 0 or not old_ex or ex_new < old_ex):
            ex = ex_new
        new_q = (old_q or 0) + q
        db.execute("UPDATE ots_item SET qty=?, expiry=?, updated_at=?, updated_by=? WHERE id=?", (new_q, ex, _now(), who, iid))
        _move(db, iid, "in", new_q, old_q, who, "paper %d" % rid)
        n += 1
    if not n:
        raise ValueError("कम से कम एक चीज़ लिखें")
    db.execute("UPDATE ots_receipt SET lines_n=? WHERE id=?", (n, rid))
    return rid, n


def save_out(db, lines, who, note=None):
    """Used in a case: each line's count goes down (never below nothing)."""
    if not isinstance(lines, list) or not lines:
        raise ValueError("कम से कम एक चीज़ लिखें")
    n = 0
    for ln in lines:
        q = _int(ln.get("q"), 1, 99999)
        iid = _int(ln.get("id"), 1, 10 ** 9)
        r = _item(db, iid) if iid else None
        if not q or not r:
            continue
        new_q = max(0, (r[1] or 0) - q)
        db.execute("UPDATE ots_item SET qty=?, updated_at=?, updated_by=? WHERE id=?", (new_q, _now(), who, iid))
        _move(db, iid, "out", new_q, r[1], who, (note or "")[:120] or None)
        n += 1
    if not n:
        raise ValueError("कम से कम एक चीज़ लिखें")
    return n


def make_kit(db, kid, who):
    """A kit made: one more ready, and every linked line taken off the store count."""
    k = db.execute("SELECT id, ready FROM ots_kit WHERE id=? AND active=1", (kid,)).fetchone()
    if not k:
        raise ValueError("kit नहीं मिली")
    for iid, q in db.execute("SELECT item_id, qty FROM ots_kit_item WHERE kit_id=? AND active=1 AND item_id IS NOT NULL",
                             (kid,)).fetchall():
        r = _item(db, iid)
        if r:
            new_q = max(0, (r[1] or 0) - (q or 0))
            db.execute("UPDATE ots_item SET qty=?, updated_at=?, updated_by=? WHERE id=?", (new_q, _now(), who, iid))
            _move(db, iid, "kit", new_q, r[1], who, "kit %d" % kid)
    db.execute("UPDATE ots_kit SET ready=COALESCE(ready,0)+1 WHERE id=?", (kid,))
    db.execute("INSERT INTO ots_kit_log(kit_id, at, who, act) VALUES(?,?,?,?)", (kid, _now(), who, "made"))


def give_kit(db, kid, who, note):
    k = db.execute("SELECT id, ready FROM ots_kit WHERE id=? AND active=1", (kid,)).fetchone()
    if not k:
        raise ValueError("kit नहीं मिली")
    if (k[1] or 0) <= 0:
        raise ValueError("यह kit तैयार नहीं है — पहले बनाएँ")
    db.execute("UPDATE ots_kit SET ready=ready-1 WHERE id=?", (kid,))
    db.execute("INSERT INTO ots_kit_log(kit_id, at, who, act, note) VALUES(?,?,?,?,?)", (kid, _now(), who, "given", (note or "")[:80]))


def _photo_dir():
    d = os.path.join(AR.UPLOAD_DIR, "ots")
    os.makedirs(d, exist_ok=True)
    return d


def _kind(head):
    if head[:3] == b"\xff\xd8\xff":
        return ".jpg", "image/jpeg"
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png", "image/png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp", "image/webp"
    if head[:5] == b"%PDF-":
        return ".pdf", "application/pdf"
    return None, None


def keep_photo(data):
    if not data:
        return None
    if len(data) > PHOTO_MAX:
        raise ValueError("फ़ोटो बहुत बड़ी है")
    ext, _mt = _kind(data[:16])
    if not ext:
        raise ValueError("यह फ़ोटो नहीं है")
    name = "paper_%s_%s%s" % (datetime.datetime.now(_IST).strftime("%Y%m%d%H%M%S"), os.urandom(3).hex(), ext)
    with open(os.path.join(_photo_dir(), name), "wb") as fh:
        fh.write(data)
    return name


# ------------------------------------------------------------------------------------------------- the pages' words and looks
CSS = """<style>
.os{font-family:'Noto Sans Devanagari',system-ui,sans-serif;max-width:560px;margin:0 auto;color:#1C1B19}
.os .row{display:flex;align-items:center;gap:8px}.os .card{background:#fff;border-radius:12px;padding:10px 12px;margin:8px 0}
.os .chip{font-size:13px;font-weight:700;padding:3px 10px;border-radius:999px;white-space:nowrap}
.os .ok{background:#E3F2EA;color:#17603C}.os .bad{background:#FDECEA;color:#8A1C12}.os .warn{background:#FFF1E0;color:#7A3A06}
.os .alert{background:#FDECEA;color:#8A1C12;border-radius:10px;padding:8px 12px;font-weight:600;margin:6px 0}
.os .note{background:#FFF1E0;color:#7A3A06;border-radius:10px;padding:8px 12px;font-weight:600;margin:6px 0}
.os .tick{width:36px;height:36px;border-radius:8px;border:2px solid #1D4E89;background:#fff;color:#1C1B19;font-weight:700;font-size:18px;flex-shrink:0}
.os .tick.on{background:#1D4E89;color:#fff}.os .big{display:block;width:100%;border:0;border-radius:14px;font-size:19px;font-weight:700;padding:13px;min-height:54px;text-align:center;text-decoration:none}
.os .go{background:#1F7A4D;color:#fff}.os .blue{background:#1D4E89;color:#fff}.os .sm{font-size:13px;color:#4A4843}
.os .tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.os .tiles a{display:block;background:#fff;border-radius:12px;padding:12px;text-decoration:none;color:#1C1B19;min-height:56px}
.os .tiles b{display:block;font-size:17px}.os button{font-family:inherit;cursor:pointer}.os a{color:#1D4E89}
.os .seg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.os .seg a{display:block;text-align:center;border:1px solid #1F7A4D;border-radius:8px;padding:8px;font-weight:700;text-decoration:none;color:#17603C}
.os .seg a.on{background:#1F7A4D;color:#fff}.os .ptabs{display:flex;gap:6px;overflow-x:auto;margin:6px 0}.os .ptabs a{white-space:nowrap;border:1px solid #1D4E89;border-radius:999px;padding:6px 12px;text-decoration:none;font-weight:600}
.os .ptabs a.on{background:#1D4E89;color:#fff}.os .grid{display:grid;gap:6px}.os .grid a{display:block;background:#fff;border-radius:10px;padding:8px;text-decoration:none;color:#1C1B19;min-height:44px;border:2px solid transparent}
.os .grid a.on{border-color:#1D4E89}.os .it{display:flex;align-items:center;gap:8px;background:#fff;border-radius:10px;padding:8px 10px;margin:5px 0}
.os input[type=text],.os input[type=search],.os input[type=number]{font-family:inherit;font-size:16px;padding:8px;border:1px solid #CFC8BA;border-radius:8px}
.os .step{display:flex;align-items:center;gap:6px}.os .step b{min-width:38px;text-align:center;font-size:22px}
</style>"""

OFF_TPL = CSS + """<div class=os><div class=card><b>OT स्टोर</b><p class=sm>यह screen अभी बंद है — Sir चालू करेंगे।</p></div></div>"""

HOME_TPL = CSS + """<div class=os>
<div class=row style="justify-content:space-between"><b style="font-size:17px">OT का काम · DTH OT</b><span class=sm>{{today}}</span></div>
{% for a in alerts %}<div class=alert>{{a}}</div>{% endfor %}{% for a in notes %}<div class=note>{{a}}</div>{% endfor %}
<div class=tiles>
<a href="{{url_for('ots_find')}}"><b>Item ढूँढें</b><span class=sm>शेल्फ · रैक · इन्जेक्शन box</span></a>
<a href="{{url_for('ots_count')}}"><b>स्टोर गिनती</b><span class=sm>हफ़्ते में एक बार</span></a>
<a href="{{url_for('ots_in')}}"><b>सामान आया</b><span class=sm>पर्ची की फ़ोटो + गिनती</span></a>
<a href="{{url_for('ots_use')}}"><b>सामान लगा</b><span class=sm>केस में जो इस्तेमाल हुआ</span></a></div>
<a class=card style="display:block;text-decoration:none;color:inherit" href="{{url_for('ots_kits')}}"><b>Kit — हर एक, एक तैयार →</b>
{% for k in kits %}<div class=row style="justify-content:space-between;margin-top:6px"><span>{{k.name}}</span>{% if k.todo %}<span class="chip bad">बनानी है</span>{% else %}<span class="chip ok">तैयार</span>{% endif %}</div>{% endfor %}</a>
{% if owner %}<p class=sm><a href="{{url_for('ots_admin')}}">Your OT page →</a></p>{% endif %}
</div>"""

FIND_TPL = CSS + """<div class=os>
<input type=search id=q placeholder="Item ढूँढें — नाम लिखें" style="width:100%;box-sizing:border-box;margin:4px 0">
<div class=seg><a href="{{url_for('ots_find', view='shelf', place=place)}}" class="{{'on' if view=='shelf'}}">शेल्फ</a>
<a href="{{url_for('ots_find', view='cat')}}" class="{{'on' if view=='cat'}}">कैटेगरी</a></div>
<div id=hits></div>
<div id=browse>
{% if view=='shelf' %}
<div class=ptabs>{% for p in places %}<a href="{{url_for('ots_find', view='shelf', place=p.k)}}" class="{{'on' if p.k==place}}">{{p.n}}</a>{% endfor %}
<a href="{{url_for('ots_find', view='shelf', place='none')}}" class="{{'on' if place=='none'}}">जगह दर्ज नहीं ({{unplaced}})</a></div>
{% if cells %}<div class=grid style="grid-template-columns:repeat({{3 if place=='main' else 1}},minmax(0,1fr))">
{% if place=='main' %}<div class=sm style="text-align:center">बायाँ</div><div class=sm style="text-align:center">बीच</div><div class=sm style="text-align:center">दायाँ</div>{% endif %}
{% for c in cells %}<a href="{{url_for('ots_find', view='shelf', place=place, cell=c.c)}}" class="{{'on' if c.c==cell}}"><b>{{c.label}}</b><div class=sm>{{c.n}} चीज़ें{% if c.alert %} · <span style="color:#8A1C12;font-weight:700">{{c.alert}}</span>{% endif %}</div></a>{% endfor %}</div>{% endif %}
<div class=sm style="margin-top:8px"><b>{{title}}</b></div>
{% for it in rows %}<div class=it><span style="flex:1;font-weight:600">{{it.name}}</span><b>{{it.qty if it.qty is not none else '?'}}</b><span class="chip {{st_cls[it.st]}}">{{st_hi[it.st]}}{% if it.exp_l and it.exp %} {{it.exp_l}}{% endif %}</span></div>{% else %}<p class=sm>यहाँ कुछ दर्ज नहीं। पहली गिनती में जगह दर्ज होगी।</p>{% endfor %}
{% else %}
{% for gname, rows in groups %}<details class=card {{'open' if loop.first}}><summary style="font-weight:700">{{gname}} <span class=sm>({{rows|length}})</span></summary>
{% for it in rows %}<div class=it><span style="flex:1"><b>{{it.name}}</b><div class=sm>{{it.where}}</div></span><b>{{it.qty if it.qty is not none else '?'}}</b><span class="chip {{st_cls[it.st]}}">{{st_hi[it.st]}}</span></div>{% endfor %}</details>{% endfor %}
{% endif %}</div></div>
<script id=osdata type="application/json">{{data|safe}}</script>
<script>(function(){var A=JSON.parse(document.getElementById('osdata').textContent),q=document.getElementById('q'),h=document.getElementById('hits'),b=document.getElementById('browse');
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
q.addEventListener('input',function(){var t=q.value.trim().toLowerCase();if(!t){h.innerHTML='';b.hidden=false;return;}b.hidden=true;
 var r=A.filter(function(x){return x.n.toLowerCase().indexOf(t)>=0;}).slice(0,40);
 h.innerHTML=r.length?r.map(function(x){return '<div class=it><span style="flex:1"><b>'+esc(x.n)+'</b><div class=sm>'+esc(x.w)+'</div></span><b>'+(x.q==null?'?':x.q)+'</b></div>';}).join(''):'<p class=sm>नहीं मिला</p>';});})();</script>"""

COUNT_TPL = CSS + """<div class=os>
<div class=row style="justify-content:space-between"><b>{{label}}</b><span class=sm>{{pos}} / {{total}}</span></div>
<p class=sm>गिनें, सबसे पास की expiry लिखें (जैसे 03/27)। पहली गिनती में जगह भी दर्ज होगी।</p>
<div id=lines></div>
<div class=card><b>+ यहाँ कोई और चीज़ भी रखी है</b>
<input type=search id=addq placeholder="नाम लिखें" style="width:100%;box-sizing:border-box;margin-top:6px"><div id=addhits></div>
<details id=lz style="margin-top:6px"><summary class=sm>शेल्फ दर्ज नहीं — <span id=lzn></span> चीज़ें (जो यहाँ है, + दबाएँ)</summary><div id=lzl></div></details></div>
<button type=button class="big go" id=save>यह शेल्फ हो गई — अगली →</button><div class=sm id=msg></div>
</div>
<script id=osdata type="application/json">{{data|safe}}</script>
<script>(function(){var D=JSON.parse(document.getElementById('osdata').textContent),L=D.rows,box=document.getElementById('lines');
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
L.forEach(function(r){r.q=(r.last==null?0:r.last);r.exp=r.exp||'';});
function draw(){box.innerHTML=L.map(function(r,i){if(r.gone)return '<div class=it style="opacity:.6"><span style="flex:1">'+esc(r.n)+' — यहाँ नहीं</span><a href="#" data-undo="'+i+'">वापस</a></div>';
 return '<div class=card><div class=row style="justify-content:space-between"><b style="font-size:17px">'+esc(r.n)+'</b><a href="#" data-gone="'+i+'" class=sm>यहाँ नहीं</a></div>'+
 '<div class=sm>पिछली बार '+(r.last==null?'—':r.last)+'</div><div class=row style="justify-content:space-between;margin-top:6px"><div class=step>'+
 '<button type=button class=tick data-m="'+i+'">\\u2212</button><b>'+r.q+'</b><button type=button class=tick data-p="'+i+'">+</button></div>'+
 '<input type=text inputmode=numeric data-e="'+i+'" value="'+esc(r.exp)+'" placeholder="एक्सपायरी" style="width:110px"></div></div>';}).join('')||'<p class=sm>इस शेल्फ में अभी कुछ दर्ज नहीं — नीचे से जोड़ें।</p>';
 box.querySelectorAll('[data-m]').forEach(function(b){b.onclick=function(){var r=L[+b.dataset.m];r.q=Math.max(0,r.q-1);draw();};});
 box.querySelectorAll('[data-p]').forEach(function(b){b.onclick=function(){var r=L[+b.dataset.p];r.q=r.q+1;draw();};});
 box.querySelectorAll('[data-e]').forEach(function(x){x.oninput=function(){L[+x.dataset.e].exp=x.value;};});
 box.querySelectorAll('[data-gone]').forEach(function(a){a.onclick=function(e){e.preventDefault();L[+a.dataset.gone].gone=true;draw();};});
 box.querySelectorAll('[data-undo]').forEach(function(a){a.onclick=function(e){e.preventDefault();L[+a.dataset.undo].gone=false;draw();};});loose();}
var aq=document.getElementById('addq'),ah=document.getElementById('addhits');
aq.addEventListener('input',function(){var t=aq.value.trim().toLowerCase();if(!t){ah.innerHTML='';return;}
 var have={};L.forEach(function(r){if(r.id)have[r.id]=1;});
 var r=D.all.filter(function(x){return !have[x.id]&&x.n.toLowerCase().indexOf(t)>=0;}).slice(0,8);
 ah.innerHTML=r.map(function(x){return '<div class=it><span style="flex:1">'+esc(x.n)+'<div class=sm>'+esc(x.w)+'</div></span><button type=button class=tick data-add="'+x.id+'">+</button></div>';}).join('')+
 '<div class=it><span style="flex:1">नया: <b>'+esc(aq.value.trim())+'</b></span><button type=button class=tick id=addnew>+</button></div>';
 ah.querySelectorAll('[data-add]').forEach(function(b){b.onclick=function(){var x=D.all.filter(function(y){return y.id==b.dataset.add;})[0];L.push({id:x.id,n:x.n,last:x.q,q:x.q==null?0:x.q,exp:x.e||''});aq.value='';ah.innerHTML='';draw();};});
 document.getElementById('addnew').onclick=function(){L.push({id:null,n:aq.value.trim(),last:null,q:0,exp:''});aq.value='';ah.innerHTML='';draw();};});
function loose(){var have={};L.forEach(function(r){if(r.id)have[r.id]=1;});var r=D.loose.filter(function(x){return !have[x.id];});
 document.getElementById('lzn').textContent=r.length;document.getElementById('lz').hidden=!r.length;
 var el=document.getElementById('lzl');el.innerHTML=r.map(function(x){return '<div class=it><span style="flex:1">'+esc(x.n)+'<div class=sm>'+esc(x.w)+'</div></span><button type=button class=tick data-lz="'+x.id+'">+</button></div>';}).join('');
 el.querySelectorAll('[data-lz]').forEach(function(b){b.onclick=function(){var x=D.loose.filter(function(y){return y.id==b.dataset.lz;})[0];L.push({id:x.id,n:x.n,last:x.q,q:x.q==null?0:x.q,exp:x.e||''});draw();};});}
document.getElementById('save').onclick=function(){var btn=this;btn.disabled=true;document.getElementById('msg').textContent='save हो रहा है…';
 var body={place:D.place,cell:D.cell,lines:L.map(function(r){return r.gone?{id:r.id,gone:1}:{id:r.id,name:r.n,q:r.q,exp:r.exp};})};
 fetch(D.save,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
 if(j.ok){location.href=D.next;}else{btn.disabled=false;document.getElementById('msg').textContent='save नहीं हुआ: '+(j.error||'');}}).catch(function(){btn.disabled=false;document.getElementById('msg').textContent='save नहीं हुआ — फिर से कोशिश करें';});};
draw();})();</script>"""

COUNT_DONE_TPL = CSS + """<div class=os><div class=card><b style="font-size:19px">पूरी गिनती हो गई ✓</b><p class=sm>सब 13 शेल्फ। डॉ. साहब को अपने आप दिख जाएगा।</p>
<a class="big blue" href="{{url_for('ots_home')}}">← OT का काम</a></div></div>"""

MOVE_TPL = CSS + """<div class=os>
<b style="font-size:17px">{{title}}</b><p class=sm>{{hint}}</p>
<form method=post enctype=multipart/form-data id=mf>
{% if inward %}<div class=card><b>पर्ची की फ़ोटो</b><input type=file name=photo accept="image/*,application/pdf" capture=environment style="display:block;margin-top:6px"></div>{% endif %}
<div id=lines></div>
<div class=card><input type=search id=addq placeholder="चीज़ का नाम लिखें" style="width:100%;box-sizing:border-box"><div id=addhits></div></div>
<input type=text name=note placeholder="{{note_ph}}" style="width:100%;box-sizing:border-box;margin:6px 0">
<input type=hidden name=lines id=lj>
<button class="big go" id=save>Save</button></form></div>
<script id=osdata type="application/json">{{data|safe}}</script>
<script>(function(){var D=JSON.parse(document.getElementById('osdata').textContent),L=[],box=document.getElementById('lines');
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function draw(){box.innerHTML=L.map(function(r,i){return '<div class=card><div class=row style="justify-content:space-between"><b>'+esc(r.n)+'</b><a href="#" data-x="'+i+'" class=sm>हटाएँ</a></div><div class=row style="justify-content:space-between;margin-top:6px"><div class=step>'+
 '<button type=button class=tick data-m="'+i+'">\\u2212</button><b>'+r.q+'</b><button type=button class=tick data-p="'+i+'">+</button></div>'+
 (D.inward?'<input type=text inputmode=numeric data-e="'+i+'" value="'+esc(r.exp)+'" placeholder="एक्सपायरी 03/27" style="width:120px">':'')+'</div></div>';}).join('');
 box.querySelectorAll('[data-m]').forEach(function(b){b.onclick=function(){var r=L[+b.dataset.m];r.q=Math.max(1,r.q-1);draw();};});
 box.querySelectorAll('[data-p]').forEach(function(b){b.onclick=function(){L[+b.dataset.p].q++;draw();};});
 box.querySelectorAll('[data-e]').forEach(function(x){x.oninput=function(){L[+x.dataset.e].exp=x.value;};});
 box.querySelectorAll('[data-x]').forEach(function(a){a.onclick=function(e){e.preventDefault();L.splice(+a.dataset.x,1);draw();};});
 document.getElementById('save').textContent=L.length?'Save ('+L.length+')':'Save';}
var aq=document.getElementById('addq'),ah=document.getElementById('addhits');
aq.addEventListener('input',function(){var t=aq.value.trim().toLowerCase();if(!t){ah.innerHTML='';return;}
 var r=D.all.filter(function(x){return x.n.toLowerCase().indexOf(t)>=0;}).slice(0,8);
 ah.innerHTML=r.map(function(x){return '<div class=it><span style="flex:1">'+esc(x.n)+'<div class=sm>'+esc(x.w)+' · '+(x.q==null?'?':x.q)+'</div></span><button type=button class=tick data-add="'+x.id+'">+</button></div>';}).join('')+
 (D.inward?'<div class=it><span style="flex:1">नया: <b>'+esc(aq.value.trim())+'</b></span><button type=button class=tick id=addnew>+</button></div>':'');
 ah.querySelectorAll('[data-add]').forEach(function(b){b.onclick=function(){var x=D.all.filter(function(y){return y.id==b.dataset.add;})[0];L.push({id:x.id,n:x.n,q:1,exp:''});aq.value='';ah.innerHTML='';draw();};});
 var an=document.getElementById('addnew');if(an)an.onclick=function(){L.push({id:null,name:aq.value.trim(),n:aq.value.trim(),q:1,exp:''});aq.value='';ah.innerHTML='';draw();};});
document.getElementById('mf').addEventListener('submit',function(e){if(!L.length){e.preventDefault();return;}document.getElementById('lj').value=JSON.stringify(L.map(function(r){return {id:r.id,name:r.name||r.n,q:r.q,exp:r.exp};}));});
draw();})();</script>"""

KITS_TPL = CSS + """<div class=os>
<div class=row style="justify-content:space-between"><b style="font-size:17px">Kit — पहले से तैयार</b><span class="chip ok">हर kit 1</span></div>
{% for k in kits %}<a class=card style="display:block;text-decoration:none;color:inherit" href="{{url_for('ots_kit', kid=k.id)}}">
<div class=row style="justify-content:space-between"><b>{{k.name}}</b>{% if k.todo %}<span class="chip bad">बनानी है</span>{% else %}<span class="chip ok">तैयार</span>{% endif %}</div>
<div class=sm>{{k.n}} item · {{k.used_for}}</div></a>{% endfor %}
</div>"""

KIT_TPL = CSS + """<div class=os>
<div class=row style="justify-content:space-between"><b style="font-size:17px">बनाएँ: {{k.name}}</b><span class=sm id=prog></span></div>
<p class=sm>{% if k.todo %}यह kit बनानी है।{% else %}तैयार: {{k.ready}}।{% endif %} हर चीज़ रख कर टिक करें।</p>
{% for r in k.lines %}<div class=it><button type=button class=tick data-t>{{''}}</button><span style="flex:1"><b>{{r.name}}</b><div class=sm>{{r.where}}</div></span><b>× {{r.qty}}</b></div>{% endfor %}
<form method=post action="{{url_for('ots_kit_make', kid=k.id)}}"><button class="big go" id=made disabled style="opacity:.5">किट बन गई — स्टोर से अपने आप घटेगा</button></form>
<form method=post action="{{url_for('ots_kit_give', kid=k.id)}}" class=card><b>किट case में दी</b>
<input type=text name=note placeholder="मरीज़ का नाम" style="width:100%;box-sizing:border-box;margin:6px 0" {{'disabled' if not k.ready}}>
<button class="big blue" {{'disabled style=opacity:.5' if not k.ready}}>किट case में दी</button>{% if not k.ready %}<div class=sm>पहले kit बनाएँ।</div>{% endif %}</form>
</div>
<script>(function(){var ts=[].slice.call(document.querySelectorAll('[data-t]')),m=document.getElementById('made');
function paint(){var n=ts.filter(function(t){return t.classList.contains('on');}).length;document.getElementById('prog').textContent=n+' / '+ts.length;
 var all=n===ts.length;m.disabled=!all;m.style.opacity=all?1:.5;}
ts.forEach(function(t){t.onclick=function(){t.classList.toggle('on');t.textContent=t.classList.contains('on')?'\\u2713':'';paint();};});paint();})();</script>"""

ADMIN_TPL = """<style>
.o2{--paper:#fff;--bg:#eef1f6;--fg:#15202e;--sec:#3b4756;--line:#d9dee7;--navy:#17325f;--navy2:#1f4a8f;--accent:#1f5fbf;--ok:#146c3e;--ok-soft:#dcf3e4;
--warn:#8a5a00;--warn-soft:#fff1cc;--bad:#b42318;--bad-soft:#fde8e6;--chip:#e7ebf2;--row:#f6f8fb;
font:14px/1.45 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--fg);max-width:1180px;margin:0 auto}
.o2 *{box-sizing:border-box}.o2 a{color:var(--accent)}.o2 h1,.o2 h2,.o2 h4{margin:0;font-weight:700}
.o2 .card{background:var(--paper);border:1px solid var(--line);border-radius:12px;margin:12px 0;overflow:hidden;box-shadow:0 1px 2px rgba(21,32,46,.06),0 6px 18px rgba(21,32,46,.05)}
.o2 .ch{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:9px 16px;min-height:46px;background:linear-gradient(90deg,#f3f6fb,#fff);border-bottom:1px solid var(--line);border-left:5px solid var(--navy2)}
.o2 .ch h2{font-size:1rem;color:var(--navy)}.o2 .ch .r{font-size:.84rem;color:var(--sec);font-weight:500}.o2 .in{padding:10px 16px}.o2 .mut{color:var(--sec);font-size:.84rem}
.o2 .chip{display:inline-block;font-size:.74rem;font-weight:700;border-radius:6px;padding:1px 7px;background:var(--chip);color:var(--sec);white-space:nowrap}
.o2 .chip.ok{background:var(--ok-soft);color:var(--ok)}.o2 .chip.warn{background:var(--warn-soft);color:var(--warn)}.o2 .chip.bad{background:var(--bad-soft);color:var(--bad)}
.o2 .btn{display:inline-block;font:inherit;font-size:.84rem;font-weight:600;min-height:34px;line-height:32px;padding:0 13px;border-radius:8px;border:1px solid var(--accent);background:var(--paper);color:var(--accent);text-decoration:none;cursor:pointer;white-space:nowrap}
.o2 .btn.s{background:var(--accent);color:#fff}.o2 .btn.w{background:#fff;color:var(--navy);border-color:#fff}.o2 .btn.q{border-color:var(--line);color:var(--fg)}
.o2 .btn.sm{min-height:28px;line-height:26px;font-size:.78rem;padding:0 10px}.o2 .btn.d{border-color:var(--bad);color:var(--bad)}.o2 .btn.armed{background:var(--bad);color:#fff;border-color:var(--bad)}
.o2 details summary{cursor:pointer;list-style:none}.o2 details summary::-webkit-details-marker{display:none}
.o2 .band{background:linear-gradient(100deg,var(--navy) 0%,var(--navy2) 70%,#2a63b8 100%);color:#fff;padding:10px 14px;border-radius:12px;box-shadow:0 2px 10px rgba(23,50,95,.25)}
.o2 .band .t{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.o2 .band .l{display:flex;align-items:center;gap:10px;flex:1 1 auto;min-width:0;flex-wrap:wrap}
.o2 .band h1{font-size:1.25rem;font-weight:800;color:#fff}.o2 .band .y{font-size:.84rem;opacity:.9;font-weight:500}
.o2 .band .next{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.3);border-radius:8px;padding:3px 10px;font-size:.82rem;font-weight:600}.o2 .band .next b{color:#ffd978}
.o2 .band .acts{display:flex;gap:8px;flex:0 0 auto;flex-wrap:wrap}.o2 .band .btn{min-height:30px;line-height:28px;font-size:.8rem;padding:0 10px}
.o2 .rel{display:contents}.o2 .rel summary{display:inline-block}.o2 .rel summary .btn{background:rgba(255,255,255,.12);border-color:rgba(255,255,255,.45);color:#fff}
.o2 .rel .grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:10px 0 2px;flex-basis:100%;width:100%}
.o2 .rel .grid a{display:block;text-decoration:none;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.28);border-radius:8px;padding:7px 10px;color:#fff}
.o2 .rel .grid a b{display:block;font-size:.88rem}.o2 .rel .grid a span{font-size:.76rem;opacity:.85}
.o2 .stat{display:grid;grid-template-columns:repeat({{tiles|length}},1fr)}.o2 .stat div{padding:9px 14px;border-right:1px solid var(--line);font-size:.8rem;color:var(--sec)}.o2 .stat div:last-child{border-right:0}
.o2 .stat b{display:block;font-size:.98rem;color:var(--fg);font-weight:700}.o2 .stat b.bad{color:var(--bad);font-style:italic}.o2 .stat b.warn{color:var(--warn);font-style:italic}.o2 .stat b.ok{color:var(--ok)}
.o2 .tabs{display:flex;gap:2px;background:var(--chip);border-radius:8px;padding:3px}.o2 .tabs button{border:0;background:none;font:inherit;font-size:.84rem;font-weight:600;padding:4px 12px;border-radius:6px;cursor:pointer;color:var(--sec)}
.o2 .tabs button.on{background:#fff;color:var(--navy);box-shadow:0 1px 2px rgba(0,0,0,.08)}
.o2 .fl{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:10px 16px;border-bottom:1px solid var(--line);background:#fbfcfe}
.o2 .fl .f{font:inherit;font-size:.82rem;font-weight:600;border:1px solid var(--line);border-radius:18px;padding:3px 6px 3px 11px;background:#fff;color:var(--fg);cursor:pointer;display:inline-flex;gap:7px;align-items:center}
.o2 .fl .f i{font-style:normal;font-size:.74rem;font-weight:700;background:var(--chip);color:var(--sec);border-radius:10px;padding:0 7px;min-width:22px;text-align:center}
.o2 .fl .f.on{background:var(--navy);border-color:var(--navy);color:#fff}.o2 .fl .f.on i{background:rgba(255,255,255,.22);color:#fff}
.o2 .fl .f.b i{background:var(--bad-soft);color:var(--bad)}.o2 .fl .f.w i{background:var(--warn-soft);color:var(--warn)}.o2 .fl .f.on.b i,.o2 .fl .f.on.w i{background:rgba(255,255,255,.22);color:#fff}
.o2 .fl input{margin-left:auto;font:inherit;font-size:.84rem;padding:6px 10px;border:1px solid var(--line);border-radius:8px;min-width:200px;background:#fff}
.o2 details.g{border-top:1px solid var(--line)}.o2 details.g>summary{padding:9px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}.o2 details.g>summary:hover{background:var(--row)}
.o2 details.g>summary::before{content:"\\25B8";color:var(--sec);width:10px;font-size:.8rem}.o2 details.g[open]>summary::before{content:"\\25BE"}.o2 details.g[open]>summary{background:#f3f6fb}
.o2 details.g>summary b{font-size:.92rem;color:var(--navy)}.o2 details.g>summary .n{font-size:.82rem;color:var(--sec)}
.o2 table{border-collapse:collapse;width:100%;table-layout:fixed}.o2 th{font-size:.72rem;color:var(--sec);text-align:left;padding:4px 8px;font-weight:600;border-bottom:1px solid var(--line);text-transform:uppercase;letter-spacing:.03em;background:#fbfcfe}
.o2 td{padding:6px 8px;border-bottom:1px solid #eef1f6;vertical-align:top;font-size:.86rem}.o2 tr.r{cursor:pointer}.o2 tr.r:hover td{background:var(--row)}.o2 tr.r.open td{background:#eef3fb}
.o2 td.num,.o2 th.num{text-align:right;white-space:nowrap}.o2 td.num.bad{color:var(--bad);font-weight:700}.o2 td.num.warn{color:var(--warn);font-weight:700}.o2 td.xw{color:var(--warn);font-weight:600}
.o2 td.c4x{white-space:nowrap}.o2 td.mut{color:var(--sec)}.o2 td.name{font-weight:600;overflow:hidden;text-overflow:ellipsis}.o2 td.name small{display:none}
.o2 td.st .chip{font-size:.7rem}.o2 th.c1{width:34%}.o2 th.c2{width:7%}.o2 th.c3{width:6%}.o2 th.c4{width:9%}.o2 th.c5{width:16%}.o2 th.c6{width:10%}.o2 th.c7{width:10%}
.o2 .suph{font-size:.76rem;color:var(--navy);font-weight:700;padding:10px 16px 2px;text-transform:uppercase;letter-spacing:.04em;border-top:1px solid var(--line);background:#fbfcfe}
.o2 tr.panel>td{background:#f3f6fb;padding:10px 16px 12px;border-bottom:2px solid var(--navy2)}
.o2 .pan{display:grid;grid-template-columns:1fr 1fr;gap:14px}.o2 .pan>div{min-width:0}
.o2 .pan h4{margin:0 0 6px;font-size:.8rem;color:var(--navy);text-transform:uppercase;letter-spacing:.04em}.o2 .pan .box{background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px 12px;overflow-x:auto;min-width:0}
.o2 .his{width:100%;table-layout:auto}.o2 .his td{padding:3px 6px;font-size:.8rem;border-bottom:1px solid #eef1f6;white-space:normal;word-break:break-word}.o2 .his td.num{white-space:nowrap}
.o2 .his td.k{font-weight:600}.o2 .his tr.o2open td{background:#eef7f1}.o2 .his tr.o2open td.k{color:var(--ok)}.o2 details.o2old summary{cursor:pointer}.o2 .his td.neg{color:var(--bad)}.o2 .his td.pos{color:var(--ok)}
.o2 .ef{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;font-size:.82rem}.o2 .ef .p{display:inline-flex;gap:5px;align-items:center;white-space:nowrap}.o2 .ef .lab{color:var(--sec);font-size:.76rem}
.o2 .ef input,.o2 .ef select{font:inherit;font-size:.82rem;padding:5px 7px;border:1px solid var(--line);border-radius:7px;background:#fff}
.o2 .foot{padding:10px 16px;font-size:.82rem;color:var(--sec);border-top:1px solid var(--line);display:flex;gap:14px;flex-wrap:wrap;align-items:center}
.o2 .one{margin:10px 0}.o2 .one>summary{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:9px 16px;min-height:46px;background:linear-gradient(90deg,#f3f6fb,#fff);border-left:5px solid var(--line)}
.o2 .one[open]>summary{border-bottom:1px solid var(--line);border-left-color:var(--navy2)}.o2 .one>summary h2{font-size:.95rem;color:var(--navy)}
.o2 .one>summary .r{font-size:.84rem;color:var(--sec);font-weight:500;text-align:right}.o2 .one>summary .r i{font-style:italic;color:var(--warn);font-weight:600}.o2 .one>summary .r em{font-style:italic;color:var(--bad);font-weight:600}
.o2 .one>summary::after{content:"\\25BE";color:var(--sec);font-size:.8rem;margin-left:4px}.o2 .one[open]>summary::after{content:"\\25B4"}
.o2 .one .in table{table-layout:auto}.o2 .one .in td{font-size:.84rem}.o2 .fold{color:var(--sec);font-size:.76rem;font-style:italic}.o2 td.bad{color:var(--bad);font-weight:600}
.o2 .card{padding:0}.o2 input,.o2 select{width:auto;max-width:none;margin:0}.o2 .fl input{width:auto}.o2 table{background:transparent;border-radius:0;overflow:visible}.o2 td{border:0;border-bottom:1px solid #eef1f6;text-align:left}.o2 td.num{text-align:right}.o2 .btn:hover{background:#f3f6fb}.o2 .btn.s:hover{background:#1a52a6}.o2 .btn.armed:hover{background:var(--bad)}.o2 .band .btn.w:hover{background:#eef3fb}.o2 .rel summary .btn:hover{background:rgba(255,255,255,.22)}.o2 .tabs button:hover{background:rgba(255,255,255,.6)}.o2 .tabs button.on:hover{background:#fff}.o2 .fl .f:hover{background:#f3f6fb}.o2 .fl .f.on:hover{background:var(--navy)}.o2 .one .in{overflow-x:auto}.o2 .ef input[type=text]{min-width:0}.o2 td .btn{min-height:26px;line-height:24px;margin:2px 0}.o2 .his td{word-break:normal;overflow-wrap:normal}.o2 .his td:not(:last-child){white-space:nowrap}.o2 .his td:last-child{min-width:140px}.o2 th.c8{width:8%}
@media (max-width:760px){.o2 .band .acts{flex:1 1 100%;min-width:0}.o2 .rel .grid{grid-template-columns:1fr 1fr}.o2 .stat{grid-template-columns:repeat(3,1fr)}.o2 .stat div:nth-child(3n){border-right:0}
.o2 .stat div:nth-child(-n+3){border-bottom:1px solid var(--line)}.o2 .fl input{margin-left:0;flex:1 1 100%;min-width:0}
.o2 th.hide,.o2 td.hide{display:none}.o2 th.c8{width:22%}.o2 .his tr{display:flex;flex-wrap:wrap;gap:0 6px;border-bottom:1px solid #eef1f6;padding:3px 0}.o2 .his td{border:0;padding:1px 3px}.o2 .his td:last-child{flex-basis:100%;min-width:0;white-space:normal}.o2 .ppl thead{display:none}.o2 .ppl tr{display:block;border-bottom:1px solid #eef1f6;padding:4px 0}.o2 .ppl td{display:block;border:0;padding:2px 5px}.o2 .ppl td:nth-child(2)::before{content:'Drums: ';color:var(--sec)}.o2 .ppl td:nth-child(3)::before{content:'Store and kits: ';color:var(--sec)}.o2 .ppl td:empty{display:none}.o2 .ef input[type=text]{width:100%}.o2 .one .in td,.o2 .one .in th{padding:4px 5px}.o2 th.c1{width:44%}.o2 th.c2{width:12%}.o2 th.c4{width:20%}.o2 th{letter-spacing:0}
.o2 td.name small{display:block;font-weight:400;color:var(--sec);font-size:.76rem;white-space:normal}.o2 .pan{grid-template-columns:1fr}
.o2 .one>summary{flex-wrap:wrap}.o2 .one>summary .r{text-align:left;flex-basis:100%}}
</style>
<div class=o2>
<div class=band><div class=t>
 <div class=l>{% if links.portal %}<a class="btn w" href="{{links.portal}}">&#8962; Portal</a>{% endif %}<h1>OT store</h1><span class=y>Dhanwantari Tomar · {{today}}</span>
 <span class=next>Store count: {% if cs.due %}<b>due</b>{% else %}<b>in date</b>{% endif %}{% if cs.oldest %} · oldest {{oldest_l}}{% endif %} · {{cs.unplaced}} line{{'s' if cs.unplaced != 1}} without a shelf</span></div>
 <div class=acts><a class="btn w" href="{{url_for('ots_home')}}">The team's screen</a><a class="btn w" href="{{url_for('ots_count')}}">Count page</a>
 <details class=rel><summary><span class=btn>Related pages &#9662;</span></summary><div class=grid>
 {% for l in related %}<a href="{{l.u}}"><b>{{l.t}} &#8594;</b><span>{{l.s}}</span></a>{% endfor %}
 </div></details></div>
</div></div>

<div class="card stat">{% for t in tiles %}<div>{{t[0]}}<b class="{{t[2]}}">{{t[1]}}</b></div>{% endfor %}</div>

<div class=card id=o2store>
 <div class=ch><h2>Store contents <span class=r>· {{items|length}} lines</span></h2><div class=tabs><button type=button class=on data-t=cat>By category</button><button type=button data-t=place>By place</button></div></div>
 <div class=fl><span class=mut>Show</span>
  <button type=button class="f on" data-f=all>all <i>{{fc.all}}</i></button><button type=button class="f b" data-f=order>to order <i>{{fc.order}}</i></button>
  <button type=button class="f w" data-f=exp>expiry due <i>{{fc.exp}}</i></button><button type=button class=f data-f=nc>not counted <i>{{fc.nc}}</i></button>
  <button type=button class=f data-f=np>no shelf <i>{{fc.np}}</i></button>
  <input id=o2q type=search placeholder="search a name&#8230;" autocomplete=off></div>
 <div id=o2list><p class="in mut">The list draws here.</p></div>
 <div class=foot><details id=o2add><summary class="btn sm q">+ Add a store line</summary>
  <form method=post action="{{url_for('ots_item_post')}}" class=ef style="margin-top:8px"><input type=hidden name=act value=add>
  <span class=p><span class=lab>name</span><input type=text name=name required style="width:190px"></span>
  <span class=p><span class=lab>category</span><select name=cat>{% for k, hi, en in cat_opts %}<option value="{{hi}}">{{en}}</option>{% endfor %}</select></span>
  <span class=p><span class=lab>supplier</span><input type=text name=supplier list=o2sups style="width:110px"></span>
  <span class=p><span class=lab>min</span><input type=number name=minq min=0 max=9999 style="width:64px"></span><button class="btn sm s">+ Add</button></form></details>
  <span>tap a row for its history and its edit form · with &#8220;to order&#8221; the rows sit under their supplier</span></div>
</div>

{% if has_drums %}<details class="card one"><summary><h2>Drums</h2><span class=r>{{d_checked}} of {{drums|length}} checked · {% if not d_dated %}<i>autoclave dates not entered yet</i>{% elif d_late %}<em>{{d_late}} overdue</em>{% else %}all in date{% endif %} · every {{d_per}} days</span></summary><div class=in>
 <table><thead><tr><th>Drum</th><th class=num>Items</th><th>Last check</th><th>Short / broken</th><th>Last autoclave</th></tr></thead><tbody>
 {% for d in drums %}<tr><td>{{d.en}}</td><td class=num>{{d.n}}</td><td class=mut>{{d.check.at[8:10] ~ '-' ~ d.check.at[5:7] ~ ' ' ~ d.check.at[11:16] if d.check else '—'}}</td>
 <td>{% for x in d.short %}<div class=bad>{{x.en or x.name}} {{x.have or 0}}/{{x.qty}}</div>{% else %}<span class=mut>—</span>{% endfor %}</td>
 <td class="{{'bad' if (d.ac_day and d.ac_late) else 'mut'}}">{% if d.ac_day %}{{d.ac_day[8:10]}}-{{d.ac_day[5:7]}} ({{d.ac_age}} days){% if d.ac_late %} — overdue{% endif %}{% else %}not entered{% endif %}</td></tr>{% endfor %}</tbody></table>
 <p class=mut>&#8220;overdue&#8221; is said only after a date exists and the period has passed.{% if links.drums %} <a href="{{links.drums}}">Drum and pack lists, photos &#8594;</a>{% endif %}</p></div></details>{% endif %}
<details class="card one"><summary><h2>Kits</h2><span class=r>{{kits_ready}} of {{kits|length}} ready{% if kit_last %} · last made {{kit_last.at[8:10]}}-{{kit_last.at[5:7]}} by {{kit_last.who}}{% endif %}</span></summary><div class=in>
 <table><tbody>{% for k in kits %}<tr><td>{{k.name}}</td><td>{% if k.todo %}<span class="chip bad">to make</span>{% else %}<span class="chip ok">ready</span>{% endif %}</td>
 <td class=mut>{% if k.last %}last {{k.last.act}} {{k.last.at[8:10]}}-{{k.last.at[5:7]}} by {{k.last.who}}{% else %}—{% endif %}</td></tr>{% endfor %}</tbody></table>
 <p class=mut><a href="{{url_for('ots_kit_edit')}}">Kits — add and edit &#8594;</a></p></div></details>
{% if dth is not none %}<details class="card one"><summary><h2>Taken from DTH pharmacy</h2><span class=r>{% if dth.n %}<i>{{dth.n}} unsettled</i>{{dth.old}}{% else %}0 unsettled{% endif %}</span></summary><div class="in mut">
 {% if dth.n %}{{dth.n}} borrowed line{{'s' if dth.n != 1}} still open{{dth.old}}.{% else %}Nothing borrowed is open.{% endif %} Every settlement (given back / billed to the patient) is on {% if links.dth %}<a href="{{links.dth}}">the record page &#8594;</a>{% else %}the record page{% endif %}</div></details>{% endif %}
{% if lib is not none %}<details class="card one"><summary><h2>OT master list</h2><span class=r>{{lib.linked}} linked · {{lib.none}} not in the list (implants, K-wire){% if lib.todo %} · <i>{{lib.todo}} to check{% if lib.names %}: {{lib.names}}{% endif %}</i>{% endif %}</span></summary><div class="in mut">
 {% if lib.todo %}{{lib.names or 'Some lines'}}: store line{{'s' if lib.todo != 1}} the master list does not know yet — link or mark &#8220;ours only&#8221; on{% else %}Every store line is linked or marked. The links are on{% endif %} {% if links.lib %}<a href="{{links.lib}}">the library page &#8594;</a>{% else %}the library page{% endif %}</div></details>{% endif %}
<details class="card one"><summary><h2>Settings</h2><span class=r>{% if has_drums %}autoclave every {{d_per}} days · {% endif %}store count every {{cs.days}} days · expiry warning {{exp_days}} days ahead</span></summary><div class=in>
 <form method=post action="{{url_for('ots_settings')}}" class=ef>{% if has_drums %}<span class=p><span class=lab>Autoclave every (days), all drums</span><input type=number name=autoclave min=1 max=365 value="{{d_per}}" style="width:64px"></span>{% endif %}
 <span class=p><span class=lab>Store count every (days)</span><input type=number name=count_days min=1 max=365 value="{{cs.days}}" style="width:64px"></span>
 <span class=p><span class=lab>Expiry warning (days ahead)</span><input type=number name=expiry_days min=1 max=730 value="{{exp_days}}" style="width:64px"></span><button class="btn sm s">Save settings</button></form>
 <p class=mut>A drum can also carry its own period from its row on the drums page. Alerts show on this page, on the team's screens and on the bar; nothing is sent by message yet.</p></div></details>
<details class="card one"><summary><h2>Who uses what</h2><span class=r>you · Shavez{% for p in who %} · {{p.display}} ({{'drums, store' if (p.drums and p.store) else ('drums' if p.drums else 'store')}}){% endfor %}</span></summary><div class=in>
 <table class=ppl><thead><tr><th>Person</th><th>Drums</th><th>Store and kits</th><th></th></tr></thead><tbody>
 <tr><td>You</td><td>&#10003; everything</td><td>&#10003; everything</td><td></td></tr><tr><td>Shavez (manager)</td><td>&#10003;</td><td>&#10003;</td><td></td></tr>
 {% for p in who %}<tr><td>{{p.display}} <span class=mut>{{p.username}}</span></td><td>{{'&#10003;'|safe if p.drums else '—'}}</td><td>{{'&#10003;'|safe if p.store else '—'}}</td><td>
 {% if p.store %}<form method=post action="{{url_for('ots_people_post')}}" class=two style="display:inline"><input type=hidden name=act value=remove><input type=hidden name=username value="{{p.username}}"><button class="btn sm q">Remove from store</button></form>{% endif %}
 {% if p.drums and has_drums %}<form method=post action="{{url_for('otd_people_post')}}" class=two style="display:inline"><input type=hidden name=act value=remove><input type=hidden name=username value="{{p.username}}"><button class="btn sm q">Remove from drums</button></form>{% endif %}</td></tr>{% endfor %}</tbody></table>
 <form method=post action="{{url_for('ots_people_post')}}" class=ef style="margin-top:8px"><input type=hidden name=act value=add><input type=text name=display placeholder=name required><input type=text name=username placeholder="portal user name" required><button class="btn sm q">+ Add to store</button></form>
 {% if has_drums %}<form method=post action="{{url_for('otd_people_post')}}" class=ef style="margin-top:6px"><input type=hidden name=act value=add><input type=text name=display placeholder=name required><input type=text name=username placeholder="portal user name" required><button class="btn sm q">+ Add to drums</button></form>{% endif %}
 <p class=mut>A removal asks a second tap. Each person needs a portal staff login with the same user name{% if links.users %} (<a href="{{links.users}}">Users</a>){% endif %}.</p></div></details>
<details class="card one"><summary><h2>The last 40 changes</h2><span class=r>{% if moves %}last: {{moves[0].when}} {{moves[0].who}} · {{moves[0].kind}} · {{moves[0].name}} &#8594; {{moves[0].qty_after if moves[0].qty_after is not none else '?'}}{% else %}none yet{% endif %}</span></summary><div class=in>
 <table class=his><tbody>{% for m in moves %}<tr><td class=mut>{{m.when}}</td><td>{{m.who}}</td><td class=k>{{m.kind}}</td><td>{{m.name}}</td>
 <td class="num {{'neg' if (m.delta or 0) < 0 else ('pos' if (m.delta or 0) > 0 else '')}}">{{'%+d' % m.delta if m.delta is not none else ''}}</td><td class=num>&#8594; {{m.qty_after if m.qty_after is not none else '?'}}</td>
 <td class=mut>{% if m.rid %}<a href="{{url_for('ots_paper', rid=m.rid)}}">{{m.ref}}</a>{% else %}{{m.ref}}{% endif %}{% if m.folded %} <span class=fold>· {{m.folded}} re-type{{'s' if m.folded != 1}} folded ({{m.chain}})</span>{% endif %}</td></tr>{% else %}<tr><td class=mut>No change recorded yet.</td></tr>{% endfor %}</tbody></table>
 <p class=mut>A re-type of the same line by the same person within a minute shows as one row.</p></div></details>
<datalist id=o2sups>{% for c in sups %}<option value="{{c}}">{% endfor %}</datalist>
</div>
<script id=o2data type="application/json">{{data|safe}}</script>
<script>(function(){var D=JSON.parse(document.getElementById('o2data').textContent),I=D.items,list=document.getElementById('o2list');
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
var ST={expired:['expired','bad'],out:['out','bad'],uncounted:['not counted',''],low:['below min','warn'],soon:['expiry due','warn'],ok:['','']};
var S={tab:'cat',flt:'all',q:'',open:null,g:{}};try{var sv=JSON.parse(window.localStorage.getItem('s1689g')||'{}');if(sv&&typeof sv==='object')S.g=sv;}catch(e){}
function keep(){try{window.localStorage.setItem('s1689g',JSON.stringify(S.g));}catch(e){}}
var BY={};I.forEach(function(it){BY[it.id]=it;});
function pass(it){if(S.q&&it.n.toLowerCase().indexOf(S.q)<0)return false;var f=S.flt;
 if(f==='order')return it.st==='out'||it.st==='low'||it.st==='expired';if(f==='exp')return it.exp==='expired'||it.exp==='soon';
 if(f==='nc')return it.nc;if(f==='np')return !it.p;return true;}
function gkey(it){return S.tab==='cat'?it.ck:it.pk;}
function row(it){var s=ST[it.st]||['',''],c=s[1],o=S.open===it.id,h=it.h==null?'?':it.h,other=S.tab==='cat'?it.pw:it.ce;
 var r='<tr class="r'+(o?' open':'')+'" data-id="'+it.id+'"><td class=name>'+esc(it.n)+(it.side&&S.tab==='place'?' <span class=chip>'+esc(it.side)+'</span>':'')+
 '<small>'+esc(other)+' · '+esc(it.s||'no supplier')+'</small></td><td class="num'+(c?' '+c:'')+'">'+h+'</td><td class="num hide mut">'+(it.m==null?'—':it.m)+'</td>'+
 '<td class="c4x '+(it.exp==='soon'?'xw':(it.exp==='expired'?'bad':'mut'))+'">'+(it.el||'—')+'</td><td class="hide mut">'+esc(other)+'</td><td class="hide mut">'+esc(it.s||'—')+'</td>'+
 '<td class="hide mut">'+esc(it.ct)+'</td><td class=st>'+(s[0]?'<span class="chip '+c+'">'+s[0]+'</span>':'')+'</td></tr>';
 if(o)r+='<tr class=panel><td colspan=8>'+panel(it)+'</td></tr>';return r;}
function hrows(rs){var a=rs.filter(function(x){return x[7]!=='old';}),b=rs.filter(function(x){return x[7]==='old';});
 return hrow(a)+(b.length?'<tr><td colspan=6 style="padding:0"><details class=o2old><summary class=mut style="padding:4px 6px">\u25b8 before the opening count \u00b7 '+b.length+' row'+(b.length===1?'':'s')+'</summary><table class=his><tbody>'+hrow(b)+'</tbody></table></details></td></tr>':'');}
function hrow(rs){return rs.map(function(x){var d=x[3],cl=d==null?'':(d<0?'neg':(d>0?'pos':''));
 var ref=x[6]?'<a href="'+esc(D.paper.replace(/\\/paper\\/0$/,'/paper/'+x[6]))+'">'+esc(x[5])+'</a>':esc(x[5]);
 return '<tr'+(x[7]==='open'?' class=o2open':'')+'><td class=mut>'+esc(x[0])+'</td><td>'+esc(x[1])+'</td><td class=k>'+esc(x[2])+'</td><td class="num '+cl+'">'+(d==null?'':(d>0?'+'+d:(d<0?'\\u2212'+(-d):'+0')))+'</td><td class=num>\\u2192 '+(x[4]==null?'?':x[4])+'</td><td class=mut>'+ref+'</td></tr>';}).join('');}
function sel(name,opts,cur){return '<select name="'+name+'">'+opts.map(function(o){return '<option value="'+esc(o[0])+'"'+(o[0]===cur?' selected':'')+'>'+esc(o[1])+'</option>';}).join('')+'</select>';}
function panel(it){var hs=it.hist,more=it.hn>hs.length;
 var cats=D.cats.slice();if(it.cat&&!cats.some(function(o){return o[0]===it.cat;}))cats.push([it.cat,it.ce]);cats.push(['__new__','— type a new category —']);
 var shelves=D.shelves.slice();var cur=it.p?(it.p+'|'+(it.cl||'')):'';if(cur&&!shelves.some(function(o){return o[0]===cur;}))shelves.push([cur,it.pw]);
 return '<div class=pan><div><h4>History · '+esc(it.n)+'</h4><div class=box><table class=his><tbody id="o2h'+it.id+'">'+(hs.length?hrows(hs):'<tr><td class=mut>No change recorded yet.</td></tr>')+'</tbody></table>'+
 '<p class=mut style="margin:6px 0 0">every count, paper received, use for a case, kit made and removal, newest first'+(more?' · <a href="'+esc(D.hist.replace('/item/0/','/item/'+it.id+'/'))+'" data-all="'+it.id+'">all '+it.hn+' rows &#8594;</a>':'')+'</p></div></div>'+
 '<div><h4>Edit the line</h4><div class=box><form method=post action="'+esc(D.post)+'" class="ef o2ed"><input type=hidden name=act value=edit><input type=hidden name=iid value="'+it.id+'">'+
 '<span class=p><span class=lab>name</span><input type=text name=name required value="'+esc(it.n)+'" style="width:190px"></span>'+
 '<span class=p><span class=lab>category</span>'+sel('cat',cats,it.cat||'')+'<input type=text class=o2nc placeholder="new category" style="width:140px" hidden></span>'+
 '<span class=p><span class=lab>supplier</span><input type=text name=supplier list=o2sups value="'+esc(it.s||'')+'" style="width:110px"></span>'+
 '<span class=p><span class=lab>min</span><input type=number name=minq min=0 max=9999 value="'+(it.m==null?'':it.m)+'" style="width:64px"></span>'+
 '<span class=p><span class=lab>shelf</span>'+sel('shelf',shelves,cur)+'</span>'+
 '<button class="btn sm s">Save</button><button type=button class="btn sm q o2x">Close</button><button type=button class="btn sm d o2rm">Remove line</button></form>'+
 '<p class=mut style="margin:8px 0 0">have '+(it.h==null?'?':it.h)+' · last counted '+esc(it.ct)+' — the count itself is entered by the team on the count page</p></div></div></div>';}
function head(){return '<table><thead><tr><th class=c1>Name</th><th class="num c2">Have</th><th class="num hide c3">Min</th><th class=c4>Expiry</th><th class="hide c5">'+(S.tab==='cat'?'Shelf':'Category')+'</th><th class="hide c6">Supplier</th><th class="hide c7">Last counted</th><th class=c8></th></tr></thead><tbody>';}
function draw(){var items=I.filter(pass),h='';
 if(S.flt==='order'){D.order.forEach(function(b){var rs=b[1].map(function(i){return BY[i];}).filter(function(it){return it&&pass(it);});if(!rs.length)return;
   h+='<div class=suph>'+esc(b[0])+' · '+rs.length+'</div>'+head()+rs.map(row).join('')+'</tbody></table>';});
  list.innerHTML=h||'<p class="in mut">Nothing to order.</p>';wire();return;}
 var any=false;(S.tab==='cat'?D.gcat:D.gplace).forEach(function(g){var all=I.filter(function(it){return gkey(it)===g[0];}),rs=all.filter(pass);
  if(!all.length&&!g[3])return;if(!rs.length&&(S.q||S.flt!=='all'))return;any=true;
  var out=all.filter(function(i){return i.st==='out'||i.st==='expired';}).length,am=all.filter(function(i){return i.st==='low'||i.st==='soon';}).length,nc=all.filter(function(i){return i.st==='uncounted';}).length;
  var op=(S.flt!=='all'||S.q)?true:!!S.g[S.tab+'|'+g[0]];
  h+='<details class=g data-g="'+esc(g[0])+'"'+(op?' open':'')+'><summary><b>'+esc(g[1])+'</b><span class=n>'+all.length+(rs.length!==all.length?' · '+rs.length+' shown':'')+(all.length?'':' · empty')+'</span>'+
   (out?'<span class="chip bad">'+out+' out</span>':'')+(am?'<span class="chip warn">'+am+' low / due</span>':'')+(nc?'<span class=chip>'+nc+' not counted</span>':'')+
   (g[2]&&(g[3]?!all.length:all.length)?'<span class=n>· '+esc(g[2])+'</span>':'')+'</summary>'+(rs.length?head()+rs.map(row).join('')+'</tbody></table>':'')+'</details>';});
 list.innerHTML=any?h:'<p class="in mut">No line matches.</p>';wire();}
function wire(){list.querySelectorAll('tr.r').forEach(function(tr){tr.onclick=function(){var id=+tr.dataset.id;S.open=S.open===id?null:id;draw();};});
 list.querySelectorAll('details.g').forEach(function(d){d.ontoggle=function(){if(S.flt==='all'&&!S.q){S.g[S.tab+'|'+d.dataset.g]=d.open?1:0;keep();}};});
 list.querySelectorAll('.o2x').forEach(function(b){b.onclick=function(){S.open=null;draw();};});
 list.querySelectorAll('form.o2ed').forEach(function(f){var s=f.querySelector('select[name=cat]'),t=f.querySelector('.o2nc');
  s.onchange=function(){var n=s.value==='__new__';t.hidden=!n;if(n){t.name='cat';t.required=true;t.focus();}else{t.removeAttribute('name');t.required=false;}};
  f.onsubmit=function(){if(s.value==='__new__')s.removeAttribute('name');};
  var rm=f.querySelector('.o2rm');rm.onclick=function(){if(!rm.classList.contains('armed')){rm.classList.add('armed');rm.textContent='tap again to remove';
   setTimeout(function(){rm.classList.remove('armed');rm.textContent='Remove line';},5000);return;}
   var a=document.createElement('input');a.type='hidden';a.name='act';a.value='remove';f.querySelector('input[name=act]').remove();f.appendChild(a);f.noValidate=true;f.submit();};});
 list.querySelectorAll('[data-all]').forEach(function(a){a.onclick=function(e){e.preventDefault();a.textContent='reading\\u2026';
  fetch(a.href,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){if(!j.ok)throw 0;var tb=document.getElementById('o2h'+a.dataset.all);
   tb.innerHTML=hrows(j.rows);a.replaceWith(document.createTextNode('all '+j.n+' rows shown'));}).catch(function(){a.textContent='could not read — tap again';});};});}
document.querySelectorAll('#o2store .tabs button').forEach(function(b){b.onclick=function(){document.querySelectorAll('#o2store .tabs button').forEach(function(x){x.classList.remove('on');});b.classList.add('on');S.tab=b.dataset.t;S.open=null;draw();};});
document.querySelectorAll('#o2store .fl .f').forEach(function(b){b.onclick=function(){document.querySelectorAll('#o2store .fl .f').forEach(function(x){x.classList.remove('on');});b.classList.add('on');S.flt=b.dataset.f;S.open=null;draw();};});
document.getElementById('o2q').oninput=function(){S.q=this.value.trim().toLowerCase();S.open=null;draw();};
document.querySelectorAll('.o2 form.two').forEach(function(f){f.onsubmit=function(e){var b=f.querySelector('button');if(b.classList.contains('armed'))return true;e.preventDefault();
 var t=b.textContent;b.classList.add('armed');b.textContent='tap again to remove';setTimeout(function(){b.classList.remove('armed');b.textContent=t;},5000);return false;};});
draw();})();</script>"""

KITEDIT_TPL = """<style>.oa{font-family:system-ui,sans-serif;max-width:980px;color:#1C1B19}.oa .box{background:#fff;border-radius:12px;padding:12px 14px;margin:12px 0}
.oa table{border-collapse:collapse;width:100%}.oa td{padding:5px 6px;border-bottom:1px solid #E6E1D6;font-size:14px}.oa .sm{font-size:13px;color:#4A4843}.oa .bad{color:#8A1C12}
.oa input[type=text],.oa input[type=number],.oa select{padding:5px;font-size:14px}</style>
<div class=oa><h2 style="margin:4px 0">Kits — add and edit</h2><p class=sm>OT, DTH · <a href="{{url_for('ots_admin')}}">your OT page</a></p>
{% for k in kits %}<div class=box><form method=post action="{{url_for('ots_kit_post')}}"><input type=hidden name=act value=edit><input type=hidden name=kid value="{{k.id}}">
<input type=text name=name value="{{k.name}}" required style="font-weight:700;width:30%"> Keep ready <input type=number name=keep min=0 max=20 value="{{k.keep}}" style="width:60px">
Ready now <input type=number name=ready min=0 max=20 value="{{k.ready}}" style="width:60px"> Used for <input type=text name=used_for value="{{k.used_for}}" style="width:30%">
<button>Save</button> <button name=act value=remove>Remove kit</button></form>
<p class=sm>Items in this kit ({{k.n}})</p><table><tbody>{% for r in k.lines %}<tr><td><form method=post action="{{url_for('ots_kit_post')}}"><input type=hidden name=act value=line_edit><input type=hidden name=lid value="{{r.id}}">
<input type=text name=name value="{{r.name}}" style="width:28%"> × <input type=number name=qty min=1 max=999 value="{{r.qty}}" style="width:60px">
store line <select name=item_id><option value="">— not linked —</option>{% for it in items %}<option value="{{it.id}}" {{'selected' if it.id==r.item_id}}>{{it.name}}</option>{% endfor %}</select>
<button>Save</button> <button name=act value=line_remove>×</button>{% if not r.item_id %} <span class="sm bad">not linked: making the kit does not take it off the store count</span>{% endif %}</form></td></tr>{% endfor %}</tbody></table>
<form method=post action="{{url_for('ots_kit_post')}}" style="margin-top:6px"><input type=hidden name=act value=line_add><input type=hidden name=kid value="{{k.id}}">
Add an item from the store list <select name=item_id><option value="">— choose —</option>{% for it in items %}<option value="{{it.id}}">{{it.name}}</option>{% endfor %}</select> or a name <input type=text name=name>
× <input type=number name=qty min=1 max=999 value=1 style="width:60px"> <button>+ Add</button></form></div>{% endfor %}
<div class=box><form method=post action="{{url_for('ots_kit_post')}}"><input type=hidden name=act value=add><b>+ New kit</b> <input type=text name=name placeholder="Kit name" required> Keep ready <input type=number name=keep min=0 max=20 value=1 style="width:60px"> Used for <input type=text name=used_for> <button>+ Add</button></form></div>
{% if tpls %}<div class=box><b>Also in your sheets — add as a kit?</b><p class=sm>Your old lists (ORTHO PACK 2023, the spinal list). Adding one makes a new kit you then edit; the lines are linked to the store where the name matches exactly.</p>
{% for t in tpls %}<form method=post action="{{url_for('ots_kit_post')}}" style="display:inline-block;margin:3px"><input type=hidden name=act value=tpl><input type=hidden name=tid value="{{t.id}}"><button>+ {{t.name}} ({{t.n}})</button></form>{% endfor %}</div>{% endif %}
</div>"""


# ------------------------------------------------------------------------------------------------- views (the team)
def _lite(its):
    return [{"id": it["id"], "n": it["name"], "w": it["where"], "q": it["qty"], "e": (it["expiry"][5:7] + "/" + it["expiry"][2:4])
             if it["expiry"] else ""} for it in its]


def _js(x):
    return json.dumps(x, ensure_ascii=False).replace("</", "<\\/")


def home_view():
    db = AR.get_db()
    s = summary(db)
    ks = kits(db)
    alerts, notes = [], []
    if s["count_due"]:
        alerts.append("स्टोर गिनती बाकी")
    for k in ks:
        if k["todo"]:
            alerts.append("%s बनानी है" % k["name"])
    if s["out"]:
        alerts.append("%d item ख़त्म" % s["out"])
    if s["expired"]:
        alerts.append("%d item एक्सपायर — अलग करें" % s["expired"])
    if s["box_nil"]:
        notes.append("Injection बॉक्स: %d ख़ाली" % s["box_nil"])
    return AR.page(HOME_TPL, alerts=alerts, notes=notes, kits=ks, today=_today().strftime("%d-%m-%Y"), owner=_role() == "owner",
                   flow=AR._flow("OT स्टोर · DTH OT"))


def _in_cell(it, place, c):
    """A line on this shelf of the staff's walk -- an OT almirah line set to a side on his page (S1689) is on its shelf's row."""
    if it["place"] != place:
        return False
    if it["cell"] == c:
        return True
    return place == "rack" and c in _LEVEL and "-" in (it["cell"] or "") and shelf_parts(place, it["cell"])[0] == _SNUM[c]


ST_CLS = {"expired": "bad", "out": "bad", "uncounted": "warn", "low": "warn", "soon": "warn", "ok": "ok"}


def find_view():
    db = AR.get_db()
    its = all_items(db)
    view = "cat" if request.args.get("view") == "cat" else "shelf"
    place = request.args.get("place") or "main"
    cell = request.args.get("cell") or ""
    ctx = dict(view=view, place=place, cell=cell, st_cls=ST_CLS, st_hi=ST_HI, data=_js(_lite(its)), cells=[], rows=[], groups=[],
               title="", unplaced=sum(1 for it in its if not it["place"]),
               places=[{"k": k, "n": n} for k, n, _e, _c in PLACES])
    if view == "shelf":
        if place == "none":
            ctx["rows"] = [it for it in its if not it["place"]]
            ctx["title"] = "जगह दर्ज नहीं — पहली गिनती में दर्ज होगी"
        else:
            pl = next((p for p in PLACES if p[0] == place), PLACES[0])
            place = ctx["place"] = pl[0]
            for c in pl[3]:
                inn = [it for it in its if _in_cell(it, place, c)]
                bad = sum(1 for it in inn if it["st"] in ("out", "expired"))
                ctx["cells"].append({"c": c, "label": cell_name(place, c) or pl[1], "n": len(inn), "alert": ("%d ख़त्म" % bad) if bad else ""})
            if len(pl[3]) == 1:
                cell = ctx["cell"] = pl[3][0]
                ctx["cells"] = []
            if cell:
                ctx["rows"] = [it for it in its if _in_cell(it, place, cell)]
                ctx["title"] = where(place, cell)
            else:
                ctx["rows"] = [it for it in its if it["place"] == place and not it["cell"]]
                ctx["title"] = ("%s — शेल्फ दर्ज नहीं" % pl[1]) if ctx["rows"] else "शेल्फ चुनें"
    else:
        groups = {}
        for it in its:
            groups.setdefault(it["cat"] or "बाकी", []).append(it)
        ctx["groups"] = sorted(groups.items())
    return AR.page(FIND_TPL, flow=AR._flow("Item ढूँढें", url_for("ots_home")), **ctx)


def count_view():
    db = AR.get_db()
    try:
        i = int(request.args.get("i", "0"))
    except ValueError:
        i = 0
    if i >= len(CELLS):
        return AR.page(COUNT_DONE_TPL, flow=AR._flow("स्टोर गिनती", url_for("ots_home")))
    i = max(0, i)
    place, cell = CELLS[i]
    its = all_items(db)
    single = len(next(p[3] for p in PLACES if p[0] == place)) == 1
    rows = [{"id": it["id"], "n": it["name"], "last": it["qty"],
             "exp": (it["expiry"][5:7] + "/" + it["expiry"][2:4]) if it["expiry"] else ""}
            for it in its if _in_cell(it, place, cell) or (it["place"] == place and single and not it["cell"])]
    loose = ([x for x in its if x["place"] == place and not x["cell"]] if not single else []) + [x for x in its if not x["place"]]
    data = {"place": place, "cell": cell, "rows": rows, "all": _lite(its), "loose": _lite(loose), "save": url_for("ots_count_save"),
            "next": url_for("ots_count", i=i + 1)}
    return AR.page(COUNT_TPL, label=where(place, cell), pos=i + 1, total=len(CELLS), data=_js(data),
                   flow=AR._flow("स्टोर गिनती", url_for("ots_home")))


def count_save():
    db = AR.get_db()
    body = request.get_json(silent=True) or {}
    try:
        n = save_count(db, body.get("place"), body.get("cell"), body.get("lines"), _who())
        db.commit()
        return jsonify({"ok": True, "n": n})
    except ValueError as e:
        db.rollback()
        return jsonify({"ok": False, "error": str(e)}), 400


def _move_page(inward):
    db = AR.get_db()
    if request.method == "POST":
        try:
            lines = json.loads(request.form.get("lines") or "[]")
            if inward:
                f = request.files.get("photo")
                ph = keep_photo(f.read() if f else b"")
                _rid, n = save_in(db, lines, _who(), ph, request.form.get("note"))
                db.commit()
                flash("%d चीज़ें दर्ज हुईं ✓" % n)
            else:
                n = save_out(db, lines, _who(), request.form.get("note"))
                db.commit()
                flash("%d चीज़ें घटाई गईं ✓" % n)
            return redirect(url_for("ots_home"))
        except (ValueError, TypeError) as e:
            db.rollback()
            flash(str(e))
    its = all_items(db)
    return AR.page(MOVE_TPL, inward=inward, data=_js({"inward": inward, "all": _lite(its)}),
                   title="सामान आया" if inward else "सामान लगा",
                   hint="पर्ची की फ़ोटो लें, फिर हर चीज़ जोड़ें और गिनती लिखें।" if inward else "केस में जो इस्तेमाल हुआ, जोड़ें।",
                   note_ph="सप्लायर / पर्ची नंबर (अगर हो)" if inward else "केस (मरीज़ का नाम)",
                   flow=AR._flow("सामान आया" if inward else "सामान लगा", url_for("ots_home")))


def in_view():
    return _move_page(True)


def use_view():
    return _move_page(False)


def kits_view():
    db = AR.get_db()
    return AR.page(KITS_TPL, kits=kits(db), flow=AR._flow("Package kits", url_for("ots_home")))


def kit_view(kid):
    db = AR.get_db()
    k = next((x for x in kits(db) if x["id"] == kid), None)
    if k is None:
        abort(404)
    return AR.page(KIT_TPL, k=k, flow=AR._flow(k["name"], url_for("ots_kits")))


def kit_make(kid):
    db = AR.get_db()
    try:
        make_kit(db, kid, _who())
        db.commit()
        flash("किट बन गई ✓ — स्टोर से घटा दिया")
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("ots_kits"))


def kit_give(kid):
    db = AR.get_db()
    try:
        give_kit(db, kid, _who(), request.form.get("note"))
        db.commit()
        flash("दर्ज हुआ ✓ — अगली kit बनानी है")
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("ots_kits"))


def paper_view(rid):
    db = AR.get_db()
    r = db.execute("SELECT photo FROM ots_receipt WHERE id=?", (rid,)).fetchone()
    if not r or not r[0]:
        abort(404)
    p = os.path.join(_photo_dir(), os.path.basename(r[0]))
    if not os.path.exists(p):
        abort(404)
    with open(p, "rb") as fh:
        _ext, mt = _kind(fh.read(16))
    return send_file(p, mimetype=mt or "application/octet-stream", max_age=3600)


# ------------------------------------------------------------------------------------------------- views (the owner)
def _drums_mod():
    m = sys.modules.get("ot_drums")
    return m if (m is not None and getattr(m, "MOUNTED", False)) else None


CAT_EN = [                         # S1689: his page's English names for the stored Hindi categories, in the FINAL's order
    ("sut", "टाँके", "Sutures"),
    ("abx", "एंटीबायोटिक इंजेक्शन", "Antibiotic injections"),
    ("med", "दवा और इंजेक्शन", "Medicines & injections"),
    ("iv", "IV फ़्लूइड", "IV fluids"),
    ("dress", "पट्टी और कास्ट", "Dressing & cast"),
    ("glove", "दस्ताने, मास्क, कैप", "Gloves, masks, caps"),
    ("needle", "सुई, सिरिंज, कैथ", "Needles, syringes, catheters"),
    ("drape", "ड्रेप, स्टेपलर, OT सामान", "Drapes, sheets, staplers, OT items"),
    ("clean", "सफ़ाई", "Cleaning & antiseptics"),
    ("box", "Injection बॉक्स", "Injection box"),
    ("impl", "इम्प्लांट और K-wire", "Implants & K-wire"),
]
CAT_NOTE = {"impl": "not on the count page, by design"}
NEW_CAT_HI = "नया (डॉ. साहब देखेंगे)"
IMPLANT_HI = "इम्प्लांट और K-wire"
HIST_INLINE = 20


def cat_en(cat):
    for _k, hi, en in CAT_EN:
        if (cat or "") == hi:
            return en
    if (cat or "") == NEW_CAT_HI:
        return "New — for you to file"
    return cat or "No category"


def cat_key(cat):
    for k, hi, _en in CAT_EN:
        if (cat or "") == hi:
            return k
    return "x:" + (cat or "")


def place_key(p, c):
    """The By place group of a line: sbox, box, main|S1..S3, main| (no shelf given), rack|S1..S3, rack|, '' (no shelf yet)."""
    if not p:
        return ""
    if p in ("main", "rack"):
        n, _s = shelf_parts(p, c)
        return "%s|%s" % (p, ("S%d" % n) if n else "")
    return p


def _mask(s):
    return re.sub(r"\d{5,}", lambda m: "…" + m.group(0)[-4:], s or "")


def ref_view(kind, ref, kits_by_id):
    """(the kind word, the ref in his words, a paper id or None) -- a case's clinic ID to its last 4."""
    ref = ref or ""
    m = re.match(r"^paper (\d+)$", ref)
    if m:
        return kind, ref, int(m.group(1))
    m = re.match(r"^kit (\d+)$", ref)
    if m:
        return kind, "kit: %s" % kits_by_id.get(int(m.group(1)), "#" + m.group(1)), None
    m = re.match(r"^केस #(\d+):\s*(.*)$", ref, re.S)
    if m:
        rest = m.group(2)
        if " · " in rest:
            head, cid = rest.rsplit(" · ", 1)
            rest = "%s · …%s" % (head, cid.strip()[-4:])
        return ("case" if kind == "out" else kind), "case #%s · %s" % (m.group(1), rest), None
    m = re.match(r"^(main|rack|box|sbox) ?(\S*)$", ref)
    if m:
        return kind, shelf_en(m.group(1), m.group(2)), None
    return kind, _mask(ref), None


def _when(at):
    return ("%s-%s %s" % (at[8:10], at[5:7], at[11:16])) if at and len(at) >= 16 else (at or "")


def _hist_row(r, kits_by_id, tag=""):
    if tag == "open":                                                # S1693: the opening stock, no change against the old figure
        return [_when(r[2]), r[3] or "", "opening stock", None, r[6], "the one-time count", None, "open"]
    k, t, rid = ref_view(r[4], r[7], kits_by_id)
    return [_when(r[2]), r[3] or "", k, r[5], r[6], t, rid, tag]


def opening_marks(db, rows=None):
    """S1693: item id -> (the id of its opening count, the ids before it). The opening count is the line's first 'count' move since the
    one-time count began (ots.count1_since), carried through its re-types by the same person within a minute (the settled number).
    A line not counted since then has no opening (absent)."""
    since = _setting(db, "ots.count1_since")
    if not since:
        return {}
    if rows is None:
        rows = db.execute("SELECT id, item_id, at, who, kind, delta, qty_after, ref FROM ots_move ORDER BY item_id, id").fetchall()
    by = {}
    for r in sorted(rows, key=lambda x: (x[1], x[0])):
        by.setdefault(r[1], []).append(r)
    out = {}
    for iid, ms in by.items():
        first = next((i for i, m in enumerate(ms) if m[4] == "count" and (m[2] or "") >= since[:16]), None)
        if first is None:
            continue
        j = first
        while (j + 1 < len(ms) and ms[j + 1][4] == "count" and (ms[j + 1][3] or "") == (ms[j][3] or "")
               and _secs(ms[j][2], ms[j + 1][2]) is not None and 0 <= _secs(ms[j][2], ms[j + 1][2]) <= 60):
            j += 1
        out[iid] = (ms[j][0], {m[0] for m in ms[:j]})
    return out


def history_rows(db, iid=None):
    """item id -> rows newest first, as the page shows them; each row's last field 'open' / 'old' / '' (S1693)."""
    kits_by_id = {r[0]: r[1] for r in db.execute("SELECT id, name FROM ots_kit")}
    q = "SELECT id, item_id, at, who, kind, delta, qty_after, ref FROM ots_move"
    rows = db.execute(q + (" WHERE item_id=?" if iid else "") + " ORDER BY item_id, at DESC, id DESC", (iid,) if iid else ()).fetchall()
    om = opening_marks(db, rows)
    out = {}
    for r in rows:
        o = om.get(r[1])
        tag = ("open" if r[0] == o[0] else ("old" if r[0] in o[1] else "")) if o else ""
        out.setdefault(r[1], []).append(_hist_row(r, kits_by_id, tag))
    return out


def fold_moves(db, limit=40):
    """The last changes, with a re-type of the same line by the same person within a minute shown as one row (display only)."""
    kits_by_id = {r[0]: r[1] for r in db.execute("SELECT id, name FROM ots_kit")}
    raw = db.execute("SELECT m.id, m.item_id, m.at, m.who, m.kind, m.delta, m.qty_after, m.ref, i.name FROM ots_move m "
                     "JOIN ots_item i ON i.id=m.item_id ORDER BY m.at DESC, m.id DESC LIMIT ?", (limit * 8,)).fetchall()
    opens = {v[0] for v in opening_marks(db).values()}
    out = []
    for r in raw:
        prev = out[-1] if out else None
        if (prev and r[4] == "count" and prev["kind_raw"] == "count" and prev["item_id"] == r[1] and prev["who"] == (r[3] or "")
                and _secs(r[2], prev["first_at"]) is not None and 0 <= _secs(r[2], prev["first_at"]) <= 60):
            prev["chain"].insert(0, r[6])
            prev["base"] = (r[6] or 0) - (r[5] or 0)
            prev["first_at"] = r[2]
            prev["folded"] += 1
            prev["delta"] = (prev["qty_after"] or 0) - prev["base"]
            continue
        if len(out) >= limit:
            break
        k, t, rid = ref_view(r[4], r[7], kits_by_id)
        if r[0] in opens:                                            # S1693
            k, t, rid = "opening stock", "the one-time count", None
        out.append({"item_id": r[1], "at": r[2], "first_at": r[2], "when": _when(r[2]), "who": r[3] or "", "kind": k, "kind_raw": r[4],
                    "name": r[8], "delta": r[5], "qty_after": r[6], "ref": t, "rid": rid, "folded": 0, "chain": [r[6]],
                    "base": (r[6] or 0) - (r[5] or 0)})
    photos = {r[0] for r in db.execute("SELECT id FROM ots_receipt WHERE photo IS NOT NULL AND photo<>''")}
    for m in out:
        if m["rid"] and m["rid"] not in photos:
            m["rid"] = None
        if m["kind"] == "opening stock":
            m["delta"] = None
        m["chain"] = " → ".join("?" if x is None else str(x) for x in m["chain"])
    return out


def _stamp(x):
    """'YYYY-MM-DD HH:MM[:SS]' (the app's clock writes minutes) -> datetime, or None."""
    x = (x or "").strip()
    for f, n in (("%Y-%m-%d %H:%M:%S", 19), ("%Y-%m-%d %H:%M", 16)):
        try:
            return datetime.datetime.strptime(x[:n], f)
        except ValueError:
            continue
    return None


def _secs(a, b):
    """b - a in seconds for two stamps; None when either is not one."""
    ta, tb = _stamp(a), _stamp(b)
    return (tb - ta).total_seconds() if (ta and tb) else None


def _ep(name, **kw):
    try:
        return url_for(name, **kw) if name in AR.app.view_functions else None
    except Exception:                                                # noqa: BLE001
        return None


def _mod(name):
    m = sys.modules.get(name)
    return m if (m is not None and getattr(m, "MOUNTED", False)) else None


def count1_since(db):
    return _setting(db, "ots.count1_since") or None


def admin_view():
    db = AR.get_db()
    its = all_items(db)
    s = summary(db)
    cs = count_status(db, its)
    dm = _drums_mod()
    ds = dm.drums(db) if dm else []
    dpeople = {p["username"]: p for p in (dm.people(db) if dm else [])}
    speople = {p["username"]: p for p in people(db)}
    who = []
    for u in sorted(set(dpeople) | set(speople)):
        p = speople.get(u) or dpeople.get(u)
        who.append({"username": u, "display": p["display"] or u, "drums": u in dpeople, "store": u in speople})
    since0 = count1_since(db)
    hist = history_rows(db)
    photos = {r[0] for r in db.execute("SELECT id FROM ots_receipt WHERE photo IS NOT NULL AND photo<>''")}
    rows = []
    for it in its:
        hs = hist.get(it["id"], [])
        for h in hs[:HIST_INLINE]:
            if h[6] and h[6] not in photos:
                h[6] = None
        n, side = shelf_parts(it["place"], it["cell"])
        ca = it["counted_at"]
        rows.append({"id": it["id"], "n": it["name"], "cat": it["cat"] or "", "ck": cat_key(it["cat"]), "ce": cat_en(it["cat"]),
                     "s": it["supplier"] or "", "h": it["qty"], "m": it["minq"], "e": it["expiry"] or "", "el": it["exp_l"], "exp": it["exp"],
                     "st": it["st"], "p": it["place"] or "", "cl": it["cell"] or "", "pk": place_key(it["place"], it["cell"]),
                     "pw": shelf_en(it["place"], it["cell"]), "side": _SIDE_EN.get(side, "") if side else "",
                     "ct": ("%s-%s-%s" % (ca[8:10], ca[5:7], ca[2:4])) if ca else "never",
                     "nc": (it["cat"] or "") != IMPLANT_HI and (not ca or (since0 is not None and ca < since0)),
                     "hist": hs[:HIST_INLINE], "hn": len(hs)})
    fc = {"all": len(rows), "order": sum(1 for r in rows if r["st"] in ("out", "low", "expired")),
          "exp": sum(1 for r in rows if r["exp"] in ("expired", "soon")), "nc": sum(1 for r in rows if r["nc"]),
          "np": sum(1 for r in rows if not r["p"])}
    seen = {k for k, _h, _e in CAT_EN}
    gcat = [[k, en, CAT_NOTE.get(k, ""), False] for k, _hi, en in CAT_EN]
    for r in rows:
        if r["ck"] not in seen:
            seen.add(r["ck"])
            gcat.append([r["ck"], r["ce"], "", False])
    gplace = [["sbox", "Suture box", "", False], ["box", "Injection box", "", False]]
    for p, a in (("main", "Iron almirah"), ("rack", "OT almirah")):
        for i in (1, 2, 3):
            gplace.append(["%s|S%d" % (p, i), "%s · shelf %d%s" % (a, i, " (top)" if i == 1 else ""),
                           "left · middle · right — put lines here from a row’s shelf field or the count page" if p == "rack" else "", p == "rack"])
        gplace.append(["%s|" % p, "%s · shelf not given" % a, "", False])
    gplace.append(["", "No shelf yet", "the staff place them on the count page, step 2", False])
    order = [[sup or "No supplier set", [it["id"] for it in grp]] for sup, grp in to_order(its)]
    cat_opts = [(k, hi, en) for k, hi, en in CAT_EN]
    shelves = [["", "— no shelf —"], ["sbox|", "Suture box"], ["box|B", "Injection box"]]
    for p, a in (("main", "Iron almirah"), ("rack", "OT almirah")):
        for lv, i in (("T", 1), ("M", 2), ("L", 3)):
            for sd in ("L", "M", "R"):
                shelves.append(["%s|%s-%s" % (p, sd, lv), "%s · shelf %d · %s" % (a, i, _SIDE_EN[sd])])
    data = {"items": rows, "gcat": gcat, "gplace": gplace, "order": order, "post": url_for("ots_item_post"),
            "hist": url_for("ots_item_history", iid=0), "paper": url_for("ots_paper", rid=0),
            "cats": [[hi, en] for _k, hi, en in CAT_EN], "shelves": shelves}
    # the status strip and the folded lines
    d_ok = sum(1 for d in ds if d["check"] and not d["short_n"])
    d_dated = sum(1 for d in ds if d["ac_day"])
    d_late = sum(1 for d in ds if d["ac_day"] and d["ac_late"])
    tiles = []
    if dm:
        tiles.append(("Drums complete", "%d / %d" % (d_ok, len(ds)), "ok" if (ds and d_ok == len(ds)) else ""))
        tiles.append(("Autoclave", "not entered" if not d_dated else ("%d overdue" % d_late if d_late else "all in date"),
                      "warn" if not d_dated else ("bad" if d_late else "ok")))
    tiles += [("Items out", s["out"], "bad" if s["out"] else "ok"), ("Below minimum", s["below_min"], "warn" if s["below_min"] else "ok"),
              ("Expired lots", s["expired"], "bad" if s["expired"] else "ok"),
              ("Kit to make", len(s["kits_to_make"]), "bad" if s["kits_to_make"] else "ok")]
    ks = kits(db)
    kl = db.execute("SELECT at, who FROM ots_kit_log WHERE act='made' ORDER BY at DESC, id DESC LIMIT 1").fetchone()
    dth = None
    oc = _mod("ot_cases")
    if oc is not None:
        try:
            o = oc.open_rows(db)
            old = ""
            if o:
                try:
                    dd = (_today() - datetime.datetime.strptime(o[0]["at"][:10], "%Y-%m-%d").date()).days
                    old = " · oldest %d day%s" % (dd, "" if dd == 1 else "s")
                except ValueError:
                    old = ""
            dth = {"n": len(o), "old": old}
        except Exception as ex:                                      # noqa: BLE001
            print("S1689 dth line: %s" % ex, file=sys.stderr)
    lib = None
    ol = _mod("ot_library_link")
    if ol is not None:
        try:
            c = ol.counts(db)
            names = [r[0] for r in db.execute("SELECT name FROM ots_item WHERE active=1 AND COALESCE(lib_how,'')='' ORDER BY sort, id LIMIT 4")]
            lib = {"linked": c["auto"] + c["his"], "none": c["none"], "todo": c["todo"],
                   "names": ", ".join(names) + (" …" if c["todo"] > len(names) else "")}
        except Exception as ex:                                      # noqa: BLE001
            print("S1689 master list line: %s" % ex, file=sys.stderr)
    links = {"portal": AR._site(AR.S440_HUB_PATH) if hasattr(AR, "_site") else None, "drums": _ep("otd_admin") if dm else None,
             "dth": _ep("s1581_admin") if oc is not None else None, "lib": _ep("s1577_library") if ol is not None else None,
             "users": AR._site("/portal/users") if hasattr(AR, "_site") else None}
    related = []
    for u, t, sub in ((links["drums"], "Drums", "drum and pack lists, autoclave, photos"),
                      (_ep("ots_kit_edit"), "Kits — add and edit", "the package kits kept ready"),
                      (links["dth"], "Taken from DTH pharmacy", "cases and the record of what is settled"),
                      (links["lib"], "OT master list", "the library and what each store line is linked to"),
                      (_ep("ots_find"), "Item dhoondhein", "the staff's by-shelf finder (Hindi)"),
                      ((_ep("s551_month") + "#s551switches") if _ep("s551_month") else None, "Switches", "ots.on · ots.count1 · drums, on the Switches card"),
                      (links["users"], "Users", "portal logins for the people on this page"),
                      (_ep("s634_page"), "Procedure room", "the other stock page")):
        if u:
            related.append({"u": u, "t": t, "s": sub})
    oldest_l = ""
    if cs["oldest"]:
        try:
            oldest_l = datetime.date.fromisoformat(cs["oldest"]).strftime("%d-%b-%y")
        except ValueError:
            oldest_l = cs["oldest"]
    return AR.page(ADMIN_TPL, items=rows, fc=fc, cs=cs, oldest_l=oldest_l, tiles=tiles, data=_js(data), cat_opts=cat_opts,
                   has_drums=bool(dm), drums=ds, d_checked=sum(1 for d in ds if d["check"]), d_dated=d_dated, d_late=d_late,
                   d_per=dm.period(db) if dm else 7, kits=ks, kits_ready=sum(1 for k in ks if not k["todo"]),
                   kit_last=({"at": kl[0], "who": kl[1]} if kl else None), dth=dth, lib=lib, links=links, related=related,
                   exp_days=expiry_days(db), who=who, moves=fold_moves(db),
                   sups=sorted({it["supplier"] for it in its if it["supplier"]}),
                   today=_today().strftime("%a %d-%m-%Y"), flow=AR._flow("OT — your page"))


def item_history(iid):
    """GET /ot/store/admin/item/<id>/history -- his login only, read-only: the whole ots_move list of one line, newest first."""
    db = AR.get_db()
    r = db.execute("SELECT id, name FROM ots_item WHERE id=?", (iid,)).fetchone()
    if not r:
        return jsonify(ok=False, error="no such line"), 404
    rows = history_rows(db, iid).get(iid, [])
    photos = {x[0] for x in db.execute("SELECT id FROM ots_receipt WHERE photo IS NOT NULL AND photo<>''")}
    for h in rows:
        if h[6] and h[6] not in photos:
            h[6] = None
    return jsonify(ok=True, id=r[0], name=r[1], n=len(rows), rows=rows)


def settings_post():
    db = AR.get_db()
    f = request.form
    n = _int(f.get("count_days"), 1, 365)
    if n:
        _set(db, "ots.count_days", n)
    n = _int(f.get("expiry_days"), 1, 730)
    if n:
        _set(db, "ots.expiry_days", n)
    n = _int(f.get("autoclave"), 1, 365)
    if n and _drums_mod():
        _set(db, "otd.period", n)
    db.commit()
    return redirect(url_for("ots_admin"))


def shelf_ok(p, c):
    """A place his edit form may set: every shelf of the walk, the OT almirah's 3 x 3 (S1689), the count page's iron almirah
    shelves 1-3, and a place with no shelf -- the suture box among them (before S1689 a save of a suture line wiped its box)."""
    return ((p, c) in SHELF_CELLS or (p in ("main", "rack", "box", "sbox") and not c)
            or (p == "main" and c in ("S1", "S2", "S3")))


def item_post():
    db = AR.get_db()
    f = request.form
    act = f.get("act")
    now, who = _now(), _who()
    name = re.sub(r"\s+", " ", (f.get("name") or "")).strip()[:120]
    minq = _int(f.get("minq"), 0, 9999)
    if act == "add" and name:
        mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM ots_item").fetchone()[0]
        db.execute("INSERT INTO ots_item(name, cat, supplier, minq, sort, updated_at, updated_by) VALUES(?,?,?,?,?,?,?)",
                   (name, (f.get("cat") or "").strip()[:60] or None, (f.get("supplier") or "").strip()[:60] or None, minq, mx + 1, now, who))
    elif act == "edit":
        iid = _int(f.get("iid"), 1, 10 ** 9)
        if iid and name:
            p, _sep, c = (f.get("shelf") or "").partition("|")
            if p and not shelf_ok(p, c):
                p, c = "", ""
            db.execute("UPDATE ots_item SET name=?, cat=?, supplier=?, minq=?, place=?, cell=?, updated_at=?, updated_by=? WHERE id=?",
                       (name, (f.get("cat") or "").strip()[:60] or None, (f.get("supplier") or "").strip()[:60] or None, minq,
                        p or None, c or None, now, who, iid))
    elif act == "remove":
        iid = _int(f.get("iid"), 1, 10 ** 9)
        if iid:
            db.execute("UPDATE ots_item SET active=0, updated_at=?, updated_by=? WHERE id=?", (now, who, iid))
    db.commit()
    return redirect(url_for("ots_admin"))


def people_post():
    db = AR.get_db()
    f = request.form
    uname = (f.get("username") or "").strip().lower()[:40]
    if f.get("act") == "add" and uname:
        disp = (f.get("display") or uname).strip()[:60]
        db.execute("INSERT OR IGNORE INTO ots_people(username, display, active, added_at, added_by) VALUES(?,?,1,?,?)",
                   (uname, disp, _now(), _who()))
        db.execute("UPDATE ots_people SET display=?, active=1 WHERE username=?", (disp, uname))
    elif f.get("act") == "remove" and uname:
        db.execute("UPDATE ots_people SET active=0 WHERE username=?", (uname,))
    db.commit()
    return redirect(url_for("ots_admin"))


def kit_edit_view():
    db = AR.get_db()
    tpls = [{"id": r[0], "name": r[1], "n": len(json.loads(r[2] or "[]"))} for r in
            db.execute("SELECT id, name, lines FROM ots_tpl WHERE used=0 ORDER BY id")]
    return AR.page(KITEDIT_TPL, kits=kits(db), items=all_items(db), tpls=tpls, flow=AR._flow("Kits — add and edit", url_for("ots_admin")))


def kit_post():
    db = AR.get_db()
    f = request.form
    act = f.get("act")
    name = re.sub(r"\s+", " ", (f.get("name") or "")).strip()[:80]
    if act == "add" and name:
        mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM ots_kit").fetchone()[0]
        db.execute("INSERT INTO ots_kit(name, keep, ready, used_for, sort) VALUES(?,?,0,?,?)",
                   (name, _int(f.get("keep"), 0, 20, 1), (f.get("used_for") or "").strip()[:120], mx + 1))
    elif act == "edit":
        kid = _int(f.get("kid"), 1, 10 ** 9)
        if kid and name:
            db.execute("UPDATE ots_kit SET name=?, keep=?, ready=?, used_for=? WHERE id=?",
                       (name, _int(f.get("keep"), 0, 20, 1), _int(f.get("ready"), 0, 20, 0), (f.get("used_for") or "").strip()[:120], kid))
    elif act == "remove":
        kid = _int(f.get("kid"), 1, 10 ** 9)
        if kid:
            db.execute("UPDATE ots_kit SET active=0 WHERE id=?", (kid,))
    elif act in ("line_add", "line_edit"):
        iid = _int(f.get("item_id"), 1, 10 ** 9)
        if iid and not db.execute("SELECT 1 FROM ots_item WHERE id=? AND active=1", (iid,)).fetchone():
            iid = None
        lname = re.sub(r"\s+", " ", (f.get("name") or "")).strip()[:120]
        if iid and not lname:
            lname = db.execute("SELECT name FROM ots_item WHERE id=?", (iid,)).fetchone()[0]
        q = _int(f.get("qty"), 1, 999, 1)
        if act == "line_add":
            kid = _int(f.get("kid"), 1, 10 ** 9)
            if kid and lname:
                mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM ots_kit_item WHERE kit_id=?", (kid,)).fetchone()[0]
                db.execute("INSERT INTO ots_kit_item(kit_id, name, item_id, qty, sort) VALUES(?,?,?,?,?)", (kid, lname, iid, q, mx + 1))
        else:
            lid = _int(f.get("lid"), 1, 10 ** 9)
            if lid and lname:
                db.execute("UPDATE ots_kit_item SET name=?, item_id=?, qty=? WHERE id=?", (lname, iid, q, lid))
    elif act == "line_remove":
        lid = _int(f.get("lid"), 1, 10 ** 9)
        if lid:
            db.execute("UPDATE ots_kit_item SET active=0 WHERE id=?", (lid,))
    elif act == "tpl":
        tid = _int(f.get("tid"), 1, 10 ** 9)
        r = db.execute("SELECT name, lines FROM ots_tpl WHERE id=? AND used=0", (tid,)).fetchone() if tid else None
        if r:
            mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM ots_kit").fetchone()[0]
            kid = db.execute("INSERT INTO ots_kit(name, keep, ready, used_for, sort) VALUES(?,?,0,?,?)",
                             (r[0], 0, "from your sheet", mx + 1)).lastrowid
            for li, (ln, q) in enumerate(json.loads(r[1] or "[]")):
                m = db.execute("SELECT id FROM ots_item WHERE active=1 AND lower(name)=lower(?)", (ln,)).fetchone()
                db.execute("INSERT INTO ots_kit_item(kit_id, name, item_id, qty, sort) VALUES(?,?,?,?,?)",
                           (kid, ln, m[0] if m else None, _int(q, 1, 999, 1), li + 1))
            db.execute("UPDATE ots_tpl SET used=1 WHERE id=?", (tid,))
    db.commit()
    return redirect(url_for("ots_kit_edit"))


def api_summary():
    return jsonify(summary(AR.get_db()))


# ------------------------------------------------------------------------------------------------- the one menu (owner / manager)
def menu_items(role):
    out = []
    try:
        db = AR.get_db()
        if role == "owner":
            out.append(("ots_admin", "OT store", url_for("ots_admin")))
        elif role == "manager" and staff_on(db):
            out.append(("ots_home", "OT store", url_for("ots_home")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


def init(ar):
    """Called once, by the S1564 block at the foot of asset_register.py."""
    global AR, MOUNTED
    AR = ar
    ensure_at_mount(ar.DB_PATH)
    app = ar.app
    r = app.add_url_rule
    r("/ot/store", "ots_home", _gate()(home_view))
    r("/ot/store/find", "ots_find", _gate()(find_view))
    r("/ot/store/count", "ots_count", _gate()(count_view))
    r("/ot/store/count/save", "ots_count_save", _gate()(count_save), methods=["POST"])
    r("/ot/store/in", "ots_in", _gate()(in_view), methods=["GET", "POST"])
    r("/ot/store/use", "ots_use", _gate()(use_view), methods=["GET", "POST"])
    r("/ot/store/kits", "ots_kits", _gate()(kits_view))
    r("/ot/store/kits/<int:kid>", "ots_kit", _gate()(kit_view))
    r("/ot/store/kits/<int:kid>/make", "ots_kit_make", _gate()(kit_make), methods=["POST"])
    r("/ot/store/kits/<int:kid>/give", "ots_kit_give", _gate()(kit_give), methods=["POST"])
    r("/ot/store/paper/<int:rid>", "ots_paper", _gate()(paper_view))
    r("/ot/store/admin", "ots_admin", _gate(owner_only=True)(admin_view))
    r("/ot/store/admin/settings", "ots_settings", _gate(owner_only=True)(settings_post), methods=["POST"])
    r("/ot/store/admin/item", "ots_item_post", _gate(owner_only=True)(item_post), methods=["POST"])
    r("/ot/store/admin/people", "ots_people_post", _gate(owner_only=True)(people_post), methods=["POST"])
    r("/ot/store/admin/kits", "ots_kit_edit", _gate(owner_only=True)(kit_edit_view))
    r("/ot/store/admin/item/<int:iid>/history", "ots_item_history", _gate(owner_only=True)(item_history))       # S1689, read-only
    r("/ot/store/admin/kit", "ots_kit_post", _gate(owner_only=True)(kit_post), methods=["POST"])
    r("/ot/store/api/summary", "ots_api", _gate()(api_summary))
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register("ots.on", "OT store and kits for the team", "Stock & procedure room",
                        "Shavez, Awdhesh, Bhati and the logins on your list open the OT store, its count and the package kits.", "off")
    except Exception as _ex:                                         # noqa: BLE001
        print("S1564 switch: %s" % _ex, file=sys.stderr)
    MOUNTED = True
    return VERSION
