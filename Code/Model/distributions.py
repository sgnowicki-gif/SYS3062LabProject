"""Random variates for the model (A2, A9, A10, A11).

All samplers take (params, rng) where rng is a random.Random instance,
and return MINUTES so the whole model shares one time unit.
"""


def has_checked_bag(params, rng):
    """A2: Bernoulli(p_bag) checked-bag indicator."""
    return rng.random() < params.p_bag


def interarrival(params, rng):
    """A9: Burr XII 4p by inverse transform (minutes); negatives clipped to 0.
    A13: the result is divided by the arrival-rate multiplier k.

    CDF: F(x) = 1 - (1 + ((x - loc) / scale) ** c) ** (-d)
    """
    u = rng.random()
    core = ((1.0 - u) ** (-1.0 / params.burr_d) - 1.0) ** (1.0 / params.burr_c)
    gap = max(0.0, params.burr_scale * core + params.burr_loc)
    return gap / params.arrival_multiplier


def bag_service(params, rng):
    """A10: lognormal(log-mean, log-sd) seconds, returned in minutes."""
    return rng.lognormvariate(params.bag_mu, params.bag_sigma) / 60.0


def security_service(params, rng):
    """A11: generalized gamma(scale a, d, p) seconds, returned in minutes.

    pdf ~ x**(d-1) * exp(-(x/a)**p). If Y ~ Gamma(d/p, 1) then a * Y**(1/p)
    has this distribution (same as scipy gengamma(a=d/p, c=p, scale=a)).
    """
    y = rng.gammavariate(params.sec_d / params.sec_p, 1.0)
    return params.sec_scale * y ** (1.0 / params.sec_p) / 60.0
