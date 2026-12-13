# 10 · Objections, reviews, the map, and references

This chapter collects the site's FAQ, critical reviews, field map, literature
guide, and contribution notes. The reviews are attributed to the site. They
are critical readings and reruns, not settled verdicts on the reviewed
papers.

## FAQ, restated plainly

### What is conformal prediction best for?

Problems where coverage, containment, recall, false-alarm control, or a
bounded set-valued error is the objective. Chapter 9 gives the families.
The site's author does not claim to be the authority on every application
and invites corrections and practitioner nominations through GitHub issues
and pull requests.

### Can conformal prediction improve my uncertainty quantification?

Split conformal changes a set. It does not improve an accompanying density,
log score, or CRPS. Conformal predictive systems and calibrators return a
cumulative distribution and can improve proper scores when they estimate a
better conditional law. At a frozen score and stratification, the
information $I(R;X)$ discarded by pooling cannot be recovered by
re-levelling.

### My conformal predictive system or CQR intervals look excellent. Is that a problem?

No. CQR can produce excellent intervals because quantile regression estimates
conditional quantiles. A conformal predictive system can produce a good
distribution because it estimates a conditional law. Conformal calibration
then certifies coverage. Discrimination comes from the conditional model;
calibration and the certificate come from the conformal step.

### Can I get conditional coverage?

Exact distribution-free conditional coverage at every input in finite
samples requires trivial width. Approximate conditional coverage is
attainable with CQR, normalized scores, Mondrian groups, pivotal quantities,
optimal-transport constructions, and localized weighting. Subgroup
guarantees cost width or sample size. Measure conditional coverage by group
and regime rather than assuming it.

### Is the guarantee really distribution-free?

The counting identity is distribution-free. The probability statement needs
exchangeability or a replacement assumption. Realized coverage after one
calibration draw also varies; the Beta law for that variation needs
independent scores, not exchangeability alone. Dependence changes the fan
and can change mean coverage under time-series assumptions.

### Should options or finance use conformal intervals?

An option price depends on the tail integral of a distribution, not only on
whether outcomes fall inside a central interval. Two distributions can share
the same 90% interval and imply option prices orders of magnitude apart.
Use a risk-neutral density, for example through Breeden–Litzenberger, or a
conditional density scored by a proper rule. Conformal calibration can wrap
that model when a coverage certificate is also required.

### What happens in time series?

Stationary dependence costs a small coverage tax of order $\tau/n$ plus a
mixing term. Drift breaks fixed split conformal and calls for adaptive
methods with long-run guarantees. Sharpness still pays the rent
$I(S_0;\text{past})$ when the score ignores the recent past. Chapter 7
separates those statements.

### Is there an analogue outside statistics?

Homogenization in partial differential equations averages a fast unobserved
variable to obtain an effective equation. The corrector that solves the
cell problem also measures fluctuations around the average. Conformal
pooling similarly averages over an unobserved state and certifies the
average. It stops before using the corrector-like structure to model the
conditional law. Two processes can share marginal intervals while conditional
coverage ranges from about 57% to 100% in the site's two-worlds example.

### How do I get better forecasts?

Model the conditional distribution. Use heteroscedastic, quantile, mixture,
or flow models as the problem requires. Recalibrate against a proper score.
Then conformalize if a marginal certificate is needed. For time series, the
site points to t-GARCH, online transform ensembles such as laplace, and
Bayesian forecasting tools, with the caveats in Chapter 4.

### Is the choice really “whether” versus “where”?

It is a cartoon with a bridge. Mondrian conformal and Vovk's predictive
systems cross part of the distance by conditioning on groups or shrinking
cells. Other routes condition through scores or local weights. The burden of
proof remains: state the averaging domain and measure conditional
performance.

### Who is the author?

Peter Cotton, associated with the skaters and microprediction projects. The
site states that he is newer to conformal prediction than to time-series
forecasting and that readers should weigh advice accordingly.

## The map of the field

The site's map has four regions and a wall.

