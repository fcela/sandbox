# 9 · When coverage is the goal: applications and recipes

Use conformal prediction when the deliverable is a set and loss depends on
whether the truth is in it. If loss depends on where the truth lands, forecast
quality is the problem (Chapter 3). Cotton's applications page: ten families. In each, a better model shrinks
the set, shortlist, tube, or pool; the guarantee is unchanged.

## 1. Selective prediction and human-in-the-loop triage

One label when the model is confident, several when ambiguous: automate
singletons, send large sets to a human with the shortlist. A hospital image
classifier returns one diagnosis for clear scans, three for difficult ones —
clear scans automated, difficult scans to a clinician, guarantee bounding how
often the true diagnosis is absent from the set shown.

Accepted and deferred cases differ in difficulty; their error rates need not
equal the marginal rate, so coverage alone does not show the combined system
improves. Measure it by trial or audit. Work includes
RAPS adaptive sets, preregistered human trials of set-valued assistance,
expert-support systems, retinal-disease triage, decision audits. Strong when
deferral is an intended action, not when set size is a general uncertainty
score.

## 2. Anomaly, novelty, and out-of-distribution detection

Calibrate a score on normal examples; the conformal p-value for a new
observation is $p=(1+\#\{i:S_i\ge S_{\mathrm{new}}\})/(n+1)$. Exchangeable
with the calibration sample, $p$ is super-uniform, $P(p\le\alpha)\le\alpha$;
flagging $p\le\alpha$ controls the false-alarm rate, exactly
$\lfloor\alpha(n+1)\rfloor/(n+1)$ with continuous scores and no ties.

A sensor stream budgeted at one false alarm per hundred normal observations
gets its threshold this way, with no parametric model of normal behaviour.
The score decides which faults are detected; the p-value controls false
alarms among inliers. Applications: trajectory novelty detection,
covariate-shift-aware anomaly detection, outlier p-values. Calibration on one
normal regime guarantees nothing in another.

## 3. Retrieval, recommendation, and screening with guaranteed recall

A shortlist fails when it drops the true hit: a coverage miss. Calibrate a
threshold on known hits so a new hit survives at least $1-\alpha$ of the time.
Screening compounds where each survivor costs a laboratory assay, the
guarantee controls how often true actives are discarded; a better ranker
shortens the list without changing recall, a weak ranker can make it
impractically long. Also document retrieval, course recommendation, false-discovery-rate control
for recommendations. Calibration hits must represent future hits; changed
candidate mix, re-audit recall.

## 4. Language models and structured outputs

Emit a candidate set, abstain when it is too large, or defer: KnowNo applies
conformal sets to robot planning; other work builds black-box candidate sets
through an API, selects factual claim subsets, bounds error in structured
outputs. A question-answering system answering only on singleton candidate
sets, routing the rest to a human with the set, guarantees the correct answer
is in the set, averaged over calibration-like prompts. Not a promise that
every sentence is factual — set-level coverage does not decompose into
claim-level truth. Calibration prompts and tasks must represent deployment.

## 5. Robotics, control, and safety envelopes

Calibrate a state predictor's error on past trajectories for a tube around a
nominal path; a tube clearing an obstacle is a probabilistic certificate at
the chosen level. A warehouse robot passing shelving needs a region it can
certify staying within, at a stated risk budget, not a sharp distribution
over its next state. Applications: pedestrian-region prediction for
model-predictive control, reachable-set tubes, signal-temporal-logic runtime
monitoring, safety under sparse feedback. The certificate is probabilistic,
and per-step coverage differs from whole-trajectory coverage over a horizon;
safety claims must state which.

## 6. Risk control, deferral, and audit

Conformal risk control extends coverage to monotone risks: a threshold
controlling expected bounded loss on fresh data — false-negative rate, miss
rate, expected edit distance, fraction of a document a human must read,
quantile risk. Learn-then-Test covers non-monotone risks and multiple
candidate procedures as hypothesis testing with family-wise error control. A
document-review system missing at most 5% of relevant documents in
expectation, minimizing human reading, calibrates against that budget; the
certificate is the audit deliverable. Coverage is the special case, loss zero
inside the set and one outside; risk control fits when bounded loss, not
membership, is the operational quantity.

## 7. Scientific discovery and candidate screening

Models rank molecules, materials, genes, experimental designs; conformal
methods bound exclusion of true candidates or control a discovery error rate.
A materials model proposing 200 candidates, 30 testable, gets a
recall-calibrated shortlist bounding how often a true high performer is
discarded before testing. Feedback breaks representativeness: selected
candidates change the next round's pool. Dependence among candidates matters
for false-discovery claims; design optimization needs shift-aware accounting.

## 8. Causal and counterfactual inference

The counterfactual is unobserved for the unit receiving the other treatment.
Conformal intervals cover individual treatment effects or counterfactual
outcomes under exchangeability assumptions; sensitivity versions widen for
bounded unmeasured confounding. A patient given treatment A gets a range of
outcomes under B, not a point estimate pretending the counterfactual was
measured. The guarantee rests on assumptions making treated and control units
comparable; calibration does not remove confounding, it quantifies predictive
uncertainty after identification.

## 9. Survival and time-to-event analysis

Censored data: observation ends before the event for some units. Conformal
methods give one-sided lower bounds for event time or adaptive cutoffs
respecting censoring. A maintenance team scheduling inspection before a lower
bound on time to failure, at controlled risk, needs the bound, not a
failure-time distribution. Censoring must appear in calibration; treating
censored times as event times breaks the rank argument.

## 10. Medical imaging and diagnostics

Diagnosis and grading sets route uncertain cases to specialists;
equalized-coverage methods balance coverage across demographic or clinical
groups; ordinal methods respect ordered grades. A prostate MRI grade set:
singletons to a standard pathway, multi-grade sets to a radiologist,
guarantee bounding how often the true grade is absent. Scanner, site,
protocol, and population shift can invalidate calibration. Measure subgroup
coverage, never infer it from marginal coverage; a validity-loss detector or
recalibration protocol is part of deployment.

## Recipes

### Coverage-first recipes

- **Prediction sets:** score labels, calibrate on held-out data, include
  labels passing the threshold.
- **Anomaly p-values:** score novelty, rank against normal calibration
  scores, flag below the false-alarm budget.
- **Guaranteed recall:** calibrate the threshold on known hits.
- **Risk control:** threshold from a corrected empirical risk bound, bounded
  monotone loss.

### Interval recipes

- **Split absolute residuals:** constant-width band around a point model.
- **CQR:** conditional quantiles plus one calibrated correction.
- **ACI:** online miscoverage updates, long-run coverage under drift.

Each re-levels a score; none creates conditional information the score omitted.

### Audit recipe

1. Separate training and calibration data.
2. Freeze score and grouping before calibration.
3. Compute the rank threshold.
4. State the averaging domain with the coverage number.
5. Measure coverage by group, regime, difficulty, time window.
6. Test dependence between rank and features or recent past.
7. Repair unevenness upstream: conditional model, score, or grouping.

Misuses: expecting sharpening, treating coverage as quality, calibrating on
training residuals, reading marginal as conditional.

Loss on membership: conformal prediction, effort on shrinking the set. Loss
on location: conditional distribution first, conformal calibration when the
certificate is needed.
