import numpy as np

from geocharge import DamageModel, damage, features, waterfill
from geocharge.design import certify, knowledge_gradient, recommend


def world(seed=0, n=30):
    rng = np.random.default_rng(seed)
    h = np.full(n, 1.0 / n)
    q = (np.arange(n) + 0.5) / n
    a = 0.4 + 2.0 * np.exp(7 * (q - 1)) + 0.3 * np.exp(-q / 0.1)
    m = 1 / (4.0 * (1 - 0.5 * q))
    tau = 1.5 * float(h @ m)
    return rng, h, q, a, m, tau


def random_protocols(rng, h, m, tau, k):
    slack = tau - h @ m
    return [m + rng.dirichlet(np.full(h.size, 0.5)) * slack / h for _ in range(k)]


def test_observations_are_linear_in_a():
    rng, h, q, a, m, tau = world()
    s = random_protocols(rng, h, m, tau, 1)[0]
    assert features(s, h, 2.0)[0] @ a == damage(s, a, h, 2.0)


def test_noise_free_learning_recovers_optimal_protocol():
    rng, h, q, a, m, tau = world()
    p = 2.0
    model = DamageModel(q, h, rel_noise=1e-4)
    for s in random_protocols(rng, h, m, tau, 25):
        model.add(s, damage(s, a, h, p))
    model.fit()
    assert model.p_grid[int(np.argmax(model.weights))] == p
    rec = recommend(model, tau, m)
    best = waterfill(a, h, tau, p, m).damage
    assert damage(rec.s, a, h, p) <= best * 1.01


def test_knowledge_gradient_nonnegative_and_certificate_consistent():
    rng, h, q, a, m, tau = world(1)
    p = 2.0
    model = DamageModel(q, h, rel_noise=0.05)
    for s in random_protocols(rng, h, m, tau, 6):
        model.add(s, damage(s, a, h, p) * np.exp(0.05 * rng.standard_normal()))
    model.fit()
    cands = np.array(random_protocols(rng, h, m, tau, 15))
    kg = knowledge_gradient(model.map, h, cands, tau, 0.05, m)
    assert np.all(kg >= -1e-9 * damage(cands[0], a, h, p))
    rec = recommend(model, tau, m)
    cert = certify(model, rec, tau, m, draws=200)
    assert 0.0 <= cert.prob_within <= 1.0
    assert cert.regret_mean >= -1e-9
    assert cert.optimum_q05 <= cert.optimum_q95
    mean, sd = model.predict(rec.s)
    assert abs(mean - cert.damage_mean) <= 4 * sd + 1e-9 * abs(mean)


def test_offset_and_measured_rows():
    """Rate-independent damage + feature rows given explicitly (phase 2 usage)."""
    rng, h, q, a, m, tau = world(2)
    p = 3.0
    grid = (2.0, 3.0, 4.0)
    base = 5.0 * float(h @ a)  # large rate-independent damage, common to all charges
    model = DamageModel(q, h, p_grid=grid, rel_noise=1e-4, offset=True)
    for s in random_protocols(rng, h, m, tau, 25):
        rows = {pp: features(s, h, pp)[0] for pp in grid}
        model.add(None, base + damage(s, a, h, p), rows=rows)
    model.fit()
    assert model.p_grid[int(np.argmax(model.weights))] == p
    assert abs(model.map.offset - base) < 0.05 * base
    rec = recommend(model, tau, m)
    assert damage(rec.s, a, h, p) <= waterfill(a, h, tau, p, m).damage * 1.02
