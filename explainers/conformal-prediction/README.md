# Conformal prediction, in plain language

Conformal prediction turns a predictive model into a set of plausible
answers with a coverage guarantee: a statement of the form “the true answer
lies in this set at least 90% of the time.” The guarantee is real, holds in
finite samples, and needs few assumptions about the data. It is also easy
to misread. This reader explains what the guarantee says, what it does not
say, and how to tell whether a problem needs the guarantee.

The two-sentence version: conformal prediction certifies the coverage of a
set. It does not typically estimate a sharp conditional distribution, and at
a fixed score it cannot, because calibration does not use the information
that such a statement requires.

## Source and credit

This reader follows the material on Peter Cotton's site
[conformalprediction.net](https://conformalprediction.net): homepage, FAQ,
applications, recipes, worked example, notes, papers, demonstrations,
reviews, map, and literature guide. The structure, emphasis, and central
observations — including the information gap, early-stopping account,
signed-de-Finetti perspective, mechanism, and coverage litmus test — are
his. The exposition is rewritten for readers who do not yet have the
background the site assumes. Where this reader and the site differ in
detail, the site and its references are the authority. Nothing here is
copied from the site's text.

The method is due to Papadopoulos, Proedrou, Vovk and Gammerman (2002), in
the tradition of Vovk, Gammerman and Shafer's *Algorithmic Learning in a
Random World* (2005).

## What you need before starting

Basic probability: random variables, quantiles, and expectations. Every
other term is defined where it first appears. Mutual information and log
score are defined in Chapter 3. The Python demonstration uses only NumPy
and covers marginal versus conditional coverage and ACI under a scale
shift.

## Contents

1. [How split conformal prediction works](01-how-split-conformal-works.md) —
   method, hand-checkable example, scores, p-values, predictive systems,
   and variants.
2. [Reading the guarantee](02-reading-the-guarantee.md) — marginal versus
   conditional coverage, realized-coverage fan, subgroup costs, and the
   price of pointwise validity.
3. [Coverage and quality are different things](03-coverage-and-quality.md) —
   trivial validity, information-gap identity and proof, coverage-score
   plane, homogenization, and dangers of closing the gap badly.
4. [Just a transform](04-just-a-transform.md) — fence-post map, forecasting
   grammar, early stopping, alternatives, seasonal pools, and universal
   predictive systems.
5. [Exchangeability and the signed corner](05-exchangeability-and-the-signed-corner.md) —
   de Finetti, finite signed mixing measures, contests, dependence, and the
   conformal fan.
6. [The mechanism](06-the-mechanism.md) — counting identity, Steinitz
   balancing, herding, Riemann rearrangement, and the $1/n$ dependence tax.
7. [Time series and shift](07-time-series-and-shift.md) — block permutation,
   dependence bounds, EnbPI, SPCI, ACI, PID, weighted conformal, conditional
   attempts, two prices of dependence, and drift detection.
8. [The worked example](08-worked-example.md) — MAPIE and crepes, oracle and
   probabilistic baselines, interval score, CRPS, conditional coverage, and
   audit recipe.
9. [When coverage is the goal](09-when-coverage-is-the-goal.md) — ten
   application families and practical recipes.
10. [Objections, reviews, and the map](10-objections-reviews-and-map.md) —
    FAQ, critical reviews, field map, literature, contributions, references,
    and site-coverage checklist.
