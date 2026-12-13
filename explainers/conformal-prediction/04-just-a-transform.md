# 4 · Just a transform: early stopping and what comes after

Conformal calibration can be viewed as a change of coordinates. That view
changes the practical question. Instead of asking whether to use conformal
prediction or modelling, one can ask where the conformal map sits in a
forecasting chain and whether modelling should continue after it.

## The fence-post map

Given calibration scores $R_1,\ldots,R_n$, define

$$
E_n(r)=\frac{1+\#\{i\le n:R_i\le r\}}{n+1}.
$$

This is the fence-post empirical map. The $n$ calibration scores cut the
line into $n+1$ cells. At a new score, $E_n$ gives a conformal p-value or
rank. Prediction sets are read from its level sets. The map itself is the
unrandomized conformal predictive distribution in the Vovk tradition.

The raw map is a step function. It has no inverse and no density. To use it
as a transform, repair it by interpolation. Place the $i$-th ordered
calibration score at probability $i/(n+1)$, equivalently at the standard
normal quantile $\Phi^{-1}(i/(n+1))$, and join the knots with a strictly
increasing curve. The repaired map sends calibration scores to normal-scale
coordinates. Its inverse pulls a predictive distribution on those
coordinates back to the score scale, with the Jacobian included.

The certificate survives at the knots. Under exchangeability, the new score
falls at or below the $i$-th ordered calibration score with probability
$i/(n+1)$. Between knots, the transformed rank is within $1/(n+1)$ of
uniform in Kolmogorov distance, regardless of the interpolation. The
certificate does not automatically transfer to a later model fitted after
the map.

## A grammar of transforms

A transform, in the site's forecasting grammar, is an online invertible map
with state. A forecaster is a chain of transforms followed by a predictive
leaf for the transformed stream. The inverse chain pulls that leaf back to
the original scale.

The grammar includes, among others:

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

Each transform removes a kind of structure and passes a residual stream to
the next stage. The conformal map is one operator in that grammar. Its
certificate is a property at its position in the chain, not a reason the
chain must end there.

## Stopping and composing

A forecaster **stops** when the repaired conformal map is the last transform
and the leaf is fixed, for example standard normal. The resulting predictive
distribution is the smoothed pooled calibration law pulled back to the
original scale.

A forecaster **composes** when it fits further transforms or a leaf to the
transformed stream and then pulls the result back. The later model can use
serial dependence, changing scale, or other structure still present after
the map. The price is that the final predictive distribution no longer
carries the conformal certificate at the map's output. A second conformal
map can be added at the end, calibrated on fresh scores, but its floor is
then the information left in the composed residual.

The site's warped-autoregression demonstration makes the distinction
concrete. A Gaussian AR(1) process is observed through a monotone power
warp. Stopping at the rank map leaves serial structure unused. Refitting an
AR(1) through the map recovers it. Fitting the same AR(1) without the map
does worse because the warp makes the raw stream nonlinear and heavy-tailed.
When the warp is removed, the two refits converge. When serial dependence
is removed, stopping becomes optimal and refitting pays a small estimation
cost. The scoring rule, not a general preference for or against conformal
prediction, decides.

## How common is stopping?

The early-stopping paper surveys arXiv papers with “conformal prediction” in
the title as of 20 August 2026. After removing six molecular-conformation
matches, 680 papers remain. Of the 623 proposing a method, the site reports
454 that stop at the empirical map, 77 that consume its output in another
procedure, 50 that replace the pooled quantile with a conditional estimate,
40 that tune the level online, and two that compose narrowly by fitting a
copula to per-target map outputs to set quantile levels. It reports no paper
that models the rank stream of a single outcome and carries a fitted law
back as the forecast.

The classification involves judgement. The paper reports two independent
readers, disagreement on 24 of 680 papers, and a hand-coded sample of 100
papers in which 93 treated the conformal step as terminal. The exact count
is less important than the pattern: stopping is the default architecture.

## What stopping cost on economic series

The same paper measures stopping on FRED economic change series. The breadth
tier contains 17,364 non-price series with 256 observations of history per
forecast origin. The deep tier contains about 6,400 series with 1,024
observations. Each series has twelve rolling origins and horizons 1, 6, and
12.

Two architectures use the same pooled empirical law in different positions.
In the stop arm, the base forecaster keeps its location and its shape is
replaced by the pooled law of its recent errors. In the compose-after arm,
the pooled law sits inside each candidate transform chain, and likelihood
weights choose among chains. Both use a generalized Pareto tail splice so
that log scores are defined beyond the residual window.

After adjustment using synthetic independent-series controls, the reported
one-step log-score cost of stopping is 0.397 nats per observation. The costs
at horizons 6 and 12 are 0.475 and 0.462 nats. Composing recovers about
33%, 34%, and 40% at those horizons. Raw deficits are larger. The deep tier
reports raw stop costs of 0.34 to 0.40 nats and recovery of 40% to 55%,
although context, panel, and window truncation change together between
tiers.

Coverage does not reveal the loss. For a nominal 80% interval on the breadth
tier, reported empirical coverage is 0.870 for the unconstrained base,
0.784 for stopping, 0.799 for recency-weighted stopping, and 0.797 for
composing. The conformal arms are closer to nominal coverage while losing
about 0.4 nats of log score. Coverage tracks the rank of the outcome. The
information floor tracks conditional information discarded by the frozen
score. They move independently.

These are site-reported results on one base forecaster and one economic
corpus. They do not prove that composing always helps. They show that the
stop is a modelling choice with a measurable price in that setting.

## Crossing the gap in the limit

The information gap is a statement about a fixed single-shape family. It is
not a prohibition on adaptive conformal systems for all time.

Vovk's universally consistent conformal predictive system partitions the
input space into fixed cells whose width shrinks with sample size, while
the expected number of observations per cell grows. Within each cell it
uses the empirical label distribution, conformally calibrated. Under
independent sampling, the predictive distribution converges weakly to the
true conditional law for any data-generating distribution, subject to the
construction's conditions.

The estimator is a regressogram: fixed cells, no label-adaptive splits. That
crudeness preserves the conformal validity argument and the martingale
consistency proof. It also makes estimation slow where the conditional law
has uneven complexity. A parametric model can converge faster when its
family is right and then stop at its bias floor. The histogram system can
eventually pass it, at nonparametric rates.

Validity does not wait for consistency. Sharpness arrives slowly. At a
finite sample size, the practical question remains which conditional-law
estimator is being run and what its error costs.

## Alternatives when sharpness is the objective

The site's alternatives page is orientation, not a permanent ranking. Its
general trade is simple: conditional models buy sharpness with assumptions;
conformal buys assumption-light coverage with marginality. Any alternative
can be conformalized afterward if a coverage certificate is also required.

- **t-GARCH** models volatility clustering and heavy-tailed innovations. It
  is a standard choice for return series. If the volatility recursion is
  wrong, the tails are wrong.
- **Auto-ARIMA** searches linear autoregression and moving-average orders
  and usually uses Gaussian innovations. It can give a serviceable point
  forecast, but constant-shape residuals inherit a conformal-like pooling
  problem on heteroscedastic series.
- **laplace**, from the skaters package, is an online likelihood-weighted
  ensemble of transform chains. It returns a full predictive distribution
  each step and carries no finite-sample coverage certificate.
- **pymc_forecast** takes a Bayesian route. The user specifies a generative
  model; inference and rolling-origin evaluation produce posterior predictive
  distributions. Calibration depends on the prior and likelihood being
  adequate.
- **Waveform and seasonal-pool methods** use repeated structure directly.
  They fit series such as hourly electricity demand, where the same phase
  of the cycle recurs.

The practical sequence for forecast quality is: model the conditional
distribution, recalibrate against a proper score, then conformalize only if
the marginal coverage certificate is needed.

## Conformal Seasonal Pools

Conformal Seasonal Pools, or CSP, forms a predictive distribution from two
pools: past values at the same phase of the cycle and signed residuals
around a seasonal-naive forecast. Recent history receives more weight.
Nothing is trained. For strongly seasonal series, past outcomes at the same
phase already contain the cycle, so calibration is almost free.

The site reports a November 2026 comparison with laplace. CSP used
`csp-forecaster` v0.2.0, default settings, refit at every step. Each series
was scored one step ahead over a rolling test window. The table reports
per-series Diebold–Mariano decisions on log score, median log-score gap,
and median CRPS ratio. A CRPS ratio above one means laplace has lower CRPS
on more than half the series, in the page's wording.

| Panel | Series | CSP better / neither / laplace better | Median log-score gap | Median CRPS ratio |
|---|---:|---:|---:|---:|
| M4 hourly | 414 | 144 / 251 / 19 | +0.057 | 0.978 |
| FRED weekly | 3,013 | 458 / 1,187 / 1,368 | −0.288 | 1.165 |
| FRED daily, economic | 2,180 | 57 / 397 / 1,726 | −0.438 | 1.210 |
| FRED daily, prices | 7,680 | 4 / 2,817 / 4,859 | −0.128 | 1.138 |

CSP wins on the strongly seasonal M4 hourly panel, by a modest margin.
Laplace wins on most FRED series. That is the expected division. Seasonal
pools are strong when the past at the same phase resembles the future. They
are stale when level, trend, scale, or regime moves.

The scoring rule matters. Winkler score at 95% judges only the central 95%
interval. CRPS integrates over quantile levels. Log score checks the full
predictive density. Counting dataset wins also gives a small dataset the
same weight as a large one, which is why the site reports per-series
results.

## Transforms all the way down

The grammar programme's broader claim is that distributional forecasting can
be built by conjugation: invertible transforms nest down to one predictive
leaf fitted by a proper score. The skaters `laplace` forecaster is presented
as a parameter-free function formed from many such chains. The site reports
that it leads held-out log-likelihood comparisons on FRED economic series,
while GARCH-t remains better on asset prices. It also reports Python,
JavaScript, R, and Rust implementations held to $10^{-6}$ agreement by a
parity suite.

Those are claims about a particular forecasting system, not consequences of
conformal theory. They belong in this reader because they explain the site's
architecture: the conformal map is useful as one transform among many, and
the modelling work is the chain around it.
