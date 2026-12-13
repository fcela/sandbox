# Conformal prediction, in plain language

Conformal prediction is a method for turning any predictive model into a
set of plausible answers with a coverage guarantee: a statement of the form
"the true answer lies in this set at least 90% of the time." The guarantee
is real, it holds in finite samples, and it needs almost no assumptions
about the data. It is also easy to misread. This reader explains what the
guarantee says, what it does not say, and how to tell whether your problem
is one where the guarantee is what you need.

The two-sentence version: conformal prediction certifies the coverage of a
set. It does not estimate a sharp conditional distribution — a precise
statement of how likely each answer is for the specific case in front of
you — and it cannot, because the method does not use the information that
such a statement would require.

## Source and credit

This reader follows the argument of Peter Cotton's site
[conformalprediction.net](https://conformalprediction.net), a collection of
demonstrations and notes on conformal prediction. The structure, the
emphasis, and several of the central observations — in particular the
"information gap" of Chapter 3 and the litmus test of Chapter 4 — are his.
The exposition here is rewritten for readers who do not yet have the
background his site assumes. Where this reader and his site differ in
detail, his site and the references at the end of Chapter 4 are the
authority. Nothing here is copied from his text.

The method itself is due to Papadopoulos, Proedrou, Vovk and Gammerman
(2002), in the tradition of Vovk, Gammerman and Shafer's *Algorithmic
Learning in a Random World* (2005).

## What you need before starting

Basic probability: what a random variable is, what a quantile of a
distribution is, and what an expectation (average) means. Every other term
is defined where it first appears. Chapter 2 includes a short Python
demonstration using only NumPy; you can run it as you read.

## Contents

1. [How split conformal prediction works](01-how-split-conformal-works.md) —
   the method, a worked example you can check by hand, and why the
   guarantee holds.
2. [Reading the guarantee](02-reading-the-guarantee.md) — marginal versus
   conditional coverage, a runnable demonstration of the difference, and
   what changes with time series and shifting data.
3. [Coverage and quality are different things](03-coverage-and-quality.md) —
   why a coverage certificate says nothing about forecast quality, the
   information gap, and the dangers of trying to close it under the
   conformal banner.
4. [When coverage is the goal](04-when-coverage-is-the-goal.md) — a litmus
   test for whether conformal prediction fits your problem, the main
   application families, and references.
