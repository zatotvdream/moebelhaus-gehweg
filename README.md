# Möbelhaus Gehweg

Ein Möbelkatalog aus echten Müllmeldungen: Zwölf Gegenstände, die in Berlin auf der Straße landen, und was die Bezirke dabei unterscheidet. Beitrag zum Open-Data-Ideenwettbewerb Berlin 2026/27.

`index.html` im Browser öffnen genügt. Die Seite lädt nichts nach.

## Daten

[Ordnungsamt-Online](https://daten.berlin.de/datensaetze/ordnungsamt-online), Landesamt für Bürger- und Ordnungsangelegenheiten, [Datenlizenz Deutschland, Namensnennung, Version 2.0](https://www.govdata.de/dl-de/by-2-0). Stand des Abrufs: 25.12.2026. Die Daten wurden gefiltert und ausgezählt.

| Datei | Inhalt |
|---|---|
| `daten/artikel-nach-bezirk.csv` | alle Zahlen der Seite |
| `daten/muellmeldungen-ohne-text.csv` | jede gezählte Müllmeldung mit Nummer, Bezirk, Monat und gefundenen Artikeln |

Die Freitexte der Meldungen sind hier nicht enthalten, weil sie persönliche Angaben enthalten können.

## Methode

1. Von 26.626 Meldungen bleiben 20.037 Müllmeldungen übrig. Entscheidend ist der Betreff. Schrottfahrräder und Autowracks sind ausgenommen.
2. In Betreff und Text wird nach zwölf Gegenständen gesucht. Die Suchmuster stehen am Anfang von `auswertung.py`.
3. Jede Meldung zählt pro Gegenstand einmal.
4. Verglichen wird der Anteil an 1.000 Müllmeldungen im Bezirk mit dem Anteil im übrigen Berlin. Als Eigenheit gilt nur ein mindestens 1,8-facher oder höchstens halb so hoher Anteil bei mindestens 30 Meldungen.

## Grenzen

- Gezählt werden Meldungen, keine Möbelstücke. Doppelte Meldungen sind möglich.
- Die Zahlen zeigen das Meldeverhalten, nicht die tatsächliche Müllmenge.
- Der Datensatz enthält nur aktuell veröffentlichte Meldungen. Sieben Bezirke kommen zusammen auf 490 Müllmeldungen und werden deshalb nicht einzeln gezeigt.

## Neu berechnen

```
curl -o meldungen.json https://ordnungsamt.berlin.de/frontend.webservice.opendata/api/meldungen
python3 auswertung.py meldungen.json 2026-12-25
```

Python 3 genügt, es werden keine weiteren Pakete gebraucht. Der Datensatz ändert sich laufend, deshalb weichen neue Zahlen ab.

## Einsatz von KI

Claude (Anthropic) hat Code, Texte und Zeichnungen erstellt.

## Lizenz

Code (`auswertung.py` und das Skript in `vorlage.html`): MIT, siehe `LICENSE`. Texte, Zeichnungen und Gestaltung: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de).
