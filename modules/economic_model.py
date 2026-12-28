"""Operating-cost model in PKR. Capital costs are not included (operating-cost basis only)."""
from modules.data_loader import load_parameters

ECONOMIC_FILE = "economic_assumptions.csv"
LITRES_PER_IMPERIAL_GALLON = 4.54609


def load_economic_assumptions():
    p = load_parameters(ECONOMIC_FILE, ["water_price_pkr_per_1000_gal", "solar_marginal_cost_pkr_kwh",
                                        "om_cost_pkr_per_kg_h2", "pv_area_m2_default",
                                        "pv_efficiency_default", "pv_performance_ratio_default"])
    p["water_price_pkr_per_m3"] = p["water_price_pkr_per_1000_gal"] / (1000 * LITRES_PER_IMPERIAL_GALLON / 1000)
    return p


def operating_costs(hourly, tariff, economics, sanctioned_kw, potable_water_kg):
    """Cost breakdown for one simulated scenario.

    hourly needs columns: grid_kw, solar_used_kw, price_pkr_kwh, h2_kg (1-hour steps).
    """
    hours = len(hourly)
    grid_energy_cost = float((hourly["grid_kw"] * hourly["price_pkr_kwh"]).sum())
    fixed_cost = tariff.fixed_charge_cost(hourly["grid_kw"].max(), sanctioned_kw, hours)
    solar_cost = float(hourly["solar_used_kw"].sum()) * economics["solar_marginal_cost_pkr_kwh"]
    water_cost = potable_water_kg / 1000.0 * economics["water_price_pkr_per_m3"]
    h2 = float(hourly["h2_kg"].sum())
    om_cost = h2 * economics["om_cost_pkr_per_kg_h2"]
    total = grid_energy_cost + fixed_cost + solar_cost + water_cost + om_cost
    return {
        "solar_electricity_cost_pkr": solar_cost,
        "grid_energy_cost_pkr": grid_energy_cost,
        "grid_fixed_charge_pkr": fixed_cost,
        "water_cost_pkr": water_cost,
        "om_cost_pkr": om_cost,
        "total_operating_cost_pkr": total,
        "h2_cost_pkr_per_kg": total / h2 if h2 > 0 else float("nan"),
    }
