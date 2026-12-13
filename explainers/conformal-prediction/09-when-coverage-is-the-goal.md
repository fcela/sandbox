# 9 · When coverage is the goal: applications and recipes

Conformal prediction is the natural tool when the deliverable is a set and
the loss depends on whether the truth is in that set. If the loss depends on
where the truth lands inside or outside the set, forecast quality is the
problem and Chapter 3 applies.

The applications page applies that litmus test across ten families. In each
family, a better model does not improve the coverage guarantee. It shrinks
the set, shortlist, tube, or candidate pool that must be handled.

## 1. Selective prediction and human-in-the-loop triage

A classification set contains one label when the model is confident and
several labels when the case is ambiguous. Singleton sets can be automated.
Large sets go to a human with the shortlist attached.

Scenario: a hospital image classifier returns one diagnosis for clear scans
and three diagnoses for difficult scans. Clear scans enter an automated
queue. Difficult scans go to a clinician. The guarantee bounds how often
the true diagnosis is absent from the set shown.

Coverage alone does not prove that the human-machine system improves.
Accepted cases and deferred cases have different difficulty. Their error
rates need not equal the marginal rate. A trial or audit must measure the
combined workflow.

Representative work includes RAPS for adaptive classification sets,
preregistered human trials of set-valued assistance, expert-support systems,
retinal-disease triage, and decision audits. The application is strong when
deferral is an intended action, not when set size is treated as a general
uncertainty score.

## 2. Anomaly, novelty, and out-of-distribution detection

Calibrate a score on normal examples. For a new observation, the conformal
p-value is

