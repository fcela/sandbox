# 8 · The worked example: what conformal wrappers add

The site's worked example is a controlled synthetic experiment, not a
general benchmark. It uses known data-generating processes, an oracle that
knows the truth, real libraries MAPIE and crepes, strong time-series
conformal methods, and probabilistic baselines. Results are means over five
seeds at target coverage 0.90. Comparisons are within each table, not across
tables. Lower interval score and CRPS are better.

The page does not state every data-generating parameter, sample length,
split, hyperparameter, or exact definition of worst-window coverage and
conditional gap. The numbers below are therefore reported as the site
reports them, with discrepancies noted.

## Scores used

**Marginal coverage** is the overall fraction covered.

**Worst-window coverage** is the lowest coverage over windows in the
time-series experiment, as defined by the experiment code.

**Conditional gap** summarizes uneven coverage across conditions or regions.
The exact definition is in the code rather than the page text.

**Interval score**, also called Winkler score, charges interval width plus
a penalty for misses proportional to miss distance. For a central interval
$[l,u]$ at miscoverage level $a$,

$$
\mathrm{IS}_a(l,u;y)
=(u-l)+\frac{2}{a}(l-y)_+ + \frac{2}{a}(y-u)_+.
$$

It is minimized in expectation by the true $a/2$ and $1-a/2$ quantiles.

**CRPS**, the continuous ranked probability score, grades a full predictive
distribution. It can be read as an integrated quantile score. Methods that
return only an interval have no CRPS in the tables.

**Log score** grades the density assigned to the realized outcome. The
benchmark README mentions it as an axis, but the displayed tables do not
report log-score values.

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

The benchmark README reports a different NexCP row: marginal 0.88,
worst-window 0.70, conditional gap 0.05, interval score 7.08. It also adds
a static Gaussian recalibration row: 0.57, 0.18, 0.59, 13.7, CRPS 1.06.
The site text does not explain the NexCP discrepancy.

MAPIE EnbPI online and MAPIE ACI have identical reported values. The page
does not explain whether that identity follows from the implementations and
configuration or is a reporting duplication.

### Reading the drift table

Fixed split conformal collapses under drift: 0.56 marginal coverage and
0.17 worst-window coverage. ACI and conformal PID recover 0.90 marginal
coverage with worst-window coverage 0.83 and 0.82. Adaptive wrappers help
when the alternative is a frozen calibration window.

The probabilistic baselines keep pace. EWMA-volatility Gaussian has interval
score 6.92, slightly better than ACI and PID at 7.00, and returns a full
distribution with CRPS 0.92. The site's skaters Gaussian forecaster has the
best non-oracle interval score, 6.57, and CRPS 0.86 against the oracle's
0.76. Adding normalized conformal changes its interval score to 6.58.
Adding naive split conformal destroys it under drift: coverage 0.60 and
interval score 11.9.

Knowing the true scale does not rescue a biased mean. True scale on a biased
mean covers 0.82 with interval score 7.02. Residual-calibrating methods can
absorb some mean bias into width. That is useful, but it is not the same as
estimating the mean well.

No method achieves per-step conditional coverage. Even the oracle has
worst-window coverage about 0.82. Repairs deliver marginal or long-run
coverage, not coverage now.

## Heteroscedastic regression

The second experiment has low-variance and high-variance regions. A constant
band should over-cover the easy region and under-cover the hard region.
Adaptive quantile methods should flatten coverage.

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

The README adds static Gaussian recalibration: marginal 0.90, low-variance
1.00, high-variance 0.72, conditional gap 0.18, interval score 8.32, CRPS
0.96.

The page prose says vanilla split under-covers the hard region at 61%, while
its table reports high-variance coverage 0.73 for MAPIE split and crepes
standard. The 61% figure may refer to a narrower region in a figure, but
the fetched page text does not reconcile it. The table values are the safer
numbers to quote.

### Reading the regression table

