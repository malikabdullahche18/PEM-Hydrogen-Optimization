# DATA GUIDE

This guide explains every data file in `data/`, every important parameter, where it came from and where it is used in the Python model.

**Data-type labels used throughout the project**

| Label | Meaning |
|---|---|
| **reference** | Value copied from a published source (manufacturer datasheet, official tariff, dataset, plant publication). |
| **measured** | Value reported by a real plant as a measurement (meter reading, weighing record). |
| **rated / planned target** | Design or nameplate value of a plant. It is *not* a measured production figure. |
| **calculated** | Value derived in the Python model from reference data and/or assumptions. |
| **assumption** | Engineering assumption made because no reliable published value was found. Code `A` in the CSV `source` column. |

All values were collected or retrieved on **23 December 2026**.

---

## 1. Source list

| Code | Source | URL / identifier |
|---|---|---|
| S1 | Cummins Inc. (Hydrogenics), *HyLYZER® Water Electrolyzers – HyLYZER-200 / HyLYZER-250* specification sheet, Bulletin 5676516, produced in the U.K. 6/21, ©2021 Hydrogenics Corporation | https://www.cummins.com/sites/default/files/2021-08/cummins-hylyzer-250-specsheet.pdf |
| S2 | M. Kopp, C. Stiller, K. Scheffer, J. Aichinger, B. Scheppat, *Power-to-Gas Project "Energiepark Mainz": Operational and economical analysis of the worldwide largest Power-to-Gas plant with PEM electrolysis*, presentation, Garching, 1 March 2016, RheinMain University of Applied Sciences (hosted by IEA) | https://iea.blob.core.windows.net/assets/imports/events/140/EnergygieparkMainzoperationalandeconomicalanalysisoftheworldwidelargestpowertogasplantwithPEMelectrolysis.pdf |
| S3 | M. Kopp, D. Coleman, C. Stiller, K. Scheffer, J. Aichinger, B. Scheppat (2017), *Energiepark Mainz: Technical and economic analysis of the worldwide largest Power-to-Gas plant with PEM electrolysis*, International Journal of Hydrogen Energy 42(19), 13311–13320. Background reading only: the full text was not accessed and no number in this project is taken from it. | https://doi.org/10.1016/j.ijhydene.2016.12.145 |
| S4 | NASA Langley Research Center, POWER Project (Prediction Of Worldwide Energy Resources), Hourly API, Renewable Energy community | https://power.larc.nasa.gov/ (exact request URL in Section 3) |
| S5 | IESCO (Islamabad Electric Supply Company), *Tariff Guide*, citing S.R.O. No. 279(I)/2026, February 2026 | https://iesco.com.pk/index.php/tariff-guide |
| S5b | Geo News, *Govt slashes industrial power tariffs by around Rs4 per unit* (news report of the same notification, used only as a cross-check of S5) | https://www.geo.tv/latest/651287-govt-slashes-industrial-power-tariffs-by-around-rs4-per-unit |
| S6 | NEPRA Consumer Affairs, Authority decision TCD-01, *PESCO & Khalid Ayub*, 05-03-2025. It quotes the seasonal peak-hour windows from the approved tariff terms and conditions. | https://nepra.org.pk/consumer%20affairs/cad/Authority%20Decisions/PESCO/2025/04%20Apr/TCD-01%20PESCO%20&%20KHALID%20AYUB%2005-03-2025%20973.pdf |
| S7 | Geo News, *Water charges increased massively for Islamabad residents* (revised Islamabad water charges, including Rs 480 per 1,000 gallons for metered houses using up to 5,000 gallons) | https://www.geo.tv/latest/534736-water-charges-increased-massively-for-islamabad-residents |
| S8 | NIST Chemistry WebBook, SRD 69, *Water* (standard enthalpy of formation: liquid −285.83 kJ/mol, gas −241.826 kJ/mol) | https://webbook.nist.gov/cgi/cbook.cgi?ID=C7732185 |
| S9 | NIST CODATA fundamental physical constants (Faraday constant, molar gas constant, molar volume of an ideal gas) | https://physics.nist.gov/cuu/Constants/ |

