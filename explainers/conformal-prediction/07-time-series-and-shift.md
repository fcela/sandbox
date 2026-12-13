# 7 · Time series, distribution shift, and conditional attempts

Time series break exchangeability because order carries information. What
changes is the assumption replacing exchangeability, and the average the
resulting 90% describes.

## Dependence is not drift

A stationary series has a stable marginal law but dependent nearby
observations: volatility clustering, where large errors follow large
errors while the long-run distribution stays stable. Drift is different —
the level, scale, or relationship moves to a new regime, and a fixed
calibration window describes a process that no longer generates the future.
Plain split conformal can collapse under drift, though it degrades
gracefully under stationary dependence.

The site's drift demonstration (rolling-mean point forecast, trend, regime
jump, high-volatility block) shows fixed split conformal near target while
the process is roughly stationary, then under-covering after the change.
Adaptive methods recover by re-estimating width from recent residuals.
Every method dips immediately after the jump; none knows the new regime
before seeing outcomes from it.

## Game 1: restore symmetry with blocks

Chernozhukov, Wüthrich, and Zhu permute blocks of a series rather than
individual points. Approximately exchangeable blocks make the rank logic
approximately valid; in the block-exchangeable limit it is exact. The
guarantee is marginal coverage averaged over paths, with an error term
depending on ergodicity or mixing that is not directly observed. The method
must be modified for blocks and gives no coverage conditional on the
observed recent past.

Shuffle whole weeks rather than individual days: within-week dependence is
preserved, but the guarantee averages over week orderings and does not
promise coverage in the storm week now visible.

## Game 2: keep split conformal and price dependence

Barber, Candès, Ramdas, and Tibshirani leave split conformal unchanged and
bound the coverage loss with total-variation terms for swapping calibration
points — useful for distribution shift, pessimistic for short-range
time-series dependence, since swapping individual points changes the joint
law substantially. Oliveira, Orenstein, Ramos, and Romano use blocking and
empirical-process concentration: for $\beta$-mixing series the loss is of
order $\sqrt{t_{\mathrm{mix}}/n}$, where $t_{\mathrm{mix}}$ measures
dependence range and $n$ is calibration size.

Barber and Pananjady sharpen the rate. For a pretrained score on a
stationary series, the site reports

$$
\text{coverage}
\ge
1-\alpha-
\min_{\tau}
\left\{
\frac{\tau}{n+1}+2\beta(\tau)
\right\},
$$

where $\tau$ is a lag chosen in the bound and $\beta(\tau)$ a mixing
coefficient for dependence remaining after that lag: pay $\tau/n$ in
quantile slippage to buy a decoupling gap of $\tau$ steps, at dependence
cost $2\beta(\tau)$. The rate is linear in $\tau/n$, not square-root — the
proof uses stability of order statistics under insertion and deletion plus
one total-variation swap, not concentration. The bound is reported as
tight up to a constant fraction over stationary mixing processes and
two-sided for continuous scores: dependence cannot silently turn nominal
90% into 99% either.

A predictor with memory $L$ costs an extra $O(L/n)$; a score trained on an
initial block needs a buffer between training and calibration. Averaging is
over paths the process generates, not the history in front of the
forecaster.

### Dependence-tax demonstration

With moving-average noise of dependence range $t$, calibration sizes $n$,
$2n$, and $3n$ plotted against $t/n$ give coverage curves collapsing onto
approximately one line. At nominal 90%, a dependence range of one tenth of
the calibration window costs about one percentage point of coverage —
empirical tax about $\alpha t/n$ in that benign setup, against a
worst-case floor of $1-\alpha-(t+1)/(n+1)$ when dependence vanishes beyond
lag $t$. In the Barber–Pananjady example on the site, $n=120$, $t=12$: the
bound permits coverage as low as 80%, observed loss is about one percentage
point. The bound is a guarantee, not a prediction of typical loss, and it
needs stationarity: the tax does not rescue fixed split conformal under
trend or regime drift.

## Game 3: assume the wrapped model is consistent

EnbPI and SPCI (Xu and Xie) add stronger modelling assumptions. **EnbPI**
builds intervals from ensemble or out-of-bag residuals along one series —
residuals of models not trained on the relevant observation — updated as
new outcomes arrive. **SPCI** replaces the empirical residual quantile with
a fitted conditional quantile of recent residuals, so lagged residuals and
covariates can change interval width by state.

