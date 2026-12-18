# S1463_FUEL_LINES (the parent, S735, 18-Dec-2026): genset, scooty, bike, petrol alert. D1526, D1527, F-2297

`morning_entry.py` 6d0e1fb7, `morning_push.py` 26a2b5ce, `reception_home.py` 61817adc (one line of words) -> TO_PINS. Reads `assets.db` only (mode=ro).
From the day in setting `morning.fuel_today` (laid by the install; the row deleted = the card as it was):

- **Genset:** nothing is asked. The line shows the last Monday reading with its date. Below 25 % with no diesel entered since: red, and every staff login and
  the owner are told once each morning until a fill is entered or a reading is 25 % or more. A Monday with no reading by noon says so.
- **Scooty, bike:** "Aaj petrol bhara?" Haan / Nahi. Petrol DATED that day answers it, whatever the hour. The bike is asked for no meter while setting
  `morning.bike_meter` is not `on`.
- **Petrol needed:** the tracker's km after the last fill's day, against 30 km per Rs 200; after four measured fills, 90 % of their median (20 to 60). The line
  says the km in red; Shavez and reception are told once for that fill.

Shavez's new lines are in Devanagari. Walk 47/47 (made-up fuel store), the old files red, 12 mutants (one twice guarded). Undo: `--undo`.
