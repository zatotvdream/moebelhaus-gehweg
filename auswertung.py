#!/usr/bin/env python3
"""Zählt Gegenstände in den Müllmeldungen von Ordnungsamt-Online und baut index.html.

Aufruf:
    curl -o meldungen.json https://ordnungsamt.berlin.de/frontend.webservice.opendata/api/meldungen
    python3 auswertung.py meldungen.json 2026-12-25

Das zweite Argument ist das Abrufdatum. Benötigt nur die Standardbibliothek.
"""
import csv
import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

HIER = Path(__file__).resolve().parent

# Nur Bezirke mit genug Müllmeldungen bekommen eine eigene "Filiale".
FILIALEN = ["Mitte", "Friedrichshain-Kreuzberg", "Neukölln", "Pankow", "Tempelhof-Schöneberg"]

# Eine Meldung zählt als Müllmeldung, wenn ihr Betreff eines dieser Wörter enthält ...
MUELL = re.compile(r"sperrm|abfall|müll|schrott|abgelagert")
# ... und nicht zu Schrottfahrrädern oder Autowracks gehört.
KEIN_MUELL = re.compile(r"schrottfahr|autowrack")

# Kürzel, Name, Katalogtext, Suchmuster (auf kleingeschriebenen Text)
ARTIKEL = [
    ("matratze", "Matratze", "Zustand: erlebt. Lehnt gern an Hauswänden.", r"matratze"),
    ("wagen", "Einkaufswagen", "Pfand bitte selbst abholen.", r"einkaufswagen"),
    ("sofa", "Sofa", "Platz für drei, Aussicht auf die Straße.", r"sofa|couch(?!tisch)"),
    ("stuhl", "Stuhl", "Vom Bürostuhl bis zum Küchenstuhl. Selten ein ganzer Satz.", r"\b(?!roll)\w*(?:stuhl|stühle)"),
    ("kuehl", "Kühlschrank", "Kühlt nur noch im Januar.", r"kühlschr[aä]nk|gefrierschr[aä]nk|kühltruhe|gefriertruhe"),
    ("schrank", "Schrank", "Oft schon zerlegt. Aufbauanleitung fehlt.", r"\b(?!\w*kühl|gefrier|strom|schalt|verteiler)\w*schr[aä]nk"),
    ("reifen", "Autoreifen", "Gern im Viererpack, nie mit Auto.", r"\b(?:auto|winter|sommer|alt|pkw-|lkw-)?reifen\b"),
    ("wasch", "Waschmaschine", "Letzter Waschgang: unbekannt.", r"waschmaschine"),
    ("teppich", "Teppich", "Vom Wetter imprägniert.", r"teppich"),
    ("kinder", "Kinderwagen", "Das Kind kann inzwischen laufen.", r"kinderwagen"),
    ("koffer", "Koffer", "Endstation Gehweg.", r"koffer(?!raum)"),
    ("tv", "Fernseher", "Zeigt rund um die Uhr dasselbe: nichts.", r"fernseher"),
]


def lies_meldungen(pfad):
    """Liest die Meldungen Eintrag für Eintrag.

    Einzelne Freitexte können Anführungszeichen enthalten, an denen ein strenger
    JSON-Leser scheitert. Deshalb wird am festen Anfang jedes Eintrags getrennt.
    """
    oeffnen = gzip.open if str(pfad).endswith(".gz") else open
    with oeffnen(pfad, "rt", encoding="utf-8") as datei:
        roh = datei.read()
    muster = re.compile(
        r'\{"id":(\d+),"meldungsNummern":\[.*?\],"bezirk":"([^"]*)","betreff":"(.*?)",'
        r'"erstellungsDatum":"([^"]*)","status":"[^"]*"(?:,"sachverhalt":"(.*))?',
        re.S,
    )
    eintraege = re.split(r'(?=\{"id":\d+,"meldungsNummern")', roh)[1:]
    meldungen = []
    for eintrag in eintraege:
        treffer = muster.match(eintrag)
        if not treffer:
            raise ValueError("Unbekannter Aufbau: " + eintrag[:80])
        nummer, bezirk, betreff, datum, text = treffer.groups()
        text = re.sub(r"\\[nrt]", " ", text or "")
        meldungen.append(dict(id=nummer, bezirk=bezirk, betreff=betreff.lower(), datum=datum, text=text))
    return meldungen


