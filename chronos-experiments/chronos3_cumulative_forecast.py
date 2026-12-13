# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "marimo>=0.19.10",
#     "chronos-forecasting>=3.0,<4",
#     "torch>=2.2",
#     "numpy>=1.26",
#     "pandas>=2.2",
#     "scipy>=1.11",
#     "matplotlib>=3.8",
#     "plotly>=6",
#     "jinja2>=3.1",
# ]
# ///

import marimo

__generated_with = "0.19.10"
app = marimo.App(width="medium", app_title="Chronos-3 Revenue Backtest")


@app.cell(hide_code=True)
def _():
    from textwrap import dedent

    import marimo as mo
    return dedent, mo


@app.cell
def _():
    # Read runtime overrides from the environment and time the forecast steps.
    import os
    import time

    # Use NumPy for simulations, pandas for dated tables, and Matplotlib for the charts.
    # Torch selects the compute device, and SciPy supplies the Gaussian CDF for the copula.
    import matplotlib

    # marimo displays figures inline, including when exporting on a headless machine.
    matplotlib.use("Agg")

    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.ticker import MaxNLocator, PercentFormatter, StrMethodFormatter
    import torch
    from scipy.stats import norm

    # The generator and forecasting implementation are defined in this notebook.
    from dataclasses import dataclass, field
    from pandas.tseries.holiday import USFederalHolidayCalendar

    # Reuse the same colors across the tutorial and the interactive backtest.
    OBSERVED, ACTUAL_BAR, MUTED = "#223441", "#8798a3", "#526775"
    DEEP_TEAL, TEAL = "#00685f", "#198b80"
    BAND_OUTER, BAND_INNER, FORECAST_WASH = "#deeeeb", "#b4d8d2", "#f3f8f7"
    GRID, DIVIDER = "#e1e9e7", "#a3b6b3"
    ORANGE, GREEN, VIOLET = "#ab592d", "#487a54", "#75629b"

    # Keep the plots quiet so lines, bars, and uncertainty bands carry the emphasis.
    # Only horizontal guides are drawn by default. Dates use compact tick labels.
    pd.set_option("display.width", 160)
    plt.rcParams.update({
        "figure.dpi": 125, "figure.facecolor": "white", "figure.titlesize": 16,
        "figure.titleweight": "semibold", "figure.constrained_layout.h_pad": 0.13,
        "figure.constrained_layout.w_pad": 0.18,
        "font.family": "sans-serif", "font.sans-serif": ["Avenir Next", "DejaVu Sans"],
        "font.size": 10, "text.color": OBSERVED,
        "axes.titlelocation": "left", "axes.titleweight": "semibold",
        "axes.titlesize": 12, "axes.titlepad": 10, "axes.labelcolor": MUTED,
        "axes.edgecolor": GRID, "axes.spines.top": False,
        "axes.spines.right": False, "axes.spines.left": False,
        "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True,
        "grid.color": GRID, "grid.linewidth": 0.85,
        "xtick.color": MUTED, "ytick.color": MUTED,
        "xtick.major.size": 0, "ytick.major.size": 0,
        "legend.frameon": False, "legend.fontsize": 9,
        "lines.linewidth": 1.65, "lines.solid_capstyle": "round",
        "axes.formatter.useoffset": False, "date.converter": "concise",
        "axes.prop_cycle": plt.cycler(color=[DEEP_TEAL, ORANGE, VIOLET, GREEN]),
    })

    # An environment override makes it possible to run the tutorial with a smaller checkpoint.
    # CUDA is used when available. The same forecasting code also runs on a CPU.
    MODEL_ID = os.environ.get("CHRONOS_MODEL_ID", "amazon/chronos-3-tiny")
    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

    # For Chronos-3, draw this many scenarios per revenue line in the main forecast.
    # Every scenario contains one simulated value for each remaining week.
    N_PATHS = 2000

    # Start with five full years before the forecast year, then add weeks as they come in.
    # Use 2025 for retrospective evaluation and 2026 for the reporting example.
    HISTORY_YEARS = 5
    BACKTEST_YEAR = 2025
    LIVE_YEAR = 2026

    # A dry run uses randomly initialized weights and fewer backtest dates.
    DRY_RUN = os.environ.get("CHRONOS_DRY_RUN") == "1"

    # Follow gate tickets through the full example and use conferences to illustrate bookings.
    DEMO_LINE = "tickets_gate"
    BOOKING_LINE = "events_corporate"

    # P5 to P95 is the central 90% band. P25 to P75 is the central 50% band.
    FAN_LEVELS = [0.05, 0.25, 0.5, 0.75, 0.95]
    return (
    ACTUAL_BAR,
    BACKTEST_YEAR,
    BAND_INNER,
    BAND_OUTER,
    BOOKING_LINE,
    DEEP_TEAL,
    DEMO_LINE,
    DEVICE,
    DIVIDER,
    DRY_RUN,
    FAN_LEVELS,
    FORECAST_WASH,
    GREEN,
    GRID,
    HISTORY_YEARS,
    LIVE_YEAR,
    LinearSegmentedColormap,
    MODEL_ID,
    MUTED,
    MaxNLocator,
    N_PATHS,
    OBSERVED,
    ORANGE,
    PercentFormatter,
    StrMethodFormatter,
    TEAL,
    USFederalHolidayCalendar,
    VIOLET,
    dataclass,
    field,
    mdates,
    norm,
    np,
    pd,
    plt,
    time,
)


@app.cell(hide_code=True)
def _(mo, plt):
    def show_figure(figure):
        # Capture the figure in this cell and release pyplot's global reference.
        mo.output.append(figure)
        plt.close(figure)


    def show_table(table):
        # pandas DataFrames and styled tables retain their row and column labels.
        mo.output.append(mo.Html(table.to_html()))
    return show_figure, show_table


@app.cell(hide_code=True)
def _(dedent, mo):
    mo.vstack([
        mo.md(r"""
        # From weekly forecasts to year-to-date revenue with Chronos-3

        It's Friday, 28 March 2025. The venue has reported 13 weeks of revenue. Finance asks how much the gate will take in next week, where total gate revenue will stand by the end of September, and how likely it is to finish the year above plan. Each question asks for a distribution, so the team can see a typical outcome and how far the result could vary.

        All revenue is synthetic and measured in thousands of dollars (`$k`). We follow **day tickets at the gate** through one forecast, use **corporate conferences** to show how we handle bookings, and run the same workflow for all 14 revenue lines. The final sections replay 2025 and produce a 2026 reporting view.
        """),
        mo.mermaid(dedent(r"""
        flowchart TD
            subgraph prepare["Notebook · prepare the forecast"]
                inputs["Use revenue through the forecast date<br/>Supply the known calendar and lagged bookings<br/>Select the quarter-end checkpoints"]
            end

            subgraph chronos["Chronos-3 · make the forecasts"]
                model["Run the pretrained model"]
                weeks["Weekly forecast<br/>Quantiles for each future week"]
                totals["Aggregation head<br/>Quantiles of future revenue summed<br/>through each selected quarter end"]
                model --> weeks
                model --> totals
            end

            subgraph scenarios["Notebook · turn quantiles into YTD reports"]
                samples["Sample correlated weekly paths"]
                adjust["Align path totals with the model's quarter-end forecasts"]
                ytd["Add the revenue already reported"]
                report["Calculate YTD bands and the chance of meeting plan"]
                samples --> adjust --> ytd --> report
            end

            inputs --> model
            weeks --> samples
            totals --> adjust

            classDef notebookStep fill:#f1f5f9,stroke:#91a2b6,color:#273747
            classDef chronosStep fill:#e8eefc,stroke:#6882c0,color:#233c73
            class inputs,samples,adjust,ytd,report notebookStep
            class model,weeks,totals chronosStep
            style prepare fill:none,stroke:#91a2b6
            style chronos fill:none,stroke:#6882c0
            style scenarios fill:none,stroke:#91a2b6
        """).strip()),
        mo.md(r"""
        The notebook chooses the forecast window and prepares the inputs, including the bookings lead. Chronos-3 produces the two sets of quantiles when asked. The notebook uses those outputs to build and reconcile the paths, then calculates the reported totals and probabilities.

        **A weekly value is a flow.** Add it to the running balance to get year-to-date (YTD) revenue. If the venue has earned 900 so far and earns 80 and 120 in the next two weeks, the two YTD values are 980 and 1,100. A *path* repeats this calculation for one simulated sequence of future weeks. Each path starts from the same observed balance.
        """),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Before you run

    This file contains the synthetic data generator, forecasting code, diagrams, and charts. Its Python dependencies are declared in the file header. Start the notebook with the command below.

    ```bash
    uvx marimo edit --sandbox chronos3_cumulative_forecast.py
    ```

    The default checkpoint is `amazon/chronos-3-tiny`. The first model run downloads weights if they are absent from the Hugging Face cache. The full replay runs all 52 forecasting origins. Set `CHRONOS_MODEL_ID=amazon/chronos-3-base` before launching to use the larger checkpoint.

    Set `CHRONOS_DRY_RUN=1` before launching to check the whole notebook with randomly initialized weights and fewer origins. This mode works without downloading a checkpoint. Its forecasts are for testing.
    """)
    return


@app.cell(hide_code=True)
def _(USFederalHolidayCalendar, dataclass, np, pd):
    # Generate all revenue and booking data from the embedded seeded simulator.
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
    return DESCRIPTIONS, KNOWN_COVARIATES, LINES, LINE_IDS, PIPELINE_LINES, VenueData, simulate


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 1. Start with the weekly data

    The dataset has one row per revenue line per Friday. `item_id` identifies the line, `timestamp` is the week-ending date, and `target` is that week's revenue. The Friday's date determines which quarter receives the whole week. A quarter's reporting endpoint is therefore its last Friday.

    Each forecast uses five complete calendar years of history plus the observed Fridays of the forecast year. The 2025 replay starts with 2020–2024. The 2026 view starts with 2021–2025. The simulator creates all weeks up front so we can score forecasts later. At each forecast date we slice the history at that date before calling the model.

    The table describes how different the lines are. Compare the weekly maximum with the mean for partner bonuses, and look at the minimum for resale. The same workflow needs to handle quiet weeks, large payments, and negative net revenue.
    """)
    return


@app.cell
def _(
    BACKTEST_YEAR,
    DESCRIPTIONS,
    HISTORY_YEARS,
    LINES,
    PIPELINE_LINES,
    VenueData,
    show_table,
    simulate,
):
    # Generate the weekly revenue, booking snapshots, and calendar once for both years.
    # The simulator's default seed makes the resulting series reproducible.
    _simulated = simulate()


    def data_for_year(year):
        # Keep at least five full calendar years before the requested forecast year.
        first_year = year - HISTORY_YEARS

        # This is the source dataset for a replay. It includes outcomes used later for scoring.
        # Each forecast separately filters revenue and bookings to its own cutoff date.
        rows = _simulated.df.loc[_simulated.df.timestamp.dt.year >= first_year]
        return VenueData(df=rows, calendar=_simulated.calendar)


    data = data_for_year(BACKTEST_YEAR)
    df, cal = data.df, data.calendar

    # The generator describes how each line behaves. Index those descriptions by line ID.
    _kinds = {k: v for k, _, v in LINES}

    # Summarize the preceding completed year as a reference for scale and variability.
    # Grouping by item_id condenses each line's Friday records into one summary row.
    _overview = (
        df[df.timestamp.dt.year == BACKTEST_YEAR - 1]
        .groupby("item_id", sort=False)["target"]
        .agg(total="sum", weekly_mean="mean", weekly_min="min", weekly_max="max")
        .round(0)
    )

    # Attach the human-readable name, simulated behavior, and types of model inputs.
    _overview.insert(0, "description", [DESCRIPTIONS[x] for x in _overview.index])
    _overview.insert(1, "behaviour", [_kinds[x] for x in _overview.index])
    _overview.insert(2, "driver", ["calendar + pipeline" if x in PIPELINE_LINES else "calendar" for x in _overview.index])

    # Report the full stored span separately from the one-year summary shown in the table.
    print(f"{df.timestamp.min():%Y-%m-%d} to {df.timestamp.max():%Y-%m-%d}, {df.timestamp.nunique()} weeks; totals for {BACKTEST_YEAR - 1} in $k")

    show_table(_overview)
    return cal, data, data_for_year, df


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 1.1 Inspect the history

    The panels below show the five complete years before the backtest. The vertical scale differs by line. Compare the repeating summer peaks in gate tickets, the steadier memberships series and the spikes in partner bonuses. Seasonal dates are plausible predictors of the *timing* of a spike. Past revenue shows the model how large the spike has tended to be.
    """)
    return


@app.cell
def _(
    BACKTEST_YEAR,
    DESCRIPTIONS,
    LINE_IDS,
    MaxNLocator,
    OBSERVED,
    StrMethodFormatter,
    data,
    mdates,
    pd,
    plt,
    show_figure,
):
    # Freeze the historical slice on the last calendar day before the backtest year.
    # The history accessor includes reporting Fridays on or before that cutoff.
    initial_history = data.history(pd.Timestamp(f"{BACKTEST_YEAR - 1}-12-31"))

    # Give all 14 lines matching dates on the x-axis and let each panel choose its own dollar scale.
    _fig, _axes = plt.subplots(7, 2, figsize=(12, 15), sharex=True, layout="constrained")
    for _ax, _line in zip(_axes.ravel(), LINE_IDS):
        # Select one line's weekly records. The common time axis makes seasonal timing comparable.
        _series = initial_history.loc[initial_history.item_id == _line]
        _ax.plot(_series.timestamp, _series.target, lw=1.1, color=OBSERVED)
        _ax.set_title(DESCRIPTIONS[_line], fontsize=11)
        _ax.yaxis.set_major_locator(MaxNLocator(4))
        _ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))

    # Label the unit once for the whole figure. Each value represents a week's revenue in $k.
    _axes[-1, 0].xaxis.set_major_locator(mdates.YearLocator())
    _axes[-1, 0].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    _fig.suptitle("Five years of weekly revenue", x=0.06, ha="left")
    _fig.supylabel("Revenue per week ($k)")
    show_figure(_fig)
    return (initial_history,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 1.2 Identify what is available ahead of time

    A **covariate** is another series the model can use to predict the target. This calendar contains six known-future covariates. Working days are a count. A nonzero value in the other rows marks a week with an event or reporting deadline. For settlements, color intensity also reflects the larger contractual weighting in December.

    Read vertically to see the features for one Friday. Notice the two festival weeks in July and the December settlement. The dates and settlement weights are known in advance. Sales and the eventual payment amount are still uncertain.
    """)
    return


