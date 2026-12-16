# S1420_LAB_DELTA_FAST
NK Pathology, session 725, 16-Dec-2026 (his 17:13 "build your update ... PCs now"). C:\ClinicLabAgent\lab_delta.py on LABPC and on the DTH
laptop: d302ed4e -> dcb10b80. The same small update, found by reading only the pages of Lab.mdb that hold the wanted rows.
NOT a server kit: nothing here is pasted on the server. It goes as a signed job (make_job_s1420.py, then S655's lab_sign.py) into the
computer's own jobs folder on Drive. The job first runs the old and the new builder on one copy of that computer's own Lab.mdb, twice,
and changes nothing unless every table is the same value for value. The agent is not touched. Undo: j_delta_undo_S1420.py, signed.
