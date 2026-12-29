# -*- coding: utf-8 -*-

import numpy as np

from exoplanet_core import driver
from exoplanet_core.testing import get_mean_and_true_anomaly


def check_kepler(e, E):
    M, f = get_mean_and_true_anomaly(e, E)
    cosf0, sinf0 = np.nan + np.zeros_like(M), np.nan + np.zeros_like(M)
    driver.solve_kepler(M, e, sinf0, cosf0)
    assert np.all(np.isfinite(cosf0))
    np.testing.assert_allclose(cosf0, np.cos(f), atol=1e-7)
    assert np.all(np.isfinite(sinf0))
    np.testing.assert_allclose(sinf0, np.sin(f), atol=1e-7)


def test_kepler():
    e = np.linspace(0, 1, 500)[:-1]
    E = np.linspace(-300, 300, 1001)
    e = e[None, :] + np.zeros((len(E), len(e)))
    E = E[:, None] + np.zeros_like(e)
    check_kepler(e, E)


def test_kepler_edge_cases():
    E = np.array([0.0, 2 * np.pi, -226.2, -170.4])
    e = (1 - 1e-6) * np.ones_like(E)
    e[-1] = 0.9939879759519037
    check_kepler(e, E)


def test_kepler_at_pi():
    e = np.linspace(0, 1.0, 100)[:-1]
    E = np.pi + np.zeros_like(e)
    check_kepler(e, E)


def quad_solution_vector_with_grad(b, r):
    b = np.ascontiguousarray(b, dtype=np.float64)
    r = np.ascontiguousarray(r, dtype=np.float64)
    s = np.empty(r.shape + (3,), dtype=np.float64)
    dsdb = np.empty_like(s)
    dsdr = np.empty_like(s)
    driver.quad_solution_vector_with_grad(b, r, s, dsdb, dsdr)
    return s, dsdb, dsdr


def test_quad_solution_vector_grad_at_b_zero():
    # b = 0 is handled by a special case; check it against the closed form,
    # finite differences, and the general branch evaluated at tiny b
    r = np.array([0.01, 0.05, 0.1, 0.15, 0.3, 0.5, 0.9])
    zero = np.zeros_like(r)
    s, dsdb, dsdr = quad_solution_vector_with_grad(zero, r)

    np.testing.assert_allclose(dsdb, 0.0)
    np.testing.assert_allclose(dsdr[:, 0], -2 * np.pi * r, rtol=1e-12)
    np.testing.assert_allclose(
        dsdr[:, 1], -2 * np.pi * r * np.sqrt(1 - r**2), rtol=1e-12
    )
    np.testing.assert_allclose(
        dsdr[:, 2], -4 * np.pi * r * (1 - 2 * r**2), rtol=1e-12
    )

    eps = 1e-6
    sp = quad_solution_vector_with_grad(zero, r + eps)[0]
    sm = quad_solution_vector_with_grad(zero, r - eps)[0]
    np.testing.assert_allclose(dsdr, 0.5 * (sp - sm) / eps, rtol=1e-6)

    s0, dsdb0, dsdr0 = quad_solution_vector_with_grad(zero + 1e-8, r)
    np.testing.assert_allclose(s, s0, rtol=1e-12)
    np.testing.assert_allclose(dsdb, dsdb0, atol=1e-6)  # dsdb0 is O(b)
    np.testing.assert_allclose(dsdr, dsdr0, rtol=1e-7)