---

## 2. `pem_reference_data.csv` – primary reference electrolyzer

**Why this machine?** Nel (M-Series), Siemens Energy (Silyzer 200/300) and Cummins (HyLYZER) were investigated. The Nel MC-Series sheet link returned *404 Not Found*. No public Silyzer 200 datasheet could be retrieved, and the Silyzer 300 brochure describes a multi-MW product line with few per-unit numbers. The **Cummins HyLYZER-250** sheet (S1) was the most complete public document for a single machine: production, load range, stack DC and system specific consumption, rectifier efficiency, auxiliary power and water use are all on one page. **All reference values below come from this one machine. No specifications from other manufacturers are mixed in.**

Columns: `parameter, value, unit, data_type, source`.

| Parameter | Value | Unit | Type | Source | Purpose | Used in |
|---|---|---|---|---|---|---|
| manufacturer / model / technology | Cummins Inc. (Hydrogenics) / HyLYZER-250 / PEM | – | reference | S1 | Identifies the reference equipment | `pem_model.py` (`name`), menu option 1 |
| rated_h2_production_nm3_h | 250 | Nm³/h | reference | S1 | Rated H2 output; fixes the rated stack current via Faraday's law | `pem_model.PEMElectrolyzer.__init__` |
| rated_h2_production_kg_day | 539 | kg/day | reference | S1 | Independent check of the Nm³→kg conversion | `validation.py` |
| min_load_fraction | 0.05 | fraction | reference | S1 ("Operating range 5-100%") | Minimum operating load | `pem_model.py`, `operating_limits.py`, `optimization.py` |
| max_load_fraction | 1.00 | fraction | reference | S1 | Maximum operating load | same as above |
| stack_dc_sec_low_kwh_kg | 40 | kWh/kg | reference | S1 ("DC power consumption at stack 40 to 48 kWh/kg") | Lower calibration point of the polarization curve | `pem_model._calibrate_polarization_curve` |
| stack_dc_sec_high_kwh_kg | 48 | kWh/kg | reference | S1 | Upper calibration point of the polarization curve | same |
| system_sec_max_kwh_kg | 55 | kWh/kg | reference | S1 ("System specific consumption ≤ 55 kWh/kg", 100 % load, beginning of life) | Used to derive the auxiliary (balance-of-plant) power | `pem_model.__init__` |
| h2_delivery_pressure_barg | 30 | barg | reference | S1 | Cathode pressure in the Nernst term; maximum-pressure limit | `pem_model._reversible_voltage`, `operating_limits.py` |
| h2_purity_percent | 99.998 | % | reference | S1 | Product quality (information only) | menu option 1 |
| rectifier_efficiency | 0.97 | – | reference | S1 | AC→DC conversion: P_ac = P_dc/0.97 + P_aux | `pem_model.py` |
| rectifier_rating_mva | 1.7 | MVA | reference | S1 | Information only. Consistent with the calculated 1.24 MW AC demand | – |
| aux_installed_power_kva | 125 | kVA | reference | S1 | Consistency check for the derived auxiliary power | `validation.py` |
| demin_water_l_per_nm3 | 0.8 | L/Nm³ | reference | S1 | Independent check of reaction stoichiometry | `validation.py` |
| potable_water_low / high_l_per_nm3 | 1.2 / 1.5 | L/Nm³ | reference | S1 ("1.2 to 1.5 L/Nm³ … to produce 0.8 L/Nm³ of demin water") | Actual plant water intake (mid-point 1.35 L/Nm³ is used) | `scenario_comparison.summarize`, `material_balance.py`, `optimization.py` |
| ambient_temp_min / max_c | −20 / 40 | °C | reference | S1 | Installation environment limits (reported only) | `operating_limits.limits_table` |
| faraday_efficiency | 0.99 | – | **assumption** | A | Current-to-hydrogen efficiency. Not in S1. Real PEM values are usually close to 1 at medium/high load and lower at very low load because of gas crossover | Faraday's law in `pem_model.py` |
| number_of_cells | 300 | cells | **assumption** | A | Cell count is not published. It sets the stack current and voltage split, but not the power or H2 output | `pem_model.py` |
| rated_current_density_a_cm2 | 2.0 | A/cm² | **assumption** | A | Typical modern PEM design value. Sets the cell area | `pem_model.py` |
| operating_temperature_c | 60 | °C | **assumption** | A | Stack temperature (not in S1) | Nernst / Tafel terms, limit check |
| stack_temp_min_c / max_c | 40 / 80 | °C | **assumption** | A | Permitted stack temperature range (not in S1). 80 °C is a common upper limit for perfluorosulfonic-acid membranes | `operating_limits.check_static_conditions` |
| anode_pressure_bar_abs | 1.0 | bar(a) | **assumption** | A | O2 side assumed near atmospheric | `pem_model._reversible_voltage` |
| charge_transfer_coefficient | 0.5 | – | **assumption** | A | Symmetry factor in the Butler–Volmer (asinh) activation term | `pem_model.py` |