Under strong mixing and consistency of the predictor or conditional-quantile
estimator, both can reach asymptotic conditional coverage and width
approaching the conditional oracle width. The guarantee flows mainly from
consistency: an inconsistent black-box model leaves the theorem silent —
the case in which distribution-free inference is usually wanted. These may
be good forecasters; their certificate belongs under model quality, not
distribution-freeness.

## Game 4: drop probability and control the time average

Adaptive conformal inference (ACI; Gibbs and Candès) adjusts the target
miscoverage level online:

$$
\alpha_{t+1}
=
\operatorname{clip}
\left(
\alpha_t+\gamma(\alpha-\mathrm{err}_t)
\right),
$$

with $\mathrm{err}_t=1$ after a miss, $0$ after a hit. A miss lowers
$\alpha_t$, raising the next quantile and widening the interval; a hit
raises $\alpha_t$ slightly. Width comes from a trailing window of
residuals. Conformal PID control adds integral and related terms to a base
radius, correcting accumulated coverage error. AgACI aggregates ACI experts
with different step sizes. Bellman conformal inference makes average
interval length the objective and solves a dynamic-programming problem
subject to long-run coverage.

The guarantee is a time average along one observed path: under method
conditions, the long-run covered fraction tends to $1-\alpha$ for arbitrary
sequences, including adversarial ones (Conformal PID assumes bounded
scores). It is not a probability statement for the next step and promises
nothing about the visible regime; a long-run average could in principle be
met by intervals oscillating between empty and infinite, though practical
methods and Bellman length objectives avoid that degeneracy.

### Runnable ACI example

The second half of [`demo.py`](demo.py) simulates a scale shift: point
forecast always zero, calibration noise with standard deviation 1, test
series at standard deviation 1 for 1,000 steps then 3 for 3,000 steps.
Fixed split conformal keeps its calibration half-width; ACI uses a trailing
window of 500 absolute residuals and updates $\alpha_t$ after each outcome.

```text
$ python demo.py
scale shift: sd 1 for 1000 steps, then sd 3 for 3000 steps
fixed split coverage, all steps       : 0.535
fixed split coverage, after shift     : 0.417
ACI coverage, all steps               : 0.899
ACI coverage, after shift             : 0.899
ACI mean half-width, after shift      : 4.943
fixed half-width                      : 1.579
```

ACI repairs the long-run rate by widening. It does not know the new scale
before misses reveal it, and the output does not show coverage conditional
on the first steps after the jump.

## Weighted conformal and covariate shift

Weighted conformal changes the rank calculation so calibration points with
larger likelihood ratio under the test distribution count more. Tibshirani,
Foygel Barber, Candès, and Ramdas give exact weighted exchangeability when
the likelihood ratio is known. Prinster, Liu, and Saria extend weighted
jackknife methods for auditing under shift; Prinster and co-authors show
weighted conformal can represent validity for any joint distribution in
principle, provided the weights are known.

The catch is the weights: a time series rarely reveals the likelihood ratio
between the calibration regime and the next step. NexCP and related online
methods use recency weights such as $\rho^{\mathrm{age}}$ — a forgetting
rule whose guarantee depends on the shift model and weight construction,
not on recency alone. Feedback is another shift: if prediction sets choose
actions and only the chosen action's outcome is observed, each action is
calibrated on a different mix of contexts. Chapter 10 reviews the site's
adaptive-logging analysis: context mix can matter more than whether actions
change outcome laws within a context.

## What the four games do not say

A 90% certificate averaged over paths or time is compatible with 99%
coverage in calm regimes and 60% in storms, provided storms are rare
enough — including when the storm is visible from the recent past. The
site separates three problems:

1. Marginal coverage under stationary dependence is largely settled, with a
   small dependence tax.
2. Past-conditional coverage and sharpness remain the practical problem.
3. Which forecaster wins empirically belongs to live forecasting benchmarks,
   not to the coverage theorem.

## Attempts at conditional coverage

Exact distribution-free conditional coverage in finite samples is
impossible without trivial width, and there is no distribution-free width
theorem: width is a quantile of supplied scores, sharpness depends on the
model behind them. Practical routes approximate conditional coverage and
should measure the remaining gap.

### Route 1: condition through the score

Use a score that already varies with state:

- volatility-normalized residuals;
- quantile regression with lagged covariates;
- SPCI's conditional residual quantile;
- attention over similar past regimes, as in HopCPT;
- per-step quantile adjustment, as in TQA;
- CQR, normalized conformal, Mondrian groups, and difficulty estimators.