The left half spends **coverage currency**. The top relaxes assumptions:
dependence, shift, feedback, and online control. The bottom refines the
certificate: sharper laws, broader losses, group-conditional targets, and
smaller sets. None of these moves the forecast itself. Re-levelling cannot
add conditional information.

The right half spends **sharpness currency**. The top measures what marginal
calibration leaves behind, including the information gap and conditional
diagnostics. The bottom belongs to the wrapped model: conditional
distribution estimation, quantile regression, volatility models, and proper
scores.

The wall is the rank $\sigma$-algebra. Distribution-free procedures are
functions of ranks. Conditional coverage and sharpness information live in
the concomitants: the input values that accompany order statistics. Pooling
discards those concomitants by construction. Localized and group-conditional
methods spend some input information inside the wrapper and sit closest to
the wall.

Placement inside a region is alphabetical or otherwise not meaningful. The
region is the claim. Dashed markers denote open problems. Corrections and
nominations are invited.

The connections page presents the same material as a selective graph. Edge
types distinguish building on or pricing a result, two readings of one
object, dual mechanisms, and gaps where a connection does not yet exist.
The wide view is the map. Interactive node text is part of the site
experience; this reader covers the underlying topics in Chapters 3 to 7.

## Authority and expertise

The authority page argues that expertise in applying conformal prediction is
mostly expertise in knowing when modelling has finished and residuals
satisfy the assumptions, exchangeability above all. That is expertise in
conditional prediction and the domain. The certification step itself is
counting.

Claims should be checked by logic, demonstrations, and proofs rather than by
authority. Some site work is under submission. Waiting for peer review is a
valid choice, but it can create a self-imposed information gap when proofs
and runnable demonstrations are already available.

## Posts

The posts page summarizes four July–August 2026 pieces:

- **Mind the gap:** the information gap, Holloway Gambit, five readings, and
  the log-optimal adversary.
- **Negative association is not enough:** a correction showing that negative
  association does not guarantee per-level fan tightness, with
  counterexamples; the summed-over-levels result stands.
- **A century of balanced walks:** Steinitz balancing, Riemann and Lévy
  rearrangement, Tijdeman's chairman problem, Welling herding, and conformal
  residuals as ledger balancing.
- **Small-sample comfort:** Beta-law realized coverage under independence,
  its conjectured generality, the average-over-levels proof, and a
  demonstration.

Chapter 3 covers the first, Chapter 5 the second, Chapter 6 the third, and
Chapter 2 the fourth. External LinkedIn texts are linked from the site but
are not reproduced here.

## Other sites and further reading

The blogs page points to:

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

These are starting points with different stances. They should not be read as
endorsement of every claim in each source.

## Critical reviews

### Conformal correlation does not measure confusion

Perlo and co-authors use Pearson correlation between binary set-membership
indicators as a “conformal correlation matrix” and read it as class
confusion. The site's review argues that the statistic is descriptive
co-membership. It discards true labels and rankings, is driven by inclusion
rates and set size, cannot identify directional confusion, and cannot
contain superset confusion.

Eight counterexamples carry the argument. Randomized APS can produce the
same matrix for opposite confusions. Perfect and perfectly wrong classifiers
can share sets with off-diagonal correlation $-1/2$. Zero correlation can
coexist with 99% directional confusion. Perfect correlation can arise from
one-in-a-million co-occurrence. Difficulty alone can make every pair
correlate at $+0.25$ for a perfect classifier. Pooling clients with
correlations near $\pm0.64$ can give zero. Never-confused pairs still receive
entries determined by inclusion rates. Rare labels can move an entry from
$1$ to about $-1/(n-1)$ with one occurrence.

The certificate is one scalar, $P(z_Y=1)$ for the true label. It does not
certify matrix entries, client-level coverage, or semantic confusion. Ten
clients with nine at 100% coverage and one at 0% pool to 90%. Federated
non-identical clients therefore need client-level reporting.

