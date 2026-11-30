# banister-trainingslast – Trainingslast, Fitness, Ermüdung und Form nach Banister

Ein [Skill für Claude Code](https://docs.claude.com/en/docs/claude-code/skills), der **Fitness (CTL)**,
**Ermüdung (ATL)** und **Form** nach dem Impuls-Antwort-Modell von Banister selbst berechnet –
so, wie [intervals.icu](https://intervals.icu) es auf der Fitness-Seite anzeigt – und das Ergebnis
mit den Werten von intervals.icu abgleicht.

Die beiden Skripte funktionieren auch ohne Claude, direkt auf der Kommandozeile. Sie brauchen nur
die Python-Standardbibliothek.

## Was der Skill kann

- **Export aus intervals.icu** (`scripts/export_intervals_belastung.py`): Belastung je Aktivität
  (HRSS, TRIMP, Dauer, Ø-Puls, die Zeit mit gemessenem Puls) und die täglichen CTL/ATL als CSV.
- **Eigene Berechnung** (`scripts/banister_fitness.py`): CTL, ATL, Form und Rampe aus Dauer und
  Durchschnittspuls – aus dem Export, aus einer einfachen Tabelle (`datum, dauer_min, hf`) oder
  aus einer Trainingshistorie. Optional mit Abgleich gegen die Werte von intervals.icu.

## Das Modell in Kürze

```
HRr   = (Ø-HF − Ruhepuls) / (HFmax − Ruhepuls)
TRIMP = Dauer[min] · HRr · 0,64 · e^(1,92 · HRr)
HRSS  = 100 · TRIMP / TRIMP(60 min an der Laktatschwelle)

CTL_t = CTL_{t−1} · e^(−1/42) + L_t · (1 − e^(−1/42))      Fitness
ATL_t = ATL_{t−1} · e^(−1/7)  + L_t · (1 − e^(−1/7))       Ermüdung
Form  = CTL − ATL,   Form % = Form / CTL
```

Die ausführliche Herleitung mit Grafiken steht in Notebook 04 des Projekts
[laufoekonomie](https://github.com/Switajski/laufoekonomie).

**Abgleich mit intervals.icu:** Der TRIMP und die Rekursion für CTL/ATL sind identisch. Das HRSS aus
dem Durchschnittspuls liegt rund 8 % unter dem Wert, den intervals.icu aus Sekundendaten rechnet,
weil die Gewichtung konvex ist (Jensensche Ungleichung). Die CTL-Verläufe korrelieren mit 0,99.

## Installation

Als persönlicher Skill für alle Projekte:

```bash
git clone https://github.com/Switajski/banister-trainingslast.git ~/.claude/skills/banister-trainingslast
```

Oder nur für ein Projekt: in dessen Ordner `.claude/skills/banister-trainingslast` klonen. Claude Code
findet den Skill danach automatisch und nutzt ihn bei Fragen nach Fitness, Form, Ermüdung,
CTL/ATL oder Taper-Zustand.

Für den Export aus intervals.icu braucht es einen API-Key (intervals.icu → Settings → Developer
Settings). Ihn als Umgebungsvariable `INTERVALS_API_KEY` setzen oder in eine `.env`-Datei schreiben,
die nicht ins Git-Repo gehört.

## Direkt auf der Kommandozeile

```bash
python3 -I scripts/export_intervals_belastung.py --env .env \
  --out-belastung intervals_belastung.csv --out-fitness intervals_fitness.csv

python3 -I scripts/banister_fitness.py --intervals intervals_belastung.csv \
  --lthr 170 --hfmax 190 --ruhe 50 --vergleich intervals_fitness.csv
```

Die Pulswerte im Beispiel sind Platzhalter – eigene Werte verwenden (intervals.icu → Settings →
Sport Settings).

## Grenzen

- Nur Herzfrequenz: Ohne Puls zählt eine Einheit nicht, Kraft und Technik gehen nur über den Puls ein.
- Durchschnittspuls unterschätzt Intervalleinheiten.
- Feste Zeitkonstanten (42 und 7 Tage) für alle Menschen.
- Aufzeichnungen, die nach dem Training weiterliefen, und doppelte Aufzeichnungen verfälschen die
  Belastung über Wochen. Siehe Abschnitt „Datenfallen“ in `SKILL.md`.

## Datenschutz

Die Exporte enthalten Gesundheitsdaten. Dieses Repo enthält keine Trainingsdaten; die `.gitignore`
schließt CSV-Dateien und `.env` aus.

## Lizenz

MIT, siehe `LICENSE`. Kein medizinischer Rat: Die Werte sind ein Modell, keine Diagnose.
