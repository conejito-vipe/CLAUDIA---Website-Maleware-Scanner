# CLAUDIA 3.1.7 - Program colors in their own file, faster start screen, CI green again on Python 3.9

- **Program colors in custom.css**: All interface colors (older palette, dark system setting, design "Control Room Blue" dark and light) and the start screen colors now live in claudia/web/custom.css, loaded after app.css. Order and selectors are unchanged; a browser comparison shows the same colors as before in all six cases (system light/dark, design default/light/dark). Why: The program decides its own colors; the CONEJITO Framework only brings defaults (code window, highlight, close red).
- **Faster start screen, Framework 0.3.9**: The start screen draws shadow, card and logo only once (0.8 instead of 22 ms per frame at 150 % scaling) and no longer slows down the start. The framework's simple toml reader now reads app.toml on Python 3.9 as well. Why: CI on Python 3.9 was red (the toml reader failed on a literal string in app.toml).

<details>
<summary>Deutsch</summary>

# CLAUDIA 3.1.7 - Programmfarben in eigener Datei, Startbild schneller, CI unter Python 3.9 wieder grün

- **Programmfarben in custom.css**: Alle Farben der Oberfläche (ältere Palette, dunkle Systemeinstellung, Design "Leitstand Blau" dunkel und hell) und die Farben des Startbilds stehen jetzt in claudia/web/custom.css, die nach app.css geladen wird. Reihenfolge und Selektoren sind unverändert; ein Vergleich im Browser zeigt in allen sechs Fällen (System hell/dunkel, Design Standard/hell/dunkel) dieselben Farben wie vorher. Warum: Die Programmfarben bestimmt das Programm selbst, das CONEJITO Framework bringt nur Vorgaben (Code-Fenster, Markierung, Schließen-Rot) mit.
- **Startbild schneller, Framework 0.3.9**: Das Startbild zeichnet Schatten, Karte und Logo nur noch einmal (0,8 statt 22 ms je Bild bei 150 % Skalierung) und bremst den Start nicht mehr. Der einfache toml-Leser des Frameworks versteht jetzt app.toml auch unter Python 3.9. Warum: Die CI unter Python 3.9 war rot (der toml-Leser scheiterte an einem Literal-String in app.toml).

</details>
