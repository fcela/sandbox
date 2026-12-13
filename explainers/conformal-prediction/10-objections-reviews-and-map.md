# 10 · Objections, reviews, the map, and references

Reviews are Cotton's critical readings and reruns, not settled verdicts.

## FAQ

### What is conformal prediction best for?

Coverage, containment, recall, false-alarm control, bounded set-valued error
(Chapter 9). Cotton invites corrections and practitioner nominations via GitHub.

### Can conformal prediction improve my uncertainty quantification?

Split conformal changes a set, not an accompanying density, log score, or
CRPS. Conformal predictive systems and calibrators return a distribution and
can improve proper scores by estimating a better conditional law. At a frozen
score and stratification, pooling discards $I(R;X)$; re-levelling cannot
recover it.

### My conformal predictive system or CQR intervals look excellent. Is that a problem?

No. Quantile regression estimates conditional quantiles; a predictive system
estimates a conditional law. Calibration certifies coverage. Discrimination: conditional model. Certificate: conformal step.

### Can I get conditional coverage?

Exact distribution-free conditional coverage at every input, finite samples:
trivial width only. Approximate: CQR, normalized scores, Mondrian groups,
pivotal quantities, optimal-transport constructions, localized weighting.
Subgroup guarantees cost width or sample size. Measure coverage by group and
regime; do not assume it.

### Is the guarantee really distribution-free?

The counting identity is. The probability statement needs exchangeability or
a replacement assumption. Realized coverage varies by calibration draw; its
Beta law needs independent scores, not exchangeability alone. Dependence
changes the fan and can change mean coverage in time series.

### Should options or finance use conformal intervals?

Option prices depend on a distribution's tail integral, not on outcomes
falling inside a central interval; distributions sharing a 90% interval can
imply prices orders of magnitude apart. Use a risk-neutral density
(Breeden–Litzenberger) or a conditional density under a proper score, wrapped
conformal only if a coverage certificate is also required.

### What happens in time series?

Stationary dependence: coverage tax of order $\tau/n$ plus a mixing term.
Drift breaks fixed split conformal; adaptive methods give long-run guarantees.
A score ignoring the recent past pays $I(S_0;\text{past})$ in sharpness
(Chapter 7).

### Is there an analogue outside statistics?

Homogenization: averaging a fast unobserved variable gives an effective
equation; the corrector solving the cell problem measures fluctuations around
the average. Conformal pooling averages over an unobserved state and
certifies the average, without using corrector-like structure to model the
conditional law. Identical marginal intervals can hide conditional coverage
from about 57% to 100% (two-worlds example).

### How do I get better forecasts?

Model the conditional distribution — heteroscedastic, quantile, mixture, or
flow models, recalibrated under a proper score — then conformalize if a
marginal certificate is needed. Time series: t-GARCH, online transform
ensembles such as laplace, Bayesian forecasting tools (Chapter 4 caveats).

### Is the choice really “whether” versus “where”?

A simplification with intermediate options: Mondrian conformal and Vovk's
predictive systems condition on groups or shrinking cells; scores and local
weights condition other ways. State the averaging domain; measure conditional
performance.

### Who is the author?

Peter Cotton (skaters, microprediction). Newer to conformal prediction than
to time-series forecasting, by his own account; weigh advice accordingly.

## The map of the field

Four regions, one wall. Left half, **coverage currency**: top relaxes
assumptions (dependence, shift, feedback, online control); bottom refines the
certificate (sharper laws, broader losses, group-conditional targets, smaller
sets). Neither moves the forecast; re-levelling adds no conditional
information. Right half, **sharpness currency**: top measures what marginal
calibration leaves behind (information gap, conditional diagnostics); bottom
is the wrapped model — conditional distribution estimation, quantile
regression, volatility models, proper scores.

The wall is the rank $\sigma$-algebra: distribution-free procedures are
functions of ranks. Conditional coverage and sharpness live in the
concomitants, the inputs accompanying order statistics, which pooling
discards. Localized and group-conditional methods spend some input information
inside the wrapper, closest to the wall.

Placement within a region is alphabetical or meaningless; the region is the
claim. Dashed: open problems. Corrections invited. The connections page is
the same material as a selective graph (edges: building on or pricing, two
readings of one object, dual mechanisms, missing connections); Chapters 3 to
7 cover its node topics.

## Authority and expertise

Applying conformal prediction well is mostly knowing when modelling has
finished and residuals meet the assumptions, exchangeability above all:
conditional-prediction and domain expertise. Certification is counting. Check claims by logic, demonstrations, proofs. Some site work is under
submission; waiting for peer review wastes available proofs and runnable
demonstrations.

