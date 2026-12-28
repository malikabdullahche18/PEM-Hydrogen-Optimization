"""Electrolyzer operating constraints taken from the reference datasheet (or flagged assumptions)."""

TOLERANCE = 1e-6


def dispatch_power(requested_kw, model):
    """Apply min/max load limits to a power request.

    Returns (power_to_electrolyzer_kw, status). Below the minimum load the
    electrolyzer is switched off; above the rated power the request is capped.
    """
    if requested_kw < model.p_min_kw - TOLERANCE:
        return 0.0, "OFF (below minimum load)" if requested_kw > 0 else "OFF (no power)"
    if requested_kw > model.p_max_kw + TOLERANCE:
        return model.p_max_kw, "RUNNING (capped at rated power)"
    return float(requested_kw), "RUNNING"


def check_operating_point(op, model):
    """Return a list of violated constraints for a running operating point (empty list = valid)."""
    violations = []
    if op["current_a"] > model.current_max + TOLERANCE:
        violations.append(f"current {op['current_a']:.0f} A > max {model.current_max:.0f} A")
    if op["current_a"] < model.current_min - TOLERANCE:
        violations.append(f"current {op['current_a']:.0f} A < min {model.current_min:.0f} A")
    if not model.voltage_min - TOLERANCE <= op["v_stack"] <= model.voltage_max + TOLERANCE:
        violations.append(f"stack voltage {op['v_stack']:.0f} V outside "
                          f"{model.voltage_min:.0f}-{model.voltage_max:.0f} V")
    violations.extend(check_static_conditions(model))
    return violations


def check_static_conditions(model, temperature_c=None, pressure_barg=None):
    """Check temperature and pressure setpoints against the permitted ranges."""
    p = model.params
    t = model.temperature_c if temperature_c is None else temperature_c
    pressure = p["h2_delivery_pressure_barg"] if pressure_barg is None else pressure_barg
    violations = []
    if not p["stack_temp_min_c"] <= t <= p["stack_temp_max_c"]:
        violations.append(f"stack temperature {t:.0f} degC outside "
                          f"{p['stack_temp_min_c']:.0f}-{p['stack_temp_max_c']:.0f} degC")
    if pressure > p["h2_delivery_pressure_barg"]:
        violations.append(f"H2 pressure {pressure:.1f} barg > max {p['h2_delivery_pressure_barg']:.0f} barg")
    return violations


def limits_table(model):
    p = model.params
    return [
        ("Minimum operating load", f"{p['min_load_fraction']*100:.0f} % ({model.p_min_kw:.1f} kW AC)", "Datasheet (S1)"),
        ("Maximum operating load", f"{p['max_load_fraction']*100:.0f} % ({model.p_max_kw:.1f} kW AC)", "Datasheet (S1)"),
        ("Maximum stack current", f"{model.current_max:.0f} A", "Calculated (Faraday + assumed cell count)"),
        ("Stack voltage range", f"{model.voltage_min:.0f} - {model.voltage_max:.0f} V", "Calculated (polarization model)"),
        ("Stack temperature range", f"{p['stack_temp_min_c']:.0f} - {p['stack_temp_max_c']:.0f} degC", "Assumption"),
        ("Maximum H2 pressure", f"{p['h2_delivery_pressure_barg']:.0f} barg", "Datasheet (S1)"),
        ("Ambient temperature range", f"{p['ambient_temp_min_c']:.0f} to {p['ambient_temp_max_c']:.0f} degC", "Datasheet (S1)"),
    ]
