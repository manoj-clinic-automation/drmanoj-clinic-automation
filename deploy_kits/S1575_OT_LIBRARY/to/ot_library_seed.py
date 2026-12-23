"""ot_library_seed.py -- S1575_OT_LIBRARY (the parent, S765, 23-Dec-2026). The OT order-set library's first contents, copied from his
rulings page (https://claude.ai/artifact/AxH86VNpjhuxsmhrMbvjG4, 'OT medicines -- the master list', read 21:5x IST 23-Dec: the M list,
the 48 rulings, no x_* edits saved) and the screens he OK'd (https://claude.ai/artifact/6oNfSN16hUVECUYHP9M7cM: brands as screen 6, the
Hindi lines as screens 3 and 7). Read ONCE, at the library's first opening, by ot_library.ensure(); after that the library is what he edits.
No patient, no number, no clinic ID. Four columns everywhere: TPA . Paying . Package . Ayushman."""

# ---- the items: name -> (form, unit, brand TPA/paying, brand package/Ayushman, store brand, generic, kind)
# form: injection . tablet . spray . fluid . consumable  (his screen 6 tabs)  --  kind: medicine . consumable . implant . K-wire (the Scan App)
# unit: strip . vial . ampoule . bottle . piece . box (the Scan App's units). Every value is editable on his page.
def _i(form, unit, tpa="", pkg="", store=0, generic="", kind=None):
    return {"form": form, "unit": unit, "tpa": tpa, "pkg": pkg, "store": store, "generic": generic,
            "kind": kind or ("consumable" if form == "consumable" else "medicine")}


