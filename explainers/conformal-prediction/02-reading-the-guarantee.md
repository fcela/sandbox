# 2 · Reading the guarantee

Chapter 1's guarantee — the band covers the true answer at least 90% of
the time — averages over all cases, easy and hard. It promises nothing
about the case in front of you. The gap can be large.

## Marginal and conditional coverage

**Marginal coverage** averages over inputs: a random case's band contains
the answer with probability at least $1 - \alpha$. That is the conformal
guarantee.

**Conditional coverage** is coverage for a specific kind of case: given
this input, or inputs like it, how often does the band contain the
answer? Users usually want this: coverage for the kind of case they face,
not the average over kinds.

If half the cases are easy (tiny errors) and half hard (errors ten times
larger), one pooled band sized for 90% average coverage covers nearly
100% of easy cases and far under 90% of hard ones.

## A pooled band on easy and hard cases

[`demo.py`](demo.py) runs this. Half the cases are easy (noise SD 0.3),
half hard (SD 3.0); the model predicts zero for all and cannot tell the
groups apart. One band is sized from 2,000 pooled calibration residuals;
coverage is measured on 20,000 fresh cases. NumPy only:

```
$ python demo.py
calibration size n = 2000, rank k = 1801, band half-width q = 3.814
overall (marginal) coverage : 0.897   (target 0.90)
easy cases only             : 1.000
hard cases only             : 0.792
```

Marginal coverage 0.897 is the promised 0.90 up to simulation noise. Easy
cases: 100%, band far wider than needed. Hard cases: 79.2% — for them
the “90% band” is a 79% band.

## The gap is a theorem, not a tuning problem

No score, calibration size, or algorithm closes the gap. Foygel Barber,
Candès, Ramdas and Tibshirani (2021): distribution-free conditional
coverage — nominal coverage at every input, no assumptions on the
data-generating process — is impossible except with trivially wide bands.
Conditional coverage is bought with assumptions (noise model, smoothness,
parametric family). They may be reasonable; the distribution-free
certificate does not cover them.

- **Measure coverage on subgroups you care about.** The certificate
  covers the average. If decisions concentrate on hard cases, measure
  hard-case coverage in validation data, expect it below nominal, budget
  for the measured number.
- **Put conditional structure in the model.** Quantile regression, or
  residuals scaled by predicted difficulty, gives wider bands for hard
  cases; calibration then sets the level of an adaptive band. The
  certificate stays marginal, conditional behaviour improves, and the
  model does that work (Chapter 3).

## The calibration set is part of the average

The proof averages over the calibration set too. You calibrate once; your
band then has a fixed true coverage rate, not claimed to equal
$1-\alpha$. The claim is at least $1-\alpha$ on average across
calibration draws, including ones you did not get.

With independent continuous scores and
$k=\lceil(n+1)(1-\alpha)\rceil$, realized coverage is exactly
$\mathrm{Beta}(k,n+1-k)$ — the conformal fan — with variance about
$\alpha(1-\alpha)/n$. At $n=100$, stamped 90%, the middle 95% of draws
realize roughly 84–95%. At $n=10$, about one draw in five realizes under
85%. Pinning realized coverage within one percentage point at 95%
confidence takes calibration data in the thousands.

A larger test set only measures your drawn band's coverage more precisely.
Remedies: more calibration data, or report the fan, not only its mean.

Snell and Griffiths give the fan a Bayesian-quadrature reading. Sorted
calibration scores split the line into $n+1$ gaps whose unknown
probability masses, under the relevant exchangeability and continuity
conditions, are $\mathrm{Dirichlet}(1,\ldots,1)$. Realized coverage sums
the first $k$ masses, hence the Beta law; the usual guarantee reports its
mean $k/(n+1)$. Reporting a lower quantile — exceeded with, say, 90%
probability over calibration draws — is stronger, and still silent on
which inputs are covered.

Tied scores without randomized tie-breaking make the rule conservative
and can break the Beta law, which exchangeability alone does not imply.
Chapter 5: how dependence widens or narrows the fan.

## Groups, bins, and the price of conditioning

Mondrian conformal calibrates per group fixed in advance: a marginal
guarantee within each group, not at every input in it, and each group
needs data. Under nine calibration cases, a 90% group band cannot be
finite — the required rank exceeds the score count.

More bins flatten coverage across bins but starve each bin. Conditioning
on a continuous input in the limit forces infinite expected interval
length at almost every input (Lei–Wasserman; Foygel
Barber–Candès–Ramdas–Tibshirani).

Subgroup version: covering at least $1-\alpha$ on every subgroup of mass
at least $\delta$ with one distribution-free band generically means
inflating the marginal level to $1-\alpha\delta$ — a uniformly wider flat
band that protects small subgroups by over-covering almost everyone.

Smoothness changes the question: if nearby inputs have similar error
distributions, local calibration can approach conditional coverage, at a
price. At a fixed input, a guarantee on most calibration draws forces
extra width of order $n^{-s/(2s+d)}$ ($s$ smoothness, $d$ input
dimension); in expectation over draws, order $n^{-s/(s+d)}$. One input,
Lipschitz: $n^{-1/3}$ and $n^{-1/2}$. Marginal conformal forces no such
inflation, because it promises nothing at that input.

Local smoothing pulls the other way. Estimating a smoothly varying
residual law efficiently borrows from nearby cases when data are scarce,
but test-centred weights break the symmetry exact validity uses. In the
site's smoothing note, coverage gap and estimation bias are both order
$h^s$ for bandwidth $h$: validity pushes to uniform pooling in a
pre-committed region, estimation to finite bandwidth. The conflict is
worst with scarce calibration data and fades as data accumulate or the
residual law stops varying with input.

## Time series and shifting data

Exchangeability fails for time series (tomorrow resembles today more than
last year) and under **distribution shift** (new cases drift from the
calibration process).

Plain split conformal degrades gradually under stationary dependence.
Repairs each certify a different average — over paths, blocks, time along
one realised path, or asymptotically under a consistent model (Chapter
7). Before adopting one, ask: 90% averaged over what?

## The guarantee's limits

- Averages over the calibration set: report its size and, if small, the
  Beta fan or a lower quantile of realized coverage.
- A lower bound: ties and rounding up make coverage slightly
  conservative, especially for small calibration sets.
- Silent on width: a satisfying band can be uselessly wide. Width is the
  model's responsibility (Chapter 3).
