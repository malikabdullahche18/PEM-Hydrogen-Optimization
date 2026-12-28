"""Electrochemical model of the reference PEM electrolyzer (Cummins HyLYZER-250).

Stack basis: N cells connected in series carry the same stack current I.
    Stack voltage   V_stack = N * V_cell(j),  j = I / A_cell
    DC power        P_dc    = V_stack * I
    Faraday's law   n_H2    = N * eta_F * I / (2 F)      (mol/s, whole stack)
    AC system power P_ac    = P_dc / eta_rectifier + P_aux
"""
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from modules.data_loader import load_parameters

FARADAY = 96485.33212          # C/mol
GAS_CONSTANT = 8.314462618     # J/(mol K)
M_H2 = 2.01588e-3              # kg/mol
M_O2 = 31.9988e-3              # kg/mol
M_H2O = 18.01528e-3            # kg/mol
NORMAL_MOLAR_VOLUME = 0.022414 # m3/mol at 0 degC, 1 atm (Nm3 basis)
ATM_BAR = 1.01325
HHV_KWH_KG = 285.83e3 / M_H2 / 3.6e6   # from dHf of liquid water (NIST)
LHV_KWH_KG = 241.826e3 / M_H2 / 3.6e6  # from dHf of water vapour (NIST)

REQUIRED = [
    "rated_h2_production_nm3_h", "rated_h2_production_kg_day", "min_load_fraction",
    "max_load_fraction", "stack_dc_sec_low_kwh_kg", "stack_dc_sec_high_kwh_kg",
    "system_sec_max_kwh_kg", "h2_delivery_pressure_barg", "rectifier_efficiency",
    "aux_installed_power_kva", "demin_water_l_per_nm3", "potable_water_low_l_per_nm3",
    "potable_water_high_l_per_nm3", "faraday_efficiency", "number_of_cells",
    "rated_current_density_a_cm2", "operating_temperature_c", "stack_temp_min_c",
    "stack_temp_max_c", "anode_pressure_bar_abs", "charge_transfer_coefficient",
]


def sec_to_cell_voltage(sec_kwh_kg, faraday_eff):
    """Cell voltage that corresponds to a stack specific energy consumption."""
    return sec_kwh_kg * faraday_eff * M_H2 * 3.6e6 / (2 * FARADAY)