@app.cell
def _(
    BACKTEST_YEAR,
    BAND_INNER,
    BAND_OUTER,
    DEEP_TEAL,
    KNOWN_COVARIATES,
    LinearSegmentedColormap,
    cal,
    np,
    plt,
    show_figure,
):
    # Select the calendar columns for the forecast year. Their full-year values are available in advance.
    year_calendar = cal.loc[str(BACKTEST_YEAR), KNOWN_COVARIATES]

    # Share dates between the working-day count and the rows of calendar flags.
    _fig, (_top, _bottom) = plt.subplots(
        2, 1, figsize=(11, 4.6), sharex=True, height_ratios=[1, 2], layout="constrained"
    )

    # Use a step plot because working days are a discrete count attached to each Friday.
    _top.step(year_calendar.index, year_calendar.working_days, where="mid", color=DEEP_TEAL)
    _top.fill_between(year_calendar.index, year_calendar.working_days, 3,
                     step="mid", color=BAND_OUTER, linewidth=0)
    _top.set(ylabel="Working days", yticks=[3, 4, 5], ylim=(2.9, 5.25))

    # The first covariate was drawn above. Give each of the remaining five flags its own row.
    # Reserve the darkest color for the largest settlement weight.
    _calendar_colors = LinearSegmentedColormap.from_list("calendar", [BAND_INNER, DEEP_TEAL])
    for _row, _feature in enumerate(KNOWN_COVARIATES[1:]):
        # Only positive values mark an active week. Use the value to size and color its square.
        _active = year_calendar[_feature].gt(0)
        _bottom.scatter(
            year_calendar.index[_active], np.full(_active.sum(), _row),
            marker="s", s=36 + 56 * year_calendar.loc[_active, _feature],
            c=year_calendar.loc[_active, _feature], vmin=0, vmax=1, cmap=_calendar_colors,
            edgecolor="white", linewidth=0.65,
        )

    # Translate code column names to axis labels and keep the first flag at the top.
    _bottom.set(yticks=range(5), yticklabels=[s.replace("_", " ") for s in KNOWN_COVARIATES[1:]],
               xlabel="Week ending Friday")
    _bottom.invert_yaxis()
    _fig.suptitle(f"{BACKTEST_YEAR} calendar features known in advance", x=0.06, ha="left")
    show_figure(_fig)
    return (year_calendar,)


@app.cell(hide_code=True)
def _(KNOWN_COVARIATES, LINE_IDS, PIPELINE_LINES, dataclass, np, pd):
    PERIODS = ["Q1", "Q2", "Q3", "Q4"]


    # --------------------------------------------------------------------------------------------------
    # calendar of the forecast year
    # --------------------------------------------------------------------------------------------------
    @dataclass
    class YearFrame:
        year: int
        weeks: pd.DatetimeIndex  # week-ending dates that belong to the year
        quarter: np.ndarray  # quarter (1..4) of each week

        @property
        def n_weeks(self) -> int:
            return len(self.weeks)

        def period_end_index(self, period: str) -> int:
            """Index (0-based, within the year) of the last week of a quarter; "FY" is Q4."""
            q = 4 if period == "FY" else int(period[1])
            return int(np.nonzero(self.quarter == q)[0][-1])


    def year_frame(calendar: pd.DataFrame, year: int) -> YearFrame:
        weeks = calendar.index[calendar.index.year == year]
        return YearFrame(year=year, weeks=weeks, quarter=weeks.quarter.to_numpy())


    def checkpoints(yf: YearFrame, n_obs: int) -> tuple[list[str], list[int]]:
        """Remaining quarter ends after ``n_obs`` observed weeks, as forecast-step counts."""
        labels, steps = [], []
        for p in PERIODS:
            end = yf.period_end_index(p)
            if end >= n_obs:
                labels.append(p)
                steps.append(end - n_obs + 1)
        return labels, steps


    # --------------------------------------------------------------------------------------------------
    # forecasting back ends
    # --------------------------------------------------------------------------------------------------
    @dataclass
    class Forecast:
        """What a back end returns for the remaining weeks of the year, one row per line."""

        levels: np.ndarray  # quantile levels
        step_q: np.ndarray | None = None  # (S, H, Q): quantiles of each future week
        agg_q: np.ndarray | None = None  # (S, K, Q): quantiles of the sum from now to each checkpoint
        paths: np.ndarray | None = None  # (S, N, H): sample paths, for back ends that produce them natively


    class Chronos3Backend:
        """Zero-shot Chronos-3: nothing is trained; each week we simply re-run it on the longer history.

        ``pipeline_mode`` says how the three event lines use the confirmed-bookings pipeline, whose
        future values are unknown:

        * ``"none"``: ignore it.
        * ``"past"``: pass it as a past-only covariate; the model learns the lead in context.
        * ``"lead"``: also pass it shifted forward by its estimated lead ``L`` as a covariate whose
          first ``L`` future values are known (they were observed ``L`` weeks ago) and the rest are
          missing (NaN). This hands the model the part of the future the pipeline really reveals.
        """

        def __init__(
            self,
            model_id: str = "amazon/chronos-3-base",
            device: str = "cpu",
            pipeline_mode: str = "lead",
            leads: dict[str, int] | None = None,
            pipeline=None,
        ):
            from chronos import Chronos3Pipeline

            self.pipeline = pipeline or Chronos3Pipeline.from_pretrained(model_id, device_map=device)
            self.levels = np.asarray(self.pipeline.quantiles, dtype=float)
            self.pipeline_mode = pipeline_mode
            self.leads = leads or {}

        def _items(self, hist: pd.DataFrame, future_cal: pd.DataFrame, lines: list[str]) -> list[dict]:
            H = len(future_cal)
            items = []
            for name in lines:
                h = hist[hist["item_id"] == name]
                past = {c: h[c].to_numpy(float) for c in KNOWN_COVARIATES}
                fut = {c: future_cal[c].to_numpy(float) for c in KNOWN_COVARIATES}
                if name in PIPELINE_LINES and self.pipeline_mode in ("past", "lead"):
                    pipe = h["pipeline"].to_numpy(float)
                    past["pipeline"] = pipe
                    if self.pipeline_mode == "lead":
                        L = int(self.leads[name])
                        shifted = np.r_[np.full(L, np.nan), pipe][: len(pipe) + L]
                        past["pipeline_lead"] = shifted[: len(pipe)]
                        known = shifted[len(pipe) :]
                        fut["pipeline_lead"] = np.r_[known, np.full(max(0, H - L), np.nan)][:H]
                items.append(dict(target=h["target"].to_numpy(float), past_covariates=past, future_covariates=fut))
            return items

        def forecast(self, hist, future_cal, steps, lines=LINE_IDS, rng=None) -> Forecast:
            H = len(future_cal)
            # items with the same covariates go in one batch; the event lines carry extra covariates
            groups = [[x for x in lines if x not in PIPELINE_LINES], [x for x in lines if x in PIPELINE_LINES]]
            if self.pipeline_mode == "none":
                groups = [list(lines)]
            step_q = np.zeros((len(lines), H, len(self.levels)))
            agg_q = np.full((len(lines), len(steps), len(self.levels)), np.nan)
            can_aggregate = H <= self.pipeline.model_prediction_length
            for group in groups:
                if not group:
                    continue
                idx = [lines.index(x) for x in group]
                items = self._items(hist, future_cal, group)
                preds = self.pipeline.predict(items, prediction_length=H)  # each (1, Q, H)
                step_q[idx] = np.stack([p[0].T.numpy() for p in preds])
                if can_aggregate:
                    for k, h in enumerate(steps):
                        preds = self.pipeline.predict(
                            items, prediction_length=H, aggregation="sum", aggregation_indices=list(range(h))
                        )
                        agg_q[idx, k] = np.stack([p[0, :, 0].numpy() for p in preds])
            step_q = np.sort(step_q, axis=-1)  # guard against tiny numerical crossings
            agg_q = np.sort(agg_q, axis=-1)
            return Forecast(levels=self.levels, step_q=step_q, agg_q=None if not can_aggregate else agg_q)


    class SeasonalNaiveBackend:
        """A spreadsheet-style benchmark: same week last year, rescaled to the recent run rate, with
        historical errors of that rule resampled in 8-week blocks to make sample paths."""

        def __init__(self, n_paths: int = 2000, levels: np.ndarray | None = None, block: int = 8):
            self.n_paths = n_paths
            self.levels = np.asarray(levels if levels is not None else np.r_[0.001, 0.01, np.arange(0.05, 0.96, 0.05), 0.99, 0.999])
            self.block = block

        @staticmethod
        def _rule(y: np.ndarray, t: int, h: int) -> float:
            """Forecast of y[t + h] from data up to y[t] (needs t >= 64)."""
            recent, before = y[t - 12 : t + 1], y[t - 64 : t - 51]
            base = y[t + h - 52] if h <= 52 else y[t + h - 104]
            if recent.sum() > 0 and before.sum() > 0:
                return base * float(np.clip(recent.sum() / before.sum(), 0.5, 2.0))
            return base + (recent.mean() - before.mean())

        def forecast(self, hist, future_cal, steps, lines=LINE_IDS, rng=None) -> Forecast:
            rng = rng or np.random.default_rng(0)
            H = len(future_cal)
            paths = np.zeros((len(lines), self.n_paths, H))
            for s, name in enumerate(lines):
                y = hist.loc[hist["item_id"] == name, "target"].to_numpy(float)
                t = len(y) - 1
                point = np.array([self._rule(y, t, h) for h in range(1, H + 1)])
                # errors of the same rule over the last three years (one week ahead)
                ts = np.arange(max(64, t - 156), t)
                err = y[ts + 1] - np.array([self._rule(y, u, 1) for u in ts])
                n_blocks = int(np.ceil(H / self.block))
                starts = rng.integers(0, len(err) - self.block, size=(self.n_paths, n_blocks))
                draws = err[(starts[..., None] + np.arange(self.block)).reshape(self.n_paths, -1)[:, :H]]
                paths[s] = point + draws
            return Forecast(levels=self.levels, paths=paths)
    return (
    Chronos3Backend,
    Forecast,
    PERIODS,
    SeasonalNaiveBackend,
    YearFrame,
    checkpoints,
    year_frame,
)


