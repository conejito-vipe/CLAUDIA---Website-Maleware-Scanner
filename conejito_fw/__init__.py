"""CONEJITO Framework: gemeinsames Grundgerüst für CLAUDIA, CLAUDIOS und CONEJITO Administration.

Alles, was in jedem Programm gleich ist, steht hier genau einmal: Ordner, Doppelstart-Schutz, Wächter, Programmprotokoll, Selbsttest,
Zeilenzähler, Deinstallation, Support-Paket, lokaler Server mit Startschlüssel, Sprachen, Hilfe, Schlüsseldatei, Kauf-Layout, Projekt-JSON,
Setup-Vorlage und Release-Ablauf. Das einzelne Programm beschreibt sich in app.toml (siehe app.example.toml); der Code liest nur diese
Angaben (AppInfo) und enthält keinen Programmnamen.

Eingebunden wird das Framework mit tools/framework_sync.py: Es kopiert eine feste Version unverändert in das Programm (Ordner conejito_fw/)
und schreibt framework.lock mit den Prüfsummen. Änderungen am Framework passieren nur hier, nie in den Kopien."""
__version__ = "0.3.10"