$$
p=\frac{1+\#\{i:S_i\ge S_{\mathrm{new}}\}}{n+1}.
$$

If the new observation is exchangeable with the normal calibration sample,
$p$ is super-uniform: $P(p\le\alpha)\le\alpha$. Flagging $p\le\alpha$
controls the false-alarm rate. With continuous scores and no ties, the exact
rate is $\lfloor\alpha(n+1)\rfloor/(n+1)$.

Scenario: a sensor stream has an operational budget of one false alarm per
hundred normal observations. Conformal calibration sets the threshold to
meet that budget without a parametric distribution for normal behaviour.
The score decides which faults are detected. The p-value controls false
alarms among inliers.

Applications include trajectory novelty detection, covariate-shift-aware
anomaly detection, and outlier p-values. Distribution shift weakens the
interpretation: a p-value calibrated on one normal regime is not a false-
alarm guarantee in another.

## 3. Retrieval, recommendation, and screening with guaranteed recall

A shortlist fails when it drops the true hit. That failure is a coverage
miss. Calibrate a score threshold on known hits so that a new hit survives
at least $1-\alpha$ of the time.

Scenario: compounds are screened for a biological property, and each
surviving compound costs a laboratory assay. The guarantee controls the rate
at which true actives are discarded. A better ranker leaves the recall
guarantee unchanged and shortens the assay list. A weak ranker can make the
list impractically long.

The same pattern appears in document retrieval, course recommendation, and
false-discovery-rate control for recommendations. Calibration hits must
represent future hits. If the search process changes the mix of candidates,
recall must be re-audited.

## 4. Language models and structured outputs

A language model can emit a candidate set, abstain when the set is too
large, or defer to a human. KnowNo applies conformal sets to robot planning
with language models. Other work constructs black-box candidate sets through
an API, selects factual claim subsets, or bounds error in structured
outputs.

Scenario: a question-answering system emits an answer only when its
calibrated candidate set is a singleton. Otherwise it routes the question
to a human with the candidate set. The guarantee concerns whether the
correct answer is in the set, averaged over calibration-like prompts.

That is not a promise that every sentence is factual. Set-level coverage
does not decompose automatically into claim-level truth. Calibration prompts
and tasks must represent deployment prompts and tasks.

## 5. Robotics, control, and safety envelopes

Control often needs containment. Calibrate a state predictor's error on
past trajectories to obtain a tube around a nominal path. If the tube clears
an obstacle, the planner holds a probabilistic certificate at the chosen
level.

Scenario: a warehouse robot plans a path past shelving. The controller does
not need a sharp distribution over the next state. It needs a region it can
certify, at a stated risk budget, that the robot stays within.

Applications include pedestrian-region prediction for model-predictive
control, reachable-set tubes, signal-temporal-logic runtime monitoring, and
safety under sparse feedback. The certificate is probabilistic, not
absolute. Pointwise coverage at each time step is also different from
coverage of the whole trajectory over a horizon. Safety claims must state
which one is meant.

## 6. Risk control, deferral, and audit

Conformal risk control extends coverage to monotone risks. Choose a
threshold so that expected bounded loss is controlled on fresh data.
Examples include false-negative rate, miss rate, expected edit distance,
fraction of a document a human must read, and quantile risk.

Learn-then-Test handles a broader family, including non-monotone risks and
multiple candidate procedures, by formulating selection as hypothesis
testing with family-wise error control.

Scenario: a document-review system must miss no more than 5% of relevant
documents in expectation while minimizing human reading. The threshold is
calibrated against that risk budget. The certificate is the deliverable for
audit.

Coverage is the special case in which loss is zero inside the set and one
outside it. Risk control is useful when the bounded loss, not set membership
alone, is the operational quantity.

## 7. Scientific discovery and candidate screening

Candidate sets and false-discovery control fit discovery pipelines. A model
ranks molecules, materials, genes, or experimental designs. Conformal
methods can bound the rate at which true candidates are excluded or control
a discovery error rate.

Scenario: a materials model proposes 200 candidates for synthesis. The
laboratory can test 30. A recall-calibrated shortlist bounds how often a
true high-performing material is discarded before testing.

Feedback complicates the guarantee. If selected candidates change the next
round's candidate distribution, calibration data may no longer represent the
new pool. Dependence among candidates also matters for false-discovery
claims. Design optimization needs shift-aware accounting.

## 8. Causal and counterfactual inference

A counterfactual outcome is unobserved for the unit that received the other
treatment. Conformal methods can produce intervals for individual treatment
effects or counterfactual outcomes under exchangeability assumptions.
Sensitivity versions widen intervals for bounded unmeasured confounding.

Scenario: a patient received treatment A. The clinical question is the range
of outcomes under treatment B. The deliverable is an interval for an
unobserved outcome, not a point estimate pretending the counterfactual was
measured.

The guarantee depends on the causal assumptions used to make treated and
control units comparable. Conformal calibration does not remove confounding.
It quantifies predictive uncertainty after the identification assumptions
are stated.

## 9. Survival and time-to-event analysis

Survival data are censored: for some units, observation ends before the
event. Conformal methods can give one-sided lower bounds for event time or
adaptive cutoffs that respect censoring.

Scenario: a maintenance team needs a lower bound for time to failure so
that inspection can be scheduled before the bound with controlled risk. The
useful output is a bound, not a full failure-time distribution.

Censoring must be represented in calibration. Treating censored times as
observed event times breaks the rank argument.

## 10. Medical imaging and diagnostics

Diagnosis and grading sets can route uncertain cases to specialists.
Equalized-coverage methods aim to balance coverage across demographic or
clinical groups. Ordinal methods respect ordered disease grades.

Scenario: a prostate MRI model returns a grade set. Singleton sets enter a
standard pathway. Multi-grade sets go to a radiologist. The guarantee bounds
how often the true grade is absent from the set.

Scanner, site, protocol, and population shift can invalidate calibration.
Subgroup coverage must be measured, not inferred from marginal coverage.
A validity-loss detector or recalibration protocol is part of deployment,
not an optional extra.

## Recipes

### Coverage-first recipes

- **Prediction sets:** score labels, calibrate the threshold on held-out
  data, include labels whose scores pass.
- **Anomaly p-values:** score novelty, rank against normal calibration
  scores, flag below the false-alarm budget.
- **Guaranteed recall:** calibrate the score threshold on known hits.
- **Risk control:** choose the threshold by a corrected empirical risk
  bound for a bounded monotone loss.

### Interval recipes

- **Split absolute residuals:** constant-width band around a point model.
- **CQR:** fit conditional quantiles, then calibrate one correction.
- **ACI:** update the miscoverage level online for long-run coverage under
  drift.

Each interval recipe re-levels a score. None creates conditional
information that the score omitted.

### Audit recipe

1. Separate training and calibration data.
2. Freeze the score and grouping before calibration.
3. Compute the rank threshold.
4. State the averaging domain in the same sentence as the coverage number.
5. Measure coverage by group, regime, difficulty, and time window.
6. Test dependence between conformal rank and features or recent past.
7. Repair unevenness upstream with a better conditional model, score, or
   grouping.

Common misuses are expecting conformal calibration to sharpen a forecast,
treating coverage as a quality metric, calibrating on training residuals,
and reading a marginal guarantee as conditional.

## The skill

Recognize which column the problem is in. If loss depends on whether truth
lands in a set, use conformal prediction and spend modelling effort on
shrinking the set. If loss depends on where truth lands, model the
conditional distribution first and add conformal calibration only when the
certificate itself is needed.
