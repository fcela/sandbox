# 1 · How split conformal prediction works

Start with a concrete statement. Suppose you have a model that predicts a
number — tomorrow's electricity demand, say — and you want not just the
prediction but a band around it that contains the true value 90% of the
time. Split conformal prediction builds that band from the model's past
errors, and it comes with a proof that the band works, under one assumption
about the data that this chapter states precisely.

## The pieces, defined

A **case** is a pair $(X, Y)$. $X$ is the input: everything known before
the answer is revealed. $Y$ is the answer: the number (or label) you want
to predict. A **model** is any rule that takes $X$ and produces a
prediction. The model can be a regression, a neural network, a physical
simulation, or a guess. The method does not care how the model was built.

**Split conformal prediction** works in three steps.

1. **Hold out a calibration set.** Set aside $n$ past cases that the model
   was not trained on. This held-out set is the calibration set. Its job
   is to measure how wrong the model typically is, on data it has not seen.
2. **Score each calibration case.** For each calibration case, compute a
   **nonconformity score**: a number that says how surprising the true
   answer was, given the model's prediction. The simplest score for
   predicting a number is the absolute error, $|Y - \text{prediction}|$.
   Larger score, more surprising. Other scores exist; Chapter 4 uses
   several. The choice of score matters for quality, as Chapter 3
   explains, but not for whether the guarantee holds.
3. **Take a quantile of the scores to size the band.** Sort the $n$ scores.
   Pick the score at a specific rank $k$ (defined below) and call it $q$.
   For a new case with prediction $\hat{Y}$, report the band
   $[\hat{Y} - q,\ \hat{Y} + q]$.

The **coverage** of the band is the probability that the true answer falls
inside it. You choose a target miscoverage rate $\alpha$ — for a 90% band,
$\alpha = 0.10$ — and the rank is

$$k = \lceil (n+1)(1-\alpha) \rceil,$$

where $\lceil \cdot \rceil$ means round up to the next whole number. If $k$
exceeds $n$, the band is infinitely wide; with a small calibration set and
a demanding target, that is the honest answer.

## A worked example you can check by hand

A model predicts daily demand. The calibration set has $n = 9$ cases, and
the absolute errors, in megawatts, are:

$$2,\ 5,\ 1,\ 8,\ 3,\ 12,\ 4,\ 6,\ 20.$$

You want a 90% band, so $\alpha = 0.10$ and

$$k = \lceil (9+1)(1-0.10) \rceil = \lceil 9 \rceil = 9.$$

Sort the errors: $1, 2, 3, 4, 5, 6, 8, 12, 20$. The 9th smallest is $20$,
so $q = 20$. Tomorrow the model predicts 500 MW. The band is
$[480, 520]$ MW.

That band is wide, because nine calibration cases is very little evidence
and one of them had an error of 20. The method is being honest about how
little it knows. With $n = 999$ calibration cases, $k = \lceil 1000 \times
0.9 \rceil = 900$, and $q$ is the 900th smallest error — a much stabler
quantity, and typically a much narrower band.

## Why the $+1$ is there: the counting argument

The $+1$ in $(n+1)$ is the whole proof, and it is worth understanding
because everything else in this reader is commentary on it.

Imagine the $n$ calibration scores and the new case's score — which you
cannot compute, because you do not know the new answer yet — written on
$n+1$ cards. The band fails to cover the new answer exactly when the new
score is larger than $q$, that is, when the new card ranks above position
$k$ in the sorted order of all $n+1$ cards.

Now the one assumption. The data are **exchangeable** if reordering the
cases does not change their joint distribution — informally, if the cases
are like draws from a shuffled deck, so that no position in the sequence is
special. Independent draws from one fixed distribution are exchangeable,
but exchangeability is weaker: it allows dependence, as long as the
dependence treats all orderings alike.

Under exchangeability, the new case's score is equally likely to land in
any of the $n+1$ rank positions. (Ties need care, and can only make the
band conservative.) So the probability that it ranks above position $k$ is
at most $(n+1-k)/(n+1)$. With $k = \lceil (n+1)(1-\alpha) \rceil$, that
probability is at most $\alpha$. Therefore

$$P\big(Y_{n+1} \in C(X_{n+1})\big) \ge 1 - \alpha,$$

where $C(X_{n+1})$ is the band for the new case. That is the guarantee.
Note what the probability averages over: the calibration set, the new
input, and the new answer, all together. Chapter 2 is about why that
averaging matters.

Three features of this argument deserve emphasis.

- **It is finite-sample.** The guarantee holds for $n = 9$ exactly as it
  holds for $n = 9999$. There is no appeal to large-sample approximations.
- **It is distribution-free.** Nothing was assumed about the shape of the
  errors, the model, or the relationship between $X$ and $Y$. The only
  assumption is exchangeability.
- **It is a counting statement.** Exactly $k$ of the $n+1$ placements of
  the new score are covered. Exchangeability enters once, to say the
  realised placement is an even draw among the $n+1$.

## What the guarantee does not require, and what it does

The model can be arbitrarily bad. If the model predicts a constant, the
calibration errors are large, the band is wide, and coverage still holds.
The guarantee is about the band, not about the model inside it. Chapter 3
takes this point seriously.

Exchangeability, by contrast, is load-bearing. If tomorrow's cases come
from a different process than the calibration cases — a regime change, a
sensor swap, a trend — the new score is no longer an even draw among the
ranks, and the proof does not go through. Chapter 2 describes how badly
things break, and the short answer is: less badly than you might fear, but
the meaning of the 90% changes.

## Variants you will meet

Split conformal is the simplest member of a family. Others reuse the same
counting argument with different bookkeeping: full conformal refits the
model for each candidate answer; cross-conformal (jackknife+, CV+) reuses
training folds to waste less data; conformalized quantile regression uses
a model that predicts quantiles directly and scores how far the answer
falls outside the predicted quantile band. The guarantee in each case is
the same kind of statement, with the same fine print. The rest of this
reader is about that fine print.
