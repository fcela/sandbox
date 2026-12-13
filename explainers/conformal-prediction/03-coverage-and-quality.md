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
worth it — Chapter 4 is about when. The mistake is making it unknowingly,
in a problem where the input plainly predicts the residual and forecast
quality is the objective.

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
accept that, a fair question is what the conformal step adds. Cotton's
site reports a controlled experiment, using the MAPIE and crepes libraries
on synthetic data with a known answer, that isolates the point: adaptive
conformal methods did help, but the help came from the conditional model
they wrapped; raw quantile regression with no conformal step tied
conformalized quantile regression on conditional coverage and proper
scores, with the conformal layer adding the marginal certificate on top.
That is the honest division of labour: modelling for quality, conformal
for the certificate.

Two dangers attend doing the modelling under the conformal banner.

**Fighting with one hand tied.** Methods designed to preserve exact
distribution-free guarantees often avoid smoothness assumptions — the
assumptions that nearby inputs behave similarly — because smoothness is
exactly what the guarantee forbids itself from using. But smoothness is
also where most of the predictive power in real problems lives. A method
that eschews it to protect the certificate can end up a worse model than
the plain conditional approach it was meant to improve.

**Stopping at the conformal step.** The community's habit is to treat the
conformal output as final. But a conformal band is, mechanically, a
transform of the model's output — a recalibration. Nothing prevents
continuing to model past it: sharpening the conditional distribution,
combining it with other information, optimising the actual decision loss.
Treating the certificate as the end of the work is a self-imposed
constraint, and it is the one most likely to cost forecast quality in
practice. Cotton's note "Conformal Prediction is Early Stopping" makes
this argument in full.

## Where this leaves a practitioner

If your objective is forecast quality — sharp conditional distributions,
good log scores, decisions that depend on where the truth lands — then
model the conditional distribution as well as you can, and treat conformal
calibration as an optional final adjustment that buys a marginal coverage
statement. If your objective is the coverage statement itself, the next
chapter is for you.
