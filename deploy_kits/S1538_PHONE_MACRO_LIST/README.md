# S1538_PHONE_MACRO_LIST -- the macro reads the recorder's folder itself (the parent, S754, 22-Dec-2026)

His call of 08:33 was recorded by Samsung, but MacroDroid's File Changed trigger never fired (its own log, 08:32 to 08:44); the two-minute word to the server worked.

| file | was | what |
|---|---|---|
| `/root/portal/phone_rec.py` | 030d1c23 (S1537) | the macro 'Clinic recordings 2' (no trigger to add by hand), the door `/portal/phone/md/list`, the set-up page in two steps |

- Every two minutes a shell line on the phone (no root) lists the folder's 25 newest names into `Recordings/clinic_list.txt`; the list goes to the server, which asks for one recording at a time.
- Three roads, the server keeps the one that works (kv md_way): 1 and 2 = MacroDroid's own HTTP action with the file named in two ways; 3 = the phone's own curl, inside the shell line.
  kv md_note says in the phone's words why a folder could not be read; md_list when the list last came; both are on /portal/phone/rec/day under "phone".
- Left-alone calls (his, Dr Bhawna's, his added numbers, MyOperator's) are still never asked for: only the file's name comes.
- The first macro's calls keep working until it is deleted on the phone.
- Proof: walk_s1538.py green (the page driven in a browser; the shell line itself run by a real shell and curl against a made-up phone folder), control red, mutants red; the installer rehearsed. Whether Samsung lets MacroDroid's shell read the folder is proven only by the phone: the set-up page's ticks.