@app.cell(hide_code=True)
def _(
    Forecast,
    LINE_IDS,
    PERIODS,
    VenueData,
    YearFrame,
    checkpoints,
    dataclass,
    field,
    norm,
    np,
    pd,
    year_frame,
):
    # from marginal quantiles to coherent paths
    # --------------------------------------------------------------------------------------------------
    RHO_GRID = np.r_[-0.4, -0.2, 0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.98]


    def gaussian_ar1(e: np.ndarray, rho: float) -> np.ndarray:
        """Turn iid N(0,1) draws (N, H) into a stationary AR(1) with unit variance."""
        z = np.empty_like(e)
        z[:, 0] = e[:, 0]
        c = np.sqrt(1 - rho**2)
        for h in range(1, e.shape[1]):
            z[:, h] = rho * z[:, h - 1] + c * e[:, h]
        return z


    def weekly_from_uniform(u: np.ndarray, step_q: np.ndarray, levels: np.ndarray) -> np.ndarray:
        """Inverse marginal CDFs: u (N, H) -> weekly values (N, H)."""
        return np.stack([np.interp(u[:, h], levels, step_q[h]) for h in range(step_q.shape[0])], axis=1)


    def _spread(x: np.ndarray, levels: np.ndarray | None = None) -> float:
        if levels is None:  # samples
            q10, q90 = np.quantile(x, [0.1, 0.9])
        else:  # quantiles at ``levels``
            q10, q90 = np.interp([0.1, 0.9], levels, x)
        return q90 - q10


    def fit_rho(step_q, total_q, levels, e) -> float:
        """Week-to-week copula correlation that makes the sampled total as wide as ``total_q``."""
        target = _spread(total_q, levels)
        best, best_err = 0.0, np.inf
        for rho in RHO_GRID:
            total = weekly_from_uniform(norm.cdf(gaussian_ar1(e, rho)), step_q, levels).sum(axis=1)
            err = abs(np.log((_spread(total) + 1e-9) / (target + 1e-9)))
            if err < best_err:
                best, best_err = rho, err
        return float(best)


    def reconcile(weekly: np.ndarray, agg_q: np.ndarray, steps: list[int], levels: np.ndarray) -> np.ndarray:
        """Rank-map each path's running total at each checkpoint onto ``agg_q`` and spread the change
        evenly over the weeks since the previous checkpoint."""
        N, H = weekly.shape
        cum = weekly.cumsum(axis=1)
        adj = np.zeros_like(cum)
        prev_h, prev_delta = 0, np.zeros(N)
        u = (np.arange(N) + 0.5) / N
        for k, h in enumerate(steps):
            if np.isnan(agg_q[k]).any():
                continue
            total = cum[:, h - 1]
            order = np.argsort(total)
            target = np.empty(N)
            target[order] = np.interp(u, levels, agg_q[k])
            delta = target - total
            ramp = np.arange(1, h - prev_h + 1) / (h - prev_h)
            adj[:, prev_h:h] = prev_delta[:, None] + (delta - prev_delta)[:, None] * ramp
            prev_h, prev_delta = h, delta
        adj[:, prev_h:] = prev_delta[:, None]
        return np.diff(cum + adj, axis=1, prepend=0.0)


    def build_paths(fc: Forecast, steps: list[int], n_paths: int, rng, rho: float | None = None, reconcile_paths=True):
        """Joint sample paths (S, N, H) from a ``Forecast``; returns (paths, fitted rho per line)."""
        if fc.paths is not None:
            return fc.paths, np.full(fc.paths.shape[0], np.nan)
        S, H, _ = fc.step_q.shape
        out = np.zeros((S, n_paths, H))
        rhos = np.zeros(S)
        for s in range(S):
            e = rng.standard_normal((n_paths, H))
            has_agg = fc.agg_q is not None and not np.isnan(fc.agg_q[s, -1]).any()
            r = rho if rho is not None else (fit_rho(fc.step_q[s], fc.agg_q[s, -1], fc.levels, e) if has_agg else 0.0)
            rhos[s] = r
            weekly = weekly_from_uniform(norm.cdf(gaussian_ar1(e, r)), fc.step_q[s], fc.levels)
            if reconcile_paths and has_agg:
                weekly = reconcile(weekly, fc.agg_q[s], steps, fc.levels)
            out[s] = weekly
        return out, rhos


    # --------------------------------------------------------------------------------------------------
    # the weekly view
    # --------------------------------------------------------------------------------------------------
    @dataclass
    class CumulativeForecast:
        """The view after ``n_obs`` weeks of ``yf.year`` have been observed."""

        yf: YearFrame
        n_obs: int
        lines: list[str]
        observed: np.ndarray  # (S, n_obs) this year's weekly actuals so far
        paths: np.ndarray  # (S, N, H) sampled future weekly values
        forecast: Forecast
        steps: list[int]
        labels: list[str]
        rho: np.ndarray = field(default_factory=lambda: np.zeros(0))

        @property
        def as_of(self) -> pd.Timestamp:
            return self.yf.weeks[self.n_obs - 1] if self.n_obs else self.yf.weeks[0] - pd.Timedelta(days=7)

        @property
        def ytd(self) -> np.ndarray:
            """(S, N, n_weeks) year-to-date total at every week of the year, per path."""
            S, N, _ = self.paths.shape
            done = np.broadcast_to(self.observed.cumsum(axis=1)[:, None, :], (S, N, self.n_obs))
            to_date = done[:, :, -1:] if self.n_obs else np.zeros((S, N, 1))
            return np.concatenate([done, to_date + self.paths.cumsum(axis=2)], axis=2)

        def _s(self, line: str) -> int:
            return self.lines.index(line)

        def ytd_at(self, line: str, period: str) -> np.ndarray:
            """Samples of the year-to-date total at the end of a quarter ("Q1".."Q4") or the year ("FY")."""
            return self.ytd[self._s(line), :, self.yf.period_end_index(period)]

        def quarter_total(self, line: str, quarter: str) -> np.ndarray:
            """Samples of one quarter's own revenue."""
            ytd = self.ytd[self._s(line)]
            end = self.yf.period_end_index(quarter)
            start = int(np.nonzero(self.yf.quarter == int(quarter[1]))[0][0])
            return ytd[:, end] - (ytd[:, start - 1] if start > 0 else 0.0)

        def prob_at_least(self, line: str, period: str, level: float) -> float:
            return float((self.ytd_at(line, period) >= level).mean())

        def fan(self, line: str, levels=(0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95)) -> pd.DataFrame:
            """Quantiles of the year-to-date path at every week."""
            q = np.quantile(self.ytd[self._s(line)], levels, axis=0).T
            return pd.DataFrame(q, index=self.yf.weeks, columns=[str(x) for x in levels])

        def weekly_fan(self, line: str, levels=(0.1, 0.5, 0.9)) -> pd.DataFrame:
            q = np.quantile(self.paths[self._s(line)], levels, axis=0).T
            return pd.DataFrame(q, index=self.yf.weeks[self.n_obs :], columns=[str(x) for x in levels])

        def summary(self, levels=(0.1, 0.5, 0.9)) -> pd.DataFrame:
            """Year-to-date quantiles at each remaining quarter end; the Q4 end is shown as "FY"."""
            rows = []
            for line in self.lines:
                for p in [x for x in PERIODS[:3] if self.yf.period_end_index(x) >= self.n_obs] + ["FY"]:
                    q = np.quantile(self.ytd_at(line, p), levels)
                    rows.append(dict(line=line, period=p, **{f"P{int(100 * l)}": v for l, v in zip(levels, q)}))
            return pd.DataFrame(rows)


    def weekly_view(
        data: VenueData,
        backend,
        year: int,
        n_obs: int,
        lines: list[str] = LINE_IDS,
        n_paths: int = 2000,
        seed: int = 0,
        **path_kwargs,
    ) -> CumulativeForecast:
        """Re-run the model after ``n_obs`` weeks of ``year`` and return the full cumulative view."""
        yf = year_frame(data.calendar, year)
        as_of = yf.weeks[n_obs - 1] if n_obs else yf.weeks[0] - pd.Timedelta(days=7)
        hist = data.history(as_of)
        hist = hist[hist["item_id"].isin(lines)]
        future_cal = data.calendar.loc[yf.weeks[n_obs:]]
        labels, steps = checkpoints(yf, n_obs)
        rng = np.random.default_rng([seed, year, n_obs])
        fc = backend.forecast(hist, future_cal, steps, lines=list(lines), rng=rng)
        paths, rhos = build_paths(fc, steps, n_paths, rng, **path_kwargs)
        this_year = hist[hist["timestamp"].dt.year == year]
        observed = np.stack([this_year.loc[this_year["item_id"] == x, "target"].to_numpy(float) for x in lines])
        observed = observed.reshape(len(lines), n_obs)
        return CumulativeForecast(yf, n_obs, list(lines), observed, paths, fc, steps, labels, rhos)


    # --------------------------------------------------------------------------------------------------
    # scoring
    # --------------------------------------------------------------------------------------------------
    def crps_samples(x: np.ndarray, y: float) -> float:
        """Continuous ranked probability score of a sample (lower is better)."""
        x = np.sort(x)
        n = len(x)
        return float(np.mean(np.abs(x - y)) - np.sum((2 * np.arange(1, n + 1) - n - 1) * x) / n**2)


    def samples_from_quantiles(q: np.ndarray, levels: np.ndarray, n: int = 2000) -> np.ndarray:
        return np.interp((np.arange(n) + 0.5) / n, levels, q)


    def alternative_totals(cf: CumulativeForecast, line: str, period: str, method: str) -> np.ndarray:
        """Year-to-date samples at a period end under the shortcuts that the path recipe replaces.

        * ``"paths"``: the reconciled paths (the recipe in this module)
        * ``"sum_of_quantiles"``: add up each week's quantiles at the same level
        * ``"independent"``: sample each week on its own and add up
        """
        s = cf._s(line)
        if method == "paths":
            return cf.ytd_at(line, period)
        fc = cf.forecast
        h = cf.yf.period_end_index(period) - cf.n_obs + 1
        done = cf.observed[s].sum()
        if method == "sum_of_quantiles":
            return done + samples_from_quantiles(fc.step_q[s, :h].sum(axis=0), fc.levels)
        if method == "independent":
            rng = np.random.default_rng(1)
            u = rng.uniform(size=(2000, h))
            return done + weekly_from_uniform(u, fc.step_q[s, :h], fc.levels).sum(axis=1)
        raise ValueError(method)


    def score(views: list[CumulativeForecast], data: VenueData, methods=("paths",)) -> pd.DataFrame:
        """One row per (origin week, line, remaining period end, method) with the realised value,
        its probability integral transform (PIT), CRPS and interval hits."""
        rows = []
        for cf in views:
            yf = cf.yf
            actual = data.df[data.df["timestamp"].dt.year == yf.year]
            for line in cf.lines:
                y_year = actual.loc[actual["item_id"] == line, "target"].to_numpy(float)
                scale = np.abs(y_year).sum() + 1e-9
                for p in [x for x in PERIODS if yf.period_end_index(x) >= cf.n_obs]:
                    y = y_year[: yf.period_end_index(p) + 1].sum()
                    for m in methods:
                        if m != "paths" and cf.forecast.step_q is None:
                            continue
                        x = alternative_totals(cf, line, p, m)
                        lo80, hi80 = np.quantile(x, [0.1, 0.9])
                        lo50, hi50 = np.quantile(x, [0.25, 0.75])
                        rows.append(
                            dict(
                                n_obs=cf.n_obs,
                                line=line,
                                period=p,
                                is_year_end=p == "Q4",
                                method=m,
                                actual=y,
                                median=np.median(x),
                                pit=float((x < y).mean() + 0.5 * (x == y).mean()),
                                crps_pct=100 * crps_samples(x, y) / scale,
                                in50=lo50 <= y <= hi50,
                                in80=lo80 <= y <= hi80,
                                width80_pct=100 * (hi80 - lo80) / scale,
                            )
                        )
        return pd.DataFrame(rows)


    def estimate_lead(hist: pd.DataFrame, line: str, max_lead: int = 20) -> int:
        """Weeks by which the bookings pipeline leads revenue: the lag at which the pipeline's
        year-on-year growth best matches the year-on-year growth of 4-week revenue."""
        h = hist[hist["item_id"] == line].set_index("timestamp")
        gy = np.log(h["target"].rolling(4).sum().clip(lower=1e-6)).diff(52)
        gp = np.log(h["pipeline"].clip(lower=1e-6)).diff(52)
        corr = [gp.shift(L).corr(gy) for L in range(1, max_lead + 1)]
        return int(np.nanargmax(corr) + 1)


    def random_tiny_pipeline(seed: int = 0):
        """A randomly initialised, untrained Chronos-3 with the real architecture and quantile grid.

        Its forecasts are meaningless. It exists only to dry-run the notebook's plumbing (shapes,
        covariates, the aggregation head, path building) on a machine that cannot download weights.
        """
        import torch
        from chronos import Chronos3Config, Chronos3Model, Chronos3Pipeline

        torch.manual_seed(seed)
        levels = [0.001, 0.005, 0.01, 0.025] + [round(x, 3) for x in np.linspace(0.05, 0.95, 19)] + [0.975, 0.99, 0.995, 0.999]
        cfg = Chronos3Config(
            d_model=64,
            d_kv=16,
            d_ff=128,
            num_layers=2,
            num_heads=4,
            use_aggregation_head=True,
            chronos_config=dict(
                context_length=512,
                input_patch_size=16,
                input_patch_stride=16,
                output_patch_size=16,
                quantiles=levels,
                max_output_patches=4,
            ),
        )
        return Chronos3Pipeline(Chronos3Model(cfg))
    return (
    CumulativeForecast,
    RHO_GRID,
    alternative_totals,
    crps_samples,
    estimate_lead,
    gaussian_ar1,
    random_tiny_pipeline,
    samples_from_quantiles,
    score,
    weekly_from_uniform,
    weekly_view,
)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. Turn past bookings into a usable forecasting input

    For event lines, the raw **bookings pipeline** is the value of confirmed bookings still awaiting delivery. Revenue is recognized when an event takes place. A large booking can lift the pipeline weeks before it lifts revenue, and cancellations or shifts in event dates make that relationship imperfect.

    The comparison later uses three inputs. `none` omits bookings. `past` includes the observed raw pipeline. `lead` adds a lagged copy of that pipeline, so that a few values of the copy are available at future revenue dates. The main workflow uses `lead`.

    ### 2.1 Estimate the lead using pre-backtest history

    For revenue, first sum four consecutive weeks to smooth the timing of individual events. For both series, take logs and subtract the value 52 weeks earlier. A log difference of 0.10 is about 10% growth. This transformation reduces recurring seasonal effects and makes the co-movement easier to see. (The model still receives revenue and pipeline values in dollars, with amounts expressed in $k.)

    For each candidate lead $L$ from 1 to 20 weeks, correlate revenue growth in week $t$ with pipeline growth in week $t-L$. Pick the lead with the highest correlation. The left panel checks the alignment for corporate conferences. The right panel shows how the choice was made for all three event lines. A broad peak means several nearby leads have similar historical alignment.
    """)
    return


@app.cell
def _(
    BOOKING_LINE,
    DEEP_TEAL,
    DESCRIPTIONS,
    ORANGE,
    PIPELINE_LINES,
    estimate_lead,
    initial_history,
    mdates,
    np,
    plt,
    show_figure,
):
    # Estimate leads from pre-2025 history to keep the backtest outcomes out of the choice.
    _train = initial_history
    LEADS = {_line: estimate_lead(_train, _line) for _line in PIPELINE_LINES}

    # Recreate the same 20 candidate lags here so readers can see the entire correlation curve.
    _lags = range(1, 21)
    _fig, _axes = plt.subplots(1, 2, figsize=(12, 3.5), layout="constrained")

    for _line in PIPELINE_LINES:
        # Align revenue and pipeline by reporting Friday before applying any transformation.
        _series = _train.loc[_train.item_id == _line].set_index("timestamp")

        # Sum four weeks to smooth event timing. Take log changes over 52 weeks to compare
        # like seasons. A tiny positive floor keeps the logarithm defined for very small values.
        _revenue_growth = np.log(_series.target.rolling(4).sum().clip(lower=1e-6)).diff(52)
        _booking_growth = np.log(_series.pipeline.clip(lower=1e-6)).diff(52)

        # A positive shift moves an older booking snapshot to a later revenue date.
        # pandas computes the correlation over dates where both growth series are available.
        _correlation = [_booking_growth.shift(lag).corr(_revenue_growth) for lag in _lags]

        # Mark the lag selected by the backend. The candidate list starts at one, so subtract
        # one to find its zero-based position in the correlation list.
        _lead = LEADS[_line]
        _curve, = _axes[1].plot(_lags, _correlation, label=f"{DESCRIPTIONS[_line]} ({_lead} weeks)")
        _axes[1].scatter(_lead, _correlation[_lead - 1], color=_curve.get_color(), zorder=3)

        # Zoom in on one event line to show what the alignment looks like in the underlying series.
        if _line == BOOKING_LINE:
            _axes[0].plot(_revenue_growth, color=DEEP_TEAL, label="Four-week revenue")
            _axes[0].plot(_booking_growth.shift(_lead), color=ORANGE, label=f"Pipeline shifted by {_lead} weeks")

    # The left axis shows growth over time. The right shows correlation by candidate lead.
    _axes[0].set(title=DESCRIPTIONS[BOOKING_LINE], ylabel="52-week log change")
    _axes[0].xaxis.set_major_locator(mdates.YearLocator())
    _axes[0].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    _axes[1].set(title="Pick the highest historical correlation",
                xlabel="Candidate lead (weeks)", ylabel="Correlation", xticks=[1, 5, 10, 15, 20])

    for _ax in _axes:
        _ax.legend(fontsize=8)
    show_figure(_fig)
    return (LEADS,)


@app.cell(hide_code=True)
def _(dedent, mo):
    mo.vstack([
        mo.md(r"""
        ### 2.2 See which future rows can be filled

        If Friday $t$ is the most recent observation and $L=2$, the shifted input on the first two future Fridays comes from records we already have. From the third future Friday onward, it would require a booking snapshot that has yet to arrive.
        """),
        mo.mermaid(dedent(r"""
        flowchart LR
            subgraph snapshots["Raw booking snapshots"]
                direction TB
                prior["B(t−1) · observed"]
                latest["B(t) · observed at the cutoff"]
                future["B(t+1) · still unknown"]
            end
            subgraph shifted["Shifted feature by revenue week"]
                direction TB
                first["Week t+1 · available"]
                second["Week t+2 · available"]
                third["Week t+3 · missing"]
            end

            prior --> first
            latest --> second
            future -.-> third
        """).strip()),
        mo.md(r"""
        At any horizon $h$, the shifted input is known when $h \le L$ because $t+h-L \le t$. The actual lead for corporate conferences comes from the plot above. We'll see these same gaps in the inputs at the March forecast date.
        """),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3. Read a probabilistic forecast

    **P10**, **P50**, and **P90** are the 10th, 50th, and 90th percentiles. In a continuous forecast, P10 is a value with a 10% chance of landing below it, P50 is the median, and the range from P10 to P90 contains the middle 80% of the forecast probability. A P90 of 120 for next week means about a 90% chance next week's revenue is at or below 120. A P90 for the year applies that same idea to a different random quantity.

    Chronos-3 uses the provided history as context with its pretrained weights (**zero-shot forecasting**). In each update we ask it for two kinds of quantiles for every line:

    | Model output | Each distribution describes | Array dimensions |
    | --- | --- | --- |
    | `step_q` | Revenue in one future week | Lines × future weeks × quantile levels |
    | `agg_q` | Sum of future revenue from the first unobserved week through a chosen quarter end | Lines × remaining quarter ends × quantile levels |

    The **aggregation head** is the model component we ask for those sums. Both outputs describe the unobserved future. We add the already reported revenue later to express the forecast in YTD dollars.
    """)
    return