## Posts

Four July–August 2026 pieces:

- **Mind the gap:** information gap, Holloway Gambit, five readings,
  log-optimal adversary (Chapter 3).
- **Negative association is not enough:** no per-level fan tightness from
  negative association, counterexamples given; summed-over-levels result
  stands (Chapter 5).
- **A century of balanced walks:** Steinitz balancing, Riemann and Lévy
  rearrangement, Tijdeman's chairman problem, Welling herding, residuals as
  ledger balancing (Chapter 6).
- **Small-sample comfort:** Beta-law realized coverage under independence,
  conjectured generality, average-over-levels proof, demonstration (Chapter 2).

LinkedIn texts are linked, not reproduced.

## Other sites and further reading

- Ben Recht's *arg min* skepticism on conformal prediction;
- Christoph Molnar's *Mindful Modeler* and *Introduction to Conformal
  Prediction with Python*;
- Angelopoulos and Bates's gentle introduction;
- Thierry Moudiki's practical posts and code;
- Jessica Hullman's writing on medical decisions;
- Larry Wasserman's *Normal Deviate* on assumption-free inference;
- Cosma Shalizi's annotated notebooks;
- Daniel Bethell's tutorial through cross-conformal and CQR;
- tidymodels conformal regression for R;
- Cyrus Samii's tutorial following Lei and co-authors;
- Valeriy Manokhin's Awesome Conformal Prediction list;
- Vovk working papers at alrw.net.

Different stances; listing is not endorsement.

## Critical reviews

### Conformal correlation does not measure confusion

Perlo and co-authors read Pearson correlation between binary set-membership
indicators, a “conformal correlation matrix”, as class confusion. It is
descriptive co-membership: true labels and rankings discarded, driven by
inclusion rates and set size, no directional confusion, no superset
confusion.

Eight counterexamples: randomized APS, same matrix for opposite confusions;
perfect and perfectly wrong classifiers sharing sets, off-diagonal correlation
$-1/2$; zero correlation with 99% directional confusion; perfect correlation
from one-in-a-million co-occurrence; difficulty alone giving every pair
$+0.25$ for a perfect classifier; clients near $\pm0.64$ pooling to zero;
never-confused pairs with entries set by inclusion rates; a rare label moving
an entry from $1$ to about $-1/(n-1)$ in one occurrence.

The certificate is one scalar, $P(z_Y=1)$: no matrix entries, client-level
coverage, or semantic confusion. Nine clients at 100% and one at 0% pool to
90%; federated non-identical clients need client-level reporting.
Never-sharing labels $i,j$ have correlation
$-\sqrt{p_ip_j/((1-p_i)(1-p_j))}$, about $-0.43$ at inclusion rate 0.30, so
entries share no common scale. Replacements: soft confusion
$E[p_b\mid y=a]$ with labels; $E[p_ip_j]$ without; co-membership reported as
co-membership with inclusion rates and set sizes, or coverage confusion by
true label.

### Forecasting RNN intervals and the Bonferroni index

Stankevičiūtė, Alaa, and van der Schaar: LSTM, $H$-step forecasts, per-horizon
absolute residuals, Bonferroni correction for joint coverage. Known problems:
vacuous quantiles when $\alpha/T\le1/(N+1)$, infinite-quantile handling,
inefficiency against copula or trajectory methods. Cotton adds mismatched
grading — baselines calibrated per horizon, graded jointly; conformal widened
for joint coverage. Ten independent 90% intervals cover jointly about 35%.

COVID cell, $m=100$ calibration sequences, $H=50$, $\alpha=0.1$: Bonferroni
index $\lceil101\times0.998\rceil=101>m$, quantile infinite. Capping the level
at one substitutes the largest calibration residual; reported width and joint
coverage carry no stated guarantee there. MIMIC and EEG indices exist, and
the guarantee holds there.

UKHSA specimen-date reconstruction, interval scores: Bonferroni conformal
3437, uncorrected conformal 394, MQ-RNN 238, DP-RNN 312; widths 577, 185, 107,
72. FRED daily, horizon 10: laplace better on 70% of 569 series at $a=0.01$,
83% at $a=0.1$, median interval-score ratio. The theorem survives where the
index exists and sequences are exchangeable. Constant width ignores input.
Baseline inferiority does not follow from mismatched grading.

### Relational conformal prediction and the missing step

