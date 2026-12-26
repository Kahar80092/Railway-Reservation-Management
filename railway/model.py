"""Train on earlier departures and score once on the held-out year."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from .config import CAPACITY, HORIZON, SEED, TEST_START

EARLY = [f"{k}_d7" for k in CAPACITY]
FEATURES = ["leg", "weekday", "month", *EARLY, "waiting_d7", "reserved_d7"]
METHODS = ["leg_mean", "average_pickup", "forecast"]


def scores(y, pred):
    return {
        "MAE": mean_absolute_error(y, pred),
        "RMSE": root_mean_squared_error(y, pred),
        "R2": r2_score(y, pred),
    }


def evaluate(legs):
    legs = legs.copy()
    legs["reserved_d7"] = legs[EARLY].sum(axis=1)
    # Exclude the gap so all training outcomes predate the first forecast.
    legs["split"] = "gap"
    legs.loc[legs.departure < TEST_START - pd.Timedelta(days=HORIZON), "split"] = "train"
    legs.loc[legs.departure >= TEST_START, "split"] = "test"
    train = legs[legs.split == "train"]
    test = legs[legs.split == "test"].copy()
    forest = RandomForestRegressor(n_estimators=200, min_samples_leaf=4, random_state=SEED)
    forest.fit(train[FEATURES], train.onboard)
    test["leg_mean"] = test.leg.map(train.groupby("leg").onboard.mean())
    pickup = (train.onboard - train.reserved_d7).groupby(train.leg).mean()
    test["average_pickup"] = test.reserved_d7 + test.leg.map(pickup)
    test["forecast"] = forest.predict(test[FEATURES])
    test[METHODS] = test[METHODS].clip(0, sum(CAPACITY.values())).round().astype(int)
    metrics = {m: scores(test.onboard, test[m]) for m in METHODS}
    test["error"] = test.forecast - test.onboard
    test["abs_error"] = test.error.abs()
    by_leg = test.groupby(["leg", "origin", "destination"], as_index=False).agg(
        mean_onboard=("onboard", "mean"), mean_forecast=("forecast", "mean"),
        mae=("abs_error", "mean"), bias=("error", "mean"),
        full_rate=("onboard", lambda x: np.mean(x == sum(CAPACITY.values()))),
    )
    splits = {}
    for key, group in legs.groupby("split"):
        splits[key] = dict(first=str(group.departure.min().date()),
                           last=str(group.departure.max().date()),
                           departures=group.departure.nunique(), rows=len(group))
    return legs, test, by_leg, {"splits": splits, "metrics": metrics}
