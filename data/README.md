# Data dictionary

The [simulator](../railway/generate.py) uses a fixed NumPy seed, weekday and month multipliers, random station demand, and a preference for shorter journeys. It creates requests for Tuesdays, Fridays and Saturdays from 2023 through 2025. No passenger identifiers or transaction histories were collected.

## Input files

[stations.csv](stations.csv) gives the ten selected station codes and names in route order. Station order and service days are based on the [20807 timetable](https://www.confirmtkt.com/train-schedule/20807). The route is a simplified teaching example.

[requests.csv.gz](requests.csv.gz) is a gzip-compressed CSV with one row per passenger request. Pandas reads it directly.

```python
import pandas as pd

requests = pd.read_csv("data/requests.csv.gz", parse_dates=["departure"])
print(requests.head())
```

| Field | Meaning |
|---|---|
| request_id | Unique integer. Breaks ties between bookings on the same day. |
| departure | Calendar date the train leaves Bhubaneswar, including for passengers boarding later. |
| origin, destination | Boarding station and a later station where the passenger leaves. |
| coach | SL for Sleeper, 3A for AC 3 Tier, 2A for AC 2 Tier. |
| booked_days_before | Whole days from booking until departure, from 1 to 60. |
| cancelled_days_before | Whole days from cancellation until departure. A value of 0 means the departure day and −1 means no cancellation. |

At the seven-day cutoff, bookings with at least seven days of lead time are visible. Cancellations with at least seven days of lead time have already occurred. Cancellations closer to departure have no effect on this snapshot.

## Derived tables

[leg_occupancy.csv](leg_occupancy.csv) contains nine rows per departure. Each row covers a route leg from the named origin up to the next selected stop. Here origin and destination describe the **leg**, whereas in the input they describe the passenger's entire trip.

| Field | Meaning |
|---|---|
| leg, weekday, month | Zero-based route leg and weekday (Monday = 0), month from 1 to 12. |
| SL_d7, 3A_d7, 2A_d7, reserved_d7 | Seats allocated seven days before departure, by class and combined. |
| waiting_d7 | Active unallocated requests that would traverse this leg at the seven-day snapshot. |
| SL, 3A, 2A, onboard | Final occupancy by class and combined. |
| boarding, alighting | Confirmed passengers joining and leaving at the start of this leg. Everyone on the last leg leaves at Amritsar. |
| split | Training, excluded gap or test membership. |

[predictions.csv](../reports/predictions.csv) adds the two baselines (`leg_mean`, `average_pickup`), model prediction (`forecast`), signed error (forecast minus final count) and absolute error for test rows.

[departures.csv](../reports/departures.csv) counts each request once. Occupancy and waitlisted leg counts can include a passenger on multiple legs. Summing them across legs would overstate unique demand.

In [capacity.csv](../reports/capacity.csv) and [by_leg.csv](../reports/by_leg.csv), rates are fractions between 0 and 1. Class capacity is pooled within each leg. The model does not assign berth numbers.