@app.cell
def _(
    Chronos3Backend,
    DEVICE,
    DRY_RUN,
    LEADS,
    MODEL_ID,
    N_PATHS,
    SeasonalNaiveBackend,
    mo,
    random_tiny_pipeline,
):
    # The random-weight model exercises the same forecast interface in the dry run.
    if DRY_RUN:
        pipe = random_tiny_pipeline()
        mo.output.append(mo.callout("Dry run with random weights. Use these outputs to check execution.", kind="warn"))
    else:
        from chronos import Chronos3Pipeline

        # Load the pretrained checkpoint for forecasting. The device map places its weights
        # on the selected device, and the initial load can use cached or downloaded weights.
        pipe = Chronos3Pipeline.from_pretrained(MODEL_ID, device_map=DEVICE)
        mo.output.append(mo.md(f"**Checkpoint:** {MODEL_ID} on {DEVICE}"))

    # Give the Chronos-3 wrapper the lead for each event line and select the shifted input.
    # Set up the seasonal-naive benchmark now so both backends can use the same replay code.
    model = Chronos3Backend(pipeline=pipe, pipeline_mode="lead", leads=LEADS)
    naive = SeasonalNaiveBackend(n_paths=N_PATHS)

    # Inspect the model's native quantile grid, which the sampling step will interpolate.
    print(f"{len(model.levels)} quantile levels, from {model.levels[0]:g} to {model.levels[-1]:g}")
    return model, naive, pipe


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 4. Work through one Friday update

    ### 4.1 Draw the boundary between observations and forecasts

    For this example, issue the forecast after 13 Fridays, at the end of Q1. The history includes everything through Friday 28 March. The forecast starts on 4 April and runs through the last Friday in December. Q2, Q3, and year end are checkpoints on that same horizon. At Q3, for instance, the aggregation head sums from April through September. Q3 revenue by itself is the difference between YTD at Q3 and YTD at Q2.

    In the first panel, look at the unshaded weeks before the forecast date and the shaded horizon after it. Green markers in the second panel are calendar flags available throughout the horizon. In the bottom panel, the teal points beyond the cutoff come from past booking snapshots. The empty stretch is where the shifted pipeline is unknown.
    """)
    return


@app.cell
def _(
    BACKTEST_YEAR,
    BOOKING_LINE,
    DEEP_TEAL,
    DEMO_LINE,
    DIVIDER,
    FORECAST_WASH,
    GREEN,
    LEADS,
    LINE_IDS,
    OBSERVED,
    ORANGE,
    cal,
    checkpoints,
    data,
    df,
    np,
    pd,
    plt,
    show_figure,
    year_calendar,
    year_frame,
):
    # Build the list of reporting Fridays and their quarter assignments.
    yf = year_frame(cal, BACKTEST_YEAR)
    N_OBS = 13

    # The 13th observation is at position 12. The forecast begins at position 13.
    as_of = yf.weeks[N_OBS - 1]

    # Keep revenue and raw bookings through the cutoff. Calendar values remain available
    # for the entire forecast horizon because their dates and flags are known in advance.
    history = data.history(as_of)
    future_calendar = cal.loc[yf.weeks[N_OBS:]]

    # A checkpoint step counts future weeks through the quarter end, including that week.
    # Subtract one to look up the corresponding zero-based date in the future calendar.
    _checkpoint_labels, _checkpoint_steps = checkpoints(yf, N_OBS)
    checkpoint_dates = future_calendar.index[np.asarray(_checkpoint_steps) - 1]


    def annual_actuals(year):
        # Pivot the stored outcomes for one year into a table with one Friday per row
        # and one revenue line per column. Keep the generator's column order.
        rows = df.loc[df.timestamp.dt.year == year]
        return rows.pivot(index="timestamp", columns="item_id", values="target")[LINE_IDS]


    # The full outcome table is available for plots and scoring. Below, slice it at the
    # reporting date when showing what the forecaster would have known.
    actual = annual_actuals(BACKTEST_YEAR)
    _lead = LEADS[BOOKING_LINE]
    _pipeline_history = history.loc[history.item_id == BOOKING_LINE].set_index("timestamp").pipeline

    # Extend the observed pipeline index across the horizon before shifting it.
    # This places older snapshots on future Fridays and leaves later entries missing.
    _shifted_pipeline = _pipeline_history.reindex(_pipeline_history.index.union(future_calendar.index)).shift(_lead)
    shifted_future = _shifted_pipeline.reindex(future_calendar.index)

    # Use the same x-axis on all three panels to line up the cutoff and quarter ends.
    _fig, _axes = plt.subplots(3, 1, figsize=(12, 6), sharex=True, layout="constrained")
    for _ax in _axes:
        _ax.axvspan(as_of, yf.weeks[-1], color=FORECAST_WASH, zorder=0)
        _ax.axvline(as_of, color=OBSERVED, linestyle=":")
        for _date in checkpoint_dates:
            _ax.axvline(_date, color=DIVIDER, linestyle="--", linewidth=0.8)

    # Show only the gate revenue reported by the cutoff. Label the Q4 endpoint as FY.
    _axes[0].plot(yf.weeks[:N_OBS], actual[DEMO_LINE].iloc[:N_OBS], color=OBSERVED, marker=".", label="Reported gate revenue")
    for _label, _date in zip(_checkpoint_labels, checkpoint_dates):
        _axes[0].annotate("FY" if _label == "Q4" else _label, (_date, 0.93), xycoords=("data", "axes fraction"),
                         ha="right", xytext=(-4, 0), textcoords="offset points")

    _axes[0].set_ylabel("Revenue ($k)")
    _axes[0].legend(loc="lower right", fontsize=8)

    # Each row marks a different calendar feature already established for those Fridays.
    for _row, _feature in enumerate(["holiday_week", "festival_week", "holiday_season", "settlement_week"]):
        _flagged = year_calendar.index[year_calendar[_feature].gt(0)]
        _axes[1].scatter(_flagged, np.full(len(_flagged), _row), color=GREEN, marker="s", s=22)

    _axes[1].set_yticks(range(4), ["Public holiday", "Festival", "Shopping season", "Settlement"])
    _axes[1].invert_yaxis()
    _axes[1].set_ylim(3.45, -0.45)

    # Show the reported pipeline in orange and the shifted observations in teal.
    # The teal series ends as soon as a future week would require an unseen snapshot.
    _axes[2].plot(yf.weeks[:N_OBS], _pipeline_history.reindex(yf.weeks[:N_OBS]), color=ORANGE, label="Reported pipeline")
    _axes[2].plot(shifted_future, color=DEEP_TEAL, marker="o", markersize=3, label=f"Known values after shifting {_lead} weeks")

    # Leave a little space at each end so the first and last Friday markers stay visible.
    _axes[2].set(xlabel="Week ending Friday", ylabel="Bookings ($k)",
                xlim=(yf.weeks[0] - pd.Timedelta(days=4), yf.weeks[-1] + pd.Timedelta(days=4)))
    _axes[2].legend(loc="lower right", fontsize=8)

    _fig.suptitle(f"What the model can see on {as_of:%d %B %Y}")
    show_figure(_fig)
    return N_OBS, actual, annual_actuals, as_of, checkpoint_dates, future_calendar, yf


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.2 Inspect the model quantiles before drawing paths

    `weekly_view` runs the model and builds the paths we will unpack below. First look at its stored **raw** weekly quantiles. The teal band is a separate interval for each future Friday. It tells you where revenue for that Friday might fall. Reading across the band does not give the trajectory of a simulated year.

    The dot and segment on the right represent an entirely different quantity, a sum of future weeks. The table puts the first week's distribution alongside the three aggregate distributions. Check the number of weeks in each row before comparing its dollar amounts.
    """)
    return


@app.cell
def _(
    BACKTEST_YEAR,
    BAND_INNER,
    BAND_OUTER,
    DEEP_TEAL,
    DEMO_LINE,
    DESCRIPTIONS,
    FAN_LEVELS,
    MaxNLocator,
    N_OBS,
    N_PATHS,
    OBSERVED,
    actual,
    as_of,
    data,
    future_calendar,
    model,
    np,
    pd,
    plt,
    show_figure,
    show_table,
    time,
    weekly_view,
):
    # Run one complete Friday update. The wrapper cuts the history, requests forecasts,
    # and builds the reconciled samples used later in the notebook.
    _t0 = time.perf_counter()
    view = weekly_view(data, model, BACKTEST_YEAR, N_OBS, n_paths=N_PATHS)

    # Keep the raw Chronos-3 outputs and locate gate tickets on the first array dimension.
    fc = view.forecast
    gate_index = view.lines.index(DEMO_LINE)

    # Print the elapsed time and array shapes to distinguish the weekly horizon from the checkpoint count.
    print(f"{view.n_obs} weeks observed, {len(future_calendar)} to forecast for {len(view.lines)} lines "
          f"in {time.perf_counter() - _t0:.1f}s")
    print(f"Weekly quantiles {fc.step_q.shape} · Aggregate quantiles {fc.agg_q.shape}")


    def fan_quantiles(quantiles, levels, index):
        # Each row contains quantiles for one date. Interpolate the model's levels to the
        # five levels used by the fan chart, then give the rows their dates.
        requested = np.array([np.interp(FAN_LEVELS, levels, row) for row in quantiles])
        return pd.DataFrame(requested, index=index, columns=[str(level) for level in FAN_LEVELS])


    def draw_fan(ax, fan, median_label="Median"):
        # Draw the outer P5–P95 band first, the inner P25–P75 band over it, and the median on top.
        ax.fill_between(fan.index, fan["0.05"], fan["0.95"], color=BAND_OUTER, linewidth=0, label="Middle 90%")
        ax.fill_between(fan.index, fan["0.25"], fan["0.75"], color=BAND_INNER, linewidth=0, label="Middle 50%")
        ax.plot(fan.index, fan["0.5"], color=DEEP_TEAL, linewidth=2, label=median_label)


    # The table uses P10, P50, and P90. Compare the first future Friday with sums ending
    # at each checkpoint. The first column makes clear how many weeks each row covers.
    p10_p50_p90 = [0.1, 0.5, 0.9]
    _names = [f"Week ending {future_calendar.index[0]:%d %b}", "Through Q2", "Through Q3", "Through FY"]
    _raw_outputs = pd.DataFrame(
        [np.interp(p10_p50_p90, fc.levels, q) for q in [fc.step_q[gate_index, 0], *fc.agg_q[gate_index]]],
        index=_names, columns=["P10 ($k)", "P50 ($k)", "P90 ($k)"],
    )
    _raw_outputs.insert(0, "Future weeks summed", [1, *view.steps])

    show_table(_raw_outputs.round(1))

    # The left plot draws the raw weekly quantiles and overlays only reported outcomes.
    _fig, (_weekly_ax, _sum_ax) = plt.subplots(1, 2, figsize=(12, 4.2), width_ratios=[1.8, 1], layout="constrained")
    draw_fan(_weekly_ax, fan_quantiles(fc.step_q[gate_index], fc.levels, future_calendar.index))
    _weekly_ax.plot(actual.index[:N_OBS], actual[DEMO_LINE].iloc[:N_OBS], color=OBSERVED, label="Reported on forecast date")
    _weekly_ax.axvline(as_of, color=OBSERVED, linestyle=":")

    _weekly_ax.set(title="Weekly distributions", ylabel="Revenue per week ($k)", xlabel="Week ending Friday")
    _weekly_ax.legend(fontsize=8)

    # The right plot drops the single-week table row. For each remaining sum, the line
    # spans P10 to P90 and the dot marks P50.
    _aggregate = _raw_outputs.iloc[1:]
    _intervals = _sum_ax.hlines(_aggregate.index, _aggregate["P10 ($k)"], _aggregate["P90 ($k)"],
                             color=BAND_INNER, linewidth=7, label="P10 to P90")
    _intervals.set_capstyle("round")
    _sum_ax.xaxis.set_major_locator(MaxNLocator(4))
    _sum_ax.scatter(_aggregate["P50 ($k)"], _aggregate.index, color=DEEP_TEAL, zorder=3, label="P50")

    # Read the checkpoints from nearest to farthest, top to bottom.
    _sum_ax.invert_yaxis()
    _sum_ax.set(title="Aggregation head", xlabel="Future revenue summed ($k)")
    _sum_ax.legend(fontsize=8)

    _fig.suptitle(DESCRIPTIONS[DEMO_LINE])
    show_figure(_fig)
    return draw_fan, fc, gate_index, p10_p50_p90, view


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.3 See why the dependence between weeks matters

    Imagine two weeks, each with a 50% chance of earning 80 and a 50% chance of earning 120. The *marginal distribution* is the distribution for a single week taken on its own. All three cases below have the same weekly marginals. Follow the possible pairs in each table, then compare the distribution of their sums.

    | How the weeks move | Possible pairs (week 1, week 2) | Chances for the total |
    | --- | --- | --- |
    | Opposite | (80, 120), (120, 80) | 200 every time |
    | Independently | (80, 80), (80, 120), (120, 80), (120, 120) | 160 with 25%, 200 with 50%, 240 with 25% |
    | In lockstep | (80, 80), (120, 120) | 160 with 50%, 240 with 50% |

    All three totals average 200. Their spreads differ because
    $\operatorname{Var}(Y_1+Y_2) = \operatorname{Var}(Y_1)+\operatorname{Var}(Y_2)+2\operatorname{Cov}(Y_1,Y_2)$.
    Covariance measures whether deviations from each week's mean tend to have the same sign. Positive covariance adds uncertainty to the sum. Negative covariance lets some deviations cancel.

    Adding every week's P90 amounts to assigning the same percentile to every week (the lockstep case). Sampling each week independently sets covariance to zero. The aggregate forecast gives us a model estimate of the spread to aim for.
    """)
    return


@app.cell
def _(PercentFormatter, TEAL, plt, show_figure):
    # Share both axes so the three ways of pairing weekly values can be compared directly.
    _fig, _axes = plt.subplots(1, 3, figsize=(11, 3.6), sharex=True, sharey=True, layout="constrained")

    # Two weeks taking values of 80 or 120 can only sum to 160, 200, or 240.
    _totals = [160, 200, 240]

    # Give each possible total a probability under each dependence assumption. For example,
    # with independent weeks, two of the four equally likely pairs produce 200.
    for _ax, _title, _chances in zip(
        _axes, ["Opposite", "Independent", "Lockstep"], [[0, 1, 0], [0.25, 0.5, 0.25], [0.5, 0, 0.5]]
    ):
        # Each bar is the probability mass at one exact total. Omit labels for zero-mass cases.
        _bars = _ax.bar(_totals, _chances, width=22, color=TEAL)
        _ax.bar_label(_bars, labels=[f"{p:.0%}" if p else "" for p in _chances], padding=3)

        # Leave headroom above 100% for the label on the opposite-movement example.
        _ax.set(title=_title, xlabel="Two-week total ($k)", xticks=_totals, ylim=(0, 1.15))

    _axes[0].set_ylabel("Probability")
    _axes[0].yaxis.set_major_formatter(PercentFormatter(1))
    _fig.suptitle("Identical weekly distributions, three different distributions for the sum")
    show_figure(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.4 Convert percentiles into weekly scenarios

    A **joint sample path** assigns one simulated revenue value to every future week. Build a path in two steps.

    1. **Draw related percentiles.** Generate a Gaussian AR(1) series $Z_h=\rho Z_{h-1}+\sqrt{1-\rho^2},\,\varepsilon_h$, starting with a standard-normal draw. The innovations $\varepsilon_h$ are independent standard-normal draws. A positive $\rho$ makes adjacent values tend to stay on the same side of zero. Apply the standard-normal cumulative distribution function $\Phi$ to each value to obtain percentiles $U_h=\Phi(Z_h)$ between 0 and 1. Each $U_h$ is uniform on its own. The collection of percentiles carries the dependence, which is why this construction is called a **copula**.
    2. **Turn each percentile into that week's revenue.** Look up $U_h$ on week $h$'s quantile curve, interpolating between the model's output levels. Outside the quantile grid the code uses the nearest endpoint. Each week keeps the model's own distribution before reconciliation, up to interpolation and sampling error. The normal draws only determine which percentiles tend to occur together.

    The backend tries a grid of $\rho$ values for each revenue line. It uses the same underlying random draws for each candidate and chooses the one whose simulated year-end P90 minus P10 is closest to the aggregation head's width on a relative scale. $\rho$ is the lag-one correlation of the hidden Gaussian series. Correlations between dollar amounts can differ.

    The first figure checks the dependence fit and shows how one percentile becomes next Friday’s revenue. The figure that follows traces percentile sequences for three draws in its upper panel and the corresponding gate revenue in its lower panel. Follow one color through the same Friday in both panels. Two Fridays at the same percentile can imply different amounts because their weekly quantile curves differ.
    """)
    return


