# Lobo count

A nightly stock count for a pizza kitchen and bar. Walk the room, tap in what is left, and it works out what to order and what to prep.

An unofficial concept. This is not an official Pizza Lobo tool. The Pizza Lobo name, logo and artwork belong to their owners.
Most items come from the public menu. The amounts, suppliers and shelves are made up.

See it live: https://firelordray.github.io/lobo-night-count/

- Items kept in two spots are added together into one order line.
- Count by the pound, order by the case. If it does not know how many make one, it leaves the item out and says so.
- Anything not counted is named, never guessed.
- Mark an order as placed and it will not be ordered twice. The next night it asks if the order came in.
- Gives you a real Excel file with the count, order, prep list and every saved night. The app builds it itself, no library.
- Opens with no signal, for the walk-in. Add it to your home screen.
- Counts are saved on the phone and are never sent anywhere. One phone per count for now.

Plain HTML, CSS and JavaScript, no build step. Open `index.html` to run it.

Tests need Python and Chrome: `python check_night_count.py` for the counting and math, `python check_offline.py` for no signal (needs `pip install websockets`).

Fonts: Archivo and Space Mono, both under the SIL Open Font License.
