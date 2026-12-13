# 4 · Just a transform: early stopping and what comes after

Conformal calibration is a change of coordinates. Where the map sits in a
forecasting chain, and whether modelling continues after it, are the
questions.

## The fence-post map

Given calibration scores $R_1,\ldots,R_n$, define

$$
E_n(r)=\frac{1+\#\{i\le n:R_i\le r\}}{n+1}.
$$

The $n$ scores cut the line into $n+1$ cells. At a new score, $E_n$ is a
conformal p-value or rank, prediction sets coming from its level sets: the
unrandomized conformal predictive distribution in the Vovk tradition.

The raw map is a step function: no inverse, no density. Interpolation
repairs it. Put the $i$-th ordered score at probability $i/(n+1)$,
equivalently normal quantile $\Phi^{-1}(i/(n+1))$, and join the knots with
a strictly increasing curve. Scores go to normal-scale coordinates; the
inverse pulls a distribution there back to the score scale, Jacobian
included.

At the knots the certificate survives: under exchangeability, the new score
is at or below the $i$-th ordered score with probability $i/(n+1)$. Between
knots the transformed rank is within $1/(n+1)$ of uniform (Kolmogorov
distance), whatever the interpolation. It does not transfer to a model
fitted after the map.

## A grammar of transforms

In the site's grammar a transform is an online invertible map with state;
a forecaster is a transform chain plus a predictive leaf for the
transformed stream, pulled back by the inverse chain:

- exponential moving-average level removal;
- differencing and seasonal differencing;
- drift and Holt level-trend removal;
- autoregression and grouped autoregression for long lags;
- fractional differencing for long memory;
- standardization by running mean and scale;
- GARCH volatility scaling;
- power and Yeo–Johnson transformations for heavy tails and coordinates;
- theta-method level and drift removal;
- Ornstein–Uhlenbeck mean-reversion transforms;
- the repaired conformal map.

Each removes one kind of structure and passes a residual stream on. The
conformal map's certificate is a property at its position, not a reason to
end the chain there.

## Stopping and composing

**Stopping:** the map is the last transform, the leaf fixed (e.g. standard
normal). The forecast is the smoothed pooled calibration law pulled
back to the original scale.

**Composing:** further transforms or a leaf are fitted to the transformed
stream and pulled back, using serial dependence, changing scale, or other
structure left after the map. The final distribution loses the certificate
at the map's output. A second conformal map can close the chain on fresh
scores; its floor is the information left in the composed residual.

The site's warped-autoregression demonstration observes a Gaussian AR(1)
through a monotone power warp. Stopping leaves serial structure unused;
refitting an AR(1) through the map recovers it. Without the map the same
AR(1) does worse: the warp makes the raw stream nonlinear and heavy-tailed.
Remove the warp and the refits converge. Remove serial dependence and
stopping is optimal; refitting pays a small estimation cost. The scoring
rule decides.

## How common is stopping?

The early-stopping paper surveys arXiv titles containing “conformal
prediction” as of 20 August 2026. Removing six molecular-conformation
matches leaves 680; of 623 proposing a method, 454 stop at the empirical
map, 77 consume its output in another procedure, 50 replace the pooled
quantile with a conditional estimate, 40 tune the level online, and two
compose narrowly, fitting a copula to per-target map outputs to set
quantile levels (site-reported). None models a single outcome's rank stream
and carries a fitted law back as the forecast.

Two readers disagreed on 24 of 680; in a hand-coded sample of 100, 93
treated the step as terminal. Stopping is the default.

## What stopping cost on economic series

The same paper uses FRED economic change series: breadth tier 17,364
non-price series with 256 observations per forecast origin, deep tier about
6,400 series with 1,024; twelve rolling origins each, horizons 1, 6, 12.

Both arms use the same pooled empirical law, differently placed. Stop: base
location kept, shape replaced by the pooled law of recent errors.
Compose-after: pooled law inside each candidate chain, likelihood weights
choosing among chains. Both splice a generalized Pareto tail so log scores
exist beyond the residual window.

Adjusted with synthetic independent-series controls, stopping costs 0.397
nats per observation at one step, 0.475 at horizon 6, 0.462 at horizon 12;
composing recovers about 33%, 34%, and 40%. Raw deficits are larger. Deep-tier
raw costs are 0.34 to 0.40 nats with 40% to 55% recovery, though context,
panel, and window truncation change together between tiers.

Coverage does not show the loss. Nominal 80%, breadth tier: coverage 0.870
unconstrained base, 0.784 stopping, 0.799 recency-weighted stopping, 0.797
composing. The conformal arms sit closer to nominal while losing about 0.4
nats. Coverage tracks the outcome's rank; the floor tracks conditional
information the frozen score discarded.

One base forecaster, one corpus, site-reported: composing is not shown to
always help, but there the stop has a measurable price.

## Crossing the gap in the limit

The gap concerns a fixed single-shape family, not adaptive conformal
systems in general.

Vovk's universally consistent system partitions the input space into fixed
cells shrinking with sample size, expected observations per cell growing,
each cell using its empirical label distribution, conformally calibrated.
Under independent sampling it converges weakly to the true conditional law
for any data-generating distribution, subject to the construction's
conditions.

The estimator is a regressogram: fixed cells, no label-adaptive splits.
That preserves the validity argument and martingale consistency proof, and
slows estimation where the conditional law has uneven complexity. A
parametric model converges faster when its family is right, then stops at
its bias floor; the histogram eventually passes it, at nonparametric rates.

Validity does not wait for consistency; sharpness arrives slowly. At finite
sample size, estimator choice and error cost matter.

## Alternatives when sharpness is the objective

The site's alternatives page is orientation, not a ranking. Conditional
models buy sharpness with assumptions; conformal buys assumption-light
coverage with marginality. Any alternative can be conformalized afterward.

- **t-GARCH:** volatility clustering, heavy-tailed innovations; standard for
  returns. Wrong recursion, wrong tails.
- **Auto-ARIMA:** searches autoregression and moving-average orders, usually
  Gaussian innovations. Serviceable point forecasts; constant-shape
  residuals pool on heteroscedastic series.
- **laplace** (skaters): online likelihood-weighted transform-chain
  ensemble, full predictive distribution each step, no finite-sample
  certificate.
- **pymc_forecast:** Bayesian; user-specified generative model, inference
  and rolling-origin evaluation giving posterior predictive distributions.
  Calibration rests on prior and likelihood.
- **Waveform and seasonal-pool methods:** repeated structure used directly,
  as in hourly electricity demand.

For forecast quality: model the conditional distribution, recalibrate on a
proper score, conformalize only if the marginal certificate is needed.

## Conformal Seasonal Pools

Conformal Seasonal Pools (CSP) builds a predictive distribution from past
values at the same phase of the cycle and signed residuals around a
seasonal-naive forecast, recent history weighted more. Nothing is trained.
On strongly seasonal series, same-phase outcomes contain the cycle;
calibration costs little.

Site-reported November 2026 comparison with laplace (`csp-forecaster`
v0.2.0, defaults, refit every step, one-step-ahead, rolling test window):
per-series Diebold–Mariano decisions on log score, median log-score gap,
median CRPS ratio. Ratio above one means laplace has lower CRPS on more
than half the series, in the page's wording.

| Panel | Series | CSP better / neither / laplace better | Median log-score gap | Median CRPS ratio |
|---|---:|---:|---:|---:|
| M4 hourly | 414 | 144 / 251 / 19 | +0.057 | 0.978 |
| FRED weekly | 3,013 | 458 / 1,187 / 1,368 | −0.288 | 1.165 |
| FRED daily, economic | 2,180 | 57 / 397 / 1,726 | −0.438 | 1.210 |
| FRED daily, prices | 7,680 | 4 / 2,817 / 4,859 | −0.128 | 1.138 |

CSP wins M4 hourly modestly; laplace wins most FRED series. Seasonal pools
work when the same-phase past resembles the future, and go stale when level,
trend, scale, or regime moves.

Winkler at 95% judges only the central 95% interval; CRPS integrates over
quantile levels; log score checks the full density. Counting dataset wins
weights small and large datasets equally, hence per-series reporting.

## Transforms all the way down

The grammar programme's broader claim is conjugation: invertible transforms
nest to one predictive leaf fitted by a proper score. Skaters `laplace` is
a parameter-free function of many such chains. The site reports it leading
held-out log-likelihood on FRED economic series, GARCH-t still better on
asset prices, and Python, JavaScript, R, and Rust implementations held to
$10^{-6}$ agreement by a parity suite.

Those are claims about one system, not conformal theory. They explain the
site's architecture: one transform among many, modelling in the chain around
it.