### 2.1 Calculated electrolyzer parameters (printed by menu option 1)

| Parameter | Value | Unit | How it is calculated |
|---|---|---|---|
| Rated H2 molar flow | 3.098 | mol/s | 250 Nm³/h ÷ 0.022414 m³/mol ÷ 3600 |
| Rated stack current | 2,013 | A | I = ṅ·2F / (N·η_F) |
| Cell active area | 1,007 | cm² | I_rated / j_rated |
| Reversible cell voltage at 60 °C, 31 bar(a) H2, 1 bar O2 | 1.247 | V | E = 1.229 − 0.9×10⁻³(T − 298.15) + (RT/2F)·ln(p_H2·p_O2^0.5) |
| Target cell voltage at rated load | 1.787 | V | from 48 kWh/kg: V = SEC·η_F·M_H2·3.6×10⁶ / (2F) |
| Target cell voltage at 5 % load | 1.489 | V | from 40 kWh/kg (same relation) |
| Exchange current density i₀ (fitted) | 1.645×10⁻³ | A/cm² | solved with `scipy.optimize.brentq` so the curve passes through both target voltages |
| Area-specific resistance (fitted) | 0.0662 | Ω·cm² | same fit |
| Stack voltage range | 447 – 536 | V | N·V_cell at 5 % and 100 % load |
| Stack DC power at rated load | 1,079 | kW | V_stack · I |
| Auxiliary (BoP) power | 124.0 | kW | 55 kWh/kg × 22.48 kg/h − P_dc/0.97 |
| Rated system (AC) power | 1,236.7 | kW | P_dc/0.97 + P_aux |
| Minimum system power (5 % load) | 170.4 | kW | same relation at 5 % current |
| H2 production at rated load | 22.48 kg/h (539.6 kg/day) | – | Faraday's law |

**Interpretation assumption:** the datasheet gives the stack DC consumption as a range (40–48 kWh/kg) without saying at which loads. This project assumes that **40 kWh/kg applies at minimum load and 48 kWh/kg at rated load (beginning of life)**. This is consistent with electrochemistry, because cell voltage rises with current density. **Auxiliary power** is assumed **constant (124 kW) whenever the electrolyzer runs**. This is conservative and makes low-load operation inefficient.

### 2.2 Parameters NOT available in the manufacturer documentation

| Parameter | Treatment in this project |
|---|---|
| Operating (stack) voltage and current | Calculated from the assumed cell count and the polarization model |
| Number of cells, cell area, current density | Assumption (300 cells, 2.0 A/cm²) |
| Faraday efficiency | Assumption (0.99) |
| Maximum current | Taken as the rated current (100 % load) |
| Voltage operating range | Calculated (447–536 V) |
| Stack operating temperature and its limits | Assumption (60 °C; 40–80 °C) |
| Rated electrical power (kW) | Not stated directly. Calculated as 1,236.7 kW AC from the system SEC |
| Start-up time and ramp rate | Not published for the HyLYZER-250. Not modelled (1-hour time steps). For context only: S2 reports ~10 min black start, < 10 s from standby to full load and a 10 %/s ramp for the *different* Siemens SILYZER 200 |
| Degradation | S1 footnote: system consumption rises about 1 % per year (≥ 8,500 h/yr). Not modelled (beginning-of-life performance) |
| O&M cost | No reliable source for this machine in Pakistan. Set to 0 PKR/kg by default (user-editable) |

