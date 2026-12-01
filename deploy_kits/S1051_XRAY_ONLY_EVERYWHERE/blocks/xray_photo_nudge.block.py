

# S1051 (S588, 01-Dec-2026; his 18:34): an X-ray answered "Sirf X-ray -- Docterz mein nahi" on Check karein (record_check 'xray_only',
# S1049) is closed for the 3 pm / 6 pm nudge too, as "X-ray nahi hua" is.
S1051_FROM = "AND c.answer = 'not_done') "
S1051_TO = "AND c.answer IN ('not_done', 'xray_only')) "
if SQL.count(S1051_FROM) == 1 and SQL_DUE.count(S1051_FROM) == 1:
    SQL = SQL.replace(S1051_FROM, S1051_TO)
    SQL_DUE = SQL_DUE.replace(S1051_FROM, S1051_TO)