ITEMS = {
    # IV fluids
    "NS 1 L": _i("fluid", "bottle", generic="Normal saline 1 L (plastic)"),
    "DNS / RL 1 L": _i("fluid", "bottle"),
    "RL 1 L": _i("fluid", "bottle", generic="Ringer lactate 1 L"),
    "NS / RL 1 L": _i("fluid", "bottle"),
    "NS 3 L": _i("fluid", "bottle", generic="Normal saline 3 L (irrigation)"),
    "Irrigation fluid 3 L": _i("fluid", "bottle"),
    "NS 100 ml": _i("fluid", "bottle"),
    "PCM 100 ml": _i("fluid", "bottle", generic="Paracetamol infusion 100 ml"),
    # injections (screen 6 brands first)
    "Pantoprazole injection": _i("injection", "vial", "Pantop", "", 1, "Pantoprazole injection (PPI)"),
    "Ranitidine injection": _i("injection", "ampoule", "Aciloc", "", 1, "Ranitidine injection"),
    "Diclofenac injection": _i("injection", "ampoule", "Dynapar", "Dynarest aqua", 1, "Diclofenac injection"),
    "Amikacin 500 injection": _i("injection", "vial", "Amikacin 500", "Mikatax 500", 1, "Amikacin 500 injection"),
    "Tobramycin 80 injection": _i("injection", "vial", "Vintob 80", "Vintob 80", 0, "Tobramycin 80 injection"),
    "Antibiotic slot 1": _i("injection", "vial", "Vinbactum DS \u00b7 Vintaz 4.5 g \u00b7 Qbact 1.5 g", "Qbact 1.5 g", 0,
                            "Antibiotic slot 1 injection (Vinbactum DS, Vintaz 4.5 g or Qbact 1.5 g)"),
    "Antibiotic slot 2": _i("injection", "vial", "Amikacin 500 \u00b7 Vintob 80", "Amikacin 500 \u00b7 Vintob 80", 0,
                            "Antibiotic slot 2 injection (Amikacin 500 or Vintob 80)"),
    "Ondansetron injection": _i("injection", "ampoule", "Ondem", "Ondem", 0, "Ondansetron injection"),
    "Tramadol injection": _i("injection", "ampoule", "Tramazac 2 ml", "Tramazac 2 ml", 0, "Tramadol 2 ml injection"),
    "Butrum 2 mg": _i("injection", "ampoule", generic="Butorphanol 2 mg injection"),
    "Lox 2% ADR": _i("injection", "vial", generic="Lignocaine 2% with adrenaline injection"),
    "Anawin plain": _i("injection", "vial", generic="Bupivacaine 0.5% plain injection"),
    "Anawin Heavy": _i("injection", "ampoule", generic="Bupivacaine heavy (spinal) injection"),
    "Periset": _i("injection", "ampoule"),
    "Mizolam": _i("injection", "ampoule"),
    "DW 5 ml": _i("injection", "ampoule", generic="Distilled water 5 ml"),
    "Profol": _i("injection", "vial"),
    "Glycopyrrolate": _i("injection", "ampoule"),
    "Atropine": _i("injection", "ampoule"),
    "Primacort 100": _i("injection", "vial"),
    "Avil": _i("injection", "ampoule"),
    "Termin": _i("injection", "ampoule"),
    "Inj Pause": _i("injection", "ampoule"),
    "Inj Clonion": _i("injection", "ampoule"),
    "Supacef 750": _i("injection", "vial"),
    "Ropivacaine (Themis)": _i("injection", "vial"),
    "Bupivacaine 0.5% vial": _i("injection", "vial"),
    "Themicaine ADR": _i("injection", "vial"),
    "Deriphyllin": _i("injection", "ampoule"),
    "Dexona": _i("injection", "ampoule"),
    "CRX 1 g": _i("injection", "vial", generic="Ceftriaxone 1 g injection"),
    # consumables
    "IV cannula 20": _i("consumable", "piece", "Viggo 20", "", 0, "IV cannula 20"),
    "Cannula fixator": _i("consumable", "piece", "Canofix", "", 0, "Cannula fixator (cath fix)"),
    "IV set": _i("consumable", "piece"),
    "LP needle 26": _i("consumable", "piece"),
    "Syringe 10 ml": _i("consumable", "piece"),
    "Syringe 5 ml": _i("consumable", "piece"),
    "Syringe 3 ml": _i("consumable", "piece"),
    "50 ml syringe": _i("consumable", "piece"),
    "Betadine scrub": _i("consumable", "bottle"),
    "Betadine lotion": _i("consumable", "bottle"),
    "Bandage 6 inch": _i("consumable", "piece"),
    "Transpore 2 inch": _i("consumable", "piece"),
    "Ethilon 3336": _i("consumable", "piece"),
    "Chromic No.1 (RB)": _i("consumable", "piece"),
    "Chromic 1-0 (RB)": _i("consumable", "piece"),
    "Vicryl VP2352": _i("consumable", "piece"),
    "Vicryl No.1": _i("consumable", "piece"),
    "Ethibond No.5": _i("consumable", "piece"),
    "Romovac 16": _i("consumable", "piece"),
    "Gloves ortho No.7": _i("consumable", "piece", "Nulife", "", 1, "Gloves ortho No.7"),
    "Iodrape / IO drape large": _i("consumable", "piece", generic="Iodrape Surgiwear 60\u00d745 (IO drape large)"),
    "Cling drape (Surgiwear)": _i("consumable", "piece"),
    "Large sheet (Surgiwear)": _i("consumable", "piece"),
    "Ioban": _i("consumable", "piece"),
    "Ioban 22\u00d717": _i("consumable", "piece"),
    "Sterilium 500 ml": _i("consumable", "bottle"),
    "Hydrogen peroxide 100 ml": _i("consumable", "bottle"),
    "Gown": _i("consumable", "piece"),
    "G-dress No.20": _i("consumable", "piece"),
    "Barrier kit": _i("consumable", "piece"),
    "Mops": _i("consumable", "piece"),
    "Plain sheet": _i("consumable", "piece"),
    "Plain towel": _i("consumable", "piece"),
    "Hip U-drape": _i("consumable", "piece"),
    "Stockinette 8 cm": _i("consumable", "piece"),
    "Cement gun": _i("consumable", "piece"),
    "Pulse lavage": _i("consumable", "piece"),
    "Suction set": _i("consumable", "piece"),
    "Skin stapler": _i("consumable", "piece"),
    "Sponges": _i("consumable", "piece"),
    "Cautery": _i("consumable", "piece"),
    "Cautery pencil": _i("consumable", "piece"),
    "Suction machine": _i("consumable", "piece"),
    "System 1": _i("consumable", "piece"),
    "Knee immobiliser": _i("consumable", "piece"),
    "Knee brace": _i("consumable", "piece"),
    "Epidural kit 18": _i("consumable", "piece"),
    "Vaccu suction": _i("consumable", "piece"),
    "TURP set": _i("consumable", "piece"),
    "Camera cover": _i("consumable", "piece"),
    # take-home medicines (discharge sets); generics from screen 6 where it gave one
    "Pantocid DSR": _i("tablet", "strip", "Pantocid DSR", "Pantocid DSR", 0, "Pantoprazole + domperidone SR"),
    "Pantocid L": _i("tablet", "strip"),
    "Pantawin D": _i("tablet", "strip"),
    "Patopan DSR": _i("tablet", "strip"),
    "Panum L": _i("tablet", "strip"),
    "Aciloc 300": _i("tablet", "strip"),
    "Nutrolin B": _i("tablet", "strip", generic="Nutrolin B (capsule)"),
    "Ceftum 500": _i("tablet", "strip", "Ceftum 500", "Ceftum 500", 0, "Cefuroxime 500"),
    "Augmentin Duo 1 g": _i("tablet", "strip", "Augmentin Duo 1 g", "Augmentin Duo 1 g", 0, "Amoxicillin-clavulanate 1 g"),
    "Ketorol DT": _i("tablet", "strip", "Ketorol DT", "Ketorol DT", 0, "Ketorolac DT"),
    "Enzomac Plus": _i("tablet", "strip"),
    "Tryvax D": _i("tablet", "strip"),
    "Calflip CQ": _i("tablet", "strip"),
    "Crocal": _i("tablet", "strip"),
    "Bio D3 max": _i("tablet", "strip"),
    "Gem K2 7": _i("tablet", "strip"),
    "Vfer 500": _i("tablet", "strip"),
    "Optifenac TBR": _i("tablet", "strip"),
    "Fora BC": _i("tablet", "strip"),
    "Combiflam": _i("tablet", "strip"),
    "Calten D": _i("tablet", "strip"),
    "Calten D 500": _i("tablet", "strip"),
    "Lupical": _i("tablet", "strip"),
    "Dologesic SP": _i("tablet", "strip"),
    "Rovic DSR": _i("tablet", "strip"),
    "Narcogen forte": _i("tablet", "strip"),
    "Defcort 6": _i("tablet", "strip"),
    "Defvax 6": _i("tablet", "strip"),
    "Neugaba M": _i("tablet", "strip"),
    "Tyro BR": _i("tablet", "strip"),
    "Pregahype NT": _i("tablet", "strip"),
    "Volitra APS spray": _i("spray", "bottle", "Volitra APS", "Volitra APS", 0, "Diclofenac gel spray"),
    "Protico plus": _i("spray", "bottle", generic="Protico plus (powder)"),
    "Vintaz P 4.5": _i("injection", "vial"),
    "Mikatax 500": _i("injection", "vial"),
}