### 2.3 Physical constants (in `modules/pem_model.py`)

| Constant | Value | Source |
|---|---|---|
| Faraday constant F | 96,485.33212 C/mol | S9 |
| Gas constant R | 8.314462618 J/(mol·K) | S9 |
| Molar volume, normal conditions (0 °C, 1 atm) | 0.022414 m³/mol | S9 (ideal gas, 101.325 kPa) |
| M(H2), M(O2), M(H2O) | 2.01588, 31.9988, 18.01528 g/mol | standard atomic weights |
| HHV of H2 | 39.39 kWh/kg (141.8 MJ/kg) | calculated from ΔfH°(H2O, l) = −285.83 kJ/mol, S8 |
| LHV of H2 | 33.32 kWh/kg (120.0 MJ/kg) | calculated from ΔfH°(H2O, g) = −241.826 kJ/mol, S8 |
| E⁰ temperature coefficient | −0.9 mV/K | standard engineering approximation (ΔS/2F ≈ −0.85 mV/K) |

---

## 3. `solar_irradiance.csv` – hourly solar resource

| Item | Value |
|---|---|
| Location | Islamabad, Pakistan |
| Latitude / longitude | 33.6844 °N, 73.0479 °E |
| Elevation (MERRA-2 grid-cell average) | 543.83 m |
| Period | 2024-01-01 00:00 to 2024-12-31 23:00 (8,784 hourly values, leap year) |
| Parameter | `ALLSKY_SFC_SW_DWN`: CERES SYN1deg all-sky surface shortwave downward irradiance (global horizontal irradiance, GHI) |
| Units | Wh/m² per hour, which is numerically equal to the mean irradiance in W/m² over that hour |
| Time standard | LST (local solar time) |
| Missing-value flag | −999 (none present in the downloaded year). The code converts any negative value to NaN and then to 0 with a warning |
| Source | NASA POWER Hourly API (S4) |
| Request URL | `https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_SW_DWN,T2M&community=RE&longitude=73.0479&latitude=33.6844&start=20240101&end=20241231&format=CSV&time-standard=LST` |
| Retrieval date | 23 December 2026 |
| Processing | The NASA header was removed; YEAR/MO/DY/HR were combined into `datetime_lst`; T2M was downloaded but dropped because the model does not use it |

Columns: `datetime_lst` (YYYY-MM-DD HH:MM), `ghi_w_m2` (W/m²). Type: **reference (dataset)**.
Used in: `solar_model.load_irradiance` and `solar_model.profile_from_irradiance` (solar input Mode B).
The default demonstration day is **2024-05-28**, the sunniest day of May 2024 in the dataset (8.54 kWh/m² daily total).

PV conversion (Mode B): **P_PV [kW] = G [W/m²] × A [m²] × η_PV × PR / 1000**

| Parameter | Default | Type | File |
|---|---|---|---|
| PV area A | 8,000 m² | assumption. Sized so peak PV power (~1.3 MW) is close to the electrolyzer rating (1.24 MW) | `economic_assumptions.csv` |
| Module efficiency η_PV | 0.21 | assumption (typical mono-crystalline module) | same |
| Performance ratio PR | 0.80 | assumption (typical system losses: temperature, inverter, wiring, soiling) | same |

The user can change all three values at run time. GHI is horizontal irradiance and is used without tilt transposition. This is a simplification (see the README limitations).

---

## 4. `electricity_tariff.csv` – grid electricity price (Pakistan)

**Applicable consumer category:** a 1.24 MW electrolyzer plant would be supplied at 11 kV. This falls under industrial tariff **B-3, "For All Loads up to 5000 kW (at 11,33 kV)"**, which is a Time-of-Use (TOU) tariff. Islamabad is served by **IESCO**.

