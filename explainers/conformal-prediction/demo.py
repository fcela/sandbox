"""Split conformal prediction: marginal coverage holds, conditional coverage fails.

Two groups of cases. Easy cases have small noise, hard cases have large
noise. The model predicts the same point value for everyone and knows
nothing about the groups. Split conformal sizes one band from pooled
calibration residuals. Run: python demo.py  (numpy only)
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