Inclusion rates impose a floor. Never-sharing labels $i$ and $j$ have
correlation $-\sqrt{p_ip_j/((1-p_i)(1-p_j))}$. At inclusion rate 0.30, the
floor is about $-0.43$. Entries are not on a common scale across pairs.

The fair replacements depend on data available. With labels, soft confusion
$E[p_b\mid y=a]$ is directional and threshold-free. Without labels, mean
pairwise products $E[p_ip_j]$ use probabilities. With sets, report
co-membership as co-membership, together with inclusion rates and set sizes,
or use coverage confusion stratified by true label.

### Forecasting RNN intervals and the Bonferroni index

Stankevičiūtė, Alaa, and van der Schaar forecast $H$ steps with an LSTM and
calibrate per-horizon absolute residuals with a Bonferroni correction for
joint coverage. The site review separates the theorem from the experiments.

Prior objections already noted vacuous Bonferroni quantiles when
$\alpha/T\le1/(N+1)$, implementation handling of the infinite quantile, and
inefficiency relative to copula or trajectory methods. The review adds a
comparison flaw: baselines were calibrated per horizon and graded jointly,
while the conformal method was widened for joint coverage. Ten independent
90% intervals have joint coverage about 35%.

For COVID data with $m=100$ calibration sequences, horizon $H=50$, and
$\alpha=0.1$, the Bonferroni index is
$\lceil101\times0.998\rceil=101>m$. The conformal quantile is infinite.
Code that caps the level at one uses the largest calibration residual. The
reported finite width and joint coverage therefore do not carry the stated
guarantee in that cell. MIMIC and EEG indices exist, so the guarantee is
real there.

A reconstruction on UKHSA specimen-date data gives interval scores of 3437
for Bonferroni conformal, 394 for uncorrected conformal, 238 for MQ-RNN, and
312 for DP-RNN, with widths 577, 185, 107, and 72. A FRED daily comparison
against laplace at horizon 10 reports laplace better on 70% of 569 series at
$a=0.01$ and 83% at $a=0.1$, by median interval-score ratio.

What survives is the theorem when the index exists and sequences are
exchangeable across sequences. Constant width does not adapt to input.
Baseline inferiority does not follow from mismatched joint grading.

### Relational conformal prediction and the missing step

Cini and co-authors train a graph neural network on residuals from related
series and output residual quantiles. The site review argues that the method
does not conformalize those quantiles on held-out data. Its proposition
bounds coverage by one minus $\alpha$ minus a total-variation distance
between fitted and true residual laws. That is close to a definition, not a
finite-sample guarantee.

Synthetic diffusion and METR-LA lookup experiments suggest much of the gain
is predictable residual structure: sensor identity, hour, speed state, and
centre shift. A lookup table using sensor, hour, weekend, and speed bins
reaches about 85% of the distance from pooled split conformal to the
relational method on METR-LA. Sensor and hour alone reach about 74%.

Reported METR-LA interval scores include 46.4 for pooled split conformal,
29.8 for sensor-plus-hour lookup, 27.1 for a selected lookup table, 30.0
for CoRNN, and 23.8 for CoRel. Laplace variants achieve nominal coverage
with worse interval scores, 52.4 using own history and 49.9 using residuals.
Pooled split coverage varies across sensors from about 78% to 98%.

The engineering may be useful. A learned sparse graph over related series is
sensible, and training is fast. The name and guarantee do not survive
without a held-out conformal step. Demo 36 shows that adding that step costs
a few percent in interval score in a coupled-series simulation and repairs
coverage toward target.

### Adaptive logging: context mix, not endogeneity alone

Qiao and co-authors study online conformal sets when sets drive actions and
only the chosen action's outcome is observed. They attribute failure to
endogeneity: actions shifting outcome laws. Inverse-propensity weighting
corrects the online update.

The site rerun argues that context mix is the operative quantity. The gap
remains when action effects are set to zero, disappears when the logger is
context-blind, and closes with per-context-action calibration without
propensities. In reported simulations, plain ACI worst gaps are about 0.23
to 0.25, propensity-weighted ACI about 0.015 to 0.017, and per-cell ACI
about 0.009 to 0.012. With a context-blind logger, all gaps are about 0.002.