| Parameter | Value | Unit | Type | Source | Purpose | Used in |
|---|---|---|---|---|---|---|
| tariff_category | B-3 Industrial TOU | – | reference | S5 | Consumer category | display |
| notification | S.R.O. No. 279(I)/2026 (Feb 2026) | – | reference | S5 | Legal basis of rates | display |
| peak_rate_pkr_kwh | 35.68 | PKR/kWh | reference | S5 (cross-checked with S5b) | Energy charge in peak hours | `grid_model.GridTariff.price` |
| offpeak_rate_pkr_kwh | 23.67 | PKR/kWh | reference | S5 (cross-checked with S5b) | Energy charge in off-peak hours | same |
| fixed_charge_pkr_kw_month | 1,250 | PKR/kW/month | reference | S5 | Fixed (demand) charge | `grid_model.fixed_charge_cost`, `optimization.py` |
| fixed_charge_min_fraction_of_sanctioned_load | 0.25 | – | reference | S5 (IESCO guide note: fixed charges are billed on 25 % of sanctioned load or actual MDI, whichever is higher) | Minimum billed demand | same |
| peak_start/end_hour_dec_feb | 17 – 21 | hour | reference | S6 | Peak window Dec–Feb (5–9 pm) | `grid_model.is_peak` |
| peak_start/end_hour_mar_may | 18 – 22 | hour | reference | S6 | Peak window Mar–May (6–10 pm) | same |
| peak_start/end_hour_jun_aug | 19 – 23 | hour | reference | S6 | Peak window Jun–Aug (7–11 pm) | same |
| peak_start/end_hour_sep_nov | 18 – 22 | hour | reference | S6 | Peak window Sep–Nov (6–10 pm) | same |
| billing_days_per_month | 30 | days | **assumption** | A | Pro-rates the monthly fixed charge to the simulated period | `grid_model.fixed_charge_cost` |

**Tariff assumptions and exclusions**
* Rates are the "applicable variable charges" before taxes. **GST, electricity duty, fuel-price and quarterly adjustments, PTV fee and other surcharges are not included.**
* The sanctioned load is assumed equal to the electrolyzer's rated system power (1,236.7 kW).
* The fixed charge is applied only when grid electricity is actually used during the period (solar-only operation is assumed to be off-grid).
* Peak windows are applied in local clock hours. NASA data are in local solar time. LST differs from PKT (UTC+5) by about 8 minutes at this longitude, plus the equation-of-time variation (up to about ±16 min). This offset is ignored.
* Tariffs change often. Check the current IESCO/NEPRA notification before reusing these numbers.

---

## 5. `economic_assumptions.csv` – other economic inputs

| Parameter | Value | Unit | Type | Source | Purpose | Used in |
|---|---|---|---|---|---|---|
| water_price_pkr_per_1000_gal | 480 | PKR / 1,000 imperial gal | **assumption (proxy)** | S7 | Water cost. This is the reported Islamabad **domestic metered** rate (≤ 5,000 gal). No published per-volume industrial rate was found, so it is used as a proxy. Converted to 105.6 PKR/m³ (1 imperial gal = 4.54609 L) | `economic_model.py`, `optimization.py` |
| solar_marginal_cost_pkr_kwh | 0 | PKR/kWh | **assumption** | A | Marginal operating cost of PV electricity. **Zero marginal cost does not mean solar electricity is free.** The PV capital cost is simply outside the operating-cost boundary. Enter a PV LCOE here to include it | `economic_model.py`, `optimization.py` |
| om_cost_pkr_per_kg_h2 | 0 | PKR/kg | **assumption (excluded)** | A | O&M cost. Excluded by default because no reliable machine- or country-specific figure was found | same |
| pv_area_m2_default | 8,000 | m² | assumption | A | Default PV area (Mode B) | `main.py` |
| pv_efficiency_default | 0.21 | – | assumption | A | Default module efficiency | `main.py` |
| pv_performance_ratio_default | 0.80 | – | assumption | A | Default performance ratio | `main.py` |

