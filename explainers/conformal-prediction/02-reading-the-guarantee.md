# 2 · Reading the guarantee

The guarantee from Chapter 1 says the band covers the true answer at least
90% of the time. This chapter is about the words "of the time." The 90% is
an average over all cases, easy and hard together. It is not a promise
about the case in front of you, and the gap between those two statements
can be large.

## Marginal and conditional coverage

**Marginal coverage** is coverage averaged over the distribution of
inputs: pick a case at random, and the band contains the answer with
probability at least $1 - \alpha$. That is what conformal prediction
guarantees.

**Conditional coverage** is coverage for a specific kind of case: given
this input, or given inputs like this one, how often does the band contain
the answer? That is usually what a user actually wants. A clinician does
not treat the average patient. A grid operator does not face the average
day.

The two can differ sharply. If half your cases are easy, with tiny errors,
and half are hard, with errors ten times larger, one pooled band sized for
90% average coverage will cover nearly 100% of the easy cases and far less
than 90% of the hard ones. The average is honest. It is also, for the hard
cases, not the number you wanted.

## See it happen

The file [`demo.py`](demo.py) in this folder runs exactly that situation.
Half the cases are easy (noise standard deviation 0.3), half are hard
(standard deviation 3.0). The model predicts zero for everyone and does
not know which group a case belongs to. Split conformal sizes one band
from 2,000 pooled calibration residuals, then coverage is measured on
20,000 fresh cases, overall and by group. It needs only NumPy:

```
$ python demo.py
calibration size n = 2000, rank k = 1801, band half-width q = 3.814
overall (marginal) coverage : 0.897   (target 0.90)
easy cases only             : 1.000
hard cases only             : 0.792
```

Read those three lines slowly, because they are the most important numbers
in this reader. The marginal coverage is 0.897, essentially the promised
0.90; the small shortfall is simulation noise. The easy cases are covered
100% of the time: the band is far wider than they need. The hard cases are
covered 79.2% of the time: for them, the "90% band" is really a 79% band.
Nothing malfunctioned. The method delivered exactly the statement it
proved.

An analogy. A weather service that says "our 90% rain intervals are right
90% of the time" may be right nearly always in the dry season and much
less often in the storm season. The annual figure is true and the
storm-season figure is the one you pack for. Conformal's guarantee is the
annual figure.

## The gap is a theorem, not a tuning problem

It is natural to ask whether a cleverer score, a bigger calibration set,
or a better algorithm closes the gap between marginal and conditional
coverage. The answer is no, in a precise sense. Foygel Barber, Candès,
Ramdas and Tibshirani (2021) proved that distribution-free conditional
coverage — coverage at the nominal rate for every input, with no
assumptions on the data-generating process — is impossible except with
trivially wide bands. Any method that promises conditional coverage is
therefore buying it with assumptions: a model of how the noise depends on
the input, smoothness, a parametric family, or similar. Those assumptions
may be reasonable. The point is that they are assumptions, and the
distribution-free certificate no longer covers them.

This does not make conformal prediction useless. It makes the reading of
the guarantee the skill. Two practical consequences follow.

- **Check coverage on the subgroups you care about.** The certificate
  covers the average. If your decisions concentrate on hard cases, measure
  coverage on hard cases in validation data, and expect it to be below
  nominal. Budget for the number you measure, not the number on the
  certificate.
- **Let the model carry the conditional structure.** If the model itself
  predicts wider bands for hard cases — quantile regression does this, as
  does scaling residuals by a predicted difficulty — the conformal step
  then calibrates the overall level of an already-adaptive band. The
  certificate is still marginal, but the conditional behaviour can be far
  better, because the model, not the certificate, is doing that work.
  Chapter 3 returns to this division of labour.

## Time series and shifting data

Exchangeability fails for time series: tomorrow resembles today more than
it resembles last year, so order matters. It also fails under
**distribution shift**, when the process generating new cases drifts away
from the process that generated the calibration set.

The good news is that plain split conformal degrades gracefully rather
than collapsing. For stationary series whose dependence fades with lag,
the coverage loss can be bounded by terms involving the dependence range
divided by the calibration size: more calibration data, less damage. The
bad news is subtler. Each repair method in the literature — blocking the
series and permuting blocks, wrapping a model that adapts online (EnbPI,
SPCI), or adjusting the target level after each miss (adaptive conformal
inference, conformal PID control) — certifies a different average: over
blocks, over paths, or over time along your one realised path. A long-run
average along one path can coexist with long stretches of under-coverage,
for the same reason the annual weather figure can coexist with a bad storm
season. Before adopting any of these methods, ask the Chapter 2 question
again: 90% averaged over what?

## The fine print, collected

- The guarantee averages over the calibration set too. One particular
  calibration set can produce a band whose true coverage is a bit above or
  below nominal; the proof averages over that luck. Large calibration sets
  make the luck small.
- The guarantee is a lower bound. Ties and the rounding-up in the rank
  formula make real coverage slightly conservative, especially with small
  calibration sets.
- The guarantee says nothing about width. A band can satisfy it and be
  uselessly wide. Width is the model's responsibility, which is the
  subject of the next chapter.