# ---- the sets. A line: (item or None, note / words, cells). cells: 4-tuple for 'four' sets, qty for 'kit', (freq, qty, hindi, checked)
# for 'discharge', None for 'list'. A line with an item prints the item; the note is printed beside it.
Y = ("1", "1", "1", "1")
O = ("1", "opt", "opt", "opt")
D = ("\u2014", "\u2014", "\u2014", "\u2014")
TPA_ONLY = lambda n: (n, "\u2014", "\u2014", "\u2014")   # noqa: E731

SETS = [
    # ---------------- OT lists by operation
    dict(id="base", kind="base", name="Every case (base list)", note="Package follows Paying wherever you have not said otherwise. "
         "Glove type and count can be changed on every case.", lines=[
        ("NS 1 L", "plastic", Y), ("DNS / RL 1 L", "", Y), ("IV cannula 20", "", Y), ("Cannula fixator", "", Y), ("IV set", "", Y),
        ("Antibiotic slot 1", "Vinbactum DS, Vintaz 4.5 g or Qbact 1.5 g", Y), ("Antibiotic slot 2", "Amikacin 500 or Vintob 80", Y),
        ("LP needle 26", "not upper limb, clavicle", Y), ("Anawin Heavy", "spinal; not upper limb, clavicle", Y), ("Lox 2% ADR", "", Y),
        ("Anawin plain", "", Y),
        ("Syringe 10 ml", "", ("5", "5", "5", "2")), ("Syringe 5 ml", "", ("5", "5", "5", "5")), ("DW 5 ml", "", ("5", "5", "5", "5")),
        ("Betadine scrub", "", ("2", "2", "2", "1")), ("Betadine lotion", "", Y), ("Bandage 6 inch", "", ("6", "6", "6", "2")),
        ("Transpore 2 inch", "", ("1", "1", "1", "\u2014")),
        ("Ethilon 3336", "", ("2", "2", "2", "2")), ("Chromic No.1 (RB)", "THR: 2", Y), ("Chromic 1-0 (RB)", "", Y),
        ("Vicryl VP2352", "", ("1", "1", "1", "\u2014")), ("Romovac 16", "open cases", Y),
        ("Butrum 2 mg", "", Y), ("Tramadol injection", "", Y), ("Diclofenac injection", "", Y), ("Periset", "", ("1", "1", "1", "\u2014")),
        ("Mizolam", "", ("1", "1", "1", "\u2014")),
        ("Gloves ortho No.7", "ordinary case (type and count can be changed)", ("8", "6", "6", "6, or as staff choose")),
        ("Gloves ortho No.7", "hip or knee replacement (type and count can be changed)", ("10", "10", "10", "as staff choose")),
        ("Iodrape / IO drape large", "", TPA_ONLY("1")), ("Cling drape (Surgiwear)", "", TPA_ONLY("1")),
        ("Large sheet (Surgiwear)", "", TPA_ONLY("2")), ("Ioban", "", TPA_ONLY("1")), ("Sterilium 500 ml", "", TPA_ONLY("1")),
        ("Gown", "", TPA_ONLY("3")), ("G-dress No.20", "", TPA_ONLY("2"))]),
    dict(id="ga", kind="ga", name="Under GA (ticked when needed)", note="Added to any kind only when the box is ticked.", lines=[
        ("Profol", "", ("2", "2", "2", "2")), ("Glycopyrrolate", "", ("5", "5", "5", "5")), ("Atropine", "", ("5", "5", "5", "5")),
        ("Primacort 100", "", ("2", "2", "2", "2")), ("Avil", "", ("2", "2", "2", "2")), ("Termin", "", Y)]),
    dict(id="viral", kind="viral", name="Viral positive (ticked when needed)", note="Added to any kind only when the box is ticked.", lines=[
        ("Barrier kit", "", Y), ("Mops", "", ("5", "5", "5", "5")), ("Plain sheet", "", ("2", "2", "2", "2")),
        ("Plain towel", "", ("2", "2", "2", "2")), ("Gown", "", ("5", "5", "5", "5"))]),
    dict(id="op_lowerlimb", kind="op", name="Lower limb", operation="Lower limb", note="On top of the base list.", lines=[
        ("RL 1 L", "extra", Y)]),
    dict(id="op_upperlimb", kind="op", name="Upper limb", operation="Upper limb", note="On top of the base list.", lines=[
        (None, "No spinal kit (LP needle 26 and Anawin Heavy left out)", D)]),
    dict(id="op_clavicle", kind="op", name="Clavicle", operation="Clavicle", note="On top of the base list.", lines=[
        (None, "No spinal kit (LP needle 26 and Anawin Heavy left out)", D), ("Ethibond No.5", "", Y)]),
    dict(id="op_thr", kind="op", name="THR \u2014 Total Hip Replacement", operation="THR", note="On top of the base list. 'opt' = on "
         "the list unticked; staff add it with one tap. THR extras: TPA always, optional for the rest.", lines=[
        ("NS / RL 1 L", "extra", Y), ("Ethibond No.5", "", Y), ("Hip U-drape", "", Y), ("Stockinette 8 cm", "", Y), ("Cement gun", "", Y),
        ("Pulse lavage", "", Y), ("Ioban 22\u00d717", "", Y), ("Suction set", "", Y), ("Skin stapler", "", Y),
        ("Inj Pause", "", ("2", "2", "2", "2")), ("Inj Clonion", "", Y), ("Hydrogen peroxide 100 ml", "", Y),
        ("Irrigation fluid 3 L", "THR extras", O), ("NS 1 L", "THR extras: plastic bottle", ("2", "opt", "opt", "opt")),
        ("Sponges", "THR extras", ("10", "opt", "opt", "opt")), ("Gown", "THR extras", ("5", "opt", "opt", "opt")),
        ("Cautery", "THR extras", O), ("Suction machine", "THR extras", O), ("System 1", "THR extras", O),
        ("Knee immobiliser", "THR extras", O)]),
    dict(id="op_tkr", kind="op", name="TKR \u2014 Total Knee Replacement", operation="TKR", note="On top of the base list. 'opt' = on the "
         "list unticked. TKR additions: always for TPA, optional for the rest.", lines=[
        ("Epidural kit 18", "", Y), ("Iodrape / IO drape large", "", Y), ("Skin stapler", "", Y), ("Vaccu suction", "", Y),
        ("Ethibond No.5", "", O), ("RL 1 L", "", O), ("Knee brace", "", O), ("Cautery pencil", "", O), ("Vicryl No.1", "", O),
        ("Bupivacaine 0.5% vial", "", O), ("Themicaine ADR", "", O), ("Primacort 100", "", O), ("Deriphyllin", "", O),
        ("Dexona", "", ("2", "opt", "opt", "opt")), ("Hydrogen peroxide 100 ml", "", O)]),
    dict(id="op_acl", kind="op", name="Arthroscopy / ACL", operation="Arthroscopy / ACL", note="On top of the base list.", lines=[
        ("NS 3 L", "irrigation", ("3", "3", "3", "3")), ("TURP set", "", Y), ("Camera cover", "", Y),
        ("Cling drape (Surgiwear)", "", Y), ("Ethibond No.5", "", Y)]),
    dict(id="op_implant", kind="op", name="Implant removal", operation="Implant removal", note="On top of the base list.", lines=[
        (None, "The base list only", D)]),
    dict(id="infil", kind="infil", name="THR infiltration pack (ticked when used, THR only)",
         note="Ropivacaine now comes only with this pack, not on every THR.", lines=[
        ("Supacef 750", "", Y), ("NS 100 ml", "", Y), ("50 ml syringe", "", Y), ("Anawin plain", "0.5% plain", Y),
        ("Ropivacaine (Themis)", "", ("2", "2", "2", "2"))]),
    # ---------------- the kits (package always; Ayushman by choice)
    dict(id="kit_ot", kind="kit", name="OT kit", used_for="package_ayushman", note="What the OT staff and the anaesthetist need first.",
         lines=[("IV cannula 20", "", "1"), ("IV set", "", "1"), ("Cannula fixator", "cath fix", "1"), ("NS 1 L", "", "1"),
                ("Antibiotic slot 1", "Qbact 1.5 g or Vinbactum DS", "1"), ("Amikacin 500 injection", "", "1"), ("Lox 2% ADR", "", "1"),
                ("Anawin plain", "Anawin vial", "1"), ("Anawin Heavy", "", "1"), ("Syringe 10 ml", "", "2"), ("Syringe 5 ml", "", "5"),
                ("Betadine lotion", "", "1"), ("Betadine scrub", "", "1")]),
    dict(id="kit_admission", kind="kit", name="Admission kit", used_for="package_ayushman", note="", lines=[
        ("IV cannula 20", "", "1"), ("IV set", "", "1"), ("Cannula fixator", "cath fix", "1"), ("NS 1 L", "", "1"), ("CRX 1 g", "", "1"),
        ("Diclofenac injection", "1 ml", "1"), ("Ranitidine injection", "Aciloc", "1")]),
    dict(id="kit_day1", kind="kit", name="Day 1 kit (after the operation)", used_for="package_ayushman", note="", lines=[
        ("Ranitidine injection", "Aciloc", "2"), ("Diclofenac injection", "1 ml", "3"), ("Antibiotic slot 1", "Qbact", "2"),
        ("Amikacin 500 injection", "", "2"), ("Syringe 10 ml", "", "2"), ("Syringe 3 ml", "", "5"), ("Butrum 2 mg", "", "1"),
        ("PCM 100 ml", "", "1"), ("NS 1 L", "", "1")]),
    dict(id="kit_day2", kind="kit", name="Day 2 kit", used_for="package_ayushman", note="", lines=[
        ("Ranitidine injection", "Aciloc", "2"), ("Diclofenac injection", "1 ml", "3"), ("Antibiotic slot 1", "Qbact", "2"),
        ("Amikacin 500 injection", "", "2"), ("Syringe 10 ml", "", "2"), ("Syringe 3 ml", "", "5")]),
    # ---------------- before surgery
    dict(id="invest", kind="invest", name="Investigations", note="Ayushman includes Deendayal Upadhyay (Ayushman for government "
         "employees). Paying and package take the general list.", lines=[
        (None, "Hb / hemogram", ("hemogram", "general list", "general list", "Hb")), (None, "Creatinine / KFT", ("KFT", "\u2014", "\u2014", "creatinine")),
        (None, "LFT", ("yes", "\u2014", "\u2014", "\u2014")), (None, "Viral markers", ("yes", "\u2014", "\u2014", "\u2014")),
        (None, "HbA1c", ("yes", "\u2014", "\u2014", "\u2014")), (None, "POP package (pre-op profile)", ("\u2014", "yes", "yes", "\u2014")),
        (None, "X-ray chest PA", ("\u2014", "yes", "yes", "if needed")), (None, "ECG", ("\u2014", "yes", "yes", "if needed")),
        (None, "Physician opinion", ("\u2014", "after investigations", "after investigations", "if needed"))]),
    dict(id="preop", kind="preop", name="Pre-op orders", note="Package orders print the brands in our store; they change with stock.", lines=[
        (None, "IV fluids", ("NS 1 L + Ivit 1 pack; DNS 1 L + Calcium 1 amp (24 h)", "as TPA", "NS 1500 ml for patency", "\u2014")),
        (None, "Stomach cover", ("Pantop IV OD", "Pantop IV OD", "Aciloc or a PPI IV, brand as in our store", "Aciloc IV BD")),
        (None, "Antibiotic", ("Vinbactum DS IV BD + Vintob 80 IV BD", "as TPA", "Vinbactum DS IV BD + Mikatax 500 IV BD (store brand)",
                              "the two antibiotic slots")),
        (None, "Pain", ("Dynapar IV TDS; Tramazac 2 cc in NS 100 ml IV TDS; Butrum 2 mg IM SOS", "as TPA",
                        "Dynarest aqua 1 cc IM TDS (store brand)", "Diclofenac 1 cc IM TDS; Tramasure 2 ml IM SOS")),
        (None, "Instructions, every patient", ("Nil orally till further orders \u00b7 consent \u00b7 shift to OT in OT dress with all reports "
                                              "\u00b7 send all investigations \u00b7 diabetics: sugar at shifting told to the surgeon",
                                              "same", "same", "same"))]),
    dict(id="check_thr", kind="check", name="THR planning checklist", note="Ticked off case by case.", lines=[
        (None, "Investigations: hemogram \u00b7 viral markers \u00b7 LFT, KFT \u00b7 thyroid profile \u00b7 urine RM, culture if needed", None),
        (None, "Before: chest physio \u00b7 diet chart \u00b7 talk with MA Ahmad \u00b7 ask about antiplatelet medicines \u00b7 discuss with "
               "attendants \u00b7 pre-op investigations and fitness \u00b7 consent", None),
        (None, "Arrangements: OT sterilised \u00b7 DVT prophylaxis cost estimate \u00b7 glucometer for sugar charting \u00b7 one staff "
               "appointed for overall supervision", None)]),
    # ---------------- the ward after the operation
    dict(id="ward", kind="ward", name="Ward after the operation", note="Package cases use the four kits; an Ayushman case when you "
         "choose. TPA and paying cases get these post-op orders.", lines=[
        (None, "Stomach cover", ("Pantop", "Pantop", "Aciloc or a PPI, brand as in our store", "Aciloc")),
        (None, "Antibiotic", ("Vinbactum DS BD", "Vinbactum DS BD", "kits: Qbact", "kits: Qbact")),
        (None, "Second antibiotic", ("Vintob 80 as advised", "Vintob 80 as advised", "kits: Amikacin", "kits: Amikacin")),
        (None, "Pain", ("Dynapar / Tramadol SOS, Butrum 1 mg", "Dynapar / Tramadol SOS, Butrum 1 mg", "kits: Diclofenac, Butrum",
                        "kits: Diclofenac, Butrum")),
        (None, "Kits (admission, OT, day 1, day 2)", ("\u2014", "\u2014", "always", "when you choose"))]),
    # ---------------- emergency
    dict(id="emergency", kind="emergency", name="Emergency", note="The same for every patient.", lines=[
        (None, "Trauma protocol, given at once: Inj Dynapar \u00b7 Inj Pantop \u00b7 Inj Ondem \u00b7 Inj Tramadol 2 ml in NS 100 ml \u00b7 "
               "Butrum 1 mg IV slow in 5 ml DW", ("yes", "yes", "yes", "yes")),
        (None, "Emergency ward list: the five above + IV set, cannula, NS 100 ml", ("yes", "yes", "yes", "yes")),
        (None, "Anaesthetist's injection box: 19 drugs, kept and counted in the OT store", ("yes", "yes", "yes", "yes"))]),
    # ---------------- vendor sets
    dict(id="vendor_distal_humerus", kind="vendor", name="Distal humerus", operation="Distal humerus", vendor="", lines=[
        (None, t, None) for t in ("4 mm cannulated cancellous screw set", "6.5 mm cancellous screw set", "Herbert screw set", "K-wires",
                                  "3.5 mm recon plate", "Lateral LCP without support", "Lateral LCP with support", "Medial LCP")]),
    dict(id="vendor_proximal_tibia", kind="vendor", name="Proximal tibia", operation="Proximal tibia", vendor="", lines=[
        (None, t, None) for t in ("Lateral LCP plates, both types", "7 mm cannulated screw set", "Recon plate 4.5 and 3.5",
                                  "3.5 mm cortical screws, long, up to 70 mm", "Posteromedial plate", "K-wires and guide wires",
                                  "Straight and curved bone tamps")]),
]

