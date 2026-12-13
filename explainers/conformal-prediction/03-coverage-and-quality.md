# 3 · Coverage and quality are different things

## The certificate does not grade the model

Coverage is independent of forecast quality. A brilliant model and an
uninformative one get the same 90% certificate, the uninformative one with
a wider band, while log-likelihood assigned to what happens ranges from
excellent to dreadful. Conformal prediction
supplies the certificate. **Sharpness**, how concentrated and informative
the forecast is, comes from the model. Gneiting, Balabdaoui and Raftery
(2007): maximise sharpness subject to calibration. Conformal prediction
handles calibration in one marginal sense and does nothing for sharpness.

A demand model using holidays and weather and one predicting last year's
average both cover 90% of days after conformalizing. The first band is
narrow; the second mostly says demand varies.

## Three demonstrations of orthogonality

Validity can be trivial: a good model, a deliberately wrong constant model,
and a randomized rule returning sometimes the whole line, sometimes nothing,
can all cover about 90% of cases at very different widths.

Hold the interval fixed and vary the density beside it. Truth standard
normal, interval the correct central 90% band, reported density normal with
the wrong scale. Coverage stays 90% because the interval did not move. The
log score is best at the true scale and deteriorates without bound as the
scale becomes badly wrong in either direction. The certificate constrains
nothing about the accompanying density's log score.

Hold coverage fixed and vary the tail shape. Two distributions can share a
central 90% interval and assign very different probabilities beyond it. In
the site's option-price demonstration, a Gaussian and a narrow-core,
heavy-tailed distribution share the interval, but a far out-of-the-money
option price differs by a factor of 138 at the displayed strike. The
interval certifies one central region; it does not price the tails.

Recalibration fits a distribution or scale to improve a proper score; split
conformal picks a score quantile for a coverage statement. With the correct model family, recalibration can be sharper. For a
finite-sample certificate under exchangeability, conformal supplies it.
The two combine.

## The information gap

Cotton names the shortfall from the pooled, model-free route the
**residual-information gap** and gives it a closed form. The name is his,
not standard terminology.

Pooling treats the residual, the model's error, as unrelated to the input:
one error distribution for everyone. Usually the error depends on the
input. Hard cases have bigger errors (Chapter 2), and the input often says
much about the error's size and direction. Pooling declines to use that
dependence. A forecaster who uses it assigns higher probability, on
average, to what happens. That average advantage, in log-likelihood units,
is the **mutual information** between residual and input, $I(R; X)$.

Mutual information is the average reduction in uncertainty about one
quantity from knowing another. If residual and input are independent,
$I(R; X) = 0$ and nothing is given up. If the input nearly determines the
residual, $I(R; X)$ is large. With natural logarithms the units are nats.
One nat means the informed forecaster's average log score is better by one,
a large difference in practice.

Cotton calls accepting the loss for the certificate the "Holloway Gambit,"
after conformal prediction's birthplace. Sometimes it is worth it; Chapter 9
is about when. The mistake is accepting it unknowingly, where the input
plainly predicts the residual and quality is the objective.

## The identity and its proof in plain steps

The identity covers a **single-shape** system: base model supplying a
location or other frozen transformation, calibration one pooled residual
shape (perhaps per fixed stratum) re-levelled for every input in the
stratum, compared against an oracle knowing the true conditional law.

Let $W$ be the frozen score, $X$ the input, $\kappa(X)$ the stratum,
$G_\kappa$ the population pooled score distribution in stratum $\kappa$,
and $\hat G_\kappa$ its calibration estimate. Under the regularity
conditions in the site's paper, expected log-score regret against the
oracle is

$$
\text{regret}
= I(W;X\mid\kappa)
+ E_\kappa\,\mathrm{KL}(G_\kappa\,\|\,\hat G_\kappa).
$$

The first term is the information floor. The second is estimation error in
the pooled shape: nonnegative, and it can shrink as calibration data grow.
The first does not shrink while score and stratification stay fixed.

1. **Change variables to the score.** For an invertible score, true and
   conformal densities share a Jacobian factor, which cancels in the log
   ratio. What remains compares the true conditional score distribution
   with one pooled distribution.
2. **Insert the pooled distribution.** Split the log ratio into conditional
   to pooled, plus pooled to estimated pooled.
3. **Take expectations.** The first part averages to $I(W;X\mid\kappa)$,
   the information the input still carries about the score within strata.
   The second averages to the KL term.
4. **Observe what calibration can move.** Calibration chooses
   $\hat G_\kappa$; it does not change $W$, $X$, or $\kappa$. It can reduce
   the second term, not the first.

With one stratum and signed residual $R$, the floor is $I(R;X)$. With a
normalized residual, quantile score, or Mondrian grouping, it is the
information left after the frozen design has used the input. A better score
lowers the floor before calibration; calibration cannot lower it after.

Absolute residuals need care: folding $R$ to $|R|$ discards the sign, and
in the symmetric reading the pooled system also pays for replacing the
signed law by a symmetrized law. Quantile scores need separate treatment;
they are not invertible transformations of the outcome.

The floor is zero when the score is independent of the input within strata:
modelling was finished before the conformal step. Otherwise it is positive.
Conformal calibration appeals when one will not assume the residual law is
conditionally adequate. That unwillingness is the condition for a positive
floor.

## Five readings of the same quantity

The site gives five interpretations of $I(R;X)$. They describe one loss.

1. **False pooling.** One residual law is assumed to fit every input; the
   gap is the cost when it does not.
