"""Two conformal demonstrations.

1. Split conformal prediction: marginal coverage holds, conditional
   coverage fails when easy and hard cases are pooled.
2. Adaptive conformal inference (ACI) on a series whose noise scale
   shifts: a fixed calibration band collapses, while ACI repairs its
   long-run coverage by adjusting the target level after each outcome.

Run: python demo.py  (numpy only)
"""
import numpy as np

rng = np.random.default_rng(7)

def draw(n):
    hard = rng.random(n) < 0.5            # half the cases are hard
    sigma = np.where(hard, 3.0, 0.3)      # hard cases: 10x the noise
    y = rng.normal(0.0, sigma)            # truth; model predicts 0 for all
    return y, hard

# Calibration: score each held-out case by |residual|.
y_cal, _ = draw(2000)
scores = np.sort(np.abs(y_cal))
alpha = 0.10                              # target: cover 90% of cases
n = len(scores)
k = int(np.ceil((n + 1) * (1 - alpha)))   # the +1 is the counting correction
q = scores[min(k, n) - 1]                 # band half-width
print(f"calibration size n = {n}, rank k = {k}, band half-width q = {q:.3f}")

# Test on fresh cases and measure coverage overall and by group.
y_test, hard = draw(20000)
covered = np.abs(y_test) <= q
print(f"overall (marginal) coverage : {covered.mean():.3f}   (target 0.90)")
print(f"easy cases only             : {covered[~hard].mean():.3f}")
print(f"hard cases only             : {covered[hard].mean():.3f}")

# --- Adaptive conformal inference under a scale shift -------------------
# The point forecast is always zero. Calibration noise has sd 1. The test
# series keeps sd 1 for 1,000 steps, then jumps to sd 3 for 3,000 steps.
rng = np.random.default_rng(11)
cal_scores = np.abs(rng.normal(0.0, 1.0, 500))
fixed_q = np.sort(cal_scores)[int(np.ceil(501 * 0.90)) - 1]
sigma = np.concatenate([np.ones(1000), np.full(3000, 3.0)])
y = rng.normal(0.0, sigma)
fixed_covered = np.abs(y) <= fixed_q

# ACI keeps a trailing window of absolute residuals. After a miss it
# lowers alpha_t, which raises the next quantile; after a hit it raises
# alpha_t slightly. The guarantee is about the long-run miss rate.
window = list(cal_scores)
alpha_t = 0.10
aci_covered = np.empty(len(y), dtype=bool)
aci_q = np.empty(len(y))
for t, y_t in enumerate(y):
    w = len(window)
    rank = int(np.ceil((w + 1) * (1 - alpha_t)))
    aci_q[t] = np.sort(window)[min(max(rank, 1), w) - 1]
    aci_covered[t] = abs(y_t) <= aci_q[t]
    err_t = 0.0 if aci_covered[t] else 1.0
    alpha_t = np.clip(alpha_t + 0.02 * (0.10 - err_t), 0.001, 0.50)
    window.append(abs(y_t))
    window.pop(0)

print()
print("scale shift: sd 1 for 1000 steps, then sd 3 for 3000 steps")
print(f"fixed split coverage, all steps       : {fixed_covered.mean():.3f}")
print(f"fixed split coverage, after shift     : {fixed_covered[1000:].mean():.3f}")
print(f"ACI coverage, all steps               : {aci_covered.mean():.3f}")
print(f"ACI coverage, after shift             : {aci_covered[1000:].mean():.3f}")
print(f"ACI mean half-width, after shift      : {aci_q[1000:].mean():.3f}")
print(f"fixed half-width                      : {fixed_q:.3f}")
