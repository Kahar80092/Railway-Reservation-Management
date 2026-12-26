"""Break down capacity constraints and monthly outcomes for the test period."""
import pandas as pd

from .config import CAPACITY, REPORTS


def summaries(test, runs):
    groups = ["leg", "origin", "destination"]
    tables = []
    for coach, seats in CAPACITY.items():
        part = test.assign(full=test[coach].eq(seats))
        stats = part.groupby(groups, as_index=False).agg(
            mean_count=(coach, "mean"), full_departures=("full", "sum"),
            departures=("full", "size"), full_rate=("full", "mean"),
        )
        stats["coach"] = coach
        stats["seats"] = seats
        stats["occupancy"] = stats.mean_count / seats
        tables.append(stats)
    classes = pd.concat(tables).sort_values(["leg", "coach"])
    classes.to_csv(REPORTS / "capacity.csv", index=False, float_format="%.4f")

    # Count requests once per departure, not once per traversed leg.
    held_out = runs[runs.departure.isin(test.departure)]
    monthly = held_out.groupby(held_out.departure.dt.month).sum(numeric_only=True)
    monthly.index.name = "month"
    monthly["mean_onboard"] = test.groupby("month").onboard.mean()
    monthly["mae"] = test.groupby("month").abs_error.mean()
    monthly.to_csv(REPORTS / "monthly.csv", float_format="%.4f")
