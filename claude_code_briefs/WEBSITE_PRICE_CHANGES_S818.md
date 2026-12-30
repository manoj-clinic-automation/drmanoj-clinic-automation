# nkpathology.com: what will change

Read from the public site and from our Tests and packages list on 29-Dec-2026. **Sections 1 and 2 were done on 30-Dec-2026 (session 823); section 3 is replaced by the end of this paper.**

## 1. Package price that differs

| Package | On the site now | Our list |
|---|---|---|
| Screen 4 | ₹2,500 | **₹2,950** |

The other 39 packages and profiles already show our price.

## 2. The crossed-out full price beside it (MRP)

| Package | On the site now | Our list |
|---|---|---|
| Screen 1 | ₹4,500 | **₹5,450** |
| Screen 2 | ₹1,950 | **₹6,050** |
| Screen 3 | ₹2,450 | **₹7,300** |
| Screen 4 | ₹2,500 | **₹8,550** |
| Essential 2 | ₹800 | **₹2,100** |
| Elderly Male | ₹5,450 | **₹4,300** |
| Elderly Female Panel | ₹4,550 | **₹4,650** |
| Pre Marital Health Checkup | ₹3,650 | **₹3,860** |
| Vitamin+ Health Check Up | ₹2,950 | **₹3,050** |
| Diabetic Care Panel 8 | ₹1,550 | **₹1,000** |
| Fever Panel 3 | ₹1,100 | **₹1,000** |
| Fever Panel 4 | ₹1,550 | **₹1,650** |
| Fever Panel 6 | ₹2,750 | **₹2,850** |
| Kidney Function Test (our KFT Advanced) | ₹2,350 | **₹2,450** |
| Kidney Function Test Basic | ₹1,400 | **₹1,750** |
| Liver Function Test (our LFT Advanced) | ₹2,500 | **₹1,900** |

## 3. Test prices that come off: 104 tests

The price goes from the home page, all the lists (also under Diabetes, Heart, Kidney, Liver and Thyroid) and each test's own page. The test's name stays. The LFT, KFT and Lipid Profile stay as packages, with their prices.

A test without a price cannot be booked and paid online, so its booking button comes off too. Packages can be booked as now.

Tests: Hemoglobin, GAMMA GT, Vitamin B12, Thalassaemia Study ( Hb Electrophoresis ), TSH, Blood Sugar PP, INDIRECT BILIRUBIN, DIRECT BILIRUBIN, Globulin, VLDL, LDL, Free Thyroid Profile, Albumin, Total Protein, VITAMIN D, LIVER + RENAL FUNCTION TEST, Complete Blood Count (CBC), SGPT, SGOT, Bilirubin, Alkaline Phosphatase, Acid Phosphatase, Serum Proteins/A:G Ratio, Phosphorous, Lipase, Amylase, H.D.L., Triglycerides, Troponin T, Cholesterol, PPD (Monteaux test), Total Lipids, ELISA For Dengue, HIV (AIDS), Uric Acid, Creatinine, Hepatitis C (HCV)/ Hepatitis E, Australia Antigen (HbsAg), Urea, Random Blood Sugar, CRP Test Quantitative, Fasting Blood Sugar, T3T4TSH, KLB Stain (Fungal Scraping), A.S.O. Titre, Gram's Staining, R.A. Factor Quantitative, AFB stain, Urine/Pus/Sputum for C/S, G6PD test, VDRL, HbA1C (Glycosylated Hemoglobin), Widal Test typhi dot, Cross Matching, Rh Antibody Titre, Bone Marrow Study + Aspiration, Coomb's Test INDIRECT, Bone marrow Study Only, Coomb's Test DIRECT, FNAC, Complete Hemogram, Fluid for Cytology, Absolute eosinophil Count, PAP Smear, Rh Factor, ABO Group, Bone Biopsy, P.T.(Prothrombin Time ), Organ Biopsy, CT, Small Biopsy, BT, Endometrial Biopsy, LDH, CPK-MB, GBP, CPK, MP by QBC, Calcium, MP, Pottassium, Sodium, Platelet Count, Reticulocyte Count, Corrected ESR, TRBC, PCV, ESR, DLC, TLC, Hb, Synovial Fluid, Pleural Fluid, Ascitic Fluid, C.S.F., Semen Examination, H.C.G. Titer, Pregnancy Test, Occult Blood test, Stool Routine & Microscopic, B.J.Proteins, Chyle (Chyluria ), 24 Hrs. Urinary Protein, Urine R & M.

## 4. Done on 30-Dec-2026 (session 823, his "change rates" of 05:57 IST)

The 16 package lines of sections 1 and 2 were saved through the site's own admin form and read back on the admin list and the public lists: exactly 16 of 144 items differ from the copy taken before. That copy is `claude_code_briefs/WEBSITE_BACKUP_S823_30DEC2026.txt` (every field of all 144 items).

## 5. His word of 30-Dec-2026, 05:54 IST: packages only, no booking

"I don't want any live bookings from the NK Pathology website. Only the packages should show there, and from there, no transaction need to be done." This replaces section 3 (the tests are hidden whole, not only their prices). The admin page has no switch for it; the site's builder has to do it:

1. The website only displays packages and profiles, with their prices. No booking and no payment of any kind.
2. Remove "Add To Cart", the Cart, the checkout page and Login / Signup from every page, and block them on the server. The same in the mobile app if it takes bookings.
3. Hide all items of type INDIVIDUAL everywhere (menu, home page, lists, "Show more", search box, their own pages). Do not delete them.
4. In place of the booking button: call or WhatsApp the lab's number shown on the site.
5. Remove the "Book A Test" step from "How It Works".
6. Keep all old orders and records; take a backup first.

## 6. Traps in the site's admin (read on 30-Dec-2026)

- Never set a price to 0: the item's own page breaks (Albumin) and its card shows 0.00 with the booking button.
- Never save Gram's Staining (59) or the two Coomb's Tests (46, 48) in the edit form: it cuts the title at the apostrophe.
- The admin sign-in holds only on the www. address. A link with `?del=` deletes an item.
- Fasting Blood Sugar (63) has a sale price of 1.00 (full price 100.00); found so, not changed.