Cini and co-authors train a graph neural network on related-series residuals
and output residual quantiles, never conformalized on held-out data. Their
bound — coverage at least one minus $\alpha$ minus a total-variation distance
between fitted and true residual laws — is near a definition, not a
finite-sample guarantee.

Much of the gain is predictable residual structure (sensor, hour, speed
state, centre shift) in synthetic diffusion and METR-LA lookup experiments. A
sensor/hour/weekend/speed-bin lookup reaches about 85% of the distance from
pooled split conformal to the relational method on METR-LA; sensor and hour
alone about 74%. METR-LA interval scores: pooled split 46.4, sensor-plus-hour
lookup 29.8, selected lookup 27.1, CoRNN 30.0, CoRel 23.8. Laplace variants
hit nominal coverage at 52.4 (own history) and 49.9 (residuals). Pooled split
coverage runs about 78% to 98% across sensors.

The sparse graph is sensible, training fast. Name and guarantee fail without
a held-out conformal step; Demo 36 adds it for a few percent of interval score
in a coupled-series simulation, coverage repaired toward target.

### Adaptive logging: context mix, not endogeneity alone

Qiao and co-authors: online sets drive actions, only the chosen action's
outcome observed, failure attributed to endogeneity (actions shifting outcome
laws), corrected by inverse-propensity weighting. Cotton's rerun: context mix
is operative. The gap persists with action effects zero, vanishes under a
context-blind logger, closes under per-context-action calibration without
propensities. Worst gaps: plain ACI about 0.23–0.25, propensity-weighted
0.015–0.017, per-cell 0.009–0.012, context-blind about 0.002 throughout.

Weighted intervals are often degenerate: whole-line rounds 58% (mean shift),
69% (variance shift), 23% (continuous context), coverage well above target.
Omitting those rounds overstates sharpness. Weighting remains natural with
many contexts and known propensities; few-context benchmarks cannot separate
endogeneity from context-mix shift. Report degenerate intervals.

### Mean set size is not certified uncertainty

Ye and co-authors average LAC and APS mean set size at nominal 90% as an LLM
uncertainty measure. Mean set size sums inclusion rates; the certificate
controls only the true-label term. Other inclusions depend on score, logit
scale, temperature, overshoot. Identical sets, accuracy 90% in one model and
5% in another: set size cannot separate them. Realized coverage: LAC about
88.5–94.5%, APS 97.6–99.7% on several tasks; larger APS sets partly buy excess
coverage.

LAC and APS rankings disagree (Kendall about 0.58–0.88 across tasks, rerun);
averaging makes a third ordering. More-accurate-model-larger-sets holds for
one score in two of four headline cases, both in one, neither in one
(released logits). Fixed score, matched realized coverage: set size can order
quality. Not a certified uncertainty axis.

### Certified uncertainty bounds relabel set size

Karimi and Samavi bound per-input uncertainty from set size; bound width at
most $2/(n+1)$. $K=10$, $\delta=0.1$, $n=1000$: singleton about 0.109, full
set about 0.919. Counterexample: group A (75%, conditional coverage 100%) and
B (25%, 65%), marginal 91.25%, both singleton sets with bounds about
$[0.1080,0.1090]$; actual values about 0.010 and 0.3565, outside. Set size is
an ordinal heuristic at best. One scalar average is the guarantee;
group-conditional coverage needs Mondrian-type methods and still averages
within groups.

## Literature guide

Filtered for methodology, foundations, precise guarantees; forecast-
improvement pitches without the marginal caveat are omitted. Sections: surveys and books, origins, validity and limits,
game theory and e-values, regression, conditional methods, risk control,
causal inference, survival analysis, language models, applications. 48
alrw.net working papers linked.

Key starting points:

- Angelopoulos and Bates, “Conformal prediction: a gentle introduction.”
- Shafer and Vovk's tutorial on conformal prediction.
- Vovk, Gammerman, and Shafer, *Algorithmic Learning in a Random World*.
- Angelopoulos, Barber, and Bates on theoretical foundations.
- Lei and Wasserman on distribution-free prediction bands.
- Foygel Barber and co-authors on limits of conditional predictive
  inference.
- Romano, Patterson, and Candès on conformalized quantile regression.
- Barber, Candès, Ramdas, and Tibshirani on jackknife+ and predictive
  inference under covariate shift.
- Angelopoulos and co-authors on conformal risk control and Learn-then-Test.

Full bibliography at `papers/marginally-useful/references.bib`, linked from
the site.

## Contributions and open qualifications

Pull requests and issues invited. Open issues when read:

