"""Year-to-date revenue paths from weekly probabilistic forecasts.

The question this module answers, every week, for each revenue line:

    "Given everything booked so far this year, where will the year-to-date total be at the end of
     each remaining quarter and at year end, and how likely is it to clear a given level?"

Why this needs care: a weekly model gives a *marginal* distribution for each future week. The
year-to-date total is a *sum* of those weeks, and its spread depends on how the weeks move
together, which marginal quantiles do not say. Adding up the weekly 90th percentiles treats every
week as moving in lockstep (bands too wide); sampling the weeks independently ignores that a bad
month is usually followed by another bad month (bands too narrow).

The recipe here:

1. Chronos-3 forecasts the quantiles of every remaining week (``step_q``).
2. Chronos-3's aggregation head forecasts the quantiles of the *sum* from now to each remaining
   quarter end directly (``agg_q``). That is the model's own answer to the cumulative question.
3. We draw joint sample paths: weekly marginals from step 1, tied together by a Gaussian copula
   whose week-to-week correlation is chosen so that the sampled year-end total has the same spread
   as the aggregation head's year-end total.
4. We rank-map each path's total at every quarter end onto the aggregation head's quantiles
   (spreading the adjustment evenly over the weeks of that quarter), so the paths reproduce the
   model's quarter-end and year-end distributions exactly while staying coherent week to week.

Every question (a quarter's own revenue, the year-to-date at any week, the chance of clearing any
level, joint events across quarters) is then read off the same set of paths.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.stats import norm

from venue_data import KNOWN_COVARIATES, LINE_IDS, PIPELINE_LINES, VenueData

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


# --------------------------------------------------------------------------------------------------
# from marginal quantiles to coherent paths
# --------------------------------------------------------------------------------------------------
RHO_GRID = np.r_[-0.4, -0.2, 0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.98]


def _ar1(e: np.ndarray, rho: float) -> np.ndarray:
    """Turn iid N(0,1) draws (N, H) into a stationary AR(1) with unit variance."""
    z = np.empty_like(e)
    z[:, 0] = e[:, 0]
    c = np.sqrt(1 - rho**2)
    for h in range(1, e.shape[1]):
        z[:, h] = rho * z[:, h - 1] + c * e[:, h]
    return z


def _weekly_from_uniform(u: np.ndarray, step_q: np.ndarray, levels: np.ndarray) -> np.ndarray:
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
        total = _weekly_from_uniform(norm.cdf(_ar1(e, rho)), step_q, levels).sum(axis=1)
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
        weekly = _weekly_from_uniform(norm.cdf(_ar1(e, r)), fc.step_q[s], fc.levels)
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
        return done + _weekly_from_uniform(u, fc.step_q[s, :h], fc.levels).sum(axis=1)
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
