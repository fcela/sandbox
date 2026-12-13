# 3 · Coverage and quality are different things

A common hope is that conformalizing a model makes its uncertainty
estimates better. This chapter explains why that hope is misplaced, what
exactly is given up when you take the coverage certificate, and the two
dangers that follow from trying to win it back inside the conformal
framework.

## The certificate does not grade the model

Coverage is independent of forecast quality. A brilliant model and an
uninformative one receive the same 90% certificate; the uninformative
model simply gets a wider band. You can hold coverage fixed at exactly 90%
while the quality of the underlying probabilistic forecast — measured by,
say, the log-likelihood it assigns to what actually happens — ranges from
excellent to dreadful. Conformal prediction supplies the certificate. The
**sharpness** of the forecast, how concentrated and informative it is,
comes from the model. The classical statement of this division is Gneiting,
Balabdaoui and Raftery (2007): the goal of probabilistic forecasting is to
maximise sharpness subject to calibration. Conformal prediction handles
the calibration constraint in one specific, marginal sense. It does
nothing for sharpness.

A concrete way to see it: conformalize two demand models, one that knows
about holidays and weather and one that predicts last year's average. Both
bands cover 90% of days. The first band is narrow and useful for planning.
The second is wide and mostly tells you that demand varies. The
certificates are identical. Everything you care about differs.

## Three demonstrations of orthogonality

The site separates coverage from quality in several ways. Each makes the
same point with a different quantity held fixed.

First, validity can be trivial. A good model, a deliberately wrong constant
model, and a randomized rule that sometimes returns the whole line and
sometimes returns nothing can all cover about 90% of cases. Their bands have
very different widths and uses. Coverage alone does not distinguish them.

Second, hold the interval fixed and vary the density reported beside it.
Suppose the truth is standard normal and the interval is the correct central
90% band. Report a normal density with the wrong scale. Coverage remains
90%, because the interval did not move. The log score is best at the true
scale and deteriorates without bound as the reported scale becomes badly
wrong in either direction. A coverage certificate therefore places no
constraint on the log score of an accompanying density.

Third, hold coverage fixed and vary the tail shape. Two predictive
distributions can share the same central 90% interval while assigning very
different probabilities beyond it. In the site's option-price demonstration,
a Gaussian and a narrow-core, heavy-tailed distribution share the interval,
but a far out-of-the-money option price differs by a factor of 138 at the
displayed strike. The interval certifies one central region. It does not
price the tails.

Conformal prediction and recalibration also differ. Recalibration fits a
distribution or scale to improve a proper score. Split conformal chooses a
score quantile to satisfy a coverage statement. If the model family is
correct, recalibration can produce the sharper predictive distribution. If
the required output is a finite-sample coverage certificate under
exchangeability, conformal supplies that statement. They answer different
questions and can be combined.

## The information gap

How much quality is surrendered by taking the pooled, model-free route?
Cotton's site gives the shortfall a name — the **residual-information
gap** — and a closed form. The name is his; it is not yet standard
terminology. The idea can be stated without information theory, then named
precisely.

The pooled method treats the residual — the model's error — as if it were
unrelated to the input. One distribution of errors for everyone. But in
most real problems the error does depend on the input: hard cases have
bigger errors, as Chapter 2 showed, and often the input tells you a great
deal about how big, and even in which direction, the error is likely to
be. Every bit of that dependence is information the pooled method declines
to use. A forecaster who uses it will, on average, assign higher
probability to what actually happens. The size of that average advantage,
measured in the natural units of log-likelihood, is exactly the
**mutual information** between the residual and the input, written
$I(R; X)$.

Mutual information, in one paragraph: it measures how much knowing one
quantity reduces your uncertainty about another, averaged over both. If
the residual is independent of the input, $I(R; X) = 0$ and nothing is
given up. If the input nearly determines the residual, $I(R; X)$ is large
and the pooled method leaves a great deal on the table. The units are nats
when logarithms are natural; a gap of one nat means the informed
forecaster's average log score is better by one, which is a large
difference in practice.

Cotton calls accepting this loss in exchange for the certificate the
"Holloway Gambit," after conformal prediction's birthplace. The name is
his; the trade is real regardless of the name. Sometimes the trade is
worth it — Chapter 9 is about when. The mistake is making it unknowingly,
in a problem where the input plainly predicts the residual and forecast
quality is the objective.

## The identity and its proof in plain steps

The identity applies to a **single-shape** predictive system. A base model
supplies a location or other frozen transformation. Calibration supplies one
pooled residual shape, perhaps within each of several fixed strata, and the
same shape is re-levelled for every input in a stratum. The comparison is
with an oracle that knows the true conditional distribution.