def finde_artikel(meldung):
    text = meldung["betreff"] + " " + meldung["text"].lower()
    return [kuerzel for kuerzel, _, _, muster in ARTIKEL if re.search(muster, text)]


def werte_aus(meldungen):
    muell = [m for m in meldungen if MUELL.search(m["betreff"]) and not KEIN_MUELL.search(m["betreff"])]
    for meldung in muell:
        meldung["artikel"] = finde_artikel(meldung)
    return muell


def besonderheit(artikel, je_filiale, gesamt, filiale):
    """Vergleicht den Anteil in einer Filiale mit dem Anteil im übrigen Berlin.

    Gemeldet wird nur ein deutlicher Unterschied: mindestens 1,8-fach oder höchstens halb
    so häufig, bei mindestens 30 Meldungen in der Filiale.
    """
    werte = []
    for a in artikel:
        hier = a["b"][filiale]
        if hier >= 30:
            verhaeltnis = (hier / je_filiale[filiale]) / ((a["all"] - hier) / (gesamt - je_filiale[filiale]))
            werte.append((verhaeltnis, a["k"]))
    hoch, tief = max(werte), min(werte)
    if hoch[0] >= 1.8:
        return dict(k=hoch[1], art="viel")
    if tief[0] <= 0.5:
        return dict(k=tief[1], art="wenig")
    return None


def main():
    muell = werte_aus(lies_meldungen(Path(sys.argv[1])))
    abruf = ".".join(reversed(sys.argv[2].split("-")))
    je_bezirk = Counter(m["bezirk"] for m in muell)
    je_filiale = [je_bezirk[f] for f in FILIALEN]
    artikel = []
    for kuerzel, name, text, _ in ARTIKEL:
        zahl = Counter(m["bezirk"] for m in muell if kuerzel in m["artikel"])
        artikel.append(dict(k=kuerzel, n=name, d=text, all=sum(zahl.values()), b=[zahl[f] for f in FILIALEN]))
    artikel.sort(key=lambda a: -a["all"])
    daten = dict(
        items=artikel, D=FILIALEN, tot=len(muell), bt=je_filiale, rest=len(muell) - sum(je_filiale),
        ohne=sum(not m["artikel"] for m in muell), abruf=abruf,
        b=[besonderheit(artikel, je_filiale, len(muell), i) for i in range(len(FILIALEN))],
    )
    with open(HIER / "daten/artikel-nach-bezirk.csv", "w", newline="", encoding="utf-8") as datei:
        schreiber = csv.writer(datei)
        schreiber.writerow(["artikel", "berlin", *FILIALEN])
        schreiber.writerow(["Müllmeldungen insgesamt", len(muell), *je_filiale])
        schreiber.writerows([a["n"], a["all"], *a["b"]] for a in artikel)
    # Ohne Freitext, weil er persönliche Angaben enthalten kann.
    namen = {kuerzel: name for kuerzel, name, _, _ in ARTIKEL}
    with open(HIER / "daten/muellmeldungen-ohne-text.csv", "w", newline="", encoding="utf-8") as datei:
        schreiber = csv.writer(datei)
        schreiber.writerow(["id", "bezirk", "monat", "artikel"])
        for m in muell:
            monat = m["datum"][6:10] + "-" + m["datum"][3:5]
            schreiber.writerow([m["id"], m["bezirk"], monat, "; ".join(namen[k] for k in m["artikel"])])
    vorlage = (HIER / "vorlage.html").read_text(encoding="utf-8")
    (HIER / "index.html").write_text(vorlage.replace("/*DATEN*/", json.dumps(daten, ensure_ascii=False)), encoding="utf-8")
    print(json.dumps(daten, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