@app.cell
def _(
    BACKTEST_YEAR,
    DEEP_TEAL,
    GREEN,
    N_OBS,
    N_PATHS,
    OBSERVED,
    ORANGE,
    PercentFormatter,
    RHO_GRID,
    TEAL,
    fc,
    future_calendar,
    gate_index,
    gaussian_ar1,
    norm,
    np,
    plt,
    show_figure,
    view,
    weekly_from_uniform,
):
    # Reproduce the draws inside weekly_view at the same seed and line position.
    # The forecast seeds the generator from the seed, year, and count of observed weeks.
    # Draw through the gate-ticket line so the gate-ticket paths start at the same position in the stream.
    _rng = np.random.default_rng([0, BACKTEST_YEAR, N_OBS])
    _innovations = _rng.standard_normal((gate_index + 1, N_PATHS, len(future_calendar)))[gate_index]

    # Apply the fitted AR(1) coefficient to introduce dependence between neighboring weeks.
    # The Gaussian CDF maps each latent draw to a uniform percentile, and the week's
    # quantile curve maps that percentile to a revenue amount in $k.
    _rho = view.rho[gate_index]
    _percentiles = norm.cdf(gaussian_ar1(_innovations, _rho))
    raw_paths = weekly_from_uniform(_percentiles, fc.step_q[gate_index], fc.levels)

    # Reuse these path indices across the plots so each color follows the same scenario.
    example_paths = [0, 1, 2]

    # Hold the innovations fixed when comparing candidate correlations. Changes in width
    # then reflect the candidate dependence applied to the same random inputs.
    _candidate_widths = []
    for _candidate in RHO_GRID:
        _candidate_uniforms = norm.cdf(gaussian_ar1(_innovations, _candidate))
        _candidate_paths = weekly_from_uniform(_candidate_uniforms, fc.step_q[gate_index], fc.levels)

        # Sum each scenario over the forecast weeks, then measure the middle 80% of those sums.
        _candidate_widths.append(np.diff(np.quantile(_candidate_paths.sum(axis=1), [0.1, 0.9]))[0])

    # The final checkpoint is the year-end target. Find its P90 minus P10 and retrieve
    # the sampled width at the coefficient that the backend chose.
    _target_width = np.diff(np.interp([0.1, 0.9], fc.levels, fc.agg_q[gate_index, -1]))[0]
    _selected_width = _candidate_widths[np.flatnonzero(RHO_GRID == _rho)[0]]

    # Plot the simulated widths against the aggregate target and highlight the selected grid point.
    _fig, (_fit_ax, _lookup_ax) = plt.subplots(1, 2, figsize=(12, 4.1), layout="constrained")
    _fit_ax.plot(RHO_GRID, _candidate_widths, color=TEAL, marker=".", label="Simulated total width")
    _fit_ax.axhline(_target_width, color=ORANGE, linestyle="--", label="Aggregation head width")
    _fit_ax.scatter(_rho, _selected_width, color=DEEP_TEAL, zorder=3, label=f"Selected ρ = {_rho:g}")

    _fit_ax.set(title="Choose dependence using the year-end spread",
               xlabel="Candidate latent correlation", ylabel="Year-end P90 − P10 ($k)")
    _fit_ax.legend(fontsize=8)

    # Use the first path's first Friday to illustrate inverse quantile sampling.
    # The x-coordinate is its percentile and the y-coordinate is its implied revenue.
    _lookup_ax.plot(fc.levels, fc.step_q[gate_index, 0], color=DEEP_TEAL)
    _u, _amount = _percentiles[0, 0], raw_paths[0, 0]
    _lookup_ax.axvline(_u, color=ORANGE, linestyle=":")
    _lookup_ax.axhline(_amount, color=ORANGE, linestyle=":")
    _lookup_ax.scatter(_u, _amount, color=ORANGE, zorder=3)

    _lookup_ax.set(title=f"Draw 1 for the first Friday: {_u:.0%} maps to {_amount:,.0f} $k",
                  xlabel="Percentile", ylabel="Revenue ($k)")
    show_figure(_fig)

    # Plot percentiles and dollar amounts on the same dates for three selected scenarios.
    _fig, _axes = plt.subplots(2, 1, figsize=(12, 5), sharex=True, layout="constrained")
    for _path, _color in zip(example_paths, [DEEP_TEAL, ORANGE, GREEN]):
        _axes[0].plot(future_calendar.index, _percentiles[_path], color=_color, label=f"Draw {_path + 1}")
        _axes[1].plot(future_calendar.index, raw_paths[_path], color=_color)

    # The horizontal line is the median percentile. It helps show whether a draw falls
    # on the high or low side of that week's forecast.
    _axes[0].axhline(0.5, color=OBSERVED, linestyle=":", linewidth=1)

    _axes[0].set(ylabel="Percentile draw", yticks=[0, 0.25, 0.5, 0.75, 1])
    _axes[0].yaxis.set_major_formatter(PercentFormatter(1))
    _axes[0].legend(ncols=3, fontsize=8)
    _axes[1].set(xlabel="Week ending Friday", ylabel="Revenue ($k)")
    _fig.suptitle(f"Map percentiles into weekly gate revenue (latent correlation {_rho:g})")
    show_figure(_fig)
    return example_paths, raw_paths


@app.cell(hide_code=True)
def _(dedent, mo):
    mo.vstack([
        mo.md(r"""
        ### 4.5 Align the paths at quarter ends

        The copula gives us a starting set of weekly paths. One fitted correlation can get the year-end spread in the right neighborhood. The aggregation head also gives us a center, a distribution shape, and forecasts for earlier quarter ends.

        At each checkpoint, sort the paths by their running total of future revenue. Assign the lowest path a low percentile from the aggregation head, the next path a slightly higher percentile, and so on. For $N$ paths, ordered position $i$ uses percentile $(i-0.5)/N$, where $i$ starts at 1. The gap between a path's assigned and original totals is its correction at that checkpoint.

        The code spreads the change in correction uniformly over the weeks since the previous checkpoint. Suppose one path's Q2 total needs +30 and its Q3 total needs +10. With three weeks per segment in the diagram, Q2 weeks receive +10 each. Q3 weeks receive a cumulative change of −20 in total, leaving the path +10 at the end of Q3.
        """),
        mo.mermaid(dedent(r"""
        flowchart LR
            origin["Forecast date<br/>Running correction 0"]
            q2["Q2 end<br/>Running correction +30"]
            q3["Q3 end<br/>Running correction +10"]

            origin -->|Add 10 per week for 3 weeks| q2
            q2 -->|Subtract 6⅔ per week for 3 weeks| q3
        """).strip()),
        mo.md(r"""
        The left plot overlays the original and corrected running totals for three identical path IDs. The right plot checks the full distribution at year end using a **cumulative distribution function**, where the height is the fraction of outcomes at or below the amount on the horizontal axis. The reconciled distribution overlaps the aggregation target by construction. Moving weekly values to hit the totals can also move their weekly quantiles. The table below the chart measures the size of that movement for gate tickets in this run.
        """),
    ])
    return


@app.cell
def _(
    DEEP_TEAL,
    DEMO_LINE,
    GREEN,
    N_PATHS,
    ORANGE,
    PercentFormatter,
    VIOLET,
    alternative_totals,
    checkpoint_dates,
    example_paths,
    fc,
    future_calendar,
    gate_index,
    mdates,
    np,
    p10_p50_p90,
    pd,
    plt,
    raw_paths,
    samples_from_quantiles,
    show_figure,
    show_table,
    view,
):
    # The wrapper has already reconciled the weekly scenarios. Select the same revenue line
    # as in raw_paths so each row can be compared with its original scenario.
    reconciled_paths = view.paths[gate_index]

    # Add the actual YTD balance to each row's running sum of future weeks.
    # Axis 1 runs across weeks in both matrices, and each resulting row is a YTD path.
    _observed_total = view.observed[gate_index].sum()
    _raw_ytd = _observed_total + raw_paths.cumsum(axis=1)
    final_ytd = _observed_total + reconciled_paths.cumsum(axis=1)


    def draw_cdf(ax, samples, **kwargs):
        # The empirical CDF is the sorted sample plotted against the fraction of draws at
        # or below each value. Use a step function so jumps represent probability mass.
        x = np.sort(samples)
        ax.step(x, np.arange(1, len(x) + 1) / len(x), where="post", **kwargs)


    _fig, (_path_ax, _cdf_ax) = plt.subplots(1, 2, figsize=(13, 4), layout="constrained")

    # Use the same color in each pair to compare a single path before and after reconciliation.
    # Dashes mark the original path and dots mark its reconciled checkpoint values.
    for _path, _color in zip(example_paths, [DEEP_TEAL, ORANGE, GREEN]):
        _path_ax.plot(future_calendar.index, _raw_ytd[_path], color=_color, linestyle="--", alpha=0.65,
                     label="Before" if _path == 0 else None)
        _path_ax.plot(future_calendar.index, final_ytd[_path], color=_color,
                     label="After" if _path == 0 else None)

        # Convert the count of future weeks to a zero-based column index for the marker positions.
        _path_ax.scatter(checkpoint_dates, final_ytd[_path, np.asarray(view.steps) - 1], color=_color, s=18)

    # Add a vertical guide for each checkpoint, with FY as the name for the final quarter end.
    for _label, _date in zip(view.labels, checkpoint_dates):
        _path_ax.axvline(_date, color="0.65", linestyle=":", linewidth=0.8)
        _path_ax.annotate("FY" if _label == "Q4" else _label, (_date, 0.03), xycoords=("data", "axes fraction"),
                         ha="right", xytext=(-3, 0), textcoords="offset points")

    _path_ax.set(title="Corrections spread between checkpoints", ylabel="YTD gate revenue ($k)",
                xlabel="Week ending Friday")
    _path_ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    _path_ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    _path_ax.legend(fontsize=8)

    # Compare two simple ways of combining weekly quantiles with the correlated scenarios.
    # All curves measure full-year YTD revenue, including the amount already observed.
    for _method, _color, _label in [
        ("independent", GREEN, "Independent weeks"), ("sum_of_quantiles", ORANGE, "Add weekly quantiles")
    ]:
        draw_cdf(_cdf_ax, alternative_totals(view, DEMO_LINE, "FY", _method), color=_color, label=_label)
    draw_cdf(_cdf_ax, _raw_ytd[:, -1], color=VIOLET, label="Before reconciliation")

    # Build an evenly spaced quantile sample from the aggregation head's year-end target.
    # Reconciliation assigns those target amounts to the ordered paths, so the curves overlap.
    _target = _observed_total + samples_from_quantiles(fc.agg_q[gate_index, -1], fc.levels, n=N_PATHS)
    draw_cdf(_cdf_ax, _target, color="0.6", linewidth=4, label="Aggregation head")
    draw_cdf(_cdf_ax, final_ytd[:, -1], color=DEEP_TEAL, linestyle="--", label="After reconciliation")

    _cdf_ax.set(title="Compare year-end distributions", xlabel="Full-year gate revenue ($k)",
               ylabel="Probability of finishing at or below")
    _cdf_ax.yaxis.set_major_formatter(PercentFormatter(1))
    _cdf_ax.legend(fontsize=8)
    show_figure(_fig)

    # Calculate the change in each week's sample percentiles after reconciliation.
    # Axis 0 runs over scenarios, so weekly_shift has one row per percentile and one column per Friday.
    _weekly_shift = np.quantile(reconciled_paths, p10_p50_p90, axis=0) - np.quantile(raw_paths, p10_p50_p90, axis=0)

    # Summarize the magnitude of the change across future weeks for each percentile.
    show_table(pd.DataFrame(
        {"Median absolute change ($k)": np.median(np.abs(_weekly_shift), axis=1),
         "Largest absolute change ($k)": np.max(np.abs(_weekly_shift), axis=1)},
        index=["Weekly P10", "Weekly P50", "Weekly P90"],
    ).round(1))
    return final_ytd, reconciled_paths


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.6 Add the actuals and read a cumulative fan chart

    If $A_t$ is reported YTD revenue at the forecast date and $Y^{(i)}_j$ is sampled revenue in future week $j$ on path $i$, then that path's YTD estimate $h$ weeks ahead is

    $$
    \mathrm{YTD}^{(i)}_{t+h}=A_t+\sum_{j=1}^{h}Y^{(i)}_j.
    $$

    The left panel shows the revised distribution of revenue *in* each week. The right shows the distribution of revenue *through* each week. Thin teal lines follow individual scenarios in both panels. At any one date, the shaded bands are the central 50% and 90% of all paths at that date. The 90% statement applies to each date individually. A probability about staying inside the band all year would require checking each path at every date. The dotted actuals arrived after the forecast and let us check the forecast in hindsight.
    """)
    return


@app.cell
def _(
    DEMO_LINE,
    DESCRIPTIONS,
    FAN_LEVELS,
    N_OBS,
    OBSERVED,
    TEAL,
    actual,
    as_of,
    checkpoint_dates,
    draw_fan,
    final_ytd,
    future_calendar,
    plt,
    reconciled_paths,
    show_figure,
    view,
):
    # Use all paths to compute the bands and display just 20 individual trajectories to keep them readable.
    fan_levels = tuple(FAN_LEVELS)
    _display_paths = slice(0, 20)
    _fig, (_weekly_ax, _ytd_ax) = plt.subplots(1, 2, figsize=(12, 4.4), sharex=True, layout="constrained")
    _gate = actual[DEMO_LINE]

    # The left panel uses future weekly flows. The right uses cumulative totals, with each
    # future path starting from the same reported YTD balance.
    for _ax, _fan, _paths, _truth, _title in [
        (_weekly_ax, view.weekly_fan(DEMO_LINE, levels=fan_levels), reconciled_paths,
         _gate, "Revenue in each week ($k)"),
        (_ytd_ax, view.fan(DEMO_LINE, levels=fan_levels), final_ytd,
         _gate.cumsum(), "Revenue through each week ($k)"),
    ]:
        draw_fan(_ax, _fan)

        # Each selected path is a row. Transpose to put dates along the first dimension for Matplotlib.
        _ax.plot(future_calendar.index, _paths[_display_paths].T, color=TEAL, linewidth=0.7, alpha=0.30)

        # Draw the observed prefix as a solid line. Start the dotted hindsight line at the
        # last observed Friday so the transition connects to the same value.
        _ax.plot(_truth.iloc[:N_OBS], color=OBSERVED, linewidth=1.6, label="Known on forecast date")
        _ax.plot(_truth.iloc[N_OBS - 1:], color=OBSERVED, linestyle=":", linewidth=1.5, label="Later actuals")
        _ax.axvline(as_of, color="0.45", linestyle="--", linewidth=1)
        _ax.set(title=_title, xlabel="Week ending Friday")

    # Mark the remaining quarter ends on the cumulative panel to show where the totals were reconciled.
    for _date in checkpoint_dates:
        _ytd_ax.axvline(_date, color="0.65", linestyle=":", linewidth=0.8, zorder=0)

    # The same legend applies to both panels because they share the same visual conventions.

    _weekly_ax.legend(fontsize=8)
    _fig.suptitle(f"{DESCRIPTIONS[DEMO_LINE]} · forecast issued {as_of:%d %B %Y}")
    show_figure(_fig)
    return (fan_levels,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Compare three other lines using the same forecast date. The loose timing of corporate revenue, the scheduled partner payments, and the online store's holiday peak give the weekly forecasts different shapes. The right panels show what those shapes imply for YTD. Use the scales printed on each panel when comparing dollar amounts.
    """)
    return


