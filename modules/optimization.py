"""Least-cost hourly dispatch of the electrolyzer using mixed-integer linear programming (scipy.optimize.milp).

Decision variables for every hour t:
    P_t  electrolyzer AC power (kW)        s_t  solar power used (kW)
    g_t  grid power purchased (kW)         h_t  hydrogen produced (kg/h)
    u_t  on/off state (binary)             plus D, the billed maximum grid demand (kW)
Objective:   minimise  sum(price_t*g_t + c_solar*s_t + c_var*h_t) + fixed_charge*D
Constraints: P_t = s_t + g_t,  s_t <= solar available,  P_min*u_t <= P_t <= P_max*u_t,
             h_t <= a_k*P_t + b_k*u_t  (piecewise-linear H2-vs-power curve, concave),
             g_t <= D,  sum(h_t) >= hydrogen target.
"""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from modules.pem_model import M_H2, NORMAL_MOLAR_VOLUME
from modules.scenario_comparison import build_hourly, summarize

PWL_SEGMENTS = 8
MAX_HOURS = 168


def h2_power_curve(model, segments=PWL_SEGMENTS):
    currents = np.linspace(model.current_min, model.current_max, segments + 1)
    points = [model.operating_point(i) for i in currents]
    return np.array([p["p_ac_kw"] for p in points]), np.array([p["h2_kg_h"] for p in points])


def max_achievable_h2(profile, model, allow_grid):
    if allow_grid:
        return len(profile) * model.operating_point(model.current_max)["h2_kg_h"]
    total = 0.0
    for solar in profile["solar_kw"]:
        if solar >= model.p_min_kw:
            p = min(solar, model.p_max_kw)
            total += model.operating_point(model.current_for_ac_power(p))["h2_kg_h"]
    return total


def optimize_dispatch(profile, model, tariff, economics, h2_target_kg, allow_grid=True):
    T = len(profile)
    if T > MAX_HOURS:
        raise ValueError(f"Optimization horizon limited to {MAX_HOURS} hours")
    limit = max_achievable_h2(profile, model, allow_grid)
    if h2_target_kg > limit + 1e-6:
        raise ValueError(f"Target {h2_target_kg:.1f} kg is not achievable; maximum is {limit:.1f} kg")

    p_pts, h_pts = h2_power_curve(model)
    slopes = np.diff(h_pts) / np.diff(p_pts)
    intercepts = h_pts[:-1] - slopes * p_pts[:-1]
    prices = tariff.prices_for(profile)
    solar = profile["solar_kw"].to_numpy(dtype=float)
    l_per_nm3 = 0.5 * (model.params["potable_water_low_l_per_nm3"] + model.params["potable_water_high_l_per_nm3"])
    nm3_per_kg = NORMAL_MOLAR_VOLUME / M_H2
    water_cost_per_kg = nm3_per_kg * l_per_nm3 / 1000 * economics["water_price_pkr_per_m3"]
    var_cost_per_kg = water_cost_per_kg + economics["om_cost_pkr_per_kg_h2"]

    iP, iS, iG, iH, iU, iD = 0, T, 2 * T, 3 * T, 4 * T, 5 * T
    n = 5 * T + 1
    c = np.zeros(n)
    c[iS:iS + T] = economics["solar_marginal_cost_pkr_kwh"]
    c[iG:iG + T] = prices
    c[iH:iH + T] = var_cost_per_kg
    c[iD] = tariff.fixed_charge * (T / 24) / tariff.billing_days

    rows, lb, ub = [], [], []

    def add(coeffs, lo, hi):
        row = np.zeros(n)
        for idx, val in coeffs:
            row[idx] = val
        rows.append(row); lb.append(lo); ub.append(hi)

    for t in range(T):
        add([(iP + t, 1), (iS + t, -1), (iG + t, -1)], 0, 0)                     # power balance
        add([(iP + t, 1), (iU + t, -model.p_max_kw)], -np.inf, 0)                # P <= Pmax*u
        add([(iP + t, -1), (iU + t, model.p_min_kw)], -np.inf, 0)                # P >= Pmin*u
        for a, b in zip(slopes, intercepts):
            add([(iH + t, 1), (iP + t, -a), (iU + t, -b)], -np.inf, 0)          # H2 curve
        add([(iG + t, 1), (iD, -1)], -np.inf, 0)                                 # g <= D
    add([(iH + t, 1) for t in range(T)], h2_target_kg, np.inf)                  # production target

    lower = np.zeros(n)
    upper = np.concatenate([np.full(T, model.p_max_kw), solar,
                            np.full(T, model.p_max_kw if allow_grid else 0.0),
                            np.full(T, h_pts[-1]), np.ones(T), [model.p_max_kw]])
    if allow_grid:
        lower[iD] = tariff.min_demand_fraction * model.p_max_kw
    integrality = np.zeros(n)
    integrality[iU:iU + T] = 1

    result = milp(c, constraints=LinearConstraint(np.array(rows), lb, ub), bounds=Bounds(lower, upper),
                  integrality=integrality, options={"time_limit": 120, "mip_rel_gap": 1e-4})
    if result.x is None:
        raise RuntimeError(f"Optimization failed: {result.message}")

    x = result.x
    on = x[iU:iU + T] > 0.5
    p_elec = np.where(on, np.clip(x[iP:iP + T], model.p_min_kw, model.p_max_kw), 0.0)
    s_used = np.minimum(np.where(on, x[iS:iS + T], 0.0), p_elec)
    grid = p_elec - s_used
    status = ["RUNNING (optimized)" if o else "OFF (optimized)" for o in on]
    hourly = build_hourly(profile, model, tariff, list(p_elec), list(solar), list(s_used), list(grid), status)
    summary = summarize("Optimized", hourly, model, tariff, economics)
    return {"hourly": hourly, "summary": summary, "objective_pkr": result.fun,
            "pwl_h2_kg": float(x[iH:iH + T].sum()), "target_kg": h2_target_kg,
            "message": result.message, "allow_grid": allow_grid}
