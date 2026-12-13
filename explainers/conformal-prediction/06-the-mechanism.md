# 6 · The mechanism: counting, Steinitz balancing, and herding

The conformal guarantee is a counting statement before it is a probability
statement. This chapter makes that mechanism explicit and explains its
connections with Steinitz balancing, herding, Riemann rearrangement, and
the $1/n$ dependence tax.

## Rotate the test label

Take $n$ calibration scores and one test score, for a total of $N=n+1$
distinct scores. Freeze the scores. Now rotate the designation “test point”
through all $N$ slots. For each placement, ask whether that slot's score
would be covered by the conformal threshold computed from the other $n$
scores.

Exactly $k$ placements are covered, where
$k=\lceil(1-\alpha)N\rceil$. The reason is rank arithmetic. A placement is
covered exactly when its score ranks at or below position $k$ among all $N$
scores. Every rank occurs once. Therefore exactly $k$ placements cover and
$N-k$ do not.

This identity holds for any distinct scores: independent, dependent,
heavy-tailed, trending, or adversarially chosen. Ties require a convention
or randomization. The identity itself contains no probability. Probability
enters when exchangeability says that the realized test placement is an
even draw among the $N$ slots. Then coverage is $k/N$, which is at least
$1-\alpha$ by the choice of $k$.

That separation is the mechanism. Counting supplies the balanced orbit.
Exchangeability supplies the random draw from that orbit.

## Centered coverage residuals

Assign each placement a centered value. A covered placement contributes
$1-k/N$. An uncovered placement contributes $-k/N$. There are $k$ covered
placements and $N-k$ uncovered placements, so the total is

$$
k\left(1-\frac{k}{N}\right)+(N-k)\left(-\frac{k}{N}\right)=0.
$$

The placements form a zero-sum population. Each value has magnitude less
than one. The question becomes: can these values be ordered so that every
prefix sum stays close to zero? If yes, the running acceptance average
stays close to $k/N$ throughout the ordering, not only at the end.

That is a balancing problem.

## Steinitz balancing

Steinitz's lemma, from 1913, says that a finite collection of bounded
vectors summing to zero can be ordered so that every prefix sum remains in
a fixed bounded region, independent of the number of vectors. A random
ordering typically drifts like $\sqrt t$ after $t$ steps. A balanced
ordering keeps the accumulated error bounded. Dividing a bounded error by
$t$ gives an average error of order $1/t$.

Conformal placements are the scalar, two-valued case. An explicit balanced
ordering is given by the mechanical word

$$
b_t=
\left\lfloor\frac{tk}{N}+\frac12\right\rfloor
-
\left\lfloor\frac{(t-1)k}{N}+\frac12\right\rfloor,
\qquad t=1,\ldots,N.
$$

Here $b_t=1$ means covered and $b_t=0$ means uncovered. The running
acceptance average stays within $1/(2t)$ of $k/N$ at every prefix and is
exact at $t=N$.

Example: $N=10$ and $k=8$. Eight placements contribute $+0.2$ and two
contribute $-0.8$. A balanced order is

$$
+0.2,\ +0.2,\ -0.8,\ +0.2,\ +0.2,\ +0.2,\ +0.2,\ -0.8,\ +0.2,\ +0.2.
$$

The prefix sums are
$0.2,0.4,-0.4,-0.2,0,0.2,0.4,-0.4,-0.2,0$.
They never move more than $0.4$ from zero. The two misses are spaced so
that the ledger never accumulates a large debt.

This is the same structure as Tijdeman's chairman assignment problem and
mechanical or Sturmian words. Leap-year rules are a familiar relative:
insert the exceptional day at spaced intervals so the calendar error stays
bounded rather than accumulating and then correcting all at once.

In the scalar two-valued case, a greedy rule is enough: take a covered
placement when the ledger is behind and an uncovered placement when it is
ahead. For vector-valued balancing, greedy rules do not have the same
dimension-free guarantee. Steinitz proofs use fractional certificates or
look-ahead to keep every coordinate bounded.

## Contragredient form