Let $W$ be the frozen score, $X$ the input, and $\kappa(X)$ the stratum.
Let $G_\kappa$ be the population pooled score distribution in stratum
$\kappa$, and let $\hat G_\kappa$ be the distribution estimated from
calibration. Under the regularity conditions in the site's paper, expected
log-score regret against the conditional oracle decomposes as

$$
\text{regret}
= I(W;X\mid\kappa)
+ E_\kappa\,\mathrm{KL}(G_\kappa\,\|\,\hat G_\kappa).
$$

The first term is the information floor. The second term is estimation
error in the pooled shape. It is nonnegative and can shrink as calibration
data accumulate. The first term does not shrink with more calibration data
when the score and stratification stay fixed.

The proof has four steps.

1. **Change variables to the score.** For an invertible score, both the true
   density and the conformal density contain the same Jacobian factor. It
   cancels in their log ratio. The problem becomes a comparison between the
   true conditional score distribution and one pooled score distribution.
2. **Insert the pooled distribution.** Write the log ratio as the log ratio
   of conditional to pooled, plus the log ratio of pooled to estimated
   pooled.
3. **Take expectations.** The first part averages to
   $I(W;X\mid\kappa)$, the information the input still carries about the
   score inside each stratum. The second part averages to the KL estimation
   term.
4. **Observe what calibration can move.** Calibration chooses
   $\hat G_\kappa$. It does not change $W$, $X$, or $\kappa$. It can reduce
   the second term, but not the first.

For one stratum and a signed residual $R$, the floor is $I(R;X)$. For a
normalized residual, a quantile score, or a Mondrian grouping, the floor is
the information remaining after that frozen design has used the input. A
better score can lower the floor before calibration. Calibration cannot
lower it afterward.

The absolute residual needs care because folding $R$ to $|R|$ discards its
sign. In the symmetric reading, the pooled absolute-residual system also
pays for replacing the signed residual law by a symmetrized law. Quantile
scores likewise need a separate treatment because they are not invertible
transformations of the outcome. The accounting principle remains: frozen
design determines what information is available; calibration estimates the
pooled law of what remains.

The floor is zero exactly when the score is independent of the input within
each stratum. That is the case in which the modelling was already finished
before the conformal step. If the residual still depends on the input, the
floor is positive. This creates the central tension. Conformal calibration
is attractive when one does not want to assume that the residual law is
conditionally adequate. That unwillingness is also the condition under
which the information floor is positive.

## Five readings of the same quantity

The site gives several interpretations of $I(R;X)$. They are not separate
losses. They are five ways to see one loss.

1. **False pooling.** The method assumes one residual law fits every input.
   The gap is the cost when that assumption is false.
2. **Average log Bayes factor.** It is
   $E\log[r(R\mid X)/\bar r(R)]$, the average evidence the conditional
   residual density gives over the pooled density at the realized residual.
3. **Conditional non-uniformity of ranks.** Let $U=G(R)$ be the pooled
   probability integral transform. Marginally, $U$ is uniform. Conditionally,
   easy inputs cluster near $1/2$ and hard inputs move toward the tails. The
   average conditional divergence from uniform is $I(R;X)$.
4. **Information projection.** The pooled law is the closest single-shape,
   input-independent law in the relevant KL geometry. The gap is the
   distance from the conditional law to that restricted family.
5. **Betting rent.** A bettor who conditions on $X$ can grow wealth against
   the pooled forecast at rate $I(R;X)$. The next section develops this
   reading.

The coverage-score plane draws the result. Put coverage error on the
horizontal axis and log-score regret on the vertical axis. Conformalizing a
fixed model moves horizontally toward zero coverage error. It does not move
vertically toward the oracle score. Conditioning the residual shape on the
input moves vertically. In the site's heteroscedastic demonstration, the
vertical distance that re-levelling cannot climb is the information gap.
With skewed residuals, a symmetric absolute-error interval pays an
additional shape penalty.

## The parimutuel reading

A parimutuel pool splits the pot among winners in proportion to their stakes
on the realized outcome. In the continuous limit, a bettor's payoff is the
ratio of the bettor's density to the crowd's density. If the crowd prices
the residual with the pooled law, a bettor who knows only that pooled law
breaks even on average. A bettor who knows the conditional law and stakes
accordingly grows log wealth at rate $I(R;X)$.

This is not a claim that every conformal user is literally being bet
against. It is an accounting device. Marginal coverage can be fair at the
margin while a side-informed entrant has a systematic edge. Re-levelling the
pooled forecast does not remove the edge, because the edge is invisible in
the marginal distribution.

The same idea gives diagnostics. Dependence measures between conformal
ranks and inputs can lower-bound the wasted score. Sequential wealth
processes can test conditional miscoverage over time, with growth rate
approaching the information gap when the informed bettor's model is correct.

