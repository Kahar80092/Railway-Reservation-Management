"""Reconstruct reservations as they were known at each point in time."""
import numpy as np
import pandas as pd

from .config import CAPACITY, CODES, HORIZON, N_LEGS


def allocate(requests, days_before):
    """Run FIFO allocation on active requests. Release capacity at alighting."""
    used = {key: [0] * N_LEGS for key in CAPACITY}
    wait = [0] * N_LEGS
    boards = [0] * len(CODES)
    exits = [0] * len(CODES)
    totals = dict(confirmed=0, waitlisted=0, cancelled=0)
    for row in requests:
        if row.booked_days_before < days_before:
            continue
        if row.cancelled_days_before >= days_before:
            totals["cancelled"] += 1
            continue
        start, end = row.start, row.end
        inventory = used[row.coach]
        if max(inventory[start:end]) >= CAPACITY[row.coach]:
            totals["waitlisted"] += 1
            for i in range(start, end):
                wait[i] += 1
            continue
        totals["confirmed"] += 1
        boards[start] += 1
        exits[end] += 1
        for i in range(start, end):
            inventory[i] += 1
    return used, wait, boards, exits, totals


def aggregate(frame):
    frame = frame.copy()
    if frame.isna().any().any() or not frame.request_id.is_unique:
        raise ValueError("Missing values or duplicate request IDs")
    order = {code: i for i, code in enumerate(CODES)}
    frame["start"] = frame.origin.map(order)
    frame["end"] = frame.destination.map(order)
    if not ((frame.start < frame.end) & frame.coach.isin(CAPACITY)
            & (frame.booked_days_before >= 1)
            & (frame.cancelled_days_before >= -1)
            & (frame.cancelled_days_before < frame.booked_days_before)).all():
        raise ValueError("Invalid station order, class or event timing")
    frame.sort_values(["departure", "booked_days_before", "request_id"],
                      ascending=[True, False, True], inplace=True)
    rows, runs = [], []
    for day, group in frame.groupby("departure"):
        requests = list(group.itertuples(index=False))
        early, wait, _, _, _ = allocate(requests, HORIZON)
        final, _, boards, exits, totals = allocate(requests, 0)
        runs.append({"departure": day, "requests": len(group), **totals})
        for leg in range(N_LEGS):
            rows.append({
                "departure": day, "leg": leg, "origin": CODES[leg],
                "destination": CODES[leg + 1], "weekday": day.weekday(),
                "month": day.month, "waiting_d7": wait[leg],
                **{f"{k}_d7": v[leg] for k, v in early.items()},
                **{k: v[leg] for k, v in final.items()},
                "boarding": boards[leg], "alighting": exits[leg],
                "onboard": sum(v[leg] for v in final.values()),
            })
    return pd.DataFrame(rows), pd.DataFrame(runs)
