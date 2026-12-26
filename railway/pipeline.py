"""Build the model, analysis tables, figures and offline dashboard."""
import json

import pandas as pd

from .analysis import summaries
from .config import CAPACITY, DATA, DOCS, REPORTS, STATIONS
from .inventory import aggregate
from .model import evaluate


def export_dashboard(test, runs, by_leg, results):
    trips = []
    summary = runs.set_index("departure")
    for day, group in test.groupby("departure"):
        columns = ["boarding", "alighting", *CAPACITY, "onboard", "forecast", "reserved_d7"]
        trips.append({"date": str(day.date()), **summary.loc[day].to_dict(),
                      "legs": group[columns].to_dict("records")})
    payload = dict(stations=STATIONS.to_dict("records"), capacity=CAPACITY,
                   trips=trips, byLeg=by_leg.round(3).to_dict("records"), **results)
    script = "const railway = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    (DOCS / "results.js").write_text(script, encoding="utf-8")


def main():
    requests = pd.read_csv(DATA / "requests.csv.gz", parse_dates=["departure"])
    legs, runs = aggregate(requests)
    legs, test, by_leg, results = evaluate(legs)
    results["totals"] = runs.sum(numeric_only=True).to_dict()
    REPORTS.mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)
    summaries(test, runs)
    runs.to_csv(REPORTS / "departures.csv", index=False)
    legs.to_csv(DATA / "leg_occupancy.csv", index=False)
    by_leg.to_csv(REPORTS / "by_leg.csv", float_format="%.4f", index=False)
    test.to_csv(DOCS / "predictions.csv", index=False)
    report = json.dumps(results, indent=2)
    (REPORTS / "metrics.json").write_text(report + "\n", encoding="utf-8")
    print(report, flush=True)
    export_dashboard(test, runs, by_leg, results)
    from .plots import plot_results
    plot_results(test, by_leg)


if __name__ == "__main__":
    main()
