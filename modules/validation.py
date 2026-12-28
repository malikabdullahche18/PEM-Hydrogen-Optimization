"""Comparison of model predictions with manufacturer data (Cummins) and measured plant data (Energiepark Mainz).

This is a comparison with published reference data, not an experimental validation.
"""
import pandas as pd

from modules.data_loader import load_parameters
from modules.material_balance import WATER_PER_KG_H2
from modules.pem_model import HHV_KWH_KG, M_H2, NORMAL_MOLAR_VOLUME

PLANT_FILE = "plant_reference_data.csv"


def _row(item, model_value, ref_value, unit, ref_type, note):
    diff = (model_value - ref_value) / ref_value * 100 if ref_value else float("nan")
    return {"Comparison": item, "Model": model_value, "Reference": ref_value, "Unit": unit,
            "Difference %": diff, "Reference type": ref_type, "Note": note}


def plant_benchmark():
    p = load_parameters(PLANT_FILE, ["sep2015_power_consumption_mwh", "sep2015_trailer_h2_t",
                                     "sep2015_storage_difference_kg", "sep2015_h2_nm3",
                                     "sep2015_utilization_factor_hhv", "sep2015_operating_hours",
                                     "continuous_power_per_unit_mw", "number_of_stacks"])
    h2_kg = p["sep2015_trailer_h2_t"] * 1000 + p["sep2015_storage_difference_kg"]
    energy_kwh = p["sep2015_power_consumption_mwh"] * 1000
    avg_kw = energy_kwh / p["sep2015_operating_hours"]
    continuous_kw = p["continuous_power_per_unit_mw"] * p["number_of_stacks"] * 1000
    return {"params": p, "h2_kg": h2_kg, "energy_kwh": energy_kwh, "sec": energy_kwh / h2_kg,
            "eff_hhv": p["sep2015_utilization_factor_hhv"], "avg_load_fraction": avg_kw / continuous_kw}


def validation_table(model):
    p = model.params
    rated = model.operating_point(model.current_rated)
    low = model.operating_point(model.current_min)
    mainz = plant_benchmark()
    part = model.operating_point(min(mainz["avg_load_fraction"], 1.0) * model.current_rated)
    stoich_l_per_nm3 = WATER_PER_KG_H2 * M_H2 / NORMAL_MOLAR_VOLUME   # kg (=L) water per Nm3 H2

    rows = [
        _row("H2 production at rated load", rated["h2_kg_h"] * 24, p["rated_h2_production_kg_day"],
             "kg/day", "Rated capacity (datasheet)", "Independent check of Faraday law + Nm3->kg conversion"),
        _row("Stack DC SEC at rated load", rated["sec_stack_kwh_kg"], p["stack_dc_sec_high_kwh_kg"],
             "kWh/kg", "Datasheet (BOL)", "Calibration point - agreement by construction"),
        _row("Stack DC SEC at minimum load", low["sec_stack_kwh_kg"], p["stack_dc_sec_low_kwh_kg"],
             "kWh/kg", "Datasheet (BOL)", "Calibration point - agreement by construction"),
        _row("System SEC at rated load", rated["sec_system_kwh_kg"], p["system_sec_max_kwh_kg"],
             "kWh/kg", "Datasheet upper limit", "Calibration point - agreement by construction"),
        _row("Auxiliary power (derived) vs installed", model.aux_power_kw, p["aux_installed_power_kva"],
             "kW / kVA", "Datasheet installed rating", "Consistency check: consumption should not exceed rating"),
        _row("Reaction water per Nm3 H2", stoich_l_per_nm3, p["demin_water_l_per_nm3"],
             "L/Nm3", "Datasheet demin water", "Independent check of stoichiometry"),
        _row("Plant SEC (model at rated load)", rated["sec_system_kwh_kg"], mainz["sec"],
             "kWh/kg", "Measured, Mainz Sep-2015", "Different machine; Mainz meter includes compression & storage"),
        _row(f"Plant SEC (model at {mainz['avg_load_fraction']*100:.0f} % load)", part["sec_system_kwh_kg"],
             mainz["sec"], "kWh/kg", "Measured, Mainz Sep-2015", "Load = Mainz avg power / continuous rating"),
        _row("Efficiency HHV (model at rated load)", rated["eff_system_hhv"] * 100, mainz["eff_hhv"] * 100,
             "%", "Reported, Mainz Sep-2015", "HHV basis on both sides"),
    ]
    reported_nm3 = mainz["params"]["sep2015_h2_nm3"]
    computed_nm3 = mainz["h2_kg"] / M_H2 * NORMAL_MOLAR_VOLUME
    rows.append(_row("Mainz H2 volume from weighed mass", computed_nm3, reported_nm3, "Nm3",
                     "Reported, Mainz Sep-2015", "Checks the model's Nm3 conversion against plant data"))
    rows.append(_row("Mainz HHV energy from weighed mass", mainz["h2_kg"] * HHV_KWH_KG / 1000,
                     mainz["params"].get("sep2015_h2_hhv_mwh", float("nan")), "MWh",
                     "Reported, Mainz Sep-2015", "Checks the HHV value used in the model"))
    return pd.DataFrame(rows)