@app.cell
def _(
    BOOKING_LINE,
    DESCRIPTIONS,
    MaxNLocator,
    N_OBS,
    OBSERVED,
    StrMethodFormatter,
    actual,
    as_of,
    draw_fan,
    fan_levels,
    plt,
    show_figure,
    view,
):
    # Choose lines with different patterns, including bookings, scheduled settlements, and holiday sales.
    _compare_lines = [BOOKING_LINE, "partner_bonus", "online_store"]
    _fig, _axes = plt.subplots(3, 2, figsize=(12, 9), sharex=True, layout="constrained")
    for _row, _line in enumerate(_compare_lines):
        # Read one line's observed weekly revenue from the stored outcome table.
        _series = actual[_line]

        # Pair weekly quantiles with actual weekly flows, and cumulative quantiles with the running sum.
        # Both panels use the paths from the same forecast date.
        for _ax, _fan, _realized in [
            (_axes[_row, 0], view.weekly_fan(_line, levels=fan_levels), _series),
            (_axes[_row, 1], view.fan(_line, levels=fan_levels), _series.cumsum()),
        ]:
            # Use the shared fan-chart style and mark where reported values give way to hindsight.
            draw_fan(_ax, _fan)
            _ax.plot(_realized.iloc[:N_OBS], color=OBSERVED, linewidth=1.4, label="Known at forecast date")
            _ax.plot(_realized.iloc[N_OBS - 1:], color=OBSERVED, linestyle=":", label="Later actuals")
            _ax.axvline(as_of, color="0.45", linestyle="--", linewidth=1)

        # Use horizontal titles for both quantities, leaving the y-axes for amounts.
        _axes[_row, 0].set_title(f"{DESCRIPTIONS[_line]} · weekly")
        _axes[_row, 1].set_title("Year to date")
        for _ax in _axes[_row]:
            _ax.yaxis.set_major_locator(MaxNLocator(4))
            _ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))

    _fig.supylabel("Revenue ($k)")
    _axes[0, 1].legend(fontsize=8)
    _fig.supxlabel("Week ending Friday")
    show_figure(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.7 Answer the finance team's questions

    Define a synthetic plan at each checkpoint as last year's YTD through the equivalent quarter plus 4%. For any given plan or threshold, count the paths that land **at or above** it and divide by the number of paths. With 200 out of 2,000 paths reaching the threshold, the estimated probability is 10%.

    The table reports this probability for each line and remaining period. Read the Q3 column as the chance of reaching the YTD plan by the last Friday in September. To ask about Q3 on its own, subtract each path's Q2 YTD from its Q3 YTD. The Q3-only plan is the difference between the two YTD plans.
    """)
    return


@app.cell
def _(annual_actuals, pd, show_table, view):
    # Set the plan to 104% of the prior year's amount through the equivalent quarter.
    GROWTH = 1.04


    def plan(line, period, year):
        # Select the same revenue line in the preceding year so the threshold is available at the cutoff.
        prior_revenue = annual_actuals(year - 1)[line]

        # FY is the end of Q4. Sum all weeks through the selected quarter to get a YTD plan.
        quarter = 4 if period == "FY" else int(period[1])
        return GROWTH * prior_revenue.loc[prior_revenue.index.quarter <= quarter].sum()


    def plan_table(forecast_view):
        # Use the remaining checkpoint labels and show Q4 as FY. After the final report,
        # keep FY as a column because its outcome is still a useful comparison with the plan.
        periods = ["FY" if p == "Q4" else p for p in forecast_view.labels] or ["FY"]

        # Make one row per line and one column per period. Each cell is the fraction of
        # that line's YTD outcomes at or above the corresponding threshold.
        return pd.DataFrame({
            period: [
                forecast_view.prob_at_least(line, period, plan(line, period, forecast_view.yf.year))
                for line in forecast_view.lines
            ]
            for period in periods
        }, index=forecast_view.lines)


    def format_probabilities(probabilities):
        # Convert fractions to percentage text only for display, leaving the underlying values numeric.
        return probabilities.style.format("{:.0%}")


    # Show the chance of meeting each remaining plan at the March cutoff.
    show_table(format_probabilities(plan_table(view)).set_caption("Chance of meeting the YTD plan"))
    return plan, plan_table


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    On the left, find the year-end plan on the horizontal axis and read up to the green FY curve. Every point on a curve answers the same question at a different threshold. On the right, each dot represents one path's Q3-only and full-year revenue. Count the dots in the upper-right quadrant to estimate the probability of meeting both plans together.
    """)
    return


@app.cell
def _(
    BACKTEST_YEAR,
    DEEP_TEAL,
    DEMO_LINE,
    DESCRIPTIONS,
    GREEN,
    ORANGE,
    PercentFormatter,
    TEAL,
    np,
    plan,
    plt,
    show_figure,
    view,
):
    # Use gate tickets to show both threshold probabilities and a joint event.
    _line = DEMO_LINE
    _fig, (_odds_ax, _joint_ax) = plt.subplots(1, 2, figsize=(12, 4.2), layout="constrained")
    _periods = ["Q2", "Q3", "FY"]

    # Sort a copy of the YTD sample at each checkpoint for quick threshold lookups.
    # The joint comparison below uses the original path order.
    _samples_by_period = {_period: np.sort(view.ytd_at(_line, _period)) for _period in _periods}
    _fy_plan = plan(_line, "FY", BACKTEST_YEAR)

    # Use one dollar range for the three curves and include the FY plan in that range.
    _low = min(_fy_plan, *(_samples[0] for _samples in _samples_by_period.values()))
    _high = max(_fy_plan, *(_samples[-1] for _samples in _samples_by_period.values()))
    _padding = 0.03 * (_high - _low)
    for _period, _color in zip(_periods, [TEAL, DEEP_TEAL, GREEN]):
        _samples = _samples_by_period[_period]

        # Use distinct outcome values as the curve's jump points and add endpoints beyond the sample range.
        _thresholds = np.unique(np.r_[_low - _padding, _samples, _high + _padding])

        # Find the first outcome equal to or above each threshold. Everything from that
        # position to the end counts as a hit, including any outcomes tied at the threshold.
        _fractions = (len(_samples) - np.searchsorted(_samples, _thresholds, side="left")) / len(_samples)
        _odds_ax.step(_thresholds, _fractions, where="pre", color=_color, label=f"{_period} YTD")

    # Keep FY outcomes in their original scenario order to pair them with Q3 totals.
    _fy_values = view.ytd_at(_line, "FY")
    _fy_hit = _fy_values >= _fy_plan

    # A Boolean mean is the share of paths that meet the plan. Mark it at the FY threshold.
    _probability = _fy_hit.mean()
    _odds_ax.axvline(_fy_plan, color=ORANGE, linestyle="--", label="FY plan")
    _odds_ax.scatter(_fy_plan, _probability, color=ORANGE, s=40, zorder=5)

    _odds_ax.set(title=f"{_fy_hit.sum():,} of {len(_fy_hit):,} paths meet FY plan ({_probability:.0%})",
                xlabel="YTD threshold ($k)", ylabel="Probability of reaching threshold", ylim=(-0.03, 1.03))
    _odds_ax.yaxis.set_major_formatter(PercentFormatter(1))
    _odds_ax.legend()

    # Use each scenario's Q3-only revenue, which is its Q3 YTD minus its Q2 YTD.
    # Subtract the Q2 plan from the Q3 plan to put the threshold on the same basis.
    _q3_values = view.quarter_total(_line, "Q3")
    _q3_plan = plan(_line, "Q3", BACKTEST_YEAR) - plan(_line, "Q2", BACKTEST_YEAR)
    _q3_hit = _q3_values >= _q3_plan

    # Match Q3 and FY for the same scenario and mark paths that clear both thresholds.
    _both = _q3_hit & _fy_hit

    # Color the scatter by the joint result. The dashed lines show the two plan cutoffs.
    _joint_ax.scatter(_q3_values[~_both], _fy_values[~_both], color=TEAL, s=8, alpha=0.24)
    _joint_ax.scatter(_q3_values[_both], _fy_values[_both], color=GREEN, s=11, alpha=0.42, label="Meets both plans")

    _joint_ax.axvline(_q3_plan, color=ORANGE, linestyle="--")
    _joint_ax.axhline(_fy_plan, color=ORANGE, linestyle="--")

    _joint_ax.set(title=f"{_both.mean():.0%} of paths meet both plans",
                 xlabel="Q3 revenue on its own ($k)", ylabel="Full-year revenue ($k)")
    _joint_ax.legend(fontsize=8)
    _fig.suptitle(DESCRIPTIONS[_line])
    show_figure(_fig)
    return


@app.cell(hide_code=True)
def _(dedent, mo):
    mo.vstack([
        mo.md(r"""
        ## 5. Replay the year one Friday at a time

        A **forecast origin** is the date on which we issue a forecast. At each origin, give the model the revenue available up to that date. Then compare the resulting distributions with the quarter totals we observed later. The same full-year outcome is scored against many forecasts issued at different dates.
        """),
        mo.mermaid(dedent(r"""
        gantt
            title Three forecasts for the same December total
            dateFormat YYYY-MM-DD
            axisFormat %b

            section Before week 1
            Forecast horizon :f1, 2024-12-27, 2025-12-26

            section After Q1
            Observed weeks :done, a2, 2024-12-27, 2025-03-28
            Forecast horizon :f2, after a2, 2025-12-26

            section After Q2
            Observed weeks :done, a3, 2024-12-27, 2025-06-27
            Forecast horizon :f3, after a3, 2025-12-26
        """).strip()),
        mo.md(r"""
        The notebook issues forecasts before week 1 and after each observation except the last. Once every Friday is in, the final total is known. The seasonal-naive benchmark starts with revenue 52 weeks earlier, rescales it by the last 13 weeks' run rate compared with the prior year, and adds historical forecast errors in eight-week blocks. Sampling consecutive errors together allows a good or bad stretch to carry across neighboring weeks.

        The backtest saves scores for each line, origin, and still-unknown quarter end. It also saves a full-year interval from each origin, which we plot next.
        """),
    ])
    return


@app.cell
def _(
    BACKTEST_YEAR,
    DRY_RUN,
    FAN_LEVELS,
    LINE_IDS,
    data,
    mo,
    model,
    naive,
    np,
    pd,
    score,
    time,
    weekly_view,
    yf,
):
    # Issue each quarter-start forecast before the first Friday assigned to that quarter.
    # Count earlier Fridays so the date is right even when quarters have different week counts.
    quarter_starts = {quarter: int(np.count_nonzero(yf.quarter < quarter)) for quarter in range(1, 5)}

    # The full replay starts before week 1 and includes every origin with future weeks left.
    # The dry run uses just the four quarter-start origins so the final plots can still be checked.
    BT_OBS = list(quarter_starts.values()) if DRY_RUN else range(yf.n_weeks)
    quarter_views = {}

    # Use fewer Chronos-3 scenarios per origin here than in the single worked example.
    BT_PATHS = 1000
    scores, fy_bands = [], []
    _t0 = time.perf_counter()

    # At each origin, issue the two forecasts using the same information cutoff.
    for _n_obs in mo.status.progress_bar(
        BT_OBS, title="Replaying forecast origins", show_eta=True, remove_on_exit=True,
    ):
        for _name, _backend in [("chronos3", model), ("seasonal_naive", naive)]:
            # The wrapper slices the actuals at the origin before calling the chosen backend.
            _v = weekly_view(data, _backend, BACKTEST_YEAR, _n_obs, n_paths=BT_PATHS)

            # Keep the original Chronos-3 paths at these four origins for the final charts.
            # Reusing the scored views avoids extra model calls and keeps both panels aligned.
            if _name == "chronos3" and _n_obs in quarter_starts.values():
                quarter_views[_n_obs] = _v

            # Chronos-3 supplies weekly quantiles for the two comparison methods. The seasonal
            # benchmark already produces complete paths, so score its own path distribution.
            _methods = ("paths", "independent", "sum_of_quantiles") if _name == "chronos3" else ("paths",)

            # Only at scoring time compare each forecast with the realized checkpoint totals.
            # Store the metrics together with the model name for later grouping.
            _scored = score([_v], data, methods=_methods)
            _scored["model"] = _name
            scores.append(_scored)

            # Keep a separate record of FY quantiles at each origin for the forecast-over-time plot.
            for _line in LINE_IDS:
                _band = np.quantile(_v.ytd_at(_line, "FY"), FAN_LEVELS)
                fy_bands.append(dict(model=_name, n_obs=_n_obs, as_of=_v.as_of, line=_line,
                                     **dict(zip(["p5", "p25", "p50", "p75", "p95"], _band))))

        # Print progress roughly once a quarter during the longer replay.
        if _n_obs % 13 == 0:
            print(f"Origin after {_n_obs:2d} observed weeks completed ({time.perf_counter() - _t0:.0f}s elapsed)")

    # Stack the per-origin score tables and convert the list of FY bands into a table.
    scores = pd.concat(scores, ignore_index=True)
    fy_bands = pd.DataFrame(fy_bands)

    # Give the two Chronos-3 shortcuts their own labels. Use the model label for ordinary paths.
    _labels_by_method = {"independent": "Chronos-3, independent weeks", "sum_of_quantiles": "Chronos-3, added quantiles"}
    labels_by_model = {"chronos3": "Chronos-3, paths", "seasonal_naive": "Seasonal naive"}
    scores["label"] = scores.method.map(_labels_by_method).fillna(scores.model.map(labels_by_model))

    # The endpoint is a zero-based week index. Add one so the first unobserved week is one week away.
    scores["weeks_to_checkpoint"] = scores.period.map(yf.period_end_index) - scores.n_obs + 1
    print(f"Scored {len(BT_OBS)} origins and {len(scores):,} model, method, line, and checkpoint combinations.")
    return BT_PATHS, fy_bands, labels_by_model, quarter_starts, quarter_views, scores


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 5.1 Compare forecasts issued on different dates

    In this chart, the horizontal axis is **the forecast date**, and every vertical slice refers to the **same December total**. This is different from the March fan chart, where a single forecast date produced a different YTD target at every point along the horizontal axis.

    Teal shows the Chronos-3 central 50% and 90% bands and median. Orange dashes mark the seasonal-naive 90% bounds. The charcoal line is the final actual. Bands often narrow as more of the total becomes observed. A new month of data can also shift or widen a forecast by changing what the model expects from the remaining weeks.
    """)
    return


@app.cell
def _(
    DESCRIPTIONS,
    FAN_LEVELS,
    LINE_IDS,
    MaxNLocator,
    OBSERVED,
    ORANGE,
    StrMethodFormatter,
    actual,
    draw_fan,
    fy_bands,
    mdates,
    plt,
    show_figure,
):
    # Give each line its own y-scale and a shared axis of forecast issue dates.
    _fig, _axes = plt.subplots(7, 2, figsize=(12, 15), sharex=True, layout="constrained")
    for _ax, _line in zip(_axes.ravel(), LINE_IDS):
        # Select the Chronos-3 rows for one line. Index them by issue date so the fan describes
        # how the same FY target changed as more weeks were reported.
        _b = fy_bands.loc[(fy_bands.model == "chronos3") & (fy_bands.line == _line)].set_index("as_of")

        # Translate the saved P-column names to the numeric strings expected by draw_fan.
        _fan = _b.rename(columns=dict(zip(["p5", "p25", "p50", "p75", "p95"], map(str, FAN_LEVELS))))
        draw_fan(_ax, _fan)

        # Overlay the seasonal benchmark's P5 and P95 as dashed lines for the same forecast dates.
        _nb = fy_bands.loc[(fy_bands.model == "seasonal_naive") & (fy_bands.line == _line)]
        _ax.plot(_nb.as_of, _nb.p5, _nb.as_of, _nb.p95, color=ORANGE, lw=0.9, ls="--")

        # Compare all those forecasts with one realized full-year total, shown as a horizontal line.
        _ax.axhline(actual[_line].sum(), color=OBSERVED, lw=1)
        _ax.set_title(DESCRIPTIONS[_line], fontsize=11)
        _ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        _ax.yaxis.set_major_locator(MaxNLocator(4))

    # Label the horizontal axis as forecast issue date to distinguish it from a single-origin fan.

    _axes[-1, 0].xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    _axes[-1, 0].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    _fig.suptitle("How forecasts of the December total changed", x=0.06, ha="left")
    _fig.supxlabel("Date the forecast was issued")
    _fig.supylabel("Full-year revenue ($k)")
    show_figure(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 5.2 Check calibration and accuracy

    **Coverage** is the fraction of realized outcomes inside a forecast band. An 80% band is well calibrated if it contains about 80% of outcomes over many comparable forecasts. Read coverage alongside width. A wide band can cover more outcomes while giving finance a less precise range.

    The **probability integral transform (PIT)** gives each actual a percentile within its forecast. If only 5% of the paths come in below the actual, its PIT is around 0.05 and the actual was low relative to the forecast. With a calibrated continuous forecast, PIT values are approximately uniform across many cases. A U-shape suggests too many outcomes in the tails, a hump suggests overly wide forecasts, and extra mass on one side suggests a bias.

    **CRPS** measures the distance between the forecast CDF and a step at the actual outcome. The example below illustrates two empirical CDFs for the same gate-ticket outcome. The shaded gaps show where each prediction disagrees with the observed step. CRPS integrates the **squared** vertical gap over dollar amounts, so lower is better. The score table scales CRPS and interval width by each line's sum of absolute weekly revenue for the year. This lets small and large lines contribute on a comparable scale.

    Different origins in this backtest often forecast the same outcome with overlapping histories. Treat the histograms and scores as diagnostics for one synthetic year.
    """)
    return


