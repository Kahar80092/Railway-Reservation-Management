"""Check reservation accounting, cutoff handling and exported test results."""
import json
import unittest

import numpy as np
import pandas as pd

from railway.config import CAPACITY, DATA, DOCS, HORIZON, N_LEGS, REPORTS
from railway.inventory import aggregate
from railway.model import FEATURES


def example(rows):
    df = pd.DataFrame(rows, columns=["origin", "destination", "booked_days_before",
                                     "cancelled_days_before"])
    df["request_id"] = np.arange(len(df))
    df["departure"] = pd.Timestamp("2025-01-03")
    df["coach"] = "2A"
    return df


class InventoryTest(unittest.TestCase):
    def test_reuse_and_overlap(self):
        n = CAPACITY["2A"]
        # The first leg is full. A through ticket must wait, but a new
        # passenger can take a vacated seat on the second leg.
        data = example([("BBS", "SBP", 12, -1)] * n +
                       [("BBS", "BSP", 11, -1), ("SBP", "BSP", 10, -1)])
        legs, runs = aggregate(data)
        self.assertEqual(legs.onboard.tolist()[:2], [n, 1])
        self.assertEqual(legs.alighting.iloc[1], n)
        self.assertEqual(runs.confirmed.item(), n + 1)
        self.assertEqual(runs.waitlisted.item(), 1)

    def test_late_events_do_not_change_snapshot(self):
        original = example([("BBS", "BSP", 12, -1)])
        revised = example([("BBS", "BSP", 12, 3), ("SBP", "ASR", 4, -1)])
        early, _ = aggregate(original)
        late, _ = aggregate(revised)
        cols = [c for c in early if c.endswith("_d7")]
        pd.testing.assert_frame_equal(early[cols], late[cols])
        self.assertFalse(early.onboard.equals(late.onboard))

    def test_cutoff_and_cancellation_release(self):
        n = CAPACITY["2A"]
        legs, runs = aggregate(example([("BBS", "ASR", 9, 7),
                                        ("BBS", "ASR", 8, 0)] +
                                       [("BBS", "SBP", 7, -1)] * n))
        self.assertEqual(legs.waiting_d7.iloc[0], 1)
        self.assertEqual(runs.cancelled.item(), 2)
        self.assertEqual(runs.confirmed.item(), n)
        self.assertEqual(legs.onboard.iloc[1], 0)

    def test_invalid_route(self):
        with self.assertRaises(ValueError):
            aggregate(example([("ASR", "BBS", 8, -1)]))


class PublishedResultsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.legs = pd.read_csv(DATA / "leg_occupancy.csv", parse_dates=["departure"])
        cls.runs = pd.read_csv(REPORTS / "departures.csv", parse_dates=["departure"])
        cls.test = pd.read_csv(DOCS / "predictions.csv", parse_dates=["departure"])
        cls.report = json.loads((REPORTS / "metrics.json").read_text())

    def test_counts(self):
        d, r = self.legs, self.runs
        self.assertTrue((r.confirmed + r.waitlisted + r.cancelled == r.requests).all())
        self.assertEqual(r.requests.sum(), len(pd.read_csv(DATA / "requests.csv.gz")))
        self.assertTrue((d.groupby("departure").size() == N_LEGS).all())
        np.testing.assert_array_equal(d.groupby("departure").boarding.sum(), r.confirmed)
        flows = (d.boarding - d.alighting).groupby(d.departure).cumsum()
        np.testing.assert_array_equal(flows, d.onboard)
        np.testing.assert_array_equal(d[list(CAPACITY)].sum(axis=1), d.onboard)
        for key, cap in CAPACITY.items():
            for col in [key, key + "_d7"]:
                self.assertTrue(d[col].between(0, cap).all())

    def test_separation(self):
        d = self.legs
        self.assertEqual(d.groupby("departure").split.nunique().max(), 1)
        last_train = d.loc[d.split == "train", "departure"].max()
        self.assertLess(last_train, self.test.departure.min() - pd.Timedelta(days=HORIZON))
        self.assertTrue((self.test.departure.dt.year == 2025).all())
        self.assertTrue(all(col.endswith("_d7") or col in {"leg", "month", "weekday"}
                            for col in FEATURES))
        pd.testing.assert_frame_equal(d[d.split == "test"].reset_index(drop=True),
                                      self.test[d.columns])

    def test_report(self):
        for key, metrics in self.report["metrics"].items():
            err = self.test[key] - self.test.onboard
            self.assertAlmostEqual(err.abs().mean(), metrics["MAE"])
            self.assertAlmostEqual(np.sqrt((err ** 2).mean()), metrics["RMSE"])
            self.assertTrue(self.test[key].between(0, sum(CAPACITY.values())).all())
        self.assertEqual(len(self.test), self.report["splits"]["test"]["rows"])


if __name__ == "__main__":
    unittest.main()