MAPIE CQR nearly matches the oracle interval score: 6.51 against 6.39. Raw
quantile gradient boosting, with no conformal step, scores 6.52. The
conditional adaptivity comes from quantile regression. Conformal adds the
finite-sample marginal certificate.

Crepes normalized and crepes CPS also approach the oracle. CPS returns a
predictive distribution and has CRPS 0.90 against the oracle's 0.88. That
performance comes from conditional distribution estimation, with conformal
calibration on top.

Vanilla split conformal and static Gaussian recalibration have the same
interval score, 8.32. Both pool the residual shape. Both cover easy cases
essentially always and hard cases only about three quarters of the time.

## What the experiment does and does not show

It shows a division of labour in two controlled settings:

- Adaptive conformal wrappers beat frozen split conformal under drift.
- CQR and normalized methods beat constant-width split conformal under
  heteroscedasticity.
- The gains track the conditional model being wrapped.
- Raw quantile regression ties CQR on interval score.
- Plain probabilistic models can match or beat conformal repairs while
  returning full distributions.
- A naive conformal wrap can damage a good adaptive forecaster under drift.

It does not show that conformal methods always help or always hurt. Five
seeds and synthetic processes cannot carry that claim. The experiment's
value is isolation: with a known oracle, one can see which part of the gain
is certificate and which part is modelling.

## Related demonstrations

### Laplace-style scale versus split conformal

Demo 17 uses a heteroscedastic series with drifting level and calm and
turbulent volatility regimes. Both forecasters use the same rolling mean and
the same marginal calibration level. Split conformal has constant width. The
laplace-style forecaster uses EWMA volatility recalibrated by one scale.

The site reports marginal coverage 94.4% for split conformal and 92.0% for
the conditional-scale method, mean half-widths 2.82 and 2.50, log likelihoods
−1.789 and −1.661, and CRPS 0.775 and 0.737. Both clear the marginal target.
The conditional-scale band is narrower on average and scores better. At zero
volatility contrast, the methods coincide because there is no conditional
scale to exploit.

### Price of a dumb model

Demo 28 uses motorcycle crash-test data with 133 observations. A
regressogram and a kernel-density conditional model are both conformalized
by CQR. Both cover about 91%. The regressogram interval is about 138 grams
wide against 103 grams for the smoother model, with CRPS 21.5 against 15.9.
The certificate is the same. The dumber conditional model pays roughly a
quarter more width and about 35% worse CRPS in that demonstration.

### Coverage-score plane

Demo 13 plots coverage error against log-score regret for a heteroscedastic
Gaussian process. Conformalizing a fixed constant-spread model moves
horizontally to calibrated coverage. Conditioning on the true scale moves
vertically toward the oracle. The numerical check computes single-shape
regret and $I(R;X)$ independently and finds agreement to four decimals in
the demonstration. With skewed residuals, the absolute interval pays an
extra symmetrization penalty.

## Audit recipe

The site's recipes page gives a practical audit pattern:

1. Hold out calibration data disjoint from training.
2. Choose the score before calibration.
3. Compute the conformal rank threshold.
4. State the averaging domain of the guarantee.
5. Test whether conformal rank or residual depends on features, groups,
   recent past, or regime.
6. If dependence is present, fix the conditional model, score, or grouping
   upstream. Changing $\alpha$ or the quantile does not remove unevenness.

The recipes page names MAPIE, crepes, puncc, TorchCP, scikit-learn, and
hand-rolled implementations as likely to produce valid marginal coverage
when used correctly. The common failure is interpretation: expecting
sharpening, treating coverage as a quality metric, calibrating on training
residuals, or reading the guarantee conditionally.

It also describes a `conformalguide` package with a coverage-dependence
test based on distance covariance. A non-significant result means dependence
was not detected at the test's power. It does not prove conditional
coverage. A significant result identifies unevenness and, with per-feature
diagnostics, can point to the variables driving it.