class PEMElectrolyzer:
    def __init__(self, params=None):
        p = params or load_parameters("pem_reference_data.csv", REQUIRED)
        self.params = p
        self.name = f"{p.get('manufacturer', '')} {p.get('model', '')}".strip()
        self.n_cells = int(p["number_of_cells"])
        self.faraday_eff = p["faraday_efficiency"]
        self.temperature_c = p["operating_temperature_c"]
        self.temp_k = self.temperature_c + 273.15
        self.cathode_pressure_bar = p["h2_delivery_pressure_barg"] + ATM_BAR
        self.anode_pressure_bar = p["anode_pressure_bar_abs"]
        self.alpha = p["charge_transfer_coefficient"]
        self.rect_eff = p["rectifier_efficiency"]

        # Rated stack current from Faraday's law and the datasheet H2 flow
        self.h2_rated_mol_s = p["rated_h2_production_nm3_h"] / NORMAL_MOLAR_VOLUME / 3600
        self.current_rated = self.h2_rated_mol_s * 2 * FARADAY / (self.n_cells * self.faraday_eff)
        self.cell_area_cm2 = self.current_rated / p["rated_current_density_a_cm2"]
        self.current_min = p["min_load_fraction"] * self.current_rated
        self.current_max = p["max_load_fraction"] * self.current_rated

        self.reversible_voltage = self._reversible_voltage()
        self.tafel_slope = GAS_CONSTANT * self.temp_k / (self.alpha * FARADAY)
        self.i0, self.asr = self._calibrate_polarization_curve()

        # Auxiliary (balance-of-plant) power closes the datasheet system SEC at rated load
        rated = self._stack_point(self.current_rated)
        self.aux_power_kw = (p["system_sec_max_kwh_kg"] * rated["h2_kg_h"]
                             - rated["p_dc_kw"] / self.rect_eff)
        self.p_min_kw = self.ac_power_kw(self.current_min)
        self.p_max_kw = self.ac_power_kw(self.current_max)
        self.voltage_min = self.stack_voltage(self.current_min)
        self.voltage_max = self.stack_voltage(self.current_max)

    def _reversible_voltage(self):
        e0 = 1.229 - 0.9e-3 * (self.temp_k - 298.15)
        nernst = (GAS_CONSTANT * self.temp_k / (2 * FARADAY)) * np.log(
            self.cathode_pressure_bar * np.sqrt(self.anode_pressure_bar))
        return e0 + nernst

    def _calibrate_polarization_curve(self):
        """Fit i0 and ASR so the curve passes through the two datasheet DC SEC points.

        Assumed interpretation: 40 kWh/kg occurs at minimum load and 48 kWh/kg at
        rated load (both at beginning of life).
        """
        p = self.params
        j_hi = p["rated_current_density_a_cm2"]
        j_lo = p["min_load_fraction"] * j_hi
        v_hi = sec_to_cell_voltage(p["stack_dc_sec_high_kwh_kg"], self.faraday_eff)
        v_lo = sec_to_cell_voltage(p["stack_dc_sec_low_kwh_kg"], self.faraday_eff)
        b, e = self.tafel_slope, self.reversible_voltage

        def asr_for(i0):
            return (v_hi - e - b * np.arcsinh(j_hi / (2 * i0))) / j_hi

        def residual(log_i0):
            i0 = 10 ** log_i0
            return e + b * np.arcsinh(j_lo / (2 * i0)) + asr_for(i0) * j_lo - v_lo

        log_i0 = brentq(residual, -9, 0)
        i0 = 10 ** log_i0
        asr = asr_for(i0)
        if asr <= 0:
            raise ValueError("Polarization-curve calibration gave a non-physical ASR")
        return i0, asr

    def cell_voltage(self, current_density):
        j = np.asarray(current_density, dtype=float)
        activation = self.tafel_slope * np.arcsinh(j / (2 * self.i0))
        return self.reversible_voltage + activation + self.asr * j

    def stack_voltage(self, current):
        return self.n_cells * self.cell_voltage(current / self.cell_area_cm2)

    def _stack_point(self, current):
        v_cell = float(self.cell_voltage(current / self.cell_area_cm2))
        v_stack = self.n_cells * v_cell
        p_dc_kw = v_stack * current / 1000
        h2_mol_s = self.n_cells * self.faraday_eff * current / (2 * FARADAY)
        h2_kg_h = h2_mol_s * M_H2 * 3600
        return {"current_a": current, "current_density_a_cm2": current / self.cell_area_cm2,
                "v_cell": v_cell, "v_stack": v_stack, "p_dc_kw": p_dc_kw,
                "h2_mol_s": h2_mol_s, "h2_kg_h": h2_kg_h,
                "h2_nm3_h": h2_mol_s * NORMAL_MOLAR_VOLUME * 3600}

    def ac_power_kw(self, current):
        return self._stack_point(current)["p_dc_kw"] / self.rect_eff + self.aux_power_kw

    def operating_point(self, current):
        """Full operating point (stack + system) at a given stack current."""
        op = self._stack_point(current)
        op["p_ac_kw"] = op["p_dc_kw"] / self.rect_eff + self.aux_power_kw
        op["load_fraction"] = current / self.current_rated
        op["sec_stack_kwh_kg"] = op["p_dc_kw"] / op["h2_kg_h"]
        op["sec_system_kwh_kg"] = op["p_ac_kw"] / op["h2_kg_h"]
        op["eff_system_hhv"] = HHV_KWH_KG / op["sec_system_kwh_kg"]
        op["eff_system_lhv"] = LHV_KWH_KG / op["sec_system_kwh_kg"]
        return op

    def current_for_ac_power(self, p_ac_kw):
        """Invert P_ac(I) = P for I (P must lie between minimum and maximum power)."""
        if not self.p_min_kw - 1e-6 <= p_ac_kw <= self.p_max_kw + 1e-6:
            raise ValueError(f"{p_ac_kw:.1f} kW is outside the operating range "
                             f"{self.p_min_kw:.1f}-{self.p_max_kw:.1f} kW")
        p = min(max(p_ac_kw, self.p_min_kw), self.p_max_kw)
        return brentq(lambda i: self.ac_power_kw(i) - p, self.current_min, self.current_max)

    def ac_power_for_load(self, load_fraction):
        return self.ac_power_kw(load_fraction * self.current_rated)

    def performance_curve(self, points=20):
        currents = np.linspace(self.current_min, self.current_max, points)
        return pd.DataFrame([self.operating_point(i) for i in currents])

    def summary_table(self):
        rated = self.operating_point(self.current_rated)
        rows = [
            ("Rated stack current", self.current_rated, "A"),
            ("Cell active area", self.cell_area_cm2, "cm2"),
            ("Reversible cell voltage (T, p)", self.reversible_voltage, "V"),
            ("Fitted exchange current density i0", self.i0, "A/cm2"),
            ("Fitted area-specific resistance", self.asr, "ohm cm2"),
            ("Cell voltage at rated load", rated["v_cell"], "V"),
            ("Stack voltage range (min-max load)", f"{self.voltage_min:.0f} - {self.voltage_max:.0f}", "V"),
            ("Stack DC power at rated load", rated["p_dc_kw"], "kW"),
            ("Auxiliary (BoP) power", self.aux_power_kw, "kW"),
            ("Minimum system power (5 % load)", self.p_min_kw, "kW"),
            ("Rated system power (100 % load)", self.p_max_kw, "kW"),
            ("H2 production at rated load", rated["h2_kg_h"], "kg/h"),
            ("System SEC at rated load", rated["sec_system_kwh_kg"], "kWh/kg"),
            ("System efficiency at rated load (HHV)", rated["eff_system_hhv"] * 100, "%"),
            ("System efficiency at rated load (LHV)", rated["eff_system_lhv"] * 100, "%"),
        ]
        return pd.DataFrame(rows, columns=["Calculated parameter", "Value", "Unit"])