@app.cell
def _(
    BAND_INNER,
    DEEP_TEAL,
    DEMO_LINE,
    OBSERVED,
    PercentFormatter,
    actual,
    alternative_totals,
    crps_samples,
    np,
    plt,
    show_figure,
    view,
):
    # Take the realized FY total for the gate-ticket example.
    _realized = actual[DEMO_LINE].sum()
    _fig, _axes = plt.subplots(1, 2, figsize=(11, 3.9), sharex=True, sharey=True, layout="constrained")

    # Compare two predictive distributions for the same origin, line, and realized target.
    for _ax, _method, _label in zip(_axes, ["paths", "independent"], ["Reconciled paths", "Independent weeks"]):
        _samples = np.sort(alternative_totals(view, DEMO_LINE, "FY", _method))

        # Include the actual as a grid point so the step for the observation lands at its exact value.
        _x = np.unique(np.r_[_samples, _realized])

        # The right insertion position counts all forecasts at or below x, including ties.
        # For the actual, the entire probability mass is at the observed outcome.
        _forecast_cdf = np.searchsorted(_samples, _x, side="right") / len(_samples)
        _actual_step = (_x >= _realized).astype(float)
        _ax.step(_x, _forecast_cdf, where="post", color=DEEP_TEAL, label="Forecast CDF")
        _ax.step(_x, _actual_step, where="post", color=OBSERVED, linestyle="--", label="Actual outcome")

        # Shade the gap to show where the distributions disagree. CRPS integrates the squared
        # vertical gap across dollar values and is reported in the panel title.
        _ax.fill_between(_x, _forecast_cdf, _actual_step, step="post", color=BAND_INNER, linewidth=0)
        _ax.set(title=f"{_label} · CRPS {crps_samples(_samples, _realized):,.0f} $k",
               xlabel="Full-year gate revenue ($k)")

    _axes[0].set_ylabel("Cumulative probability")
    _axes[0].yaxis.set_major_formatter(PercentFormatter(1))
    _axes[0].legend(fontsize=8)
    show_figure(_fig)
    return


@app.cell
def _(scores, show_table):
    # Combine scores across all lines, origins, and remaining checkpoints for each method.
    summary = (
        scores.groupby("label")
        # Count scored cases. Average the Boolean interval hits to measure coverage,
        # and average the width and CRPS after each case has been normalized.
        .agg(n=("pit", "size"), inside_50=("in50", "mean"), inside_80=("in80", "mean"),
             width_80_pct=("width80_pct", "mean"), crps_pct=("crps_pct", "mean"))
        # Put the lowest average CRPS first.
        .sort_values("crps_pct")
    )

    # Use explicit column names so coverage percentages are easy to distinguish from
    # width and CRPS expressed relative to the revenue scale.
    _report = summary.rename(columns={
        "n": "Cases", "inside_50": "Coverage of 50% band", "inside_80": "Coverage of 80% band",
        "width_80_pct": "80% band width (% of scale)", "crps_pct": "CRPS (% of scale)",
    })

    # Format coverage fractions as percentages. The width and CRPS columns are already scaled by 100.
    show_table(_report.style.format({
        "Cases": "{:,}", "Coverage of 50% band": "{:.0%}", "Coverage of 80% band": "{:.0%}",
        "80% band width (% of scale)": "{:.2f}", "CRPS (% of scale)": "{:.2f}",
    }))
    return (summary,)


@app.cell
def _(MUTED, PercentFormatter, TEAL, plt, scores, show_figure, summary):
    # Keep the ordering from the score table and use a shared density scale.
    _labels = list(summary.index)
    _fig, _axes = plt.subplots(2, 2, figsize=(10, 6.4), sharex=True, sharey=True, layout="constrained")

    # A density histogram takes the shape of the PIT distribution. The dashed line
    # marks the density of a perfectly uniform distribution.
    for _ax, _label in zip(_axes.flat, _labels):
        _ax.hist(
            scores.loc[scores.label == _label, "pit"], bins=10, range=(0, 1),
            density=True, color=TEAL, edgecolor="white", linewidth=1.25,
        )
        _ax.axhline(1, color=MUTED, ls="--", label="Uniform reference")
        _ax.set_title(_label)
        _ax.set(xticks=[0, 0.25, 0.5, 0.75, 1], xlim=(0, 1))
        _ax.xaxis.set_major_formatter(PercentFormatter(1))

    _axes[0, 0].legend()
    _fig.supxlabel("Percentile of the actual outcome in its forecast")
    _fig.supylabel("Density")
    show_figure(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 5.3 Look for differences by horizon and line

    The average can hide where a forecast helps. First group by the number of weeks to the checkpoint. Compare models at the same horizon, and use the horizontal 80% reference to judge coverage. Then compare each line against its own benchmark. A bar below zero means Chronos-3 had lower average CRPS for that line in this replay.
    """)
    return


@app.cell
def _(DEEP_TEAL, OBSERVED, ORANGE, PercentFormatter, labels_by_model, pd, plt, scores, show_figure):
    # Group each forecast by weeks remaining until its particular checkpoint.
    # The right edge of each bin is included, so a four-week case belongs in 1–4.
    _horizon_names = ["1–4", "5–13", "14–26", "27–53"]
    _horizon_scores = scores.assign(
        horizon=pd.cut(scores.weeks_to_checkpoint, [0, 4, 13, 26, 53], labels=_horizon_names)
    )

    # Compare the two backends using their main path distributions.
    path_scores = _horizon_scores.loc[_horizon_scores.method == "paths"]

    # Average normalized CRPS and 80% band hits within each horizon and model.
    # Keep the horizon labels in order along the x-axis.
    _by_h = path_scores.pivot_table(index="horizon", columns="model", values=["crps_pct", "in80"],
                                   aggfunc="mean", observed=True).reindex(_horizon_names)

    # Put accuracy and coverage side by side because those metrics answer different questions.
    _fig, _axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for _name, _color in [("chronos3", DEEP_TEAL), ("seasonal_naive", ORANGE)]:
        _label = labels_by_model[_name]
        _axes[0].plot(_horizon_names, _by_h["crps_pct"][_name], color=_color, marker="o", label=_label)

        # Multiply the mean of the coverage hits by 100 to match the axis in percent.
        _axes[1].plot(_horizon_names, 100 * _by_h["in80"][_name], color=_color, marker="o", label=_label)

    _axes[0].set(xlabel="Weeks to checkpoint", ylabel="Mean CRPS (% of scale)")

    # The nominal rate for an 80% interval is 80%, drawn as a visual reference.
    _axes[1].axhline(80, color=OBSERVED, linestyle=":", label="Nominal coverage")
    _axes[1].set(xlabel="Weeks to checkpoint", ylabel="Actuals inside 80% band (%)", ylim=(0, 103))
    _axes[1].yaxis.set_major_formatter(PercentFormatter(100))
    for _ax in _axes:
        _ax.legend()
    show_figure(_fig)
    return (path_scores,)


@app.cell
def _(DESCRIPTIONS, OBSERVED, ORANGE, TEAL, path_scores, plt, show_figure):
    # Average CRPS across the available origins and checkpoints separately for each revenue line.
    _by_line = path_scores.pivot_table(index="line", columns="model", values="crps_pct", aggfunc="mean")

    # Divide by the same line's seasonal-naive score. A negative percentage means
    # Chronos-3 had lower CRPS for that line.
    _relative_crps = (100 * (_by_line.chronos3 / _by_line.seasonal_naive - 1)).sort_values()

    # Sort and color the bars by the size and sign of the change, using one baseline at zero.
    _fig, _ax = plt.subplots(figsize=(11, 6.4), layout="constrained")
    _bars = _ax.barh(
        _relative_crps.index.map(DESCRIPTIONS), _relative_crps, height=0.64,
        color=[TEAL if value <= 0 else ORANGE for value in _relative_crps],
    )
    _ax.bar_label(_bars, labels=[f"{value:+.0f}%" for value in _relative_crps], padding=5, fontsize=9)
    _ax.margins(x=0.18)
    _ax.yaxis.grid(False)
    _ax.xaxis.grid(True)
    _ax.axvline(0, color=OBSERVED, linewidth=1)

    # Place the largest reductions at the top of the plot.
    _ax.invert_yaxis()

    _ax.set_xlabel("Change in CRPS versus seasonal naive (%)")
    show_figure(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 6. Test whether the bookings input helps

    Repeat the backtest for the three events lines at every second origin, using the same model checkpoint and pre-backtest lead in all modes. Change only how the model sees the pipeline. The shifted values cover the first few forecast weeks, so compare checkpoints within 13 weeks with those farther away. Each bar is the average CRPS for one mode, line, and horizon group. The shortest bar shows which mode performed best for that group in this replay.
    """)
    return


@app.cell
def _(
    ACTUAL_BAR,
    BACKTEST_YEAR,
    BT_PATHS,
    Chronos3Backend,
    DEEP_TEAL,
    DESCRIPTIONS,
    DRY_RUN,
    LEADS,
    PIPELINE_LINES,
    data,
    np,
    pd,
    pipe,
    plt,
    score,
    show_figure,
    weekly_view,
    yf,
):
    # Use every second backtest origin for the bookings comparison and a sparser sample in the dry run.
    EXP_OBS = range(0, yf.n_weeks, 2) if not DRY_RUN else range(0, yf.n_weeks, 26)

    # Try three input modes. The model either omits bookings, reads past snapshots,
    # or also sees the shifted feature where it is known.
    _modes = ["none", "past", "lead"]
    exp = []

    for _mode in _modes:
        # Reuse the checkpoint and the leads estimated before the backtest. The input mode
        # is the only model setting that changes across runs.
        _backend = Chronos3Backend(pipeline=pipe, pipeline_mode=_mode, leads=LEADS)
        for _n_obs in EXP_OBS:
            # Forecast only the three event lines because those are the lines with booking snapshots.
            _v = weekly_view(data, _backend, BACKTEST_YEAR, _n_obs, lines=PIPELINE_LINES, n_paths=BT_PATHS)

            # Score the result against the same realized outcomes and record which input mode produced it.
            _scored = score([_v], data)
            _scored["pipeline"] = _mode
            exp.append(_scored)

    # Combine the evaluations and group them by how far each target is from its own forecast date.
    exp = pd.concat(exp, ignore_index=True)
    _weeks_left = exp.period.map(yf.period_end_index) - exp.n_obs + 1
    exp["horizon"] = np.where(_weeks_left <= 13, "Within 13 weeks", "Farther than 13 weeks")

    # Average CRPS by line, horizon group, and pipeline mode. Keep the three modes in display order.
    _comparison = exp.pivot_table(index=["line", "horizon"], columns="pipeline", values="crps_pct",
                                 aggfunc="mean")[_modes]

    # Use one panel per event line and a shared y-scale to compare score magnitudes across panels.
    _fig, _axes = plt.subplots(1, 3, figsize=(12, 4.1), layout="constrained", sharey=True)
    for _ax, _line in zip(_axes, PIPELINE_LINES):
        # Within each panel, plot one bar per mode for the nearer and farther checkpoint groups.
        _comparison.loc[_line].reindex(["Within 13 weeks", "Farther than 13 weeks"]).plot.bar(
            ax=_ax, rot=0, color=[ACTUAL_BAR, "#6aaba4", DEEP_TEAL], legend=False, xlabel="", ylabel=""
        )
        _ax.set_title(DESCRIPTIONS[_line], fontsize=10)

    _axes[0].set_ylabel("Mean CRPS (% of scale)")
    _axes[0].legend(title="Pipeline input", fontsize=8)
    show_figure(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 7. Produce a 2026 reporting view

    At each reporting date, the total so far is already known. The report lists the median, the middle 80% range, and the chance of reaching plan at each remaining checkpoint. Those ranges and odds refer to YTD totals at each listed quarter end, with FY reporting the last Friday in December.

    The code shows a midyear example and the latest completed Friday available in the synthetic year. You can set `AS_OF` to another 2026 Friday. When the final week is already in, all outcomes are known and the report uses the observed total.
    """)
    return


@app.cell
def _(
    CumulativeForecast,
    DESCRIPTIONS,
    Forecast,
    LINE_IDS,
    LIVE_YEAR,
    N_PATHS,
    annual_actuals,
    cal,
    data_for_year,
    model,
    np,
    pd,
    plan_table,
    show_table,
    weekly_view,
    year_frame,
):
    # Start a new forecasting window for the reporting year, with its own five-year history.
    _live_data = data_for_year(LIVE_YEAR)
    lyf = year_frame(cal, LIVE_YEAR)

    # Use the current date in the reporting timezone. Drop the timezone after taking
    # midnight so the comparison uses calendar dates, like the simulator's Fridays.
    _today = pd.Timestamp.now(tz="America/New_York").normalize().tz_localize(None)

    # Treat Fridays strictly before today as complete. With no completed week, use
    # the Friday before the first reporting week. Use the last Q2 Friday as the other example.
    _completed_weeks = lyf.weeks[lyf.weeks < _today]
    _AS_OF = _completed_weeks[-1] if len(_completed_weeks) else lyf.weeks[0] - pd.Timedelta(days=7)
    _MID_YEAR = lyf.weeks[lyf.quarter == 2][-1]


    def reporting_view(as_of_date):
        # Turn the requested date into a count of reported Fridays. The forecast begins after that count.
        n_obs = int((lyf.weeks <= as_of_date).sum())

        # Call the ordinary forecasting workflow when at least one week remains.
        if n_obs < lyf.n_weeks:
            return weekly_view(_live_data, model, LIVE_YEAR, n_obs, n_paths=N_PATHS)

        # After the final Friday, observed is a matrix with one row per line and all weekly actuals.
        # One path with zero future weeks lets the same table and plotting methods return
        # known totals, with identical quantiles and a plan probability of zero or one.
        observed = annual_actuals(LIVE_YEAR).T.to_numpy()
        empty_paths = np.empty((len(LINE_IDS), 1, 0))
        return CumulativeForecast(lyf, n_obs, LINE_IDS, observed, empty_paths,
                                     Forecast(levels=model.levels), steps=[], labels=[])


    # Deduplicate the midyear and latest examples when they refer to the same Friday.
    _reporting_dates = dict.fromkeys([_MID_YEAR, _AS_OF])
    live_views = {_date: reporting_view(_date) for _date in _reporting_dates}

    # Print each report's cutoff and observation count so the reader can interpret the remaining uncertainty.
    for _date, _forecast_view in live_views.items():
        print(f"{_date:%d %B %Y} · {_forecast_view.n_obs} weeks reported · "
              f"{lyf.n_weeks - _forecast_view.n_obs} weeks remaining")

        # Reshape the plan probabilities from one column per period to one row per line and period.
        # Join on those fields so each probability sits next to the matching YTD quantiles.
        _table = _forecast_view.summary().merge(
            plan_table(_forecast_view).rename_axis(index="line", columns="period").stack().rename("Chance of plan"),
            left_on=["line", "period"], right_index=True,
        )

        # Use readable line names and format dollar values separately from probability fractions.
        _table["line"] = _table["line"].map(DESCRIPTIONS)
        show_table(_table.set_index(["line", "period"]).style.format({
            "P10": "{:,.0f}", "P50": "{:,.0f}", "P90": "{:,.0f}", "Chance of plan": "{:.0%}",
        }).set_caption("YTD interval and median ($k) with probability of meeting plan"))
    return live_views, lyf


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Each panel below is the same gate-ticket series viewed on a different reporting date. The charcoal segment is known on that date. Compare how much of the year still depends on the teal forecast, then read where it intersects the FY plan. An intersection earlier in the year concerns that date's YTD forecast. The reported FY probability uses the last Friday only.
    """)
    return


