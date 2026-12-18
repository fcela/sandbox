# Conformal prediction, in plain language

Conformal prediction turns a predictive model into a set of plausible
answers with a coverage guarantee: “the true answer lies in this set at
least 90% of the time.” The guarantee holds in finite samples, needs few
assumptions, and is easy to misread.

It certifies the coverage of a set. It does not typically estimate a sharp
conditional distribution, and at a fixed score it cannot: calibration
does not use the information such a statement requires.

## Source and credit

This reader follows Peter Cotton's
[conformalprediction.net](https://conformalprediction.net) — homepage,
FAQ, applications, recipes, worked example, notes, papers, demonstrations,
reviews, map, literature guide. Structure, emphasis, and central
observations (information gap, early-stopping account, signed-de-Finetti
perspective, mechanism, coverage litmus test) are his. The exposition is
rewritten for readers without the background the site assumes. Where the
two differ in detail, the site and its references are the authority.
Nothing is copied from the site's text.

The method is due to Papadopoulos, Proedrou, Vovk and Gammerman (2002), in
the tradition of Vovk, Gammerman and Shafer's *Algorithmic Learning in a
Random World* (2005).

## What you need before starting

Basic probability: random variables, quantiles, expectations. Other terms
are defined where they first appear; mutual information and log score in
Chapter 3. The Python demonstration uses only NumPy and covers marginal
versus conditional coverage and ACI under a scale shift.

## Contents

1. [How split conformal prediction works](01-how-split-conformal-works.md) —
   method, example, scores, p-values, variants.
2. [Reading the guarantee](02-reading-the-guarantee.md) — marginal versus
   conditional coverage, realized-coverage fan, subgroup costs.
3. [Coverage and quality are different things](03-coverage-and-quality.md) —
   trivial validity, information gap, coverage-score plane, homogenization.
4. [Just a transform](04-just-a-transform.md) — fence-post map, forecasting
   grammar, early stopping, seasonal pools.
5. [Exchangeability and the signed corner](05-exchangeability-and-the-signed-corner.md) —
   de Finetti, signed mixing measures, dependence, fan.
6. [The mechanism](06-the-mechanism.md) — counting identity, Steinitz
   balancing, herding, $1/n$ dependence tax.
7. [Time series and shift](07-time-series-and-shift.md) — dependence
   bounds, EnbPI, SPCI, ACI, PID, weighted conformal, drift.
8. [The worked example](08-worked-example.md) — MAPIE, crepes, baselines,
   interval score, CRPS, audit recipe.
9. [When coverage is the goal](09-when-coverage-is-the-goal.md) — ten
   application families, recipes.
10. [Objections, reviews, and the map](10-objections-reviews-and-map.md) —
    FAQ, reviews, field map, literature, references.
