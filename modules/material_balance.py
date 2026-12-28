"""Hydrogen material balance for 2 H2O -> 2 H2 + O2."""
from modules.pem_model import M_H2, M_H2O, M_O2, NORMAL_MOLAR_VOLUME

WATER_PER_KG_H2 = M_H2O / M_H2          # ~8.94 kg H2O / kg H2 (often rounded to 9)
OXYGEN_PER_KG_H2 = 0.5 * M_O2 / M_H2    # ~7.94 kg O2 / kg H2 (often rounded to 8)
WATER_DENSITY_KG_L = 1.0                # assumption for process water


def material_balance(h2_kg, potable_l_per_nm3):
    """Return the stoichiometric balance plus the actual plant water intake estimate."""
    water_reacted = h2_kg * WATER_PER_KG_H2
    oxygen = h2_kg * OXYGEN_PER_KG_H2
    mass_in = water_reacted
    mass_out = h2_kg + oxygen
    error = 0.0 if mass_in == 0 else abs(mass_in - mass_out) / mass_in * 100
    h2_nm3 = h2_kg / M_H2 * NORMAL_MOLAR_VOLUME
    potable_intake = h2_nm3 * potable_l_per_nm3 * WATER_DENSITY_KG_L
    return {
        "h2_produced_kg": h2_kg,
        "water_reacted_kg": water_reacted,
        "o2_produced_kg": oxygen,
        "total_mass_in_kg": mass_in,
        "total_mass_out_kg": mass_out,
        "mass_balance_error_percent": error,
        "potable_water_intake_kg": potable_intake,
        "water_treatment_reject_kg": max(0.0, potable_intake - water_reacted),
    }