@app.cell
def _(
    DEMO_LINE,
    LIVE_YEAR,
    OBSERVED,
    ORANGE,
    draw_fan,
    fan_levels,
    live_views,
    lyf,
    plan,
    plt,
    show_figure,
):
    # Use matching date and dollar scales across the midyear and latest reporting panels.
    # Keep the axes array two-dimensional even if the reporting dates coincide.
    _fig, _axes = plt.subplots(1, len(live_views), figsize=(6 * len(live_views), 4.3),
                             sharex=True, sharey=True, layout="constrained", squeeze=False)

    # The same prior-year-based full-year target applies on both dates.
    _gate_plan = plan(DEMO_LINE, "FY", LIVE_YEAR)
    for _ax, _forecast_view in zip(_axes[0], live_views.values()):
        # Compute the fan from the YTD scenarios and recover the observed prefix for this report.
        _n_obs = _forecast_view.n_obs
        draw_fan(_ax, _forecast_view.fan(DEMO_LINE, levels=fan_levels))
        _line_index = _forecast_view.lines.index(DEMO_LINE)

        # Sum only the revenue reported at this cutoff. The charcoal line ends there.
        _ax.plot(lyf.weeks[:_n_obs], _forecast_view.observed[_line_index].cumsum(),
                color=OBSERVED, linewidth=1.6, label="Reported YTD")

        # Draw the dollar threshold horizontally and the date that separates observations from the forecast vertically.
        _ax.axhline(_gate_plan, color=ORANGE, linestyle="--", label="FY plan")
        _ax.axvline(_forecast_view.as_of, color="0.45", linestyle=":", label="Reporting date")

        # The title reports the fraction of full-year paths at or above the plan.
        # Use it to read the odds at year end even though the fan spans all Fridays.
        _prob = _forecast_view.prob_at_least(DEMO_LINE, "FY", _gate_plan)
        _ax.set(title=f"{_forecast_view.as_of:%d %B %Y} · {_prob:.0%} chance of FY plan", xlabel="Week ending Friday")

    _axes[0, 0].set_ylabel("YTD gate revenue ($k)")
    _axes[0, 0].legend(fontsize=8)
    show_figure(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 8. Know which conclusions the paths support

    * **Quarter-end YTD distributions.** Reconciliation makes the sorted checkpoint totals follow the aggregation head's quantile curve at the sample percentiles. The reported precision still depends on the underlying forecast.
    * **Intermediate weeks and joint events within one line.** The Gaussian AR(1) dependence and the spreading of corrections shape how a surprise carries from one week to the next. A match at Q2 and Q3 fixes the individual distributions. The joint odds still depend on how the paths connect those checkpoints.
    * **Totals across revenue lines.** We sample lines independently. A portfolio-level band needs a model of how lines move together. Shared demand could affect gate tickets, parking, and food sales in the same week.
    * **Longer horizons.** The backend requests aggregation when the whole horizon fits inside one forward pass. For a horizon beyond that limit, it builds weekly paths without the aggregate checkpoints.
    * **Uncertainty at the extremes.** Sampling interpolates between the model's supplied quantile levels and clamps draws beyond them. Treat estimates of exceptionally rare outcomes accordingly.
    * **Evidence from the backtest.** The replay uses one synthetic year with many overlapping forecasts. Several years of real outcomes would give a stronger test of calibration, especially for lumpy lines.

    To trace a reported number back through the notebook, locate the forecasting date, the line, and the quarter-end column. That selects a slice of the same matrix of paths used for the fan charts. Take percentiles down the slice for bands, or compare the values with a threshold for plan odds.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 9. Four quarter-start backtests

    Each chart answers the same question from a different point in the year. What did we expect through December, given the weeks reported before this quarter began?

    1. **Choose a revenue segment.** The picker updates all four quarters together. It starts on day tickets at the gate.
    2. **Start with the top panel.** The charcoal line is actual year-to-date revenue. The dotted vertical guide marks the transition from known actuals on the left to hindsight on the right. The dashed teal line is the forecast median. Dark teal shading contains the middle 50% of the forecast and light shading extends it to the middle 90%. The December callout gives actual revenue and the forecast median. Hover on any Friday for the amounts. If the actual is above the teal median, revenue through that date was higher than forecast at the median.
    3. **Look directly below at the weekly bars.** Gray bars are the actual revenue for each Friday's week. Teal bars show the forecast median for the corresponding week. For example, if the teal bar is 400 and the gray bar is 500, the actual was 100 thousand dollars above the weekly median. That comparison can help pinpoint when a gap opened in the cumulative chart.

    Start with Q2 below and find June in both panels. The upper value is the total earned **since January**. The lower value is revenue **in that week**. The cumulative median comes from summing each scenario first, then taking the median across scenarios.

    Both panels show thousands of dollars. Changing the segment redraws the charts using the forecasts already computed in the replay.
    """)
    return


@app.cell
def _(
    ACTUAL_BAR,
    DEEP_TEAL,
    DESCRIPTIONS,
    DIVIDER,
    FORECAST_WASH,
    GRID,
    MUTED,
    OBSERVED,
    TEAL,
    actual,
    fan_levels,
    pd,
    quarter_starts,
    quarter_views,
):
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots


    def quarter_backtest_chart(quarter, line):
        # Reuse the exact forecast that the backtest scored at the start of this quarter.
        snapshot = quarter_views[quarter_starts[quarter]]
        n_obs = snapshot.n_obs
        weeks = snapshot.yf.weeks
        first_forecast = weeks[n_obs]
        cutoff = snapshot.as_of + (first_forecast - snapshot.as_of) / 2
        start_of_year = weeks[0] - pd.Timedelta(days=7)

        # Both panels share dates, but each has its own dollar scale.
        fig = make_subplots(
            rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.14,
            row_heights=[0.56, 0.44], subplot_titles=["Year-to-date revenue", "Weekly revenue"],
        )

        # Keep one forecast color and two translucent interval levels so the forecast
        # stays readable against the lightly shaded area after the cutoff.
        outer_band, inner_band = "rgba(25, 139, 128, 0.14)", "rgba(25, 139, 128, 0.24)"
        def format_revenue(amount):
            # The model returns amounts in thousands. Compact the header when they reach millions.
            sign = "−" if amount < 0 else ""
            amount = abs(amount)
            return f"{sign}{amount / 1000:,.1f}M" if amount >= 1000 else f"{sign}{amount:,.0f}k"

        # Display the actuals across the full year and start the cumulative line at zero.
        weekly_actual = actual[line].reindex(weeks)
        ytd_actual = pd.concat([pd.Series(0.0, index=[start_of_year]), weekly_actual.cumsum()])

        # Start the fan at the last known balance. The Q1 view has zero observed weeks.
        fan = snapshot.fan(line, levels=fan_levels).iloc[max(n_obs - 1, 0):]
        if n_obs == 0:
            fan = fan.reindex(ytd_actual.index, fill_value=0.0)

        # Each shaded band fills from its lower boundary to its upper boundary.
        # The boundaries themselves have no outline. Hover uses the median's full interval data.
        for low, high, label, color in [
            ("0.05", "0.95", "Middle 90%", outer_band),
            ("0.25", "0.75", "Middle 50%", inner_band),
        ]:
            fig.add_trace(go.Scatter(
                x=fan.index, y=fan[low], mode="lines", line_width=0,
                showlegend=False, hoverinfo="skip",
            ), row=1, col=1)
            fig.add_trace(go.Scatter(
                x=fan.index, y=fan[high], mode="lines", line_width=0, fill="tonexty",
                fillcolor=color, name=label, hoverinfo="skip", legendrank=4 if low == "0.05" else 3,
            ), row=1, col=1)

        # Keep the actual line on top of the shading and use a dash for the forecast median.
        fig.add_trace(go.Scatter(
            x=fan.index, y=fan["0.5"], mode="lines", name="Forecast median",
            line=dict(color=DEEP_TEAL, width=2.5, dash="dash"), legendrank=2,
            customdata=fan[["0.25", "0.75", "0.05", "0.95"]].to_numpy(),
            hovertemplate=(
                "Forecast median $%{y:,.0f}k"
                "<br>Middle 50% $%{customdata[0]:,.0f}k–$%{customdata[1]:,.0f}k"
                "<br>Middle 90% $%{customdata[2]:,.0f}k–$%{customdata[3]:,.0f}k<extra></extra>"
            ),
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=ytd_actual.index, y=ytd_actual, mode="lines", name="Actual", legendrank=1,
            line=dict(color=OBSERVED, width=2.5),
            hovertemplate="Actual YTD $%{y:,.0f}k<extra></extra>",
        ), row=1, col=1)

        # Weekly medians are separate from the cumulative fan. Group bars at the
        # same Friday so the forecast and the later actual can be compared directly.
        weekly_median = snapshot.weekly_fan(line, levels=(0.5,))["0.5"]
        fig.add_trace(go.Bar(
            x=weekly_actual.index, y=weekly_actual, name="Actual",
            marker_color=ACTUAL_BAR, offsetgroup="actual", showlegend=False,
            hovertemplate="Actual week $%{y:,.0f}k<extra></extra>",
        ), row=2, col=1)
        fig.add_trace(go.Bar(
            x=weekly_median.index, y=weekly_median, name="Forecast median",
            marker_color=TEAL, offsetgroup="forecast", showlegend=False,
            hovertemplate="Forecast week $%{y:,.0f}k<extra></extra>",
        ), row=2, col=1)
        # Show the two December values next to the cumulative chart heading.
        year_end = (
            f"December total · Actual <b>{format_revenue(ytd_actual.iloc[-1])}</b>"
            f" · Forecast median <b>{format_revenue(fan['0.5'].iloc[-1])}</b>"
        )

        # Separate the quarter's forecast window with a pale background and one vertical guide.
        # Keep the headings anchored to the left so the chart reads like the notebook prose.
        for annotation in fig.layout.annotations:
            annotation.update(x=0, xanchor="left", yshift=10, font=dict(size=16, color=OBSERVED))

        right_edge = weeks[-1] + pd.Timedelta(days=5)
        fig.add_vrect(x0=cutoff, x1=right_edge, fillcolor=FORECAST_WASH, line_width=0, layer="below")
        fig.add_vline(x=cutoff, line=dict(color=DIVIDER, dash="dot", width=1.6))
        fig.add_annotation(
            x=cutoff, xref="x", y=1, yref="y domain",
            xanchor="left", yanchor="top", xshift=8, yshift=-5,
            text="Forecast starts", showarrow=False,
            font=dict(size=11, color=MUTED),
        )

        # Call out the selected segment's December actual and forecast median.
        fig.add_annotation(
            x=0, y=1.035, xref="paper", yref="paper", xanchor="left", yanchor="bottom",
            text=year_end, showarrow=False, font=dict(size=12, color=MUTED),
        )
        fig.layout.annotations[0].yshift = 36

        # Give the title, date, and key their own rows. The chart area stays white
        # so the actual revenue line and the forecast bands have clear contrast.
        fig.update_layout(
            template="plotly_white", height=650,
            margin=dict(l=76, r=32, t=154, b=64),
            font=dict(family="Avenir Next, system-ui, sans-serif", size=13, color=OBSERVED),
            paper_bgcolor="white", plot_bgcolor="white",
            title=dict(
                text=f"<b>Q{quarter} · {DESCRIPTIONS[line]}</b><br>"
                     f"<span style='font-size:12px;color:{MUTED}'>Issued {snapshot.as_of:%d %b %Y}"
                     f" · First forecast Friday {first_forecast:%d %b %Y}</span>",
                x=0, xref="paper", xanchor="left", y=0.965, yanchor="top", font=dict(size=22, color=OBSERVED),
            ),
            barmode="group", bargap=0.16, bargroupgap=0.10, barcornerradius=1,
            hovermode="x unified", hoverlabel=dict(bgcolor="white", bordercolor=GRID),
            legend=dict(orientation="h", x=0, y=1.14, xanchor="left", yanchor="bottom",
                        traceorder="normal", itemclick=False, itemdoubleclick=False, font=dict(size=12)),
        )

        # Keep the date ticks aligned. The zero line in the bar chart also makes
        # negative actuals visible for the net ticket resale segment.
        fig.update_xaxes(
            range=[start_of_year, right_edge], tickformat="%b",
            dtick="M2", hoverformat="%d %b %Y", showgrid=False, color=MUTED,
        )
        fig.update_yaxes(
            title_text="$k", tickformat=",.0f", nticks=5, gridcolor=GRID, zerolinecolor=DIVIDER,
            tickfont=dict(color=MUTED), automargin=True,
        )
        fig.update_xaxes(title_text="Week ending Friday", row=2, col=1)
        fig.update_yaxes(rangemode="tozero", row=2, col=1)

        return fig
    return (quarter_backtest_chart,)


@app.cell
def _(DEMO_LINE, DESCRIPTIONS, LINE_IDS, mo):
    # One native control synchronizes the revenue line across all four figures.
    quarter_segment = mo.ui.dropdown(
        options={DESCRIPTIONS[line]: line for line in LINE_IDS},
        value=DESCRIPTIONS[DEMO_LINE],
        label="Revenue segment",
    )
    quarter_segment
    return (quarter_segment,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Q1 forecast
    """)
    return


@app.cell
def _(mo, quarter_backtest_chart, quarter_segment):
    # Display this quarter using the selected segment. The forecast paths stay in memory.
    mo.ui.plotly(quarter_backtest_chart(1, quarter_segment.value), config={"displaylogo": False})
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Q2 forecast
    """)
    return


@app.cell
def _(mo, quarter_backtest_chart, quarter_segment):
    # Display this quarter using the selected segment. The forecast paths stay in memory.
    mo.ui.plotly(quarter_backtest_chart(2, quarter_segment.value), config={"displaylogo": False})
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Q3 forecast
    """)
    return


@app.cell
def _(mo, quarter_backtest_chart, quarter_segment):
    # Display this quarter using the selected segment. The forecast paths stay in memory.
    mo.ui.plotly(quarter_backtest_chart(3, quarter_segment.value), config={"displaylogo": False})
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Q4 forecast
    """)
    return


@app.cell
def _(mo, quarter_backtest_chart, quarter_segment):
    # Display this quarter using the selected segment. The forecast paths stay in memory.
    mo.ui.plotly(quarter_backtest_chart(4, quarter_segment.value), config={"displaylogo": False})
    return


if __name__ == "__main__":
    app.run()