- separate error reporting for accepted and deferred cases;
- Beta realized-coverage law needs independence, not exchangeability alone;
- safety coverage: pointwise versus whole-horizon;
- care with all-subgroup variable-width claims;
- precise two-worlds pooling limits;
- time-series fan statements: stationary averages versus next-step coverage.

Open issues are qualifications to check, not refutations; counts change.

## Site-coverage checklist

| Site material | Covered in |
|---|---|
| Homepage sections 1–3: split conformal, guarantee, coverage versus quality | Chapters 1–3 |
| Homepage sections 4–6: information gap, pooled residuals, closing the gap | Chapters 3–4 |
| Homepage section 7: transform grammar | Chapter 4 |
| Homepage section 8: exchangeability and signed corner | Chapter 5 |
| Homepage section 9: mechanism and balanced placements | Chapter 6 |
| Homepage section 10: time series and shift | Chapter 7 |
| Homepage section 11: worked example | Chapter 8 |
| Homepage sections 12–18: applications | Chapter 9 |
| Homepage section 19: contributions | This chapter |
| FAQ | This chapter |
| Applications page, ten families | Chapter 9 |
| Recipes and audit pattern | Chapters 8–9 |
| Worked example and benchmark tables | Chapter 8 |
| Marginally Useful and coverage-score plane | Chapter 3 |
| Early stopping and transform grammar | Chapter 4 |
| Alternatives, CSP, universal predictive systems | Chapter 4 |
| Signed de Finetti, Thurstone contest, conformal fan | Chapters 2 and 5 |
| Steinitz, herding, Riemann, dependence tax | Chapters 6–7 |
| Coverage games and conditional coverage | Chapter 7 |
| Homogenization and two worlds | Chapters 3 and 10 |
| Map and connections | This chapter |
| Authority page | This chapter |
| Posts and blogs pages | This chapter |
| Reviews: correlation, RNN, relational, adaptive logging, set size, certified uncertainty | This chapter |
| Demonstrations 1–36 | Chapters 1–10, by topic |
| Literature page and key references | This chapter and references below |
| Redirect stubs for notes, theory, patterns, herding, exchangeability time series | Their target topics above |

Unlinked draft, status, and submission files are not site material.
Interactive graph node text and LinkedIn post bodies are summarized by topic.

## References

- Angelopoulos, A. N. & Bates, S. (2023). Conformal prediction: a gentle
  introduction. *Foundations and Trends in Machine Learning* 16(4).
- Angelopoulos, A. N., Bates, S., Fisch, A., Lei, L. & Schuster, T. (2024).
  Conformal risk control. *ICLR*.
- Barber, R. F. & Pananjady, A. (2026). Conformal prediction under
  stationarity and mixing. Site-linked preprint.
- Chernozhukov, V., Wüthrich, K. & Zhu, Y. (2018). Exact and robust
  conformal inference methods for predictive machine learning models with
  dependent data.
- Cotton, P. [conformalprediction.net](https://conformalprediction.net) —
  homepage, FAQ, applications, recipes, worked example, notes, papers,
  demonstrations, reviews, map, and literature guide.
- Foygel Barber, R., Candès, E. J., Ramdas, A. & Tibshirani, R. J. (2021).
  The limits of distribution-free conditional predictive inference.
  *Information and Inference* 10(2).
- Gibbs, I. & Candès, E. J. (2021). Adaptive conformal inference under
  distribution shift. *NeurIPS*.
- Gneiting, T., Balabdaoui, F. & Raftery, A. E. (2007). Probabilistic
  forecasts, calibration and sharpness. *JRSS-B* 69(2).
- Kerns, G. J. & Székely, G. J. (2006). De Finetti's theorem for abstract
  finite exchangeable sequences. *Journal of Theoretical Probability* 19.
- Lei, J. & Wasserman, L. (2014). Distribution-free prediction bands for
  non-parametric regression. *JRSS-B* 76(1):71–96.
- Papadopoulos, H., Proedrou, V., Vovk, V. & Gammerman, A. (2002). Inductive
  confidence machines for regression. *ECML*.
- Romano, Y., Patterson, E. & Candès, E. J. (2019). Conformalized quantile
  regression. *NeurIPS*.
- Tibshirani, R. J., Foygel Barber, R., Candès, E. J. & Ramdas, A. (2019).
  Conformal prediction under covariate shift. *NeurIPS*.
- Vovk, V., Gammerman, A. & Shafer, G. (2005). *Algorithmic Learning in a
  Random World.* Springer.
- Xu, C. & Xie, Y. (2021). Conformal prediction interval for dynamic
  time-series. *ICML*; and SPCI (2023).
