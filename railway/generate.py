"""Create repeatable, anonymous requests. No real passenger records are used."""
import gzip

import numpy as np
import pandas as pd

from .config import CODES, DATA, N_LEGS, SEED


def simulate():
    rng = np.random.default_rng(SEED)
    # Station weights and journey length preferences are scenario assumptions.
    origins, ends = np.triu_indices(N_LEGS + 1, k=1)
    weights = np.array([4, 2, 2.6, 1.6, 2, 1.3, 4.5, 1.5, 1.6, 4])
    base = weights[origins] * weights[ends] / (ends - origins) ** 0.78
    months = [0.96, 0.91, 1.01, 1.03, 1.18, 1.13, 0.91, 0.99, 0.93, 1.16, 1.10, 1.08]
    frames = []
    for day in pd.date_range("2023-01-01", "2025-12-31"):
        if day.weekday() not in (1, 4, 5):
            continue
        season = months[day.month - 1] * {1: 0.88, 4: 1.1, 5: 1.04}[day.weekday()]
        size = rng.poisson(770 * season * rng.lognormal(0, 0.12))
        local = rng.lognormal(0, 0.22, N_LEGS + 1)
        demand = base * local[origins] * local[ends]
        pairs = rng.choice(len(base), size, p=demand / demand.sum())
        start, end = origins[pairs], ends[pairs]
        coach = rng.choice(["SL", "3A", "2A"], size, p=[0.56, 0.29, 0.15])
        # Longer journeys tend to be requested earlier.
        early = rng.random(size) < 0.53 + 0.035 * (end - start)
        lead = np.where(early, rng.integers(7, 61, size), rng.integers(1, 7, size))
        cancel = rng.random(size) < 0.06 + 0.002 * lead
        cancelled_at = np.where(cancel, (rng.random(size) * lead).astype(int), -1)
        frame = pd.DataFrame({
            "departure": day, "origin": np.array(CODES)[start],
            "destination": np.array(CODES)[end], "coach": coach,
            "booked_days_before": lead, "cancelled_days_before": cancelled_at,
        })
        frames.append(frame)
    df = pd.concat(frames, ignore_index=True)
    df.index += 1
    df.index.name = "request_id"
    return df


if __name__ == "__main__":
    data = simulate()
    csv = data.to_csv(lineterminator="\n").encode("utf-8")
    (DATA / "requests.csv.gz").write_bytes(gzip.compress(csv, mtime=0))
    print(f"{len(data):,} requests over {data.departure.nunique()} departures")
