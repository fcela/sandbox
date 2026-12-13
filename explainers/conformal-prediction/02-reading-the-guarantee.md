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

## The calibration set is part of the average

There is a second average inside the guarantee. The proof averages over the
calibration set as well as over the new case. You, however, calibrate once.
After that draw, your band has a fixed true coverage rate. The theorem does
not say that this realized rate equals $1-\alpha$. It says that the
procedure reaches at least $1-\alpha$ on average across calibration draws,
including draws you did not get.

Under independent continuous scores, the realized coverage has an exact
distribution. If $k=\lceil(n+1)(1-\alpha)\rceil$, it follows a
$\mathrm{Beta}(k,n+1-k)$ law. This spread is sometimes called the conformal
fan. Its variance is approximately $\alpha(1-\alpha)/n$. At $n=100$ and a
stamped 90% level, the middle 95% of calibration draws gives realized
coverage roughly from 84% to 95%. At $n=10$, about one calibration set in
five delivers less than 85% coverage. Pinning realized coverage to within
one percentage point with 95% confidence takes calibration data in the
thousands.

A larger test set does not repair this. It only measures the coverage of
the band you already drew more precisely. The remedies are a larger
calibration set or reporting the fan rather than only its mean.

The fan also has a Bayesian-quadrature reading due to Snell and Griffiths.
The sorted calibration scores divide the line into $n+1$ gaps. Under the
relevant exchangeability and continuity conditions, the unknown probability
masses of those gaps have a $\mathrm{Dirichlet}(1,\ldots,1)$ distribution.
Realized coverage is the sum of the first $k$ gap masses, hence the Beta
law above. The usual guarantee reports the mean, $k/(n+1)$. One can instead
report a lower quantile: for example, a value that realized coverage
exceeds with 90% probability over calibration draws. That is a stronger
calibration-conditional statement. It still says nothing about which inputs
are covered.

Ties matter. With tied scores and no randomized tie-breaking, the ordinary
rule is conservative and realized coverage need not follow the Beta law.
Exchangeability alone also does not imply the independent-score Beta law.
Chapter 5 explains how dependence widens or narrows the fan.

## Groups, bins, and the price of conditioning

If the groups that matter are known in advance, Mondrian conformal
calibrates separately in each group. That buys a marginal guarantee within
each named group. It does not buy coverage at every input inside the group,
and each group needs enough calibration data. For a 90% band, a group with
fewer than nine calibration cases cannot produce a finite distribution-free
band at the stated level: the required rank exceeds the number of scores.

Refining the groups makes the trade visible. More bins can flatten coverage
across bins, but the bins starve. In the limit of conditioning on a
continuous input, exact distribution-free conditional coverage forces
infinite expected interval length at almost every input. This is the
Lei–Wasserman and Foygel Barber–Candès–Ramdas–Tibshirani impossibility
result in operational form.

There is also a subgroup version. If one distribution-free band must cover
at least $1-\alpha$ on every subgroup with probability mass at least
$\delta$, the generic construction inflates the marginal level to
$1-\alpha\delta$. The result is a uniformly wider flat band. It protects
small subgroups by over-covering almost everyone, rather than by learning
which cases are hard.

Smoothness assumptions change the question. If nearby inputs have similar
error distributions, local calibration can approach conditional coverage.
The price can be stated. For a fixed input, a guarantee that holds on most
calibration draws forces extra width of order $n^{-s/(2s+d)}$, where $s$
measures smoothness and $d$ is the input dimension. A weaker guarantee in
expectation over calibration draws forces order $n^{-s/(s+d)}$. With one
input and Lipschitz smoothness, those rates are $n^{-1/3}$ and $n^{-1/2}$.
The marginal conformal guarantee forces no such inflation, because it does
not promise coverage at that input.

Local smoothing has a related tension. Efficient estimation of a smoothly
varying residual law borrows more heavily from nearby calibration cases
when data are scarce. Test-centred weights, however, break the symmetry
that exact distribution-free validity uses. In the site's smoothing note,
the coverage gap and the estimation bias are both of order $h^s$ for
bandwidth $h$. Exact validity pushes toward uniform pooling within a
pre-committed region. Efficient local estimation pushes toward a finite
bandwidth. The separation is largest when calibration data are scarce and
shrinks as data accumulate or when the residual law does not vary with the
input.

## Time series and shifting data

Exchangeability fails for time series: tomorrow resembles today more than
it resembles last year, so order matters. It also fails under
**distribution shift**, when the process generating new cases drifts away
from the process that generated the calibration set.

The good news is that plain split conformal degrades gracefully rather than
collapsing under stationary dependence. The bad news is subtler. Each repair
method certifies a different average: over paths, over blocks, over time
along one realised path, or asymptotically under a consistent model.
Chapter 7 develops those choices. Before adopting any of them, ask the
Chapter 2 question again: 90% averaged over what?

## The fine print, collected

- The guarantee averages over the calibration set too. Report the
  calibration size and, when it is small, the Beta fan or a lower quantile
  of realized coverage.
- The guarantee is a lower bound. Ties and the rounding-up in the rank
  formula make real coverage slightly conservative, especially with small
  calibration sets.
- The guarantee says nothing about width. A band can satisfy it and be
  uselessly wide. Width is the model's responsibility, which is the
  subject of the next chapter.
