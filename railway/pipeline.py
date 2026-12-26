"""Train and test the occupancy model, then save analysis tables and figures."""
import json

import pandas as pd

from .analysis import summaries
from .config import DATA, REPORTS
from .inventory import aggregate
from .model import evaluate


def main():
    requests = pd.read_csv(DATA / "requests.csv.gz", parse_dates=["departure"])
    legs, runs = aggregate(requests)
    legs, test, by_leg, results = evaluate(legs)
    results["totals"] = runs.sum(numeric_only=True).to_dict()
    REPORTS.mkdir(exist_ok=True)
    summaries(test, runs)
    runs.to_csv(REPORTS / "departures.csv", index=False)
    legs.to_csv(DATA / "leg_occupancy.csv", index=False)
    by_leg.to_csv(REPORTS / "by_leg.csv", float_format="%.4f", index=False)
    test.to_csv(REPORTS / "predictions.csv", index=False)
    report = json.dumps(results, indent=2)
    (REPORTS / "metrics.json").write_text(report + "\n", encoding="utf-8")
    print(report, flush=True)
    from .plots import plot_results
    plot_results(test, by_leg)


if __name__ == "__main__":
    main()