# ---- discharge sets: (item, note, freq, qty) ; Hindi lines -- screen 3 and 7's exact lines for the injury set (he saw them: checked);
# every other line a draft from its frequency, shown on his page as 'to check' until he ticks it.
HINDI_SEEN = {
    "Pantocid DSR": "\u0938\u0941\u092c\u0939 \u0928\u093e\u0936\u094d\u0924\u0947 \u0938\u0947 \u0906\u0927\u093e \u0918\u0902\u091f\u093e \u092a\u0939\u0932\u0947, \u0916\u093e\u0932\u0940 \u092a\u0947\u091f 1 \u0917\u094b\u0932\u0940",
    "Enzomac Plus": "\u0926\u093f\u0928 \u092e\u0947\u0902 3 \u092c\u093e\u0930, \u0916\u093e\u0928\u0947 \u0915\u0947 \u092c\u093e\u0926 1 \u0917\u094b\u0932\u0940",
    "Ketorol DT": "\u0926\u0930\u094d\u0926 \u0939\u094b \u0924\u094b 1 \u0917\u094b\u0932\u0940 \u092a\u093e\u0928\u0940 \u092e\u0947\u0902 \u0918\u094b\u0932\u0915\u0930; \u0926\u093f\u0928 \u092e\u0947\u0902 2 \u0938\u0947 \u091c\u093c\u094d\u092f\u093e\u0926\u093e \u0928\u0939\u0940\u0902",
    "Volitra APS spray": "\u0926\u0930\u094d\u0926 \u0935\u093e\u0932\u0940 \u091c\u0917\u0939 \u092a\u0930 \u0926\u093f\u0928 \u092e\u0947\u0902 2 \u092c\u093e\u0930 \u0938\u094d\u092a\u094d\u0930\u0947 \u0915\u0930\u0947\u0902",
    "Nutrolin B": "\u0930\u093e\u0924 \u0915\u094b \u0916\u093e\u0928\u0947 \u0915\u0947 \u092c\u093e\u0926 1 \u0915\u0948\u092a\u094d\u0938\u0942\u0932",
    "Augmentin Duo 1 g": "\u0938\u0941\u092c\u0939-\u0936\u093e\u092e \u0916\u093e\u0928\u0947 \u0915\u0947 \u092c\u093e\u0926 1 \u0917\u094b\u0932\u0940",
}

