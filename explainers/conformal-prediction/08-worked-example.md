# 8 · The worked example: what conformal wrappers add

Cotton's worked example is a controlled synthetic experiment, not a general
benchmark: known data-generating processes, an oracle knowing the truth,
MAPIE, crepes, strong time-series conformal methods, probabilistic baselines.
Means over five seeds, target coverage 0.90; comparisons within tables, not
across. Lower interval score and CRPS are better. The page omits some
parameters, sample lengths, splits, hyperparameters, and exact definitions of
worst-window coverage and conditional gap. Discrepancies are noted.

## Scores used

**Marginal coverage:** overall fraction covered. **Worst-window coverage:**
lowest coverage over time-series windows, as the code defines it.
**Conditional gap:** uneven coverage across conditions or regions; definition
in the code, not the page.

**Interval score** (Winkler): width plus a miss penalty proportional to miss
distance. For $[l,u]$ at miscoverage level $a$,
$\mathrm{IS}_a(l,u;y)=(u-l)+\frac{2}{a}(l-y)_+ + \frac{2}{a}(y-u)_+$,
minimized in expectation by the true $a/2$ and $1-a/2$ quantiles. **CRPS**
grades a full predictive distribution (an integrated quantile score);
interval-only methods have none. **Log score** grades density at the outcome;
the README mentions it, the tables omit it.

## Time series under drift

| Method | Marginal | Worst window | Conditional gap | Interval score | CRPS |
|---|---:|---:|---:|---:|---:|
| Oracle, true mean and scale | 0.90 | 0.82 | 0.02 | 5.52 | 0.76 |
| skaters Gaussian | 0.89 | 0.70 | 0.04 | 6.57 | 0.86 |
| skaters + normalized conformal | 0.89 | 0.69 | 0.04 | 6.58 | — |
| EWMA-volatility Gaussian | 0.89 | 0.81 | 0.03 | 6.92 | 0.92 |
| Conformal PID | 0.90 | 0.82 | 0.01 | 7.00 | — |
| ACI | 0.90 | 0.83 | 0.01 | 7.00 | — |
| True scale on biased mean | 0.82 | 0.70 | 0.12 | 7.02 | 0.92 |
| NexCP weighted | 0.90 | 0.72 | 0.03 | 7.06 | — |
| AgACI | 0.86 | 0.78 | 0.06 | 7.15 | — |
| MAPIE EnbPI online | 0.84 | 0.36 | 0.20 | 8.87 | — |
| MAPIE ACI | 0.84 | 0.36 | 0.20 | 8.87 | — |
| GARCH(1,1) Gaussian | 0.69 | 0.48 | 0.34 | 9.84 | 0.98 |
| skaters + split conformal | 0.60 | 0.20 | 0.56 | 11.9 | — |
| Fixed split conformal | 0.56 | 0.17 | 0.60 | 13.8 | — |

The README gives a different NexCP row (0.88, 0.70, 0.05, 7.08), unexplained
in the site text, and adds static Gaussian recalibration (0.57, 0.18, 0.59,
13.7, CRPS 1.06). MAPIE EnbPI online and MAPIE ACI report identical values;
the page does not say whether that is implementation or duplication.

Fixed split conformal fails under drift (0.56 marginal, 0.17 worst-window);
ACI and conformal PID recover 0.90 marginal, worst-window 0.83 and 0.82.
Adaptive wrappers beat a frozen calibration window. Probabilistic baselines
match them: EWMA-volatility Gaussian scores 6.92 against ACI/PID 7.00 and
returns a distribution (CRPS 0.92); skaters Gaussian is the best non-oracle
(6.57, CRPS 0.86 against oracle 0.76), unchanged by normalized conformal
(6.58) and ruined by naive split conformal (0.60 coverage, 11.9). True scale
on a biased mean covers 0.82 (7.02): residual calibration absorbs some mean
bias into width, which is not estimating the mean well. Even the oracle's
worst window is about 0.82. No method gives per-step conditional coverage;
repairs give marginal or long-run coverage.

## Heteroscedastic regression

Low- and high-variance regions. A constant band should over-cover the easy
region, under-cover the hard one; adaptive quantile methods should flatten
coverage.

