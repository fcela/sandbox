# 1 · How split conformal prediction works

A model predicts tomorrow's electricity demand. You want a band around
the prediction containing the true value 90% of the time. Split conformal
prediction builds the band from the model's past errors, with a proof
under one assumption, stated below.

## Definitions

A **case** is a pair $(X, Y)$: $X$ is everything known before the answer
is revealed, $Y$ the number (or label) to predict. A **model** is any rule
mapping $X$ to a prediction — regression, neural network, physical
simulation, guess. How it was built does not matter.

**Split conformal prediction** has three steps.

1. **Hold out a calibration set:** $n$ past cases the model was not
   trained on, to measure its error on unseen data.
2. **Score each calibration case.** A **nonconformity score** measures how
   surprising the true answer was given the prediction. For a number, the
   simplest is the absolute error $|Y - \text{prediction}|$; larger means
   more surprising. Other scores are below. The score affects quality
   (Chapter 3), not whether the guarantee holds.
3. **Size the band from a quantile of the scores.** Sort the scores, take
   the one at rank $k$ (below), call it $q$. For prediction $\hat{Y}$,
   report $[\hat{Y} - q,\ \hat{Y} + q]$.

**Coverage** is the probability the true answer falls in the band. For
target miscoverage $\alpha$ (90% band: $\alpha = 0.10$),

$$k = \lceil (n+1)(1-\alpha) \rceil,$$

with $\lceil \cdot \rceil$ rounding up. If $k > n$ the band is infinitely
wide: a small calibration set cannot support a demanding target.

## A worked example you can check by hand

Daily demand, $n = 9$ calibration cases, absolute errors in megawatts:

$$2,\ 5,\ 1,\ 8,\ 3,\ 12,\ 4,\ 6,\ 20.$$

For 90%, $\alpha = 0.10$ and
$k = \lceil (9+1)(1-0.10) \rceil = \lceil 9 \rceil = 9$.
Sorted: $1, 2, 3, 4, 5, 6, 8, 12, 20$. The 9th smallest is $20$, so
$q = 20$. Prediction 500 MW gives the band $[480, 520]$ MW.

Nine cases is little evidence, and one error was 20, so the band is wide.
With $n = 999$, $k = \lceil 1000 \times 0.9 \rceil = 900$ and $q$ is the
900th smallest error: stabler, typically narrower.

## Why the $+1$ is there: the counting argument

Put the $n$ calibration scores and the new case's score — unknowable
until its answer arrives — on $n+1$ cards. The band misses exactly when
the new score exceeds $q$: when its card ranks above position $k$.

The assumption: cases are **exchangeable** if reordering them does not
change their joint distribution; no position is special. Independent
draws from one distribution are exchangeable. Exchangeability is weaker:
it allows dependence that treats all orderings alike.

Then the new score is equally likely to hold any of the $n+1$ ranks
(ties only make the band conservative), so it ranks above $k$ with
probability at most $(n+1-k)/(n+1) \le \alpha$ for
$k = \lceil (n+1)(1-\alpha) \rceil$. Hence

$$P\big(Y_{n+1} \in C(X_{n+1})\big) \ge 1 - \alpha,$$

where $C(X_{n+1})$ is the new case's band. The probability averages over
calibration set, new input, and new answer together (Chapter 2).

- **Finite-sample:** holds for $n = 9$ as for $n = 9999$; no large-sample
  approximation.
- **Distribution-free:** nothing assumed about error shape, model, or the
  $X$–$Y$ relationship — only exchangeability.
- **Counting:** $k$ of the $n+1$ placements of the new score are covered;
  exchangeability says the realised placement is an even draw.

## What the guarantee does not require, and what it does

The model can be arbitrarily bad: a constant prediction yields large
errors and a wide band, and coverage holds. The guarantee covers the
band, not the model (Chapter 3).

Exchangeability cannot be dropped. Under a regime change, sensor swap, or
trend, the new score is not an even draw among the ranks and the proof
fails. Chapter 7 measures the damage and the change in what the 90%
means.

## Choosing the score

Any score fixed before calibration works. It should be small for answers
the model finds plausible, large for surprising ones. A good score does
not strengthen the guarantee; it shrinks the set.

- **Absolute residual** $|Y-\hat\mu(X)|$: constant band width.
- **Normalized residual** $|Y-\hat\mu(X)|/\hat\sigma(X)$, with
  $\hat\sigma(X)$ a predicted difficulty or scale: the band widens where
  larger errors are expected.
- **Signed residual** $Y-\hat\mu(X)$: its empirical distribution gives an
  asymmetric predictive distribution, not only a symmetric band.
- **Quantile score**
  $\max(\hat q_{\mathrm{lo}}(X)-Y,\ Y-\hat q_{\mathrm{hi}}(X))$ for
  predicted quantiles $\hat q_{\mathrm{lo}}, \hat q_{\mathrm{hi}}$ —
  conformalized quantile regression (CQR). Negative inside the predicted
  quantile band, positive by the distance outside. Calibration shifts
  both ends by one amount.
- **Classification:** with model probability $\hat\pi_y(X)$ for label
  $y$, the least-ambiguous score is $1-\hat\pi_y(X)$. Adaptive prediction
  sets sort labels by probability and score the true label by cumulative
  probability down to it; regularized variants penalize many
  low-probability labels. Sets grow on ambiguous cases.
- **Density, rank, difficulty:** score by estimated conditional rank,
  density level, or predicted local difficulty, so calibration applies to
  a quantity already varying with the input.

Score and grouping are frozen before calibration, which estimates one
pooled score distribution per group. Information the score discarded
cannot be recovered later (Chapter 3).

## Conformal p-values and predictive distributions

The rank count also gives a **conformal p-value**. For new score $s(X,Y)$
and calibration scores $s_1,\ldots,s_n$:

$$p=\frac{1+\#\{i:s_i\ge s(X,Y)\}}{n+1}.$$

Under exchangeability $p$ is uniform or stochastically larger; small $p$
means an unusually large new score. Chapter 9 uses this for anomaly
detection.

A **conformal predictive system** reports a distribution function, not one
set: signed residuals placed around the point prediction, or a
recalibrated model distribution. This can improve proper scores such as
CRPS by fixing overall shape or level. It adds no information about which
inputs are harder; that must come from model or score.

## Variants

- **Full conformal:** refit the model per candidate answer, candidate
  included symmetrically. Data-efficient, expensive.
- **Cross-conformal, CV+, jackknife+:** reuse training folds or
  leave-one-out fits to waste less data; guarantees and costs differ in
  detail.
- **Mondrian (group-conditional):** calibrate within groups fixed in
  advance; guarantee holds per group, with fewer cases each.
- **Weighted:** unequal calibration weights. Correct likelihood-ratio
  weights handle covariate shift; similarity or recency weights target a
  local or recent population, with the guarantee depending on how weights
  were chosen.
- **Conformal risk control, Learn-then-Test:** replace covered-or-not with
  a broader monotone risk — false-negative rate, bounded expected loss
  (Chapter 9).

Each variant guarantees a specified average. Which average, and whether
it is the statement the problem needs, is the rest of this reader.