---

## 6. `plant_reference_data.csv` – industrial benchmark: Energiepark Mainz

| Item | Value |
|---|---|
| Plant | Energiepark Mainz, Mainz (Hechtsheim), Germany. Partners: Stadtwerke Mainz, Linde, Siemens, RheinMain University of Applied Sciences |
| Technology | PEM electrolysis, 3 × Siemens SILYZER 200, connected to an 8 MW wind farm and the 20 kV grid |
| Why chosen | One of the few PEM plants whose **measured** monthly energy use and hydrogen output (from trailer weighing records) are publicly documented |

| Parameter | Value | Unit | Type | Source | Purpose | Used in |
|---|---|---|---|---|---|---|
| number_of_stacks | 3 | – | reference | S2 | Plant description | `validation.py` |
| continuous_power_per_unit_mw | 1.3 | MW | rated | S2 | Converts Mainz average power into a load fraction | `validation.plant_benchmark` |
| peak_power_per_unit_mw / total_peak_power_mw | 2.1 / 6.3 | MW | rated | S2 | Plant description | display |
| h2_output_pressure_mpa | 3.5 | MPa | rated | S2 | Plant description | display |
| h2_storage_kg | 1,000 | kg | rated | S2 | Plant description | display |
| target_annual_output_t | 200 | t/yr | **planned target** | S2 | Design target. **Not** a measured production | display only |
| sep2015_power_consumption_mwh | 432.5 | MWh | **measured** | S2 (whole-plant grid-operator meter) | Measured energy input | `validation.py` |
| sep2015_trailer_h2_t | 6.51 | t | **measured** | S2 (truck-trailer weighing documents) | Measured hydrogen output | `validation.py` |
| sep2015_storage_difference_kg | 10.1 | kg | **measured** | S2 | Change in storage inventory | `validation.py` |
| sep2015_h2_nm3 | 72,526 | Nm³ | reported (derived by plant team) | S2 | Cross-check of the Nm³ conversion | `validation.py` |
| sep2015_h2_hhv_mwh | 256.9 | MWh | reported (derived) | S2 | Cross-check of the HHV value | `validation.py` |
| sep2015_utilization_factor_hhv | 0.594 | – | reported (derived) | S2 | Measured plant efficiency, HHV basis | `validation.py` |
| sep2015_operating_hours | 146 | h | measured (as reported) | S2 | Average-load estimate (432.5 MWh / 146 h ≈ 2.96 MW). The exact definition of these hours is not stated in S2, so the derived load fraction is approximate | `validation.py` |

**Calculated from the Mainz data:** measured plant SEC = 432,500 kWh / 6,520.1 kg = **66.3 kWh/kg**. Average load ≈ 2.96 MW / 3.9 MW continuous = **76 %**.

**Rated vs. reported vs. measured vs. simulated production**

| Term | Meaning | Example in this project |
|---|---|---|
| Rated production capacity | Nameplate maximum output | HyLYZER-250: 250 Nm³/h = 539 kg/day; Mainz: 6.3 MW peak, 200 t/yr target |
| Reported production | Figure published by the operator, possibly derived from measurements | Mainz Sep-2015: 72,526 Nm³, 256.9 MWh HHV |
| Actual measured production | Direct measurement | Mainz Sep-2015: 6.51 t weighed in trailers + 10.1 kg storage change |
| Simulated production | Output of this Python model | e.g. 539.6 kg/day at full load; 194.9 kg on 2024-05-28 solar-only |

No measured operating data were found for the HyLYZER-250 itself. The Cummins datasheet values are **rated / beginning-of-life manufacturer specifications**, not plant measurements.

---

## 7. Generated data (results folder)

Files in `results/tables/` and `results/graphs/` are **simulation-generated results**, not reference data. `results/sample_run_output.txt` is a complete terminal transcript for the default case (2024-05-28, 8,000 m² PV, 100 % setpoint, optimization target 269.8 kg).
