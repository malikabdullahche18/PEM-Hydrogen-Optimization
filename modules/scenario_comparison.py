"""Hourly simulation of the solar-only, grid-only and hybrid operating strategies."""
import pandas as pd

from modules.economic_model import operating_costs
from modules.grid_model import allocate_hybrid
from modules.material_balance import material_balance
from modules.operating_limits import check_operating_point, dispatch_power
from modules.pem_model import HHV_KWH_KG, LHV_KWH_KG

SCENARIOS = {"solar": "Solar-only", "grid": "Grid-only", "hybrid": "Hybrid"}


def build_hourly(profile, model, tariff, p_elec, solar_avail, solar_used, grid, status):
    """Evaluate the electrolyzer model for an hourly power schedule (1-hour time steps)."""
    rows = []
    for k in range(len(profile)):
        row = {"current_a": 0.0, "v_stack": 0.0, "load_percent": 0.0, "h2_kg": 0.0,
               "constraint_check": "OK"}
        if p_elec[k] > 0:
            op = model.operating_point(model.current_for_ac_power(p_elec[k]))
            violations = check_operating_point(op, model)
            row.update(current_a=op["current_a"], v_stack=op["v_stack"],
                       load_percent=op["load_fraction"] * 100, h2_kg=op["h2_kg_h"],
                       constraint_check="; ".join(violations) or "OK")
        rows.append(row)
    hourly = pd.DataFrame(rows)
    hourly.insert(0, "time", profile["time"].values)
    hourly.insert(1, "solar_available_kw", solar_avail)
    hourly.insert(2, "electrolyzer_kw", p_elec)
    hourly.insert(3, "solar_used_kw", solar_used)
    hourly.insert(4, "grid_kw", grid)
    hourly.insert(5, "excess_solar_kw", [a - u for a, u in zip(solar_avail, solar_used)])
    hourly["price_pkr_kwh"] = tariff.prices_for(profile)
    hourly["status"] = status
    return hourly


def simulate_scenario(scenario, profile, model, tariff, setpoint_load=1.0):
    """scenario: 'solar', 'grid' or 'hybrid'. setpoint_load is a fraction of rated load."""
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown scenario '{scenario}'")
    p_set = model.ac_power_for_load(setpoint_load)
    p_elec, solar_avail, solar_used, grid, status = [], [], [], [], []
    for solar in profile["solar_kw"]:
        if scenario == "solar":
            p, st = dispatch_power(solar, model)
            s_used, g, avail = p, 0.0, solar
        elif scenario == "grid":
            p, st = dispatch_power(p_set, model)
            s_used, g, avail = 0.0, p, 0.0          # no PV in this scenario
        else:
            request = max(p_set, min(solar, model.p_max_kw))   # absorb free solar up to rated
            p, st = dispatch_power(request, model)
            s_used, g, _ = allocate_hybrid(p, solar)
            avail = solar
        p_elec.append(p); solar_avail.append(avail); solar_used.append(s_used)
        grid.append(g); status.append(st)
    return build_hourly(profile, model, tariff, p_elec, solar_avail, solar_used, grid, status)


def summarize(name, hourly, model, tariff, economics):
    h2 = float(hourly["h2_kg"].sum())
    energy = float(hourly["electrolyzer_kw"].sum())          # kWh (1-hour steps)
    potable = model.params
    l_per_nm3 = 0.5 * (potable["potable_water_low_l_per_nm3"] + potable["potable_water_high_l_per_nm3"])
    balance = material_balance(h2, l_per_nm3)
    costs = operating_costs(hourly, tariff, economics, model.p_max_kw, balance["potable_water_intake_kg"])
    return {
        "scenario": name,
        "operating_hours_h": int((hourly["electrolyzer_kw"] > 0).sum()),
        "total_electricity_kwh": energy,
        "solar_electricity_kwh": float(hourly["solar_used_kw"].sum()),
        "grid_electricity_kwh": float(hourly["grid_kw"].sum()),
        "excess_solar_kwh": float(hourly["excess_solar_kw"].sum()),
        "h2_produced_kg": h2,
        "water_reacted_kg": balance["water_reacted_kg"],
        "potable_water_intake_kg": balance["potable_water_intake_kg"],
        "o2_produced_kg": balance["o2_produced_kg"],
        "sec_kwh_per_kg": energy / h2 if h2 > 0 else float("nan"),
        "efficiency_hhv_percent": h2 * HHV_KWH_KG / energy * 100 if energy > 0 else float("nan"),
        "efficiency_lhv_percent": h2 * LHV_KWH_KG / energy * 100 if energy > 0 else float("nan"),
        **costs,
        "constraint_violations": int((hourly["constraint_check"] != "OK").sum()),
    }


def compare_scenarios(profile, model, tariff, economics, setpoint_load=1.0):
    hourly = {key: simulate_scenario(key, profile, model, tariff, setpoint_load) for key in SCENARIOS}
    summary = pd.DataFrame([summarize(SCENARIOS[k], hourly[k], model, tariff, economics)
                            for k in SCENARIOS]).set_index("scenario")
    return hourly, summary
