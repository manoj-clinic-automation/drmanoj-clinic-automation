# S1454_LAB_HOME_CHARGE -- NK Pathology, session 734, 18-Dec-2026

His 10:05: "You do it" (the home collection charge that Labmate's bill does not have).

- `lab_journey_web.py`: in the day statement (and every page that uses its sum) a sample that came from a home booking is compared with Labmate after its
  home collection charge is set apart. The money is counted as reception took it and the line says what the extra is. Any other difference still says CHECK.
- `lab_journey.py`, `lab_bhawna_pages.py`: Labmate's own item COLLECTION CHARGES (G01S01T37) is money, not a test. It is not named as a test and no report is waited for.
- No new file, table, setting, grant or cron line. Labmate is never written.

Install: `bash /root/deploy/repo/deploy_kits/S1454_LAB_HOME_CHARGE/install_S1454_LAB_HOME_CHARGE.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1454_LAB_HOME_CHARGE/undo_s1454.sh`