This is the sensible default. Conditional quality equals the wrapped
model's conditional quality and the certificate remains marginal:
violations become less visible when the model is good, but are not
certified away.

### Route 2: reweight calibration toward the present state

Localized conformal weights calibration points by similarity to the current
point. Hore and Barber use randomized local weights for a genuine local
guarantee; Gibbs, Cherian, and Candès obtain exact coverage simultaneously
over a finite-dimensional class of covariate shifts chosen in advance. The
class is coarse and fixed in advance: “calm versus stormy” may be
attainable, “conditional on this exact history” is not. Time-series
versions also need dependence accounting for serially dependent calibration
data, less complete than the marginal theory.

### Route 3: make width the objective

Bellman conformal inference minimizes interval length subject to long-run
coverage; EnbPI and SPCI approach oracle width under consistency. Neither
supplies distribution-free sharpness without model assumptions.

### Route 4: measure the remaining gap

Diagnostics include:

- probability integral transform histograms, in the Diebold–Gunther–Tay
  tradition;
- distance covariance between conformal rank and visible past;
- realized-coverage fan width;
- classify-the-miss diagnostics;
- mutual information between conformal rank and ignored side information.

For time series the ignored side information is often the recent past, and
the information gap becomes $I(S_0;\text{past})$ for score $S_0$.

## The two prices of dependence

The **coverage tax**,

$$
\min_{\tau}\left\{\frac{\tau}{n+1}+2\beta(\tau)\right\},
$$

vanishes as calibration size grows. The **sharpness rent**,

$$
\Delta H=I(S_0;\text{past}),
$$

the per-step log-score regret of the marginal predictive against the
past-conditional oracle, does not vanish with $n$ and is untouched by
re-levelling the marginal shape.

For Gaussian score processes, oracle intervals are narrower by $e^{-\Delta
H}$ at matched coverage. For AR(1) dependence with correlation $\phi$ the
factor is $\sqrt{1-\phi^2}$; at $\phi=0.9$, oracle width is about 0.436 of
marginal width. The rent is $-\frac12\log(1-\phi^2)$ nats at every $n$,
while the coverage tax for geometrically mixing AR(1) is $O(\log n/n)$.
The comparison is against an oracle, the width formula is Gaussian, and
dependence already absorbed by a fixed predictor does not appear in
$\Delta H$.

## Forgetting caps the effective sample

Rolling and weighted calibration repair drift by forgetting, but a trailing
window of $w$ residuals is permanently an effective sample of about $w$,
so the Beta fan from Chapter 2 never fully resolves. Forget quickly and
coverage tracks the regime with a wide fan; forget slowly and the fan
narrows around a level drift has already moved. The adaptation rule — step
size, window length, or discount factor — is fixed in advance and competes
with adaptive time-series models built to track a moving conditional
distribution. The site's laplace-versus-conformal demonstration reports the
same marginal target with a narrower conditional-scale band, better log
likelihood, and better CRPS than frozen split conformal, and states the
objection plainly: frozen split conformal is a straw man under drift. ACI
and weighted methods are the practical conformal variants.

## Drift detection is not a certificate

Passing a drift check does not prove historical errors still calibrate
future forecasts. The site's anomaly-power note uses a detection theorem of
Wan and co-authors for a hidden-direction change: even with the Gaussian
reference law known exactly, a low-degree polynomial monitor with a 5%
false-alarm budget passes the changed law at least 84% of the time in their
regime, and a pass raises a 50% prior belief in the old law to at most
about 53% in that construction.

Coverage after drift depends on the interval and orientation: in one example
a symmetric 95% interval still covers 95% under the changed law while a
one-sided upper bound covers about 93.08%. In a separate block example,
giving daily errors in each 40-day block a common sign leaves every daily
marginal Gaussian and every magnitude sequence unchanged, while coverage of
the 40-day total falls below 0.1%. Magnitude-only monitoring cannot see
that failure. A drift monitor is a diagnostic with limited power, not
exchangeability restored.

## Practical reading

Before using a time-series conformal method, state five things:

1. Is the problem stationary dependence, drift, covariate shift, or feedback?
2. What replaces exchangeability?
3. What does 90% average over: paths, blocks, time, subgroups, or a shift
   class?
4. What model supplies conditional width?
5. How will conditional coverage be measured in calm and turbulent regimes?

If those answers are unclear, the method name is doing work the guarantee
does not do.