| Method | Marginal | Low variance | High variance | Conditional gap | Interval score | CRPS |
|---|---:|---:|---:|---:|---:|---:|
| Oracle, true mean and scale | 0.90 | 0.90 | 0.90 | 0.02 | 6.39 | 0.88 |
| MAPIE CQR | 0.90 | 0.92 | 0.89 | 0.03 | 6.51 | — |
| Quantile gradient boosting, no conformal | 0.89 | 0.90 | 0.88 | 0.03 | 6.52 | — |
| crepes normalized | 0.90 | 0.92 | 0.87 | 0.04 | 6.85 | — |
| crepes CPS | 0.91 | 0.92 | 0.88 | 0.04 | 6.86 | 0.90 |
| Heteroscedastic Gaussian | 0.93 | 0.93 | 0.89 | 0.06 | 7.08 | 0.90 |
| MAPIE split absolute | 0.90 | 1.00 | 0.73 | 0.17 | 8.32 | — |
| crepes standard | 0.90 | 1.00 | 0.73 | 0.17 | 8.32 | — |

The README adds static Gaussian recalibration (0.90, 1.00, 0.72, 0.18, 8.32,
CRPS 0.96). Page prose puts vanilla split's hard-region coverage at 61%; the
table says 0.73. The 61% may be a narrower figure region; the text does not
reconcile it. Quote the table.

MAPIE CQR (6.51) nearly matches the oracle (6.39); raw quantile gradient
boosting without conformal scores 6.52. Adaptivity comes from quantile
regression; conformal adds the finite-sample marginal certificate. crepes
normalized and CPS also approach the oracle, CPS with CRPS 0.90 against 0.88.
Vanilla split and static Gaussian recalibration tie at 8.32: both pool the
residual shape, cover easy cases essentially always, hard cases about three
quarters of the time.

## What the experiment shows

- Adaptive wrappers beat frozen split conformal under drift.
- CQR and normalized methods beat constant-width split under
  heteroscedasticity.
- Gains track the wrapped conditional model; raw quantile regression ties CQR.
- Probabilistic models can match or beat conformal repairs and return full
  distributions.
- A naive wrap can damage a good adaptive forecaster under drift.

Five seeds, synthetic processes: no general verdict follows. A known oracle
separates certificate from modelling.

## Related demonstrations

### Laplace-style scale versus split conformal

Demo 17: heteroscedastic series, drifting level, calm and turbulent regimes,
same rolling mean and marginal calibration level. Split conformal: constant
width. Laplace-style: EWMA volatility recalibrated by one scale. Coverage
94.4% against 92.0%, mean half-widths 2.82 against 2.50, log likelihoods
−1.789 against −1.661, CRPS 0.775 against 0.737. Both clear the marginal
target; the conditional-scale band is narrower and scores better. At zero
volatility contrast they coincide.

### Price of a dumb model

Demo 28: motorcycle crash-test data, 133 observations, regressogram and
kernel-density conditional model both conformalized by CQR, both covering
about 91%. Widths about 138 against 103 grams, CRPS 21.5 against 15.9. Same
certificate; the weaker conditional model pays roughly a quarter more width
and about 35% worse CRPS.

### Coverage-score plane

Demo 13: coverage error against log-score regret, heteroscedastic Gaussian
process. Conformalizing a constant-spread model moves horizontally to
calibrated coverage; conditioning on true scale moves vertically toward the
oracle. Single-shape regret and $I(R;X)$, computed independently, agree to
four decimals. Skewed residuals add a symmetrization penalty to the absolute
interval.

## Audit recipe

1. Hold out calibration data disjoint from training.
2. Choose the score before calibration.
3. Compute the conformal rank threshold.
4. State the guarantee's averaging domain.
5. Test whether rank or residual depends on features, groups, recent past, or
   regime.
6. If it does, fix the conditional model, score, or grouping upstream.
   Changing $\alpha$ or the quantile does not remove unevenness.

MAPIE, crepes, puncc, TorchCP, scikit-learn, and hand-rolled implementations
should give valid marginal coverage used correctly. Common failures are
interpretive: expecting sharpening, treating coverage as quality, calibrating
on training residuals, reading the guarantee conditionally. The
`conformalguide` package tests coverage dependence by distance covariance:
non-significant means undetected at the test's power, not conditional
coverage; significant identifies unevenness, and per-feature diagnostics can
locate the driving variables.
