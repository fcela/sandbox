# 4 · When coverage is the goal

Everything so far has been about reading the guarantee carefully. The
reward for that care is recognising the problems where conformal
prediction is not merely valid but the natural tool. Cotton's site states
the test as one question:

> Is your loss a function of *whether* the truth lands in a set, or of
> *where* it lands?

If the answer is "whether," coverage is the objective, the set is the
deliverable, and a distribution-free guarantee of coverage is exactly what
conformal prediction supplies. If the answer is "where" — you need a sharp
conditional distribution, a good log score, a decision that depends on the
shape of the uncertainty — then modelling is the work and conformal is at
most a calibration step, as Chapter 3 argued.

The "whether" column is large and often high-stakes. The families below
are the main ones. In each, note the same pattern: the marginal guarantee
is the product, and a better model does not change the guarantee — it
shrinks the set, the shortlist, or the tube you have to deal with.

## Prediction sets and selective triage

In classification, conformal prediction returns a **set of labels**
guaranteed to contain the true label at the chosen rate. The score is
typically based on the model's estimated probability for each label, and
labels enter the set until the calibrated threshold is met. The set's size
adapts to difficulty: one label when the model is confident, a shortlist
when the case is genuinely ambiguous.

Scenario: a support-ticket router. Tickets whose prediction set is a
single label are routed automatically. Tickets with a set of three labels
go to a human with the shortlist attached. The guarantee bounds how often
the true category is missing from what the human is shown. The adaptivity
that was a caveat in Chapter 2 — sets that grow on hard cases — is the
feature here, because the set is what you ship.

## Anomaly and out-of-distribution detection

Here conformal prediction works as a statistical test rather than a
forecaster. Score each new observation by how unusual it is relative to a
calibration set of normal examples, and convert the score's rank into a
**conformal p-value**: roughly, the fraction of calibration scores at
least as extreme. For a genuine normal observation this p-value is
uniformly distributed (or stochastically larger), so flagging whenever
$p \le \alpha$ controls the false-alarm rate at most $\alpha$ —
distribution-free, finite-sample, with no threshold to tune by hand.

Scenario: monitoring a sensor stream for faults, with a contractual or
operational budget of false alarms. The false-alarm rate is coverage by
another name — Type-I error control — and coverage is what conformal
certifies. How many real faults you catch (the power) is the score's job;
the false-alarm budget is guaranteed.

## Retrieval and screening: guaranteed recall

Drug-candidate triage, document retrieval, fraud review: the deliverable
is a shortlist, and the failure that must not happen is dropping the real
hit. That is a **recall** guarantee, which is coverage under another name.
Calibrate one threshold on the model's score using known hits, and a new
hit survives the cut at least $1 - \alpha$ of the time, with no assumption
about how scores are distributed.

Scenario: screening compounds for a property, where each surviving
candidate costs a laboratory assay. The guarantee controls the rate at
which true actives are discarded. A sharper model leaves the guarantee
unchanged and shortens the list you pay to assay.

## Safety in robotics and control

The question in control is usually containment: will the true state lie
inside a region the planner can work around? Calibrate a state
predictor's error on past trajectories and the result is a
distribution-free **safety tube** around the nominal trajectory. If the
tube clears the obstacle, you hold a certificate that the system stays out
of the keep-out zone at the chosen confidence.

Scenario: a warehouse robot planning a path past shelving. The controller
rarely needs a sharp forecast of the next state. It needs a region it can
certify it stays within, and that is a coverage statement.

## Language models and structured outputs

The same idea applies to generative models. Emit a set of candidate
answers guaranteed to contain the correct one at the chosen rate, or
abstain when the set grows too large to be useful. That gives a
distribution-free handle on hallucination and a principled deferral rule:
answer when the set is small, escalate when it is not.

Scenario: a question-answering system over a document collection. Answers
are emitted only when the candidate set is a singleton; otherwise the
question is routed to a human with the set attached. The guarantee bounds
how often the correct answer was absent from what the system considered.

## Risk control, deferral, and audit

Sometimes the deliverable is the certificate itself. Conformal risk
control and the related Learn-then-Test framework extend the machinery
from coverage to any monotone risk — a bounded miss rate, false-negative
rate, or expected loss — chosen in advance and honoured on fresh data. For
compliance and audit, "contained 95% of the time, under almost no
assumptions" is a guarantee few other methods can offer so cheaply. The
same pattern appears in scientific discovery, causal inference, survival
analysis, and medical imaging, wherever a bounded error rate on a set-valued
output is the requirement.

## The skill, restated

In every family above, the work is recognising which column your problem
is in. When the loss depends on whether the truth lands in a set, reach
for conformal prediction with confidence, and spend your modelling effort
on shrinking the set. When the loss depends on where the truth lands,
model the conditional distribution, and do not expect the certificate to
do that work for you.

## References

- Papadopoulos, Proedrou, Vovk & Gammerman (2002). Inductive confidence
  machines for regression. *ECML.*
- Vovk, Gammerman & Shafer (2005). *Algorithmic Learning in a Random
  World.* Springer.
- Angelopoulos & Bates (2023). Conformal prediction: a gentle
  introduction. *Foundations and Trends in Machine Learning* 16(4). The
  friendly modern survey; start here for the mathematics.
- Lei & Wasserman (2014). Distribution-free prediction bands for
  non-parametric regression. *JRSS-B* 76(1):71–96.
- Foygel Barber, Candès, Ramdas & Tibshirani (2021). The limits of
  distribution-free conditional predictive inference. *Information and
  Inference* 10(2). The impossibility result behind Chapter 2.
- Romano, Patterson & Candès (2019). Conformalized quantile regression.
  *NeurIPS.*
- Angelopoulos, Bates, Fisch, Lei & Schuster (2024). Conformal risk
  control. *ICLR.*
- Gneiting, Balabdaoui & Raftery (2007). Probabilistic forecasts,
  calibration and sharpness. *JRSS-B* 69(2).
- Cotton, P. [conformalprediction.net](https://conformalprediction.net) —
  demonstrations and notes, including the information-gap identity, the
  worked example with MAPIE and crepes, and the applications survey this
  chapter draws on.
