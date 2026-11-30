"""Exportiert Belastung je Aktivität und tägliche CTL/ATL aus intervals.icu.

Der API-Key kommt aus der Umgebungsvariablen INTERVALS_API_KEY oder aus einer .env-Datei
(Zeile INTERVALS_API_KEY=…). Er wird nie ausgegeben und nur an intervals.icu gesendet.
Den Key gibt es in intervals.icu unter Settings → Developer Settings.

Zusätzlich zu den Kopfdaten jeder Aktivität: puls_sekunden = Zeit mit gültigem Puls in Sekunden,
zeitgewichtet aus dem Herzfrequenz-Stream (manche Uhren zeichnen nicht jede Sekunde auf; Lücken
> 60 s zählen nicht). Das ist die Dauer, über die intervals.icu die Belastung summiert.

Nur Standardbibliothek.
"""
import argparse
import base64
import csv
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request

BASE = "https://intervals.icu/api/v1"
UA = "banister-trainingslast/1.0"          # ohne User-Agent antwortet intervals.icu mit HTTP 403
FELDER = ["id", "start_date_local", "type", "moving_time", "elapsed_time", "distance", "total_elevation_gain",
          "average_heartrate", "max_heartrate", "icu_training_load", "hr_load", "hr_load_type", "power_load",
          "pace_load", "trimp", "lthr", "icu_resting_hr", "athlete_max_hr", "icu_ignore_hr"]


def lies_key(env_pfad):
    key = os.environ.get("INTERVALS_API_KEY")
    if key:
        return key
    if env_pfad and os.path.exists(env_pfad):
        with open(env_pfad, encoding="utf-8") as f:
            m = re.search(r"INTERVALS_API_KEY\s*=\s*[\"']?([^\"'\s]+)", f.read())
        if m:
            return m.group(1)
    sys.exit("INTERVALS_API_KEY weder als Umgebungsvariable noch in der .env-Datei gefunden")


class Client:
    def __init__(self, key):
        token = base64.b64encode(f"API_KEY:{key}".encode()).decode()
        self.headers = {"Authorization": "Basic " + token, "User-Agent": UA}

    def get(self, pfad):
        req = urllib.request.Request(BASE + pfad, headers=self.headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            sys.exit(f"HTTP {e.code} bei {pfad.split('?')[0]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--env", default=".env", help="Datei mit INTERVALS_API_KEY=… (Default: .env)")
    ap.add_argument("--out-belastung", required=True, help="z. B. intervals_belastung.csv")
    ap.add_argument("--out-fitness", required=True, help="z. B. intervals_fitness.csv")
    ap.add_argument("--since", default="2015-01-01", help="ältestes Datum (JJJJ-MM-TT)")
    a = ap.parse_args()

    c = Client(lies_key(a.env))
    heute = datetime.date.today().isoformat()

    acts = c.get(f"/athlete/0/activities?oldest={a.since}&newest={heute}&limit=5000")
    with open(a.out_belastung, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FELDER + ["puls_sekunden"])
        for akt in sorted(acts, key=lambda x: x["start_date_local"]):
            puls = ""
            if akt.get("average_heartrate"):
                S = {x["type"]: x.get("data") for x in c.get(f"/activity/{akt['id']}/streams?types=time,heartrate")}
                hr, t = S.get("heartrate") or [], S.get("time") or []
                puls = sum(t[i + 1] - t[i] for i in range(min(len(t), len(hr)) - 1)
                           if hr[i] and hr[i] > 30 and t[i + 1] - t[i] <= 60)
            w.writerow([akt.get(k) for k in FELDER] + [puls])

    well = c.get(f"/athlete/0/wellness?oldest={a.since}&newest={heute}")
    with open(a.out_fitness, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Date", "CTL", "ATL"])
        for x in well:
            w.writerow([x["id"], x.get("ctl"), x.get("atl")])
    print(f"{len(acts)} Aktivitäten → {a.out_belastung}, {len(well)} Tage → {a.out_fitness}")


if __name__ == "__main__":
    main()
