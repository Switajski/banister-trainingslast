"""Fitness (CTL), Ermüdung (ATL) und Form nach dem Impuls-Antwort-Modell von Banister.

Belastung je Einheit als HRSS aus Dauer und Ø-Puls:
    HRr   = (HF − HF_Ruhe) / (HF_max − HF_Ruhe)
    TRIMP = Dauer[min] · HRr · 0,64 · e^(b·HRr)          (b = 1,92 Männer, 1,67 Frauen)
    HRSS  = 100 · TRIMP / TRIMP(60 min an der LTHR)
Tagesbelastung L_t = Summe der HRSS eines Tages, dann
    CTL_t = CTL_{t−1}·e^(−1/42) + L_t·(1 − e^(−1/42))
    ATL_t = ATL_{t−1}·e^(−1/7)  + L_t·(1 − e^(−1/7))
    Form  = CTL − ATL,  Form % = 100 · Form / CTL

Nur Standardbibliothek. Herleitung: https://github.com/Switajski/laufoekonomie
(notebooks/04_fitness_modell_banister.ipynb).

Eingaben (genau eine):
  --csv        einfache Tabelle mit den Spalten datum (JJJJ-MM-TT), dauer_min, hf
  --history    Trainingshistorie mit Date, Duration_raw, Duration_cleaned_est (optional),
               Avg_HR_bpm, Data_Quality (optional, UNGUELTIG wird übersprungen), Sport
  --intervals  Export von export_intervals_belastung.py
"""
import argparse
import csv
import datetime as dt
import math
import sys


def trimp(dauer_min, hf, ruhe, hfmax, b):
    hrr = min(max((hf - ruhe) / (hfmax - ruhe), 0.0), 1.0)
    return dauer_min * hrr * 0.64 * math.exp(b * hrr)


def hrss(dauer_min, hf, ruhe, hfmax, lthr, b):
    return 100 * trimp(dauer_min, hf, ruhe, hfmax, b) / trimp(60, lthr, ruhe, hfmax, b)


def hms_zu_min(text):
    if not text:
        return None
    teile = [int(x) for x in text.strip().split(":")]
    while len(teile) < 3:
        teile.insert(0, 0)
    return teile[0] * 60 + teile[1] + teile[2] / 60