## Two worlds that pooling cannot distinguish

Consider two error processes.

- **World A:** every period's error comes from the same Student $t$
  distribution with three degrees of freedom. Large errors are bad luck.
  One interval width is correct.
- **World B:** each period has its own volatility. Given that volatility,
  the error is Gaussian. Large errors occur in high-volatility periods. If
  volatility is known or predictable, the correct interval is narrow in calm
  periods and wide in turbulent periods.

A Student $t$ distribution is exactly a Gaussian scale mixture, so the two
worlds have the same marginal error distribution. Split conformal sees the
same pooled residuals, chooses the same band, and certifies the same 90%
marginal coverage. In World A, conditional coverage stays near 90%. In
World B, the site reports conditional coverage from about 57% to 100%
across volatility levels. The discarded information is about 0.17 nats per
observation in that example.

The qualification matters. If volatility is genuinely unobserved and
unpredictable, the pooled $t$ law is the right forecast from the available
information. If volatility is observed or predictable, pooling discards
usable information. The certificate does not state which situation holds.

## Homogenization: averaging without the corrector

Homogenization theory studies systems with a fast variable and a slow
variable. A standard first step averages the fast variable over its
stationary law. The next steps ask when that average is legitimate, compute
a corrector for what averaging removed, and bound the error using the
separation between time scales.

Residual pooling performs the same first step. It averages errors over
states, regimes, or volatility levels. Split conformal then attaches a
coverage certificate to the average. Homogenization treats the average as a
leading term to correct. The analogy does not make the certificate wrong.
It identifies what the certificate does not examine: whether the pooled law
is conditionally adequate for the state now visible.

Under Markov dependence, the site's Poisson-equation note makes the analogy
more precise. One corrector describes both the gap between current-state
coverage and invariant-law coverage and the long-run variance of dependent
calibration. In a GARCH example at equity-like persistence, marginal
coverage holds while conditional coverage across volatility deciles runs
from 98% to 74%, as reported on the site. The corrector is modelling work.
It is not supplied by the rank count.

## "Model-free" is itself a strong assumption

It is tempting to hear "model-free" as "assumption-free." For the pooled
residual distribution, the opposite is true. Using one empirical error
distribution for all inputs is a strong prior commitment: it asserts that
the residual looks the same whatever the input. In the demo of Chapter 2
that assertion is false by a factor of ten, and the cost shows up as 100%
coverage on easy cases and 79% on hard ones. The pooled weight is what
buys the average-coverage guarantee. The cost is the information gap. Both
sides of that sentence should be kept in view at once.

## Closing the gap means modelling, with two dangers

The way to recover the surrendered information is to model: predict
quantiles conditional on the input, model the residual distribution as a
function of the input, estimate a full conditional distribution. Once you
accept that, a fair question is what the conformal step adds. Chapter 8
reports the site's controlled experiment with MAPIE and crepes. Adaptive
conformal methods helped, but the help came from the conditional model they
wrapped. Raw quantile regression tied conformalized quantile regression on
conditional coverage and proper scores, with the conformal layer adding the
marginal certificate.

Two dangers attend doing the modelling under the conformal banner.

**Fighting with one hand tied.** Methods designed to preserve exact
distribution-free guarantees often avoid smoothness assumptions — the
assumptions that nearby inputs behave similarly — because smoothness is
exactly what the guarantee forbids itself from using. But smoothness is
also where most of the predictive power in real problems lives. A method
that eschews it to protect the certificate can end up a worse model than
the plain conditional approach it was meant to improve.

**Stopping at the conformal step.** The community's habit is to treat the
conformal output as final. But a conformal band is, mechanically, a transform
of the model's output — a recalibration. Nothing prevents continuing to
model past it. Chapter 4 develops that point.

## A related scoring warning: point clouds

Some forecasting systems submit samples rather than a density. Smoothing
those samples into a density and evaluating the density at the outcome is
not automatically a proper scoring rule. It can reward submitting a
deconvolved, over-sharpened belief. The site's point-cloud note repairs the
procedure by adding outcome noise from the same kernel used for smoothing.
More generally, composing a proper score with a fixed Markov kernel
preserves propriety under stated conditions. A ladder of smoothing scales
can decompose log-score regret by scale. The lesson matches the conformal
one: the scoring mechanism determines what information is rewarded, and a
certificate or score should not be read as measuring something it does not
contain.

## Where this leaves a practitioner

If your objective is forecast quality — sharp conditional distributions,
good log scores, decisions that depend on where the truth lands — then
model the conditional distribution as well as you can, and treat conformal
calibration as an optional final adjustment that buys a marginal coverage
statement. If your objective is the coverage statement itself, Chapter 9 is
for you.
