"""Constrained anthropometric fitting using an equality-constrained least-squares solve.

This solves a transparent geometric consistency problem. It does not infer anatomy
from pixels; image-derived constraints must be supplied by validated detectors.
"""
from __future__ import annotations

import numpy as np

SEGMENTS = ("head_height", "neck_length", "torso_length", "thigh_length", "lower_leg_length", "foot_vertical")
PRIOR_FRACTIONS = np.array([.130, .045, .300, .245, .246, .034], dtype=np.float64)
PRIOR_SIGMAS = np.array([.018, .012, .035, .025, .025, .012], dtype=np.float64)
LOWER = np.array([.085, .015, .20, .16, .16, .015], dtype=np.float64)
UPPER = np.array([.17, .085, .40, .32, .32, .075], dtype=np.float64)


def fit_vertical_chain(height_m: float, inseam_m: float | None = None) -> dict:
    if not np.isfinite(height_m) or not .30 <= height_m <= 2.50:
        raise ValueError("height_m must be between 0.30 and 2.50 metres")
    prior = PRIOR_FRACTIONS * height_m
    sigma = PRIOR_SIGMAS * height_m
    lower, upper = LOWER * height_m, UPPER * height_m

    rows = [np.ones(6, dtype=np.float64)]
    targets = [height_m]
    if inseam_m is not None:
        if not np.isfinite(inseam_m) or not .30 * height_m <= inseam_m <= .62 * height_m:
            raise ValueError("inseam must be between 30% and 62% of stature")
        row = np.zeros(6, dtype=np.float64)
        row[3], row[4] = 1.0, 1.0
        rows.append(row)
        targets.append(float(inseam_m))
    A, b = np.vstack(rows), np.asarray(targets)

    # Minimize sum(((x - prior) / sigma)^2), subject to A x = b and
    # physical bounds. An active-set loop fixes violated bounds and resolves.
    weights = 1.0 / np.square(sigma)
    fixed: dict[int, float] = {}
    x = prior.copy()
    for _ in range(7):
        free = [i for i in range(6) if i not in fixed]
        fixed_idx = list(fixed)
        x[fixed_idx] = [fixed[i] for i in fixed_idx]
        rhs = b - (A[:, fixed_idx] @ x[fixed_idx] if fixed_idx else 0.0)
        Af = A[:, free]
        inv_w = 1.0 / weights[free]
        gram = (Af * inv_w) @ Af.T
        residual = Af @ prior[free] - rhs
        lagrange = np.linalg.lstsq(gram, residual, rcond=None)[0]
        x[free] = prior[free] - inv_w * (Af.T @ lagrange)
        violations = [(i, lower[i] - x[i]) for i in free if x[i] < lower[i]]
        violations += [(i, upper[i] - x[i]) for i in free if x[i] > upper[i]]
        if not violations:
            break
        idx, _ = max(violations, key=lambda item: abs(item[1]))
        fixed[idx] = float(lower[idx] if x[idx] < lower[idx] else upper[idx])
    else:
        raise ValueError("Anthropometric constraints are infeasible under configured bounds")

    constraint_error = float(np.max(np.abs(A @ x - b)))
    if constraint_error > 1e-7:
        raise ValueError("Could not satisfy the geometric constraints")

    objective = float(np.sum(np.square((x - prior) / sigma)))
    return {
        "method": "bounded-equality-constrained-weighted-least-squares",
        "status": "solved",
        "units": "m",
        "segments": {name: round(float(value), 6) for name, value in zip(SEGMENTS, x)},
        "constraints": {
            "stature_sum_m": round(float(np.sum(x)), 8),
            "stature_target_m": round(float(height_m), 8),
            "inseam_constraint_m": None if inseam_m is None else round(float(x[3] + x[4]), 8),
            "max_constraint_residual_m": round(constraint_error, 10),
        },
        "prior_deviation_objective": round(objective, 6),
        "interpretation": "Prior-regularized geometric fit; segment values remain inferred unless independently measured.",
    }
