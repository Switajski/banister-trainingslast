---
name: banister-trainingslast
description: Berechnet die Trainingslast je Einheit (HRSS aus Dauer und Ø-Puls, wie intervals.icu) und daraus Fitness (CTL), Ermüdung (ATL) und Form nach dem Impuls-Antwort-Modell von Banister – und gleicht sie mit den Werten von intervals.icu ab. Nutze diesen Skill, wenn der Nutzer nach Fitness, Form, Ermüdung, CTL/ATL/TSB, Trainingsbelastung, Rampe oder Taper-Zustand fragt, wenn er wissen will, wie intervals.icu diese Werte berechnet oder ob sie stimmen, wenn Einheiten ohne intervals.icu (z. B. aus einer eigenen Trainingstabelle) mitgerechnet werden sollen, oder wenn Belastung je Einheit und tägliche CTL/ATL aus intervals.icu exportiert werden sollen.
---

# banister-trainingslast

Trainingslast und ihre Wirkung nach dem Impuls-Antwort-Modell (Fitness-Fatigue-Modell) von Banister.

Das Modell (Herleitung: https://github.com/Switajski/laufoekonomie, Notebook 04):

- **Belastung je Einheit (HRSS):** TRIMP = Dauer[min] · HRr · 0,64 · e^(1,92·HRr) mit
  HRr = (Ø-HF − Ruhepuls) / (HFmax − Ruhepuls); HRSS = 100 · TRIMP / TRIMP(1 h an der LTHR).
  Für Frauen wird statt 1,92 oft 1,67 verwendet (`--b 1.67`).
- **Fitness (CTL)** und **Ermüdung (ATL):** exponentiell gewichtete Mittelwerte der Tagesbelastung
  mit 42 bzw. 7 Tagen; **Form** = CTL − ATL, **Form %** = Form / CTL.
- Gegen intervals.icu geprüft: TRIMP identisch, Rekursion identisch, HRSS aus Ø-Puls und Zeit mit
  Puls etwa 8 % niedriger als aus Sekundendaten (Jensensche Ungleichung); CTL-Verlauf Korrelation 0,99.

## Parameter

Das Skript braucht Laktatschwelle (`--lthr`), Maximalpuls (`--hfmax`) und Ruhepuls (`--ruhe`) der
Person. Sie stehen in intervals.icu unter Settings → Sport Settings (Spalte im Export: `lthr`,
`athlete_max_hr`, `icu_resting_hr`) oder in einem Athletenprofil des Projekts. Fehlen sie, beim
Nutzer nachfragen – nicht raten. Die Form in Prozent hängt nicht von der LTHR ab, das CTL-Niveau schon.

## Aufruf

Pfade relativ zum Skill-Ordner `scripts/`; die Skripte brauchen nur die Python-Standardbibliothek.

```bash
# 1. Belastung je Einheit + tägliche CTL/ATL aus intervals.icu exportieren
#    (API-Key aus INTERVALS_API_KEY oder einer .env-Datei)
python3 -I scripts/export_intervals_belastung.py --env .env \
  --out-belastung intervals_belastung.csv --out-fitness intervals_fitness.csv

# 2a. Modell aus dem Export rechnen und mit intervals.icu vergleichen
python3 -I scripts/banister_fitness.py --intervals intervals_belastung.csv \
  --lthr <LTHR> --hfmax <HFmax> --ruhe <Ruhepuls> --vergleich intervals_fitness.csv

# 2b. … oder aus einer eigenen Tabelle (Spalten datum, dauer_min, hf)
python3 -I scripts/banister_fitness.py --csv einheiten.csv --lthr <LTHR> --hfmax <HFmax> --ruhe <Ruhepuls>
```

Weitere Eingabe: `--history` für eine Trainingshistorie mit den Spalten Date, Duration_raw,
Duration_cleaned_est (optional), Avg_HR_bpm, Data_Quality (optional; `UNGUELTIG` wird übersprungen), Sport.

Optionen: `--out datei.csv` schreibt die Tagesreihe (Date, Load, CTL, ATL, Form, Form_pct),
`--bis JJJJ-MM-TT` setzt den letzten Tag, `--tage N` die Länge der Tabelle, `--b 1.67` die
TRIMP-Gewichtung.

## Einordnen

- **Rampe** (CTL-Veränderung pro Woche) und **Form %** sind aussagekräftiger als das CTL-Niveau.
- Form-Bereiche (Orientierung wie in intervals.icu): unter −30 % hohes Risiko, −30 bis −10 % optimaler
  Trainingsreiz, −10 bis +5 % grau, +5 bis +20 % frisch, über +20 % Übergang/Formverlust.
- Dieselbe Idee wie die ACWR (akut gegen chronisch), nur mit exponentiellen statt gleitenden Fenstern.
- Weniger als 42 Tage Daten: CTL ist in der Einschwingphase und zu niedrig.

## Datenfallen

- **Aufzeichnung lief weiter** (Uhr nicht gestoppt): Ø-Puls × volle Aufzeichnungszeit überschätzt massiv.
  Der intervals-Export enthält deshalb `puls_sekunden`; mit `--intervals` wird diese Zeit genutzt. In eigenen
  Tabellen die tatsächliche Dauer eintragen.
- **Doppelte oder parallele Aufzeichnungen** zählen doppelt – in intervals.icu löschen (nur nach Rückfrage
  beim Nutzer, das ist nicht rückgängig zu machen).
- Einheiten ohne Puls zählen nicht (Liste wird ausgegeben).
- Durchschnittspuls unterschätzt Intervalleinheiten (Jensensche Ungleichung).

## Datenschutz

Die Exporte enthalten Gesundheitsdaten. Nur lokal halten, nicht committen oder veröffentlichen.
Den API-Key nie ausgeben und nie an eine andere Stelle als intervals.icu senden.
