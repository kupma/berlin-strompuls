# berlin-strompuls

Beitrag zum **Open-Data-Ideenwettbewerb Berlin 2026/27**: Berlins Stromlast in jeder Viertelstunde von 2008 bis 2025 – und die Frage, was Balkonkraftwerke daran ändern (können).

> Status: in Arbeit. Dieser Stand enthält die Datenaufbereitung und einen ersten Entwurf der Visualisierung.

![Berlins Strompuls 2008–2025](figures/strompuls_berlin_2008-2025.png)

## Worum es geht

Die Heatmap zeigt die Netzlast Berlins für jede Viertelstunde seit 2008: je Zeile ein Jahr, waagerecht der Tag im Jahr, senkrecht die Uhrzeit. Darin sieht man Wochenrhythmus, Feiertage, Sommerpausen – und wie sich der Verbrauch über die Jahre verändert.

Erste Zahlen aus den Daten:

- Der jährliche Verbrauch (inkl. Netzverluste) ist von **14,3 TWh (2008)** auf **12,3 TWh (2025)** gesunken.
- An Sommerwerktagen (Juni–August) lag die Last mittags (11–14 Uhr) 2008 rund **190 MW** über der am Abend (19–21 Uhr), 2025 nur noch rund **100 MW**. Der Abstand schrumpft vor allem seit 2021 – das passt zum Ausbau von Solaranlagen mit Eigenverbrauch, ist aber noch nicht sauber von anderen Effekten getrennt.

Nächste Schritte: die Mittagsdelle genauer untersuchen (Differenzbilanzierung der Standardlastprofil-Kunden, Einspeisung Niederspannung, Wetterdaten), Balkonkraftwerke aus dem Marktstammdatenregister einbeziehen und ein Szenario „Was wäre, wenn mehr Balkone Solarmodule hätten?“ bauen.

## Daten

Alle Lastdaten stammen von der **Stromnetz Berlin GmbH** (Veröffentlichungspflichten nach EnWG und StromNZV), Lizenz **CC BY**:

- Datensatz auf daten.berlin.de: [Historie 2008-2020 – Jahreshöchstlast der Netzlast (Berlin)](https://daten.berlin.de/datensaetze/historie-2008-2020-jahresh%C3%B6chstlast-der-netzlast-berlin)
- Jahresdateien 2011–2025 (Last je Spannungsebene, Einspeisungen, Standardlastprofil-Kunden, Differenzbilanzierung, Netzverluste): [stromnetz.berlin – Veröffentlichungen nach EnWG](https://www.stromnetz.berlin/uber-uns/veroffentlichungspflichten/energiewirtschaftsgesetz-enwg)

`data/MANIFEST.tsv` listet alle 165 verwendeten Dateien mit Größe und Quell-URL (Stand 18.12.2026).

`data/derived/gesamtlast_berlin_2008-2025_viertelstunde.csv.gz` enthält die daraus gebaute durchgehende Gesamtlast (Beginn der Viertelstunde in Berliner Ortszeit, Last in kW).

### Aufbereitung

- Jeder Wert ist die mittlere Leistung (kW) einer Viertelstunde; die Dateien beschriften das **Ende** der Viertelstunde in Ortszeit mit Sommerzeit. Die Zeitstempel werden deshalb über die Position in der Jahresdatei vergeben und die Zeilenzahl je Jahr geprüft.
- Ab 2021 veröffentlicht Stromnetz Berlin keine Gesamtlast mehr, nur noch Kurven je Spannungsebene. Die Gesamtlast 2021–2025 ist rekonstruiert als **Last Hochspannung + Einspeisung Mittelspannung + Einspeisung Niederspannung**. Für 2020, wo beides vorliegt, trifft diese Summe die veröffentlichte Gesamtlast im Mittel auf 0,0 kW (Standardabweichung 0,7 kW).
- **Datenfehler:** In allen Dateien für 2025 sind die 96 Zeitstempel des 1. Mai durch `#BEZUG!` ersetzt; ab dort ist jedes Datum um einen Tag verschoben. Die positionsbasierte Zuordnung korrigiert das.

## Nachrechnen

```bash
pip install -r requirements.txt
python3 scripts/download_data.py                                  # lädt die Dateien aus data/MANIFEST.tsv
python3 scripts/parse_stromnetz.py data/raw/stromnetz_berlin work # liest alle Jahresdateien ein
python3 scripts/total_load.py data/raw/stromnetz_berlin work      # Gesamtlast 2008–2025
python3 scripts/heatmap.py work figures/strompuls_berlin_2008-2025.png
python3 scripts/poster_art.py work figures/strompuls_poster_art.png  # Poster-Motiv ohne Beschriftung
```

## Lizenzen

- **Code** (`scripts/`): MIT, siehe [LICENSE](LICENSE)
- **Grafiken und Texte** (`figures/`, diese README): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de), Namensnennung: Malte Kupzok
- **Daten**: Stromnetz Berlin GmbH, CC BY; die abgeleiteten Daten in `data/derived/` stehen ebenfalls unter CC BY mit Nennung von Stromnetz Berlin als Quelle

## KI-Unterstützung

Code und Auswertung entstehen mit Unterstützung von Claude (Anthropic). Eine genaue Beschreibung folgt mit der Einreichung.
