# Railway Reservation Management

**How many seats will be occupied on each part of a train journey, seven days from now?** This Python project follows the Bhubaneswar–Amritsar section of the 20807 Hirakud Express. It reconstructs passenger movements, trains a random forest and compares its forecasts with the final passenger counts.

[Open the interactive journey](https://kahar80092.github.io/Railway-Reservation-Management/) · [View the model results](https://kahar80092.github.io/Railway-Reservation-Management/#analysis) · [Download test predictions](https://raw.githubusercontent.com/Kahar80092/Railway-Reservation-Management/main/docs/predictions.csv)

> The station sequence is based on the [Hirakud Express timetable](https://www.confirmtkt.com/train-schedule/20807). All 380,771 reservation requests, capacities and outcomes are simulated. The results describe this scenario only.

[![Journey replay showing the train, station controls, passenger forecast and class occupancy](reports/dashboard.png)](https://kahar80092.github.io/Railway-Reservation-Management/)

## What the analysis found

Across the 156 simulated departures in 2025, **104,386 of 126,491 requests were confirmed**, 8,776 ended on the waiting list and 13,329 were cancelled.

- **Agra Cantt to New Delhi was the busiest leg.** On average, 246 of 264 seats were occupied. All three classes filled together on 27 departures, but AC 3 Tier alone filled on 99. A train-wide vacancy count can therefore hide shortages in a particular class.
- **The largest average forecast error was near the start.** Bhubaneswar to Sambalpur averaged 8.56 passengers of error, compared with 5.14 from Agra to New Delhi. The model underpredicted the latter by 2.33 passengers on average.
- **May was the busiest month** with an average of 229.8 passengers per leg, compared with 187.5 in February. This reflects the seasonal assumptions in the simulation.

[Class capacity](reports/capacity.csv) · [Monthly breakdown](reports/monthly.csv) · [Leg statistics](reports/by_leg.csv) · [Departure outcomes](reports/departures.csv)

![Mean occupancy and mean absolute error on the nine route legs](docs/legs.png)

## How the reservations work

The simulation covers ten selected stops. A leg connects two consecutive selected stops, even when the actual train calls at additional stations between them.

**Bhubaneswar → Sambalpur → Bilaspur → Katni Murwara → Jhansi → Agra Cantt → New Delhi → Ambala Cantt → Ludhiana → Amritsar**

Each request covers one passenger, one class and a continuous stretch of the route. A seat used from Bhubaneswar to Sambalpur can be reused from Sambalpur to Bilaspur. A passenger going through to Bilaspur needs capacity on both legs. The simulated inventory is 144 Sleeper, 72 AC 3 Tier and 48 AC 2 Tier seats.

Python rebuilds the allocation in booking order twice, at seven days before departure and at departure. Each snapshot excludes cancellations already known at that time. Active requests that cannot fit on every required leg enter the waiting list. The allocation is a simplified class-level simulation. It omits quotas, RAC, seat preferences and passengers who boarded before Bhubaneswar.

## Training and evaluation

Each example represents a **departure and a leg**. The target is the number of confirmed passengers on that leg at departure. All nine legs from a departure stay in the same split.

| Split | Departure dates | Trains | Leg observations |
|---|---|---:|---:|
| Train | 3 Jan 2023 – 24 Dec 2024 | 310 | 2,790 |
| Excluded gap | 27–31 Dec 2024 | 3 | 27 |
| Test | 3 Jan – 30 Dec 2025 | 156 | 1,404 |

The gap keeps the training outcomes earlier than the first test forecast date. The model uses leg number, weekday, month, reserved counts by class, total reservations and waitlisted demand known seven days before departure. Final boardings, alightings, cancellations and occupancy are excluded from the inputs.

| Method | MAE (passengers) | RMSE (passengers) | R² |
|---|---:|---:|---:|
| Training mean for that leg | 24.38 | 30.80 | 0.470 |
| Seven-day count + average historical change for that leg | 9.46 | 12.03 | 0.919 |
| **Random forest** | **7.19** | **9.36** | **0.951** |

The forest reduced mean absolute error by **24.0%** relative to the stronger baseline. Predictions are rounded to whole passengers and bounded by capacity. The scores weight each test leg equally. The chart below averages across legs to show each departure, so errors in opposite directions can cancel out.

![Forecast and final mean occupancy by 2025 departure](docs/forecasts.png)

## Run locally

To explore the saved results, open [docs/index.html](docs/index.html) in a browser after downloading the project. Select a test departure and press **Play journey** or choose a station. **Export CSV** downloads the predictions for all test departures.

To rebuild the analysis, use Python 3.11 and run the following in the repository root.

```bash
python -m venv .venv
```

Activate the environment with `.venv\Scripts\Activate.ps1` on Windows PowerShell or `source .venv/bin/activate` on macOS and Linux.

```bash
python -m pip install -r requirements.txt
python -m railway.pipeline
python -m unittest discover -s tests -v
```

The [input dataset](data/requests.csv.gz) is included. To regenerate it from seed 20807, run `python -m railway.generate` before the pipeline. Tests check seat reuse, booking cutoffs, passenger conservation, capacity limits, chronological splits and published metrics.

## Project guide

| Location | Purpose |
|---|---|
| [data](data/README.md) | Data dictionary, station list, compressed requests and leg observations |
| [railway/generate.py](railway/generate.py) | Simulated booking and cancellation events |
| [railway/inventory.py](railway/inventory.py) | Seat allocation and passenger movement |
| [railway/model.py](railway/model.py) | Forecast features, split, two baselines and random forest |
| [railway/analysis.py](railway/analysis.py) and [plots.py](railway/plots.py) | Pandas summaries and Matplotlib figures |
| [reports](reports/) | Evaluation metrics and analysis tables |
| [docs](docs/) | GitHub Pages dashboard with precomputed Python results |
| [tests](tests/) | Python unit and output consistency tests |

The browser displays saved outputs, so it works without a Python server. To evaluate real-world use, replace the simulated requests with authorized, anonymized booking histories and repeat the time-based evaluation on future departures.