def einheiten_csv(pfad):
    """Einfache Tabelle: datum, dauer_min, hf (weitere Spalten werden ignoriert)."""
    with open(pfad, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            dauer = float(r["dauer_min"]) if r.get("dauer_min") else None
            hf = float(r["hf"]) if r.get("hf") else None
            yield r["datum"][:10], dauer, hf, r.get("sport", "")


def einheiten_history(pfad):
    """Trainingshistorie: bereinigte Dauer, sonst Rohdauer; UNGUELTIG wird übersprungen."""
    with open(pfad, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if (r.get("Data_Quality") or "").strip().upper() == "UNGUELTIG":
                yield r["Date"], None, None, "ungültig"
                continue
            dauer = hms_zu_min(r.get("Duration_cleaned_est")) or hms_zu_min(r.get("Duration_raw"))
            hf = float(r["Avg_HR_bpm"]) if r.get("Avg_HR_bpm") else None
            yield r["Date"], dauer, hf, r.get("Sport", "")


def einheiten_intervals(pfad):
    """intervals_belastung.csv: Dauer = Zeit mit Puls (falls vorhanden), sonst Gesamtzeit."""
    with open(pfad, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            gesamt = float(r["elapsed_time"]) if r.get("elapsed_time") else None
            puls = float(r["puls_sekunden"]) if r.get("puls_sekunden") else None
            sek = min(gesamt, puls) if gesamt and puls else gesamt
            hf = float(r["average_heartrate"]) if r.get("average_heartrate") else None
            yield r["start_date_local"][:10], (sek / 60 if sek else None), hf, r.get("type", "")


def fitness(tage, ctl0, atl0, ctl_tage=42, atl_tage=7):
    k_ctl, k_atl = math.exp(-1 / ctl_tage), math.exp(-1 / atl_tage)
    ctl, atl, aus = ctl0, atl0, []
    for datum, last in tage:
        ctl = ctl * k_ctl + last * (1 - k_ctl)
        atl = atl * k_atl + last * (1 - k_atl)
        form = ctl - atl
        aus.append({"Date": datum.isoformat(), "Load": last, "CTL": ctl, "ATL": atl, "Form": form,
                    "Form_pct": 100 * form / ctl if ctl > 1 else None})
    return aus


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    quelle = ap.add_mutually_exclusive_group(required=True)
    quelle.add_argument("--csv", help="Tabelle mit datum, dauer_min, hf")
    quelle.add_argument("--history", help="Trainingshistorie (Date, Duration_raw, Avg_HR_bpm, …)")
    quelle.add_argument("--intervals", help="intervals_belastung.csv (Export-Skript dieses Skills)")
    ap.add_argument("--lthr", type=float, required=True, help="Laktatschwelle in bpm")
    ap.add_argument("--hfmax", type=float, required=True)
    ap.add_argument("--ruhe", type=float, required=True, help="Ruhepuls in bpm")
    ap.add_argument("--b", type=float, default=1.92, help="TRIMP-Gewichtung (1,92 Männer, 1,67 Frauen)")
    ap.add_argument("--bis", help="letzter Tag (Default: heute)")
    ap.add_argument("--out", help="CSV mit Date, Load, CTL, ATL, Form, Form_pct je Tag")
    ap.add_argument("--vergleich", help="intervals_fitness.csv (Date, CTL, ATL) zum Abgleich")
    ap.add_argument("--tage", type=int, default=14, help="so viele letzte Tage ausgeben")
    a = ap.parse_args()

    if a.csv:
        quelle_iter = einheiten_csv(a.csv)
    elif a.history:
        quelle_iter = einheiten_history(a.history)
    else:
        quelle_iter = einheiten_intervals(a.intervals)
    last_je_tag, ohne_puls, ungueltig, n = {}, [], 0, 0
    for datum, dauer, hf, sport in quelle_iter:
        if sport == "ungültig":
            ungueltig += 1
            continue
        if not dauer or not hf:
            ohne_puls.append(f"{datum} {sport}")
            continue
        d = dt.date.fromisoformat(datum)
        last_je_tag[d] = last_je_tag.get(d, 0.0) + hrss(dauer, hf, a.ruhe, a.hfmax, a.lthr, a.b)
        n += 1
    if not last_je_tag:
        sys.exit("Keine Einheiten mit Dauer und Puls gefunden.")

    start = min(last_je_tag)
    ende = dt.date.fromisoformat(a.bis) if a.bis else dt.date.today()
    tage = [(start + dt.timedelta(days=i), last_je_tag.get(start + dt.timedelta(days=i), 0.0))
            for i in range((ende - start).days + 1)]
    reihe = fitness(tage, 0.0, 0.0)

    print(f"{n} Einheiten mit Puls, {start} bis {ende}; Parameter LTHR {a.lthr:.0f}, HFmax {a.hfmax:.0f}, "
          f"Ruhepuls {a.ruhe:.0f}, b {a.b}")
    if ohne_puls:
        print(f"Ohne Puls oder Dauer, nicht gezählt ({len(ohne_puls)}): " + ", ".join(ohne_puls[-8:])
              + (" …" if len(ohne_puls) > 8 else ""))
    if ungueltig:
        print(f"Als UNGUELTIG markiert und übersprungen: {ungueltig}")
    if (ende - start).days < 42:
        print("Hinweis: weniger als 42 Tage Daten – CTL ist noch in der Einschwingphase und zu niedrig.")

    heute = reihe[-1]
    vor7 = reihe[-8] if len(reihe) > 7 else reihe[0]
    fp = f"{heute['Form_pct']:+.0f} %" if heute["Form_pct"] is not None else "–"
    print(f"\nStand {heute['Date']}: Fitness (CTL) {heute['CTL']:.1f} · Ermüdung (ATL) {heute['ATL']:.1f} · "
          f"Form {heute['Form']:+.1f} ({fp}) · Rampe {heute['CTL'] - vor7['CTL']:+.1f} CTL/Woche")
    print(f"\n{'Datum':<11}{'Last':>7}{'CTL':>7}{'ATL':>7}{'Form':>7}{'Form %':>8}")
    for r in reihe[-a.tage:]:
        fp = f"{r['Form_pct']:+.0f}" if r["Form_pct"] is not None else "–"
        print(f"{r['Date']:<11}{r['Load']:>7.0f}{r['CTL']:>7.1f}{r['ATL']:>7.1f}{r['Form']:>+7.1f}{fp:>8}")

    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(reihe[0]))
            w.writeheader()
            for r in reihe:
                w.writerow({k: (f"{v:.3f}" if isinstance(v, float) else ("" if v is None else v)) for k, v in r.items()})
        print(f"\ngeschrieben: {a.out}")

    if a.vergleich:
        ref = {}
        with open(a.vergleich, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("CTL") and r.get("ATL"):
                    ref[r["Date"]] = (float(r["CTL"]), float(r["ATL"]))
        paare = [(r, ref[r["Date"]]) for r in reihe if r["Date"] in ref]
        if paare:
            print(f"\nAbgleich mit {a.vergleich} ({len(paare)} Tage):")
            for i, name in enumerate(["CTL", "ATL"]):
                x = [p[0][name] for p in paare]
                y = [p[1][i] for p in paare]
                mx, my = sum(x) / len(x), sum(y) / len(y)
                sxy = sum((u - mx) * (v - my) for u, v in zip(x, y))
                sxx = sum((u - mx) ** 2 for u in x)
                syy = sum((v - my) ** 2 for v in y)
                korr = sxy / math.sqrt(sxx * syy) if sxx and syy else float("nan")
                rmse = math.sqrt(sum((u - v) ** 2 for u, v in zip(x, y)) / len(x))
                print(f"  {name}: Korrelation {korr:.3f}, RMSE {rmse:.1f}, Ø Abweichung {mx - my:+.1f} "
                      f"(heute {x[-1]:.1f} vs. {y[-1]:.1f})")


if __name__ == "__main__":
    main()