DISCHARGE = [
    ("dis_dth1", "DTH (1)", "", "", [("Pantawin D", "", "", ""), ("Nutrolin B", "", "", ""), ("Ceftum 500", "", "BD", ""),
                                    ("Tryvax D", "", "TDS", ""), ("Calflip CQ", "", "", ""), ("Crocal", "", "weekly", ""),
                                    ("Tobramycin 80 injection", "Inj Vintob 80", "IV BD", "")]),
    ("dis_dth2", "DTH (2)", "3", "", [("Pantocid DSR", "", "", ""), ("Nutrolin B", "", "", ""), ("Ceftum 500", "", "BD", ""),
                                     ("Enzomac Plus", "", "TDS", ""), ("Bio D3 max", "", "", ""), ("Crocal", "", "weekly", ""),
                                     ("Tobramycin 80 injection", "Inj Vintob 80", "IV BD", ""),
                                     ("Amikacin 500 injection", "Inj Amikacin 500", "IV BD", ""), ("Ketorol DT", "", "2 SOS", "")]),
    ("dis_clinic", "Clinic", "3", "", [("Panum L", "", "OD", ""), ("Gem K2 7", "", "OD", ""), ("Vfer 500", "", "BD", ""),
                                      ("Vintaz P 4.5", "Inj Vintaz P 4.5", "IV TDS", ""), ("Mikatax 500", "Inj Mikatax 500", "IV BD", ""),
                                      ("Optifenac TBR", "", "TDS", ""), ("Fora BC", "", "OD", ""),
                                      ("Protico plus", "2 tsp with hot milk", "", "")]),
    ("dis_ar", "A/R discharge", "", "", [("Aciloc 300", "", "", ""), ("Nutrolin B", "", "", ""), ("Ceftum 500", "", "BD", ""),
                                        ("Combiflam", "", "TDS", ""), ("Ketorol DT", "", "TDS", ""), ("Calten D", "", "BD", ""),
                                        ("Crocal", "", "weekly", ""), ("Amikacin 500 injection", "Inj Amikacin 500", "IV BD", "")]),
    ("dis_free", "Free medication", "", "", [("Lupical", "", "BD", "10"), ("Dologesic SP", "", "", "15"), ("Rovic DSR", "", "OD", "5"),
                                            ("Protico plus", "", "", "1")]),
    ("dis_chest", "Blunt injury chest", "3", "rib belt \u00b7 complete bed rest \u00b7 review SOS / after 3 days",
     [("Pantawin D", "", "OD", ""), ("Narcogen forte", "", "TDS", ""), ("Enzomac Plus", "", "TDS", ""), ("Ceftum 500", "", "BD", "")]),
    ("dis_lumbar", "Sciatica / lumbar PIVD", "7", "complete hard bed rest \u00b7 review SOS / after 7 days",
     [("Pantocid L", "", "OD", ""), ("Defcort 6", "", "BD", ""), ("Calten D 500", "", "BD", ""), ("Enzomac Plus", "", "TDS", ""),
      ("Ketorol DT", "", "TDS", ""), ("Neugaba M", "", "BD", "")]),
    ("dis_cervical", "Cervical spine", "3", "hard collar \u00b7 physiotherapy \u00b7 hard bed rest \u00b7 review SOS / after 3 days",
     [("Patopan DSR", "", "OD", ""), ("Defvax 6", "", "BD", ""), ("Tyro BR", "", "TDS", ""), ("Ketorol DT", "", "TDS", ""),
      ("Pregahype NT", "", "BD", "")]),
    ("dis_injury", "Injury primary medication", "5", "", [("Pantocid DSR", "", "OD", ""), ("Enzomac Plus", "", "TDS", ""),
                                                        ("Ketorol DT", "", "2 SOS", ""), ("Volitra APS spray", "", "BD", ""),
                                                        ("Nutrolin B", "", "OD", ""), ("Augmentin Duo 1 g", "", "BD", "")]),
]

