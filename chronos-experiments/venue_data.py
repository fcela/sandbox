"""Synthetic weekly revenue for a fictional leisure and events operator.

The operator runs a lakeside venue and reports 14 revenue lines every week (weeks end on Friday).
The lines are deliberately different from each other, because that is what makes a single
forecasting recipe hard:

* smooth, trending lines (memberships, licensing, hotel rooms),
* seasonal, calendar-driven lines (gate tickets, food and drink, parking, shop),
* lumpy lines paid on contractual dates (partner bonuses),
* a volatile line that can go negative (resale marketplace, net of refunds),
* three event lines whose revenue is recognised when a booked event takes place. For those we
  also observe the value of confirmed bookings not yet delivered (the "pipeline"): it leads
  revenue by several weeks, but nobody gives us its future values.

Calendar drivers (working days, public-holiday weeks, the summer festival, the holiday shopping
season, contractual settlement weeks, quarter-end weeks) are known for any future week.

Everything is generated from a seed, so the notebook is reproducible. Amounts are in $k.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

WEEK_FREQ = "W-FRI"

# id, description, kind
LINES: list[tuple[str, str, str]] = [
    ("events_private", "Private events and weddings", "pipeline"),
    ("events_corporate", "Corporate conferences", "pipeline"),
    ("group_tours", "Group tours", "pipeline"),
    ("tickets_gate", "Day tickets at the gate", "calendar"),
    ("memberships", "Annual memberships", "smooth"),
    ("food_drink", "Food and drink", "calendar"),
    ("parking", "Parking", "calendar"),
    ("licensing", "Brand licensing fees", "smooth"),
    ("partner_bonus", "Partner performance bonuses", "settlement"),
    ("shop", "On-site shop", "calendar"),
    ("resale_net", "Ticket resale marketplace, net of refunds", "volatile"),
    ("other_income", "Other income", "volatile"),
    ("hotel_rooms", "Hotel rooms", "smooth"),
    ("online_store", "Online store", "calendar"),
]
LINE_IDS = [x[0] for x in LINES]
PIPELINE_LINES = [x[0] for x in LINES if x[2] == "pipeline"]
DESCRIPTIONS = {x[0]: x[1] for x in LINES}

KNOWN_COVARIATES = [
    "working_days",
    "holiday_week",
    "festival_week",
    "holiday_season",
    "settlement_week",
    "quarter_end_week",
]


@dataclass
class VenueData:
    """Long-format data: one row per (line, week)."""

    df: pd.DataFrame  # item_id, timestamp, target, known covariates, pipeline (NaN for non-event lines)
    calendar: pd.DataFrame  # one row per week, known covariates, for the whole simulated span

    def history(self, as_of: pd.Timestamp) -> pd.DataFrame:
        """Everything observed up to and including the week ending ``as_of``."""
        return self.df[self.df["timestamp"] <= as_of]


def make_calendar(start: str, end: str) -> pd.DataFrame:
    weeks = pd.date_range(start, end, freq=WEEK_FREQ)
    days = pd.date_range(weeks[0] - pd.Timedelta(days=6), weeks[-1], freq="D")
    holidays = set(USFederalHolidayCalendar().holidays(days[0], days[-1]))
    weekday = days[days.dayofweek < 5]
    is_holiday = pd.Series([d in holidays for d in weekday], index=weekday)
    week_end = pd.DatetimeIndex([d + pd.Timedelta(days=4 - d.dayofweek) for d in weekday])
    working = (~is_holiday).groupby(week_end).sum().reindex(weeks).fillna(5)
    holiday = is_holiday.groupby(week_end).any().reindex(weeks).fillna(False)

    cal = pd.DataFrame(index=weeks)
    cal["working_days"] = working.astype(float)
    cal["holiday_week"] = holiday.astype(float)
    woy = weeks.isocalendar().week.to_numpy()
    # two summer-festival weeks, announced a year ahead
    cal["festival_week"] = np.isin(woy, [29, 30]).astype(float)
    # from the week of the fourth Thursday of November to Christmas
    cal["holiday_season"] = (
        ((weeks.month == 11) & (weeks.day >= 24)) | ((weeks.month == 12) & (weeks.day <= 27))
    ).astype(float)
    # contractual partner settlements: last week of each quarter, the big one in December
    next_week = weeks + pd.Timedelta(days=7)
    quarter_end = (next_week.quarter != weeks.quarter).astype(float)
    cal["quarter_end_week"] = quarter_end
    cal["settlement_week"] = quarter_end * np.where(weeks.month == 12, 1.0, 0.35)
    cal.index.name = "timestamp"
    return cal


def _season(woy: np.ndarray, peak: float, amp: float) -> np.ndarray:
    return 1.0 + amp * np.cos(2 * np.pi * (woy - peak) / 52.18)


def simulate(start: str = "2017-01-06", end: str = "2026-12-25", seed: int = 9) -> VenueData:
    rng = np.random.default_rng(seed)
    cal = make_calendar(start, end)
    n = len(cal)
    t = np.arange(n) / 52.18
    woy = cal.index.isocalendar().week.to_numpy().astype(float)
    wd = cal["working_days"].to_numpy() / 5.0

    # shared "visitor climate": a slow cycle plus persistent shocks, felt by every line
    climate = np.zeros(n)
    for i in range(1, n):
        climate[i] = 0.97 * climate[i - 1] + rng.normal(0, 0.03)
    climate += 0.08 * np.sin(2 * np.pi * (t - 7) / 6)

    out: dict[str, np.ndarray] = {}
    pipeline: dict[str, np.ndarray] = {}

    def noisy(scale: float, sigma: float, load: float) -> np.ndarray:
        return scale * np.exp(load * climate + rng.normal(0, sigma, n))

    # ---- calendar-driven lines
    fest, hol = cal["festival_week"].to_numpy(), cal["holiday_season"].to_numpy()
    growth = np.exp(0.04 * t)
    out["tickets_gate"] = noisy(420, 0.12, 1.4) * growth * _season(woy, 28, 0.45) * wd**1.2 * (1 + 0.6 * fest)
    out["food_drink"] = noisy(260, 0.10, 1.2) * growth * _season(woy, 28, 0.35) * wd * (1 + 0.45 * fest)
    out["parking"] = noisy(90, 0.07, 1.0) * growth * _season(woy, 28, 0.30) * wd * (1 + 0.5 * fest)
    out["shop"] = noisy(70, 0.11, 1.1) * growth * _season(woy, 30, 0.25) * wd * (1 + 0.3 * fest + 0.5 * hol)
    out["online_store"] = noisy(55, 0.13, 0.9) * np.exp(0.09 * t) * _season(woy, 50, 0.15) * (1 + 1.6 * hol)

    # ---- smooth lines
    out["memberships"] = noisy(300, 0.02, 0.4) * np.exp(0.06 * t) * _season(woy, 20, 0.04)
    out["licensing"] = noisy(150, 0.015, 0.2) * np.exp(0.05 * t + 0.02 * np.sin(2 * np.pi * t / 3))
    out["hotel_rooms"] = noisy(180, 0.05, 0.8) * np.exp(0.07 * t) * _season(woy, 30, 0.20) * (1 + 0.25 * fest)

    # ---- contractual settlements: a small base, then payments in settlement weeks whose size depends
    # on how the year went (unknown in advance, but related to the visitor climate)
    base = noisy(15, 0.25, 0.5)
    settle = cal["settlement_week"].to_numpy()
    perf = pd.Series(climate).rolling(13, min_periods=1).mean().to_numpy()
    payout = settle * 900 * np.exp(2.5 * perf + rng.normal(0, 0.35, n)) * np.exp(0.03 * t)
    out["partner_bonus"] = base + payout

    # ---- volatile lines
    out["resale_net"] = 25 + 120 * climate + rng.standard_t(3, n) * 30 - 10 * cal["holiday_week"].to_numpy()
    out["other_income"] = noisy(40, 0.35, 0.6)

    # ---- event lines: bookings are made weeks ahead; revenue arrives when the event happens.
    # pipeline[t] = value of confirmed bookings made up to week t that have not yet taken place.
    specs = {
        # scale, mean lead (weeks), lead spread, big-booking rate, big-booking size, climate load, quarter-end pull
        "events_private": (210, 9.0, 3.0, 0.10, 900, 1.3, 0.0),
        "events_corporate": (260, 11.0, 4.0, 0.15, 1400, 1.8, 0.35),
        "group_tours": (120, 4.0, 1.5, 0.05, 300, 1.1, 0.0),
    }
    qend = cal["quarter_end_week"].to_numpy().astype(bool)
    for name, (scale, lead, spread, big_rate, big_size, load, qpull) in specs.items():
        booked = scale * np.exp(load * climate + rng.normal(0, 0.15, n)) * np.exp(0.04 * t)
        # bookings for summer weddings and autumn conferences are made in spring
        booked *= _season(woy, 18 if name != "events_corporate" else 30, 0.3)
        revenue = np.zeros(n + 80)
        pipe = np.zeros(n + 80)
        lags = np.arange(1, 40)
        pmf = np.exp(-0.5 * ((lags - lead) / spread) ** 2)
        pmf /= pmf.sum()
        for s in range(n):
            # 8% of booked value is cancelled before the event; nobody knows which in advance
            realised = booked[s] * (1 - 0.08 * rng.uniform(0.5, 1.5))
            revenue[s + lags] += realised * pmf
            pipe[s : s + lags[-1]] += booked[s] * (1 - np.concatenate([[0], np.cumsum(pmf)[:-1]]))[: lags[-1]]
            # occasional large bookings with their own date
            if rng.uniform() < big_rate:
                size = big_size * rng.lognormal(0, 0.5) * np.exp(0.04 * t[s])
                lag = max(2, int(rng.normal(lead + 4, spread + 2)))
                target = s + lag
                if qpull and rng.uniform() < qpull:
                    nxt = np.nonzero(qend[target:])[0]
                    target = target + (nxt[0] if len(nxt) else 0)
                if rng.uniform() > 0.1:  # 10% of large bookings fall through
                    revenue[target] += size
                pipe[s:target] += size
        if qpull:  # conference invoicing also clusters at quarter ends
            shift = 0.25 * revenue[:n] * ~qend
            revenue[:n] -= shift
            for i in np.nonzero(shift)[0]:
                nxt = np.nonzero(qend[i:])[0]
                if len(nxt):
                    revenue[i + nxt[0]] += shift[i]
        out[name] = revenue[:n] * np.exp(rng.normal(0, 0.06, n))
        pipeline[name] = pipe[:n]

    rows = []
    for name in LINE_IDS:
        part = cal.reset_index().copy()
        part.insert(0, "item_id", name)
        part.insert(2, "target", np.round(out[name], 1))
        part["pipeline"] = np.round(pipeline[name], 1) if name in pipeline else np.nan
        rows.append(part)
    df = pd.concat(rows, ignore_index=True)
    # the first year is burn-in for the booking process
    df = df[df["timestamp"] >= pd.Timestamp(start) + pd.Timedelta(days=364)].reset_index(drop=True)
    return VenueData(df=df, calendar=cal)