The site's note states the duality in contragredient form. One can hold the
scores fixed and shuffle the verdicts, or hold the verdicts fixed and
shuffle which slot is called the test point. The pairing between a coverage
function and a placement vector is preserved when one side is transformed
by a permutation and the other by its inverse transpose.

In plain language, conformal validity averages a fixed coverage ledger over
all placements. Steinitz balancing orders that same ledger so its prefixes
stay balanced. They are primal and dual readings of one permutation action.
The shuffled object is the zero-one coverage vector, not the raw scores.

Balancing does not remove the need for exchangeability in one-shot
prediction. The orbit count is deterministic. The claim that your actual
test slot is an even draw from the orbit still needs exchangeability or a
replacement assumption.

## Herding as the with-replacement relaxation

Kernel herding, due to Welling and developed by Chen, Welling, and Smola,
chooses points one at a time to keep a running feature average close to a
target mean. At each step it picks the point that most reduces the current
ledger error. Unlike Steinitz ordering, herding may reuse points. It is a
with-replacement relaxation of the permutation problem.

The rate comes from the same ledger argument. If accumulated feature error
stays bounded, average error after $n$ points is bounded error divided by
$n$, hence $O(1/n)$. Independent Monte Carlo sampling has accumulated error
of order $\sqrt n$, hence average error $O(1/\sqrt n)$. Herding spaces
points more evenly than independent draws, like a quasi-Monte Carlo
sequence.

The conditions matter. Herding's $O(1/n)$ rate requires interiority or
related assumptions in the Frank–Wolfe analysis. Without them, the rate can
fall back toward $O(1/\sqrt n)$. The finite-population version in which each
point is used once is the Steinitz ordering problem studied by Harvey and
Samadi.

The contrast is useful:

- Herding moves observations to balance a target measure.
- Conformal prediction leaves scores alone and moves the test label through
  slots.
- Steinitz balancing orders a fixed zero-sum population without replacement.

All three earn $1/n$ when the accumulated ledger stays bounded.

## Riemann rearrangement and balanced walks

Riemann rearrangement is the warning from the other side. A conditionally
convergent series can be rearranged to converge to different limits when
positive and negative terms are not absolutely summable. Ordering matters
when the ledger is unbounded.

Steinitz balancing is the finite, bounded counterpart. The population sums
to zero, each term is bounded, and an ordering exists whose prefixes never
drift far. Lévy's work on rearrangements and Tijdeman's chairman problem
belong to the same family: control the path, not only the endpoint.

Conformal placements sit in the safest corner. The terms are two-valued,
bounded by one, and sum exactly to zero. The balanced word is explicit.

## Balanced sampling and cubature

On the measure side, balanced sampling and exact cubature choose points or
weights so that averages of specified functions match a target measure
exactly or nearly exactly. The cube method and Tchakaloff's theorem belong
to this family. Herding is an iterative solver for a related discrepancy
problem.

The conformal connection is not that calibration points are chosen by
cubature. They usually are not. The connection is algebraic: a function–
measure pairing can be balanced by moving points, moving weights, or moving
labels. Conformal prediction moves labels and exposes a rank count that was
already balanced.

## Where the $1/n$ dependence tax comes from

The slot picture also explains the time-series dependence bound in Chapter
7. If dependence has range $\tau$, deleting or decoupling $\tau$ slots
around the splice between calibration and test changes the covered count by
at most about $\tau$. Divided by $n$, the coverage loss is of order
$\tau/n$. That is a counting rate.

Blocking-and-concentration arguments often give $\sqrt{\tau/n}$ because
they bound random fluctuations of an empirical process. The sharper
Barber–Pananjady argument uses order-statistic stability: deleting a block
moves a quantile by a controlled number of ranks, and one total-variation
swap prices the dependence. The ledger stays bounded, so the rate is
linear in $\tau/n$.

The mechanism therefore connects three facts that look separate:

1. exact finite-sample coverage under exchangeability;
2. balanced orderings with $1/t$ prefix error;
3. a dependence tax of order $\tau/n$ rather than $\sqrt{\tau/n}$.

None of these facts supplies conditional coverage. They explain why the
marginal count is stable. What the count averages over remains the subject
of Chapters 2, 5, and 7.
