# 6 · The mechanism: counting, Steinitz balancing, and herding

The conformal guarantee is a counting statement before it is a probability
statement.

## Rotate the test label

Take $n$ calibration scores and one test score, $N=n+1$ distinct scores.
Freeze the scores and rotate the designation “test point” through all $N$
slots, asking of each placement whether that slot's score would be covered
by the threshold computed from the other $n$ scores.

Exactly $k$ placements are covered, where $k=\lceil(1-\alpha)N\rceil$: a
placement is covered when its score ranks at or below position $k$ among
all $N$ scores, and every rank occurs once. This holds for any distinct
scores — independent, dependent, heavy-tailed, trending, adversarially
chosen; ties need a convention or randomization. The identity contains no
probability. Probability enters when exchangeability says the realized test
placement is an even draw among the $N$ slots; then coverage is $k/N$, at
least $1-\alpha$ by the choice of $k$.

## Centered coverage residuals

Give each placement a centered value: covered contributes $1-k/N$,
uncovered $-k/N$. The total is

$$
k\left(1-\frac{k}{N}\right)+(N-k)\left(-\frac{k}{N}\right)=0.
$$

The placements are a zero-sum population, each value below one in
magnitude. Ordered so every prefix sum stays near zero, the running
acceptance average stays near $k/N$ throughout, not only at the end.

## Steinitz balancing

Steinitz's lemma (1913): a finite collection of bounded vectors summing to
zero can be ordered so every prefix sum stays in a fixed bounded region,
independent of the number of vectors. A random ordering drifts like
$\sqrt t$ after $t$ steps; a balanced ordering keeps accumulated error
bounded, so average error is of order $1/t$.

Conformal placements are the scalar, two-valued case, with an explicit
balanced ordering, the mechanical word

$$
b_t=
\left\lfloor\frac{tk}{N}+\frac12\right\rfloor
-
\left\lfloor\frac{(t-1)k}{N}+\frac12\right\rfloor,
\qquad t=1,\ldots,N,
$$

where $b_t=1$ means covered and $b_t=0$ uncovered. The running acceptance
average stays within $1/(2t)$ of $k/N$ at every prefix and is exact at
$t=N$.

Example: $N=10$, $k=8$. Eight placements contribute $+0.2$, two $-0.8$. A
balanced order is

$$
+0.2,\ +0.2,\ -0.8,\ +0.2,\ +0.2,\ +0.2,\ +0.2,\ -0.8,\ +0.2,\ +0.2,
$$

with prefix sums $0.2,0.4,-0.4,-0.2,0,0.2,0.4,-0.4,-0.2,0$, never more
than $0.4$ from zero.

This is Tijdeman's chairman assignment problem and mechanical or Sturmian
words. Leap-year rules are a relative: insert the exceptional day at spaced
intervals so calendar error stays bounded instead of accumulating and
correcting at once. In the scalar two-valued case a greedy rule suffices —
take a covered placement when the ledger is behind, an uncovered one when
ahead. For vector-valued balancing greedy has no dimension-free guarantee;
Steinitz proofs use fractional certificates or look-ahead to keep every
coordinate bounded.

## Contragredient form

The site's note states the duality in contragredient form: hold the scores
fixed and shuffle the verdicts, or hold the verdicts fixed and shuffle
which slot is called the test point. The pairing between a coverage
function and a placement vector is preserved when one side is transformed
by a permutation and the other by its inverse transpose. Conformal validity
averages a fixed coverage ledger over all placements; Steinitz balancing
orders the same ledger so its prefixes stay balanced — primal and dual
readings of one permutation action. The shuffled object is the zero-one
coverage vector, not the raw scores.

Balancing does not remove the need for exchangeability in one-shot
prediction: the orbit count is deterministic, but that your test slot is an
even draw from the orbit still needs exchangeability or a replacement
assumption.

## Herding as the with-replacement relaxation

Kernel herding (Welling; Chen, Welling, and Smola) chooses points one at a
time to keep a running feature average near a target mean, each step
picking the point that most reduces the current ledger error. It may reuse
points, unlike Steinitz ordering: a with-replacement relaxation of the
permutation problem.

Bounded accumulated feature error gives average error $O(1/n)$ after $n$
points. Independent Monte Carlo sampling has accumulated error of order
$\sqrt n$, hence average error $O(1/\sqrt n)$. Herding spaces points more
evenly than independent draws, like a quasi-Monte Carlo sequence. Its
$O(1/n)$ rate needs interiority or related assumptions in the Frank–Wolfe
analysis; without them it can fall back toward $O(1/\sqrt n)$. The
finite-population version, each point used once, is the Steinitz ordering
problem studied by Harvey and Samadi.

- Herding moves observations to balance a target measure.
- Conformal prediction leaves scores alone and moves the test label through
  slots.
- Steinitz balancing orders a fixed zero-sum population without replacement.

All three earn $1/n$ when the accumulated ledger stays bounded.

## Riemann rearrangement and balanced walks

Riemann rearrangement: a conditionally convergent series can be rearranged
to converge to different limits when positive and negative terms are not
absolutely summable. Ordering matters when the ledger is unbounded.
Steinitz balancing is the finite, bounded counterpart — population summing
to zero, terms bounded, prefixes never drifting far. Lévy's work on
rearrangements and Tijdeman's chairman problem are the same family: control
the path, not only the endpoint. Conformal placements are two-valued,
bounded by one, sum exactly to zero, and have an explicit balanced word.

## Balanced sampling and cubature

Balanced sampling and exact cubature choose points or weights so averages
of specified functions match a target measure exactly or nearly; the cube
method and Tchakaloff's theorem belong to this family, and herding is an
iterative solver for a related discrepancy problem. Calibration points are
usually not chosen by cubature. The connection is algebraic: a
function–measure pairing can be balanced by moving points, weights, or
labels. Conformal prediction moves labels and exposes a rank count that was
already balanced.

## Where the $1/n$ dependence tax comes from

The slot picture explains the time-series dependence bound in Chapter 7.
If dependence has range $\tau$, deleting or decoupling $\tau$ slots around
the splice between calibration and test changes the covered count by at
most about $\tau$; divided by $n$, the coverage loss is of order $\tau/n$.
Blocking-and-concentration arguments often give $\sqrt{\tau/n}$ because
they bound random fluctuations of an empirical process. The sharper
Barber–Pananjady argument uses order-statistic stability — deleting a block
moves a quantile by a controlled number of ranks — and one total-variation
swap to price the dependence. The ledger stays bounded, so the rate is
linear in $\tau/n$.

The mechanism connects three facts: exact finite-sample coverage under
exchangeability, balanced orderings with $1/t$ prefix error, and a
dependence tax of order $\tau/n$ rather than $\sqrt{\tau/n}$. None supplies
conditional coverage. They explain why the marginal count is stable; what
the count averages over is the subject of Chapters 2, 5, and 7.
