# CLAUDIA 3.1.12 - Start window on Windows closes correctly

- **Start screen no longer hangs on 64-bit Windows**: On some starts the start screen failed with "int too long to convert" and the window stayed open until it was closed by hand. All Windows calls of the start screen now have their types. Why: Without types, 64-bit window handles were truncated to 32-bit numbers.

<details>
<summary>Deutsch</summary>

# CLAUDIA 3.1.12 - Startfenster unter Windows schließt sauber

- **Startbildschirm hängt auf 64-Bit-Windows nicht mehr**: Bei manchen Starts scheiterte der Startbildschirm mit „int too long to convert“, und das Fenster blieb offen, bis man es von Hand schloss. Alle Windows-Aufrufe des Startbildschirms haben jetzt ihre Typangaben. Warum: Ohne Typangaben wurden 64-Bit-Fensterhandles auf 32-Bit-Zahlen gekürzt.

</details>
