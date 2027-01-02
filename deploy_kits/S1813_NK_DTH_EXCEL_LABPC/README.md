# S1813_NK_DTH_EXCEL_LABPC (NK Pathology, session 829, 02-Jan-2027)

Dr Manoj, 2-Jan 13:21 IST: "Set it up, and this will be a regular feature in the lab PC, and the system generated one will be read only. Do it and confirm to me." 13:23: "You will set up the staff Excel as well as the system Excel, both."

- The server: `POST /finance/api/lab/dthxl`, signed with the lab PC's own key (lab_door), gives the running month's DTH Excel and the month before (late corrections), every sheet locked. From January 2027.
- The lab PC: `C:\ClinicLabAgent\dth_excel.py`, the Windows task ClinicLabDthExcel every 30 minutes under the staff's login. It places `G:\DTH SYSTEM EXCEL (READ ONLY)\2026-27\DTH PATHOLOGY STATEMENT JAN 2027 SYSTEM.xlsx`, read-only,
  outside the folder that goes to Google Drive, and the desktop shortcut `DTH PATHOLOGY STATEMENT JAN 2027 SYSTEM - Shortcut`. A changed or deleted file is put back; one open in Excel waits for the next time.
- The staff's own blank Excel of each month: a copy of their template, their name and folder, once, never over a file; its desktop shortcut is named as theirs, `DTH PATHOLOGY STATEMENT JAN 2027 - Shortcut`. `PC_STAFF = False` in lab_dthxl.py stops it when they stop typing.
- The owner's DTH payments page says what the lab PC last reported.

| file | from | to |
|---|---|---|
| finance/lab_dthxl.py | 78b36ee2 (S1809) | see TO_PINS.md5 |
| finance/lab_dthpay.py | 7dff2be8 (S1809) | |
| finance/finance_app.py (the parent's) | b30413d4 | one line in PUBLIC_PATHS |

Proof: walk_s1813 (7), the live files red; walks s1809, s1643 as before; walk_client_s1813 (17) on a Windows PC. The lab PC's part goes by a signed job (labpc/job_install.py.txt with dth_excel.py inside). DUTY_MAP unchanged: no staff duty is added.
Undo: `undo_s1813.sh` on the server; labpc/job_undo.py.txt as a signed job for the lab PC.