_TAB = "\u0917\u094b\u0932\u0940"          # tablet
_CAP = "\u0915\u0948\u092a\u094d\u0938\u0942\u0932"   # capsule
HINDI_BY_FREQ = {
    "OD": "\u0926\u093f\u0928 \u092e\u0947\u0902 1 \u092c\u093e\u0930, 1 {u}",
    "BD": "\u0938\u0941\u092c\u0939-\u0936\u093e\u092e, 1-1 {u}",
    "TDS": "\u0926\u093f\u0928 \u092e\u0947\u0902 3 \u092c\u093e\u0930, 1-1 {u}",
    "SOS": "\u0926\u0930\u094d\u0926 \u0939\u094b \u0924\u094b 1 {u}",
    "2 SOS": "\u0926\u0930\u094d\u0926 \u0939\u094b \u0924\u094b 1 {u}; \u0926\u093f\u0928 \u092e\u0947\u0902 2 \u0938\u0947 \u091c\u093c\u094d\u092f\u093e\u0926\u093e \u0928\u0939\u0940\u0902",
    "weekly": "\u0939\u092b\u093c\u094d\u0924\u0947 \u092e\u0947\u0902 1 \u092c\u093e\u0930, 1 {u}",
    "IV BD": "\u0905\u0938\u094d\u092a\u0924\u093e\u0932 \u092e\u0947\u0902 \u0928\u0938 \u092e\u0947\u0902 \u2014 \u0926\u093f\u0928 \u092e\u0947\u0902 2 \u092c\u093e\u0930",
    "IV TDS": "\u0905\u0938\u094d\u092a\u0924\u093e\u0932 \u092e\u0947\u0902 \u0928\u0938 \u092e\u0947\u0902 \u2014 \u0926\u093f\u0928 \u092e\u0947\u0902 3 \u092c\u093e\u0930",
}


def hindi_draft(item, freq, form):
    """(line, checked): the screen's own line for the injury set; else a draft from the frequency (unchecked); '' when none fits."""
    t = HINDI_BY_FREQ.get(freq or "")
    if not t:
        return "", 0
    return t.format(u=_CAP if item == "Nutrolin B" else _TAB), 0