Weighted intervals can also be degenerate. Reported whole-line rounds are
58% for mean shift, 69% for variance shift, and 23% for a continuous-context
case, with played coverage well above target. Set-quality figures that omit
degenerate rounds overstate sharpness.

Weighted methods remain natural with many contexts and known propensities.
The review's point is narrower: benchmarks with few discrete contexts do not
separate endogeneity from context-mix shift, and degenerate intervals must
be reported.

### Mean set size is not certified uncertainty

Ye and co-authors use mean conformal set size at nominal 90% as an LLM
uncertainty measure, averaging LAC and APS scores. The site review argues
that mean set size is the sum of inclusion rates. The certificate controls
the true-label term. Other labels' inclusion depends on score choice, logit
scale, temperature, and overshoot beyond nominal coverage.

Identical prediction sets can have accuracy 90% for one model and 5% for
another in a constructed example. No function of set size alone separates
them. Realized coverage also differs by score: reported LAC coverage ranges
about 88.5% to 94.5%, while APS reaches 97.6% to 99.7% on several tasks.
Larger APS sets partly buy excess coverage.

Rankings by LAC and APS disagree. Kendall correlations across tasks range
about 0.58 to 0.88 in the rerun. Averaging creates a third ordering rather
than removing score dependence. Headline examples in which a more accurate
model has larger sets hold for one score only in two of four cases, for both
scores in one, and for neither in one, using released logits.

At fixed score and matched realized coverage, mean set size can order model
quality. It is not a certified, separate uncertainty axis.

### Certified uncertainty bounds relabel set size

Karimi and Samavi bound a per-input uncertainty quantity from conformal set
size. The site review argues that the bounds have width at most $2/(n+1)$
and are essentially a relabelling of set size. With $K=10$ classes,
$\delta=0.1$, and $n=1000$, a singleton set gives uncertainty about 0.109
and a full set about 0.919.

A two-group example shows the failure. Group A, 75% of cases, has conditional
coverage 100%. Group B, 25%, has conditional coverage 65%. Marginal coverage
is 91.25%. Both groups receive singleton sets and the same certified bounds,
about $[0.1080,0.1090]$. Actual uncertainty values are about 0.010 and
0.3565, outside the bounds.

Set size can be a useful ordinal heuristic. The guarantee remains one scalar
average. Group-conditional coverage requires Mondrian or related methods and
still averages within groups.

## Literature guide

The literature page filters for careful methodology, foundations, and precise
guarantees. It omits work whose main pitch is forecast improvement or
reliable uncertainty without the marginal caveat. Sections cover surveys and
books, origins, validity and limits, game theory and e-values, regression,
conditional methods, risk control, causal inference, survival analysis,
language models, and applications. It also links 48 alrw.net working papers.

Key starting points are:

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

The full bibliography is linked from the site as
`papers/marginally-useful/references.bib`. This reader does not reproduce
every bibliography entry. It covers the substantive claims and names the
papers that carry them.

## Contributions and open qualifications

The site invites pull requests and issues for demonstrations, papers,
insights, pushback, and practitioner nominations. Open issues at the time
of reading included qualifications that matter for interpretation:

- accepted and deferred cases need separate error reporting;
- the Beta realized-coverage law needs independence, not exchangeability
  alone;
- safety coverage must distinguish pointwise from whole-horizon;
- all-subgroup variable-width claims need care;
- two-worlds pooling limits need precise statement;
- time-series fan statements must distinguish stationary averages from
  next-step coverage.

An open issue is a qualification to check, not proof that the corresponding
claim is false. Counts of open pull requests and issues change and are not
stated as current here.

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

Unlinked draft, status, and submission files in the site repository are not
treated as site material. Interactive graph node text and external LinkedIn
post bodies are summarized by topic rather than reproduced.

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
