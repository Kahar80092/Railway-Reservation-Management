"""Static figures for GitHub and the dashboard, generated from test rows only."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

from .config import CAPACITY, DOCS

INK, TEAL, BLUE, MUTED, GRID = "#102b42", "#057e72", "#285aca", "#4c6577", "#e2ebee"


def canvas(title, note):
    fig = plt.figure(figsize=(12, 5.7))
    fig.text(0.065, 0.91, title, size=19, color=INK, weight="bold")
    fig.text(0.065, 0.845, note, size=11, color=MUTED)
    fig.text(0.065, 0.035, "20807   /   BBS – ASR      •      SIMULATED RESERVATIONS      /      2025 TEST SET",
             color=MUTED, size=9, weight="bold")
    return fig


def axes(fig, rect, grid_axis):
    ax = fig.add_axes(rect)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis=grid_axis, color=GRID)
    ax.tick_params(length=0, pad=8, colors=MUTED, labelsize=10)
    return ax


def save(fig, name):
    fig.savefig(DOCS / name, dpi=145, facecolor="white", metadata={"Software": "Railway analytics"})
    plt.close(fig)


def plot_results(test, by_leg):
    capacity = sum(CAPACITY.values())
    labels = by_leg.origin + "  →  " + by_leg.destination
    fig = canvas("Which legs fill up, and where are errors largest?",
                 f"Average share of {capacity} seats occupied and mean absolute forecast error (MAE) by leg.")
    idx = np.arange(len(labels))
    panels = [
        ([0.2, 0.13, 0.38, 0.58], "Mean occupancy", by_leg.mean_onboard / capacity * 100, "%", TEAL),
        ([0.66, 0.13, 0.27, 0.58], "MAE in passengers", by_leg.mae, "", BLUE),
    ]
    for i, (rect, title, values, unit, color) in enumerate(panels):
        ax = axes(fig, rect, "x")
        ax.set_title(title, color=INK, loc="left", pad=14, weight="bold")
        ax.barh(idx, values, color=color, height=0.56)
        ax.set_yticks(idx, labels if i == 0 else [])
        ax.invert_yaxis()
        ax.set_xlim(0, values.max() * 1.2)
        ax.set_xticks([])
        for j, value in enumerate(values):
            ax.text(value + values.max() * 0.025, j, f"{value:.1f}{unit}", va="center", color=INK)
    save(fig, "legs.png")

    fig = canvas("Seven-day forecasts against final occupancy",
                 "Each value is the mean passenger count across the nine legs of one departure.")
    ax = axes(fig, [0.10, 0.19, 0.84, 0.51], "y")
    daily = test.groupby("departure")[["onboard", "forecast"]].mean()
    ax.plot(daily.index, daily.onboard, lw=1.9, color=TEAL, label="Final occupancy")
    ax.plot(daily.index, daily.forecast, lw=1.5, color=BLUE, ls="--", label="Forecast")
    ax.set_ylabel("Passengers per leg", color=MUTED, labelpad=10)
    ax.set_xlim(daily.index.min().replace(day=1), daily.index.max().replace(day=31))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.legend(ncol=2, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.01), labelcolor=INK)
    save(fig, "forecasts.png")