2. **Average log Bayes factor.** $E\log[r(R\mid X)/\bar r(R)]$, the average
   evidence of the conditional residual density over the pooled density at
   the realized residual.
3. **Conditional non-uniformity of ranks.** $U=G(R)$, the pooled
   probability integral transform, is marginally uniform. Conditionally,
   easy inputs cluster near $1/2$, hard inputs move to the tails. Average
   conditional divergence from uniform is $I(R;X)$.
4. **Information projection.** The pooled law is the closest single-shape,
   input-independent law in the relevant KL geometry; the gap is the
   distance from the conditional law to that family.
5. **Betting rent.** A bettor conditioning on $X$ grows wealth against the
   pooled forecast at rate $I(R;X)$ (next section).

Put coverage error horizontal and log-score regret vertical. Conformalizing a
fixed model moves horizontally to zero coverage error, not vertically
toward the oracle. Conditioning the residual shape on the input moves
vertically. In the site's heteroscedastic demonstration, the vertical
distance re-levelling cannot climb is the gap. Skewed residuals add a shape
penalty to a symmetric absolute-error interval.

## The parimutuel reading

A parimutuel pool splits the pot among winners in proportion to stakes on
the realized outcome. In the continuous limit, payoff is the ratio of the
bettor's density to the crowd's. If the crowd prices by the pooled law, a bettor
knowing only that law breaks even on average; a bettor knowing the
conditional law and staking accordingly grows log wealth at rate $I(R;X)$.

Marginal coverage can be fair while a side-informed entrant holds a
systematic edge. Re-levelling does not remove it; the edge is invisible
marginally.

Dependence between conformal ranks and inputs can lower-bound the wasted
score. Sequential wealth processes can test conditional miscoverage over
time, growth approaching the gap if the informed model is correct.

## Two worlds that pooling cannot distinguish

- **World A:** each error is Student $t$, three degrees of freedom. Large
  errors are bad luck. One interval width is correct.
- **World B:** each period has its own volatility; given it, the error is
  Gaussian. Large errors fall in high-volatility periods. Known or
  predictable volatility means narrow intervals in calm periods, wide in
  turbulent ones.

Student $t$ is a Gaussian scale mixture, so both worlds share a marginal
error distribution. Split conformal sees the same pooled residuals, picks
the same band, certifies the same 90% marginal coverage. World A:
conditional coverage near 90%. World B: the site reports about 57% to 100%
across volatility levels, with about 0.17 nats per observation discarded.

If volatility is unobserved and unpredictable, the pooled $t$ law is the
right forecast from the available information. If it is observed or
predictable, pooling discards usable information. The certificate does not
say which holds.

## Homogenization: averaging without the corrector

Homogenization theory handles a fast and a slow variable: average the fast
variable over its stationary law, ask when that is legitimate, compute a
corrector for what averaging removed, and bound the error by the time-scale
separation.

Pooling does the first step — errors averaged over states, regimes, or
volatility levels — and split conformal certifies the average, which
homogenization would treat as a leading term to correct. The certificate is
not thereby wrong; it does not examine whether the pooled law fits the
state now visible.

Under Markov dependence, the site's Poisson-equation note sharpens this.
One corrector describes both the gap between current-state and
invariant-law coverage and the long-run variance of dependent calibration.
In a GARCH example at equity-like persistence, marginal coverage holds
while conditional coverage across volatility deciles runs 98% to 74%
(site-reported). The corrector is modelling work; the rank count does not
supply it.

## "Model-free" is itself a strong assumption

"Model-free" is not "assumption-free." One error distribution for all
inputs asserts the residual looks the same whatever the input. In Chapter
2's demo that is false by a factor of ten: 100% coverage on easy cases, 79%
on hard ones. Pooling buys the average-coverage guarantee; the information
gap is the cost.

## Closing the gap means modelling, with two dangers

Recovering the information means modelling the conditional distribution:
conditional quantiles, residual distribution as a function of input, or a
full conditional law. What then does the conformal step add? Chapter 8
reports the site's MAPIE and crepes experiment. Adaptive conformal methods
helped through the conditional model they wrapped. Raw quantile regression
tied conformalized quantile regression on conditional coverage and proper
scores; the conformal layer added the marginal certificate.

**Avoiding smoothness.** Methods preserving exact distribution-free
guarantees often avoid smoothness assumptions, that nearby inputs behave
similarly, because the guarantee forbids using smoothness. Most predictive
power in real problems sits in smoothness. Eschewing it for the certificate
can produce a worse model than the plain conditional approach.

**Stopping at the conformal step.** The output is habitually treated as
final, though mechanically it is a transform of the model's output, a
recalibration. Modelling can continue past it (Chapter 4).

## A related scoring warning: point clouds

Some systems submit samples, not a density. Smoothing samples into a
density and evaluating it at the outcome is not automatically a proper
scoring rule; it can reward a deconvolved, over-sharpened belief. The
site's point-cloud note repairs this by adding outcome noise from the
smoothing kernel. Composing a proper score with a fixed Markov kernel
preserves propriety under stated conditions. A ladder of smoothing scales
can decompose log-score regret by scale.

## Where this leaves a practitioner

If the objective is forecast quality — sharp conditional distributions,
good log scores, decisions depending on where the truth lands — model the
conditional distribution and treat conformal calibration as an optional
final adjustment buying a marginal coverage statement. If the objective is
the coverage statement itself, see Chapter 9.
