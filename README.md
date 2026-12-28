# Python-Based Economic Optimization of a Hybrid Solar-Grid Powered PEM Hydrogen Production System

**CHE-226 Programming and Data Science · Final Project · Group 1**
School of Chemical and Materials Engineering (SCME), National University of Sciences and Technology (NUST), Islamabad

## Team and contributions

| Member | Modules | Responsibility |
|---|---|---|
| Malik Muhammad Abdullah | `modules/pem_model.py`, `modules/optimization.py` | PEM electrochemical model (polarization curve, `brentq` calibration, Faraday's law) and the MILP least-cost scheduler (`scipy.optimize.milp`, HiGHS) |
| Muhammad Mustafa Zuberi | `modules/material_balance.py`, `modules/validation.py` | Water / H₂ / O₂ material balance and comparison with the datasheet and the Energiepark Mainz plant |
| Sheherbano Usman | `modules/scenario_comparison.py`, `modules/operating_limits.py` | Solar-only, grid-only and hybrid simulation; minimum/maximum load and constraint checks |
| Zahra Hasan | `modules/economic_model.py`, `modules/data_loader.py` | Operating-cost model (energy, demand charge, water) and validated CSV loading |
| Zara Fatima | `modules/solar_model.py`, `modules/grid_model.py` | Solar input Modes A/B (NASA POWER irradiance) and the IESCO B-3 time-of-use tariff with hybrid allocation |
| Radhia Khalil | `main.py`, `visualization/graphs.py` | Terminal menu and program flow, six Matplotlib graphs |

Course knowledge units: KU-03.03 Material balance with reaction · KU-11.04 Engineering economics · KU-01.08 Data science and machine learning (data handling and error analysis; no ML model is used) · KU-10.01 Process dynamics (hour-by-hour operation, each hour treated as quasi-steady-state).

## Quick start

```powershell
pip install -r requirements.txt
```
```powershell
python main.py
```
Then choose **2** (press Enter to accept the defaults), **6** (compare strategies), **7** (optimize), **8** (material balance), **9** (validation), **10** (graphs) and **11** (export). The `results/` folder (graphs and tables) is created automatically the first time you run the program.

## Key results (default case, 28 May 2024, Islamabad)

| | Solar-only | Grid-only | Hybrid | Optimized (target 269.8 kg) |
|---|---|---|---|---|
| H₂ produced (kg) | 194.93 | 539.63 | 539.63 | 269.84 |
| Total operating cost (PKR) | 308.94 | 814,309.38 | 550,385.24 | 114,057.75 |
| H₂ cost (PKR/kg) | 1.58 | 1,509.01 | 1,019.93 | 422.69 |

Hydrogen at rated load: 539.63 kg/day vs 539 kg/day in the datasheet (+0.12 %). The model is compared with manufacturer specifications and published plant data; it has **not** been experimentally validated. Costs are operating costs only (no capital cost).

---

A terminal-based Chemical Engineering simulation. It models a real PEM electrolyzer (**Cummins HyLYZER-250**) powered by solar PV and the Pakistani grid in **Islamabad**. It evaluates the technical and economic performance of three operating strategies, and it finds the least-cost hourly operating schedule with a mixed-integer linear program in SciPy.

---

## 1. Project overview

The program takes hourly solar availability (typed in by the user, or calculated from NASA POWER irradiance data). It then simulates a PEM electrolyzer whose voltage-current behaviour is calibrated against the manufacturer's datasheet. Every hour it calculates power, current, voltage, hydrogen, water and oxygen flows, and it applies the equipment's operating limits. Electricity is costed with the official IESCO/NEPRA B-3 industrial time-of-use tariff, which gives a hydrogen production cost in PKR/kg. An optimizer then decides, hour by hour, how hard to run the electrolyzer and how much grid power to buy so that a hydrogen target is met at minimum cost.

Every input is labelled as **reference data**, **measured data**, **calculated value** or **engineering assumption**. Full traceability is in [DATA_GUIDE.md](DATA_GUIDE.md).

## 2. Problem statement

Green hydrogen from water electrolysis needs large amounts of electricity. Solar power in Pakistan is abundant but intermittent. Grid power is available around the clock but expensive, and its price changes with the time of day. An electrolyzer also cannot run at any power: it has a minimum load, a rated maximum, and an efficiency that changes with load. The engineering question is:

> *For a given solar resource, tariff and electrolyzer, which operating strategy produces the required hydrogen at the lowest operating cost, without violating equipment limits?*

## 3. Project objectives

1. Collect real PEM electrolyzer, solar, tariff and plant data from traceable sources.
2. Build a physically consistent electrochemical model (Faraday's law, polarization curve, P = V·I) calibrated to a real machine.
3. Enforce real operating limits (minimum/maximum load, current, voltage, temperature, pressure).
4. Perform a hydrogen material balance (2 H₂O → 2 H₂ + O₂).
5. Compare solar-only, grid-only and hybrid operation technically and economically.
6. Minimise operating cost for a hydrogen production target using SciPy optimization.
7. Compare the model with manufacturer specifications and measured plant data.

## 4. Relevance to Chemical Engineering

| Chemical Engineering topic | Where it appears |
|---|---|
| Electrochemical reaction engineering | Faraday's law, Nernst equation, activation and ohmic overpotentials |
| Material balances with reaction | Stoichiometric water, H₂ and O₂ balance; actual vs. theoretical water intake |
| Energy balances and efficiency | Specific energy consumption, HHV/LHV efficiency, rectifier and balance-of-plant losses |
| Process operation and constraints | Turndown (minimum load), rated capacity, pressure/temperature limits |
| Process economics | Operating cost, utility tariffs, cost per kg of product |
| Process optimization | Mixed-integer linear programming for scheduling |

## 5. How the system works

```
 Solar input (Mode A: kW typed in | Mode B: NASA GHI -> P_PV = G·A·η·PR)
                        │  hourly solar_kw
                        ▼
 Power management ── solar first, grid supplements (hybrid) ── tariff price per hour
                        │  requested power
                        ▼
 Operating limits ── OFF below 5 % load, capped at rated power, constraint checks
                        │  electrolyzer AC power
                        ▼
 PEM model ── invert P_ac(I) -> stack current -> V_cell, V_stack, H2 (Faraday)
                        │
          ┌─────────────┼───────────────┐
          ▼             ▼               ▼
  Material balance   Economics      Optimization (MILP)
  (H2O, O2, H2)      (PKR/kg)       least-cost schedule
          └─────────────┼───────────────┘
                        ▼
          Terminal tables, graphs, CSV export
```

## 6. System architecture and workflow

1. **Start-up**: `main.py` loads the five CSV files, builds the electrolyzer model and calibrates its polarization curve.
2. **Solar input** (menu 2): the user chooses Mode A or Mode B. Both produce the same hourly table (`time, hour, month, solar_kw`).
3. **Simulation** (menu 3–6): each hour, the scenario logic decides the requested power. `operating_limits` applies the limits, `pem_model` calculates the operating point, and `grid_model` supplies the tariff.
4. **Post-processing**: `material_balance`, `economic_model` and `scenario_comparison.summarize` produce the totals.
5. **Optimization** (menu 7): `optimization.optimize_dispatch` solves the MILP. The resulting schedule is then re-evaluated with the full nonlinear model.
6. **Validation, graphs, export** (menu 9–11).

## 7. Mathematical equations

**Electrical power (stack, DC):** P_dc = V_stack · I, with V_stack = N_cells · V_cell. Every cell in the series stack carries the same current I.

**AC power drawn from the supply:** P_ac = P_dc / η_rect + P_aux  (η_rect = 0.97 from the datasheet; P_aux = 124 kW, derived).

**Cell voltage (polarization curve):**

V_cell(j) = E_rev + (R·T / (α·F)) · asinh( j / (2·i₀) ) + ASR · j,  with j = I / A_cell (A/cm²)

E_rev = 1.229 − 0.9×10⁻³ (T − 298.15) + (R·T / 2F) · ln( p_H2 · p_O2^0.5 )

i₀ and ASR are **fitted** (SciPy `brentq`) so that the curve reproduces the datasheet DC consumption: 40 kWh/kg at 5 % load and 48 kWh/kg at 100 % load.

**Faraday's law (whole stack):** ṅ_H2 = N_cells · η_F · I / (2F)  [mol/s]

**Hydrogen mass flow:** ṁ_H2 = ṅ_H2 · M_H2 · 3600  [kg/h], M_H2 = 2.01588×10⁻³ kg/mol

**Normal volume:** V̇_H2 = ṅ_H2 · 0.022414 · 3600  [Nm³/h, 0 °C, 1 atm]

**Specific energy consumption:** SEC = E_electric / m_H2  [kWh/kg]. The *system* SEC uses AC energy and the *stack* SEC uses DC energy.

**Energy efficiency** (both bases are reported; **HHV is the main basis** because the Mainz benchmark uses it):
η_HHV = m_H2 · 39.39 / E_electric,  η_LHV = m_H2 · 33.32 / E_electric

**Link between SEC and cell voltage:** SEC_stack = V_cell · 2F / (η_F · M_H2 · 3.6×10⁶). So 48 kWh/kg ⇔ 1.787 V/cell and 40 kWh/kg ⇔ 1.489 V/cell.

**PV power (Mode B):** P_PV = G · A · η_PV · PR / 1000  [kW]

**Grid supplement:** P_grid = max(0, P_required − P_solar_used)

**Material balance:** water reacted = 8.936 · m_H2 (≈ 9), O₂ = 7.936 · m_H2 (≈ 8).

**Cost:** Hydrogen cost = Total operating cost / Total hydrogen produced  [PKR/kg]

## 8. Description of each Python module

| File | Purpose |
|---|---|
| `main.py` | Terminal menu, user input validation, formatted output, export |
| `modules/data_loader.py` | Reads and validates CSV files (missing file, missing columns, non-numeric values) |
| `modules/pem_model.py` | `PEMElectrolyzer` class: calibration, polarization curve, Faraday's law, operating point, power→current inversion |
| `modules/solar_model.py` | Mode A (direct kW) and Mode B (irradiance → PV power); one common output format |
| `modules/grid_model.py` | B-3 TOU tariff (seasonal peak windows, fixed charge) and hybrid solar/grid allocation |
| `modules/operating_limits.py` | Minimum/maximum load dispatch, current/voltage/temperature/pressure checks |
| `modules/material_balance.py` | Stoichiometric H₂O/H₂/O₂ balance and actual water intake |
| `modules/economic_model.py` | Solar, grid energy, grid fixed charge, water and O&M costs; cost per kg |
| `modules/scenario_comparison.py` | Hourly simulation of the three scenarios and summary table |
| `modules/optimization.py` | MILP least-cost dispatch (`scipy.optimize.milp`) |
| `modules/validation.py` | Comparison with the Cummins datasheet and Energiepark Mainz measurements |
| `visualization/graphs.py` | Six Matplotlib graphs saved to `results/graphs/` |

## 9. The two solar input modes

| | Mode A – direct input | Mode B – irradiance CSV |
|---|---|---|
| User supplies | Solar electrical power (kW) for each hour, comma-separated, plus the date and clock hour of the first value | Start date (2024), number of days (1–31), PV area, module efficiency, performance ratio |
| Calculation | Used directly | P_PV = G·A·η_PV·PR / 1000 using NASA POWER hourly GHI for Islamabad |
| Output | `time, hour, month, solar_kw` | `time, hour, month, solar_kw` (+ `ghi_w_m2`) |

The date is needed in Mode A because the tariff's peak hours depend on the season. Example Mode A entry (starting 09:00): `10,20,35,45`.

## 10. Electrolyzer operating limits

| Limit | Value | Basis |
|---|---|---|
| Minimum load | 5 % of rated current → 170.4 kW AC | Datasheet |
| Maximum load | 100 % → 1,236.7 kW AC | Datasheet (power calculated) |
| Maximum stack current | 2,013 A | Calculated (Faraday + assumed 300 cells) |
| Stack voltage range | 447 – 536 V | Calculated |
| Stack temperature | 40 – 80 °C (operating point 60 °C) | Assumption |
| Maximum H₂ pressure | 30 barg | Datasheet |

Behaviour:
* Requested power **below 170.4 kW → electrolyzer OFF** (status `OFF (below minimum load)`). In solar-only mode this power is reported as excess solar.
* Requested power **above rated → capped** at 1,236.7 kW (`RUNNING (capped at rated power)`), and the surplus is reported as excess solar.
* Every running hour is checked against the current and voltage limits, and the static conditions (temperature, pressure) are checked at start-up. Any violation is printed in the `Constraints` column and counted in the summary. It is never hidden.
* In **hybrid** mode the grid tops the power up to the setpoint, so the electrolyzer never has to switch off for lack of power.

## 11. Hydrogen material balance

Overall reaction: **2 H₂O → 2 H₂ + O₂**

| Quantity | Basis |
|---|---|
| H₂ produced | From the PEM model (Faraday's law) |
| Water reacted (theoretical) | 8.936 kg H₂O / kg H₂ (exact molar masses; ≈ 9) |
| O₂ produced | 7.936 kg O₂ / kg H₂ (≈ 8) |
| Mass in / mass out / error | Water in = H₂ + O₂ out. The error is ~0 %, which confirms the stoichiometry |
| **Actual potable water intake** | 1.35 L/Nm³ H₂ (mid-point of the datasheet's 1.2–1.5 L/Nm³). The reverse-osmosis plant rejects part of the feed. The reject/losses are reported separately |

Theoretical reaction water (0.80 L/Nm³) matches the datasheet's demineralised-water figure (0.8 L/Nm³). The larger potable intake (≈ 15 kg/kg H₂) is the amount that must actually be bought and is the basis for the water cost.

## 12. The three operating scenarios

The same electrolyzer, the same solar profile and the same tariff are used in every scenario.

| Scenario | Rule |
|---|---|
| **A – Solar-only** | Electrolyzer follows available PV power. It is OFF below minimum load and capped at rated power. No grid connection, so no fixed charge |
| **B – Grid-only** | Runs at the user setpoint (default 100 %) every hour from the grid. No PV |
| **C – Hybrid** | Solar used first; grid supplies the remainder up to the setpoint. If solar exceeds the setpoint, the extra free solar is absorbed up to rated power |

Calculated for each: total, solar and grid electricity; excess solar; H₂, water and O₂; SEC; HHV and LHV efficiency; each cost component; total cost; PKR/kg.

## 13. Economic analysis methodology

| Cost item | Calculation | Default data |
|---|---|---|
| Solar electricity | solar kWh × marginal cost | 0 PKR/kWh (assumption) |
| Grid energy | Σ grid kWh × TOU price of that hour | 35.68 (peak) / 23.67 (off-peak) PKR/kWh |
| Grid fixed charge | 1,250 PKR/kW/month × max(MDI, 25 % of sanctioned load) × (days / 30) | IESCO B-3 |
| Water | potable intake (m³) × 105.6 PKR/m³ | Proxy tariff (assumption) |
| O&M | kg H₂ × O&M PKR/kg | 0 (excluded; no reliable data) |
| **Total operating cost** | sum of the above | |
| **H₂ cost** | Total operating cost / H₂ produced | PKR/kg |

* **No double counting:** solar and grid energy are costed separately, and only for the energy that actually reaches the electrolyzer. Unused (excess) solar is not counted as consumption.
* **Zero marginal cost of solar ≠ free solar.** PV panels have a capital and generation cost. This project calculates *operating* cost only. To include PV cost, enter a PV LCOE in `economic_assumptions.csv` (`solar_marginal_cost_pkr_kwh`).
* Capital costs of the electrolyzer and PV, taxes, and tariff surcharges are outside the scope.

## 14. Optimization methodology

`modules/optimization.py` formulates and solves a **mixed-integer linear program** with `scipy.optimize.milp` (HiGHS solver).

**Decision variables (each hour t):** P_t electrolyzer AC power, s_t solar used, g_t grid purchased, h_t hydrogen produced, u_t ∈ {0,1} on/off. One additional variable D is the billed maximum grid demand.

**Objective:** minimise Σ_t ( price_t·g_t + c_solar·s_t + c_var·h_t ) + (1,250 · T/24 / 30) · D
(c_var = water + O&M cost per kg)

**Constraints**
* Power balance: P_t = s_t + g_t
* Solar availability: 0 ≤ s_t ≤ P_PV,t (the remainder is curtailed; no export)
* Operating window: P_min·u_t ≤ P_t ≤ P_max·u_t (OFF, or between 5 % and 100 % load)
* Hydrogen production curve: h_t ≤ a_k·P_t + b_k·u_t for 8 secant segments of the model's H₂-vs-power curve. The curve is concave, so these secants give an exact piecewise-linear lower approximation
* Demand: g_t ≤ D, D ≥ 25 % of sanctioned load
* Production target: Σ_t h_t ≥ target
* Optional: grid disabled (g_t = 0) for a solar-only optimization

The resulting schedule is **re-evaluated with the full nonlinear model**. Because the secants lie below the true curve, the re-evaluated H₂ is always slightly *above* the target. If the target exceeds the maximum achievable production, the program says so and does not solve. The horizon is limited to 168 h (7 days).

## 15. Model validation methodology

`validation.py` compares the model with two kinds of published reference data and reports % differences:

| Comparison | Model | Reference | Diff. | Nature |
|---|---|---|---|---|
| H₂ at rated load (kg/day) | 539.6 | 539 (datasheet) | +0.12 % | Independent check of Faraday + Nm³→kg |
| Stack DC SEC at rated / 5 % load | 48 / 40 | 48 / 40 | 0 % | **Calibration points** (agree by construction) |
| System SEC at rated load | 55.0 | ≤ 55 | 0 % | **Calibration point** |
| Derived aux power vs installed | 124.0 kW | 125 kVA | −0.8 % | Consistency check |
| Reaction water per Nm³ | 0.804 L | 0.8 L (demin) | +0.5 % | Independent stoichiometry check |
| Plant SEC (model rated / 76 % load) | 55.0 / 55.4 | 66.3 kWh/kg measured, Mainz Sep-2015 | −17 % / −16 % | Different plant, see below |
| Efficiency, HHV (model rated) | 71.6 % | 59.4 % measured, Mainz | +21 % | Different plant |
| Mainz Nm³ / HHV from weighed mass | 72,495 Nm³ / 256.8 MWh | 72,526 / 256.9 | −0.04 % | Checks the model's conversion constants |

**Why the model is more efficient than Mainz:** Mainz used a 2015 first-generation SILYZER 200, not a HyLYZER. Its meter covers the *whole plant*: hydrogen compression to 22.5 MPa trailers, gas purification, storage, standby and start-up losses. It also ran dynamically on market signals. The model is a beginning-of-life datasheet machine at steady state. A 16–21 % gap is therefore expected, and it shows the scale of real-plant losses.

**The model is compared with manufacturer specifications and published plant data. It has NOT been experimentally validated.**

## 16. Python libraries used

| Library | Use |
|---|---|
| NumPy | Numerical arrays and equations |
| pandas | CSV input/output, tables |
| Matplotlib | Graphs (Agg backend, saved as PNG) |
| SciPy | `optimize.brentq` (calibration and power→current inversion), `optimize.milp` (optimization) |
| Built-ins | `pathlib` |

Tested with Python 3.14.6, NumPy 2.5.5, pandas 3.1.2, Matplotlib 3.11.2 and SciPy 1.18.1. SciPy ≥ 1.9 is required for `milp`.

## 17. Project folder structure

```
Final Project/
│   main.py                       terminal application (entry point)
│   README.md                     this guide
│   DATA_GUIDE.md                 data sources and parameter documentation
│   requirements.txt              Python libraries (pip install -r requirements.txt)
├── data/
│   ├── pem_reference_data.csv    Cummins HyLYZER-250 data + model assumptions
│   ├── solar_irradiance.csv      NASA POWER hourly GHI, Islamabad, 2024
│   ├── plant_reference_data.csv  Energiepark Mainz rated and measured data
│   ├── electricity_tariff.csv    IESCO/NEPRA B-3 TOU tariff
│   └── economic_assumptions.csv  water price, solar/O&M cost, PV defaults
├── modules/
│   ├── data_loader.py   pem_model.py   solar_model.py   grid_model.py
│   ├── operating_limits.py   material_balance.py   economic_model.py
│   └── optimization.py   scenario_comparison.py   validation.py
├── visualization/
│   └── graphs.py
└── results/                      created when the program runs
    ├── tables/                   exported CSV results
    └── graphs/                   saved PNG graphs
```

`data_loader.py` and `economic_assumptions.csv` were added to the suggested structure so that CSV validation is written only once and non-tariff economic inputs are kept separate from the official tariff.

## 18. Installation

```powershell
python --version
```
```powershell
pip install numpy pandas matplotlib scipy
```

## 19. How to run

From the project folder:

```powershell
python main.py
```

Press **Enter** at any prompt to accept the default shown in brackets.

## 20. Preparing and using CSV input files

* **Parameter files** (`pem_reference_data.csv`, `electricity_tariff.csv`, `plant_reference_data.csv`, `economic_assumptions.csv`) use the columns `parameter,value,unit,data_type,source`. Edit only the `value` column (for example, a new tariff). Do not rename parameters.
* **`solar_irradiance.csv`** needs the columns `datetime_lst` (`YYYY-MM-DD HH:MM`) and `ghi_w_m2` (W/m²), one row per hour. To use another year or city, download hourly `ALLSKY_SFC_SW_DWN` from NASA POWER (CSV, LST) and convert it to these two columns.
* **Error handling:** a missing file, missing columns, unreadable timestamps, non-numeric parameters or an incomplete date range produce a clear error message instead of a crash. Missing irradiance values (−999) are set to 0 with a warning.

## 21. Terminal menu

| Option | Action |
|---|---|
| 1 | Show datasheet parameters, calculated model parameters, operating limits, benchmark plant, tariff and economic assumptions |
| 2 | Choose solar Mode A or B and the grid/hybrid setpoint (5–100 %) |
| 3 / 4 / 5 | Run solar-only / grid-only / hybrid: hourly table + summary |
| 6 | Run all three and show the comparison table |
| 7 | Optimization: allow grid (y/n), H₂ target (kg) → least-cost schedule |
| 8 | Material balance for every scenario (and the optimized case) |
| 9 | Validation table with % differences and notes |
| 10 | Save the six graphs to `results/graphs/` |
| 11 | Export hourly and summary CSV tables to `results/tables/` |
| 12 | Exit |

If no solar input has been selected, options 3–11 use the default (Mode B, 2024-05-28, 8,000 m², η = 0.21, PR = 0.80).

## 22. Generated results and graphs

**Sample results**: default case, 2024-05-28 (clear day, 11,484 kWh PV available), 100 % setpoint. Simulation-generated.

| | Solar-only | Grid-only | Hybrid | Optimized (target 269.8 kg) |
|---|---|---|---|---|
| Operating hours | 12 | 24 | 24 | 15 |
| Electricity used (kWh) | 10,948 | 29,680 | 29,680 | 15,031 |
| – of which solar / grid | 10,948 / 0 | 0 / 29,680 | 11,106 / 18,574 | 11,019 / 4,012 |
| H₂ produced (kg) | 194.9 | 539.6 | 539.6 | 269.8 |
| Water reacted / O₂ (kg) | 1,742 / 1,547 | 4,823 / 4,283 | 4,823 / 4,283 | 2,411 / 2,142 |
| SEC (kWh/kg) | 56.2 | 55.0 | 55.0 | 55.7 |
| Efficiency HHV (%) | 70.1 | 71.6 | 71.6 | 70.7 |
| Total operating cost (PKR) | 309 | 814,309 | 550,385 | 114,058 |
| **H₂ cost (PKR/kg)** | **1.6** | **1,509** | **1,020** | **423** |

Interpretation:
* Solar-only is almost free *at the margin*, because only water is paid for. It produces only 36 % as much H₂ as the grid cases, and PV capital cost is not included.
* The hybrid saves 32 % per kg compared with grid-only, because 37 % of its energy is free PV.
* For a 270 kg target, the optimizer uses all useful daylight solar. It adds a small, *flat* off-peak grid draw (~448 kW) in the early morning and late afternoon, and it never runs in the evening peak (35.68 PKR/kWh). The flat grid draw keeps the billed demand (fixed charge) low. The result is 423 PKR/kg, 58 % less than the full-day hybrid.

**Graphs** (`results/graphs/`):
1. `1_solar_power_vs_time.png`: available PV power with the electrolyzer's minimum and rated power lines.
2. `2_hydrogen_production_vs_time.png`: kg/h for each scenario (and the optimized schedule).
3. `3_solar_grid_contributions.png`: stacked solar/grid supply to the electrolyzer (optimized case if available, otherwise hybrid).
4. `4_hydrogen_cost_comparison.png`: PKR/kg per scenario.
5. `5_electricity_consumption_comparison.png`: solar and grid kWh per scenario.
6. `6_operating_load_vs_time.png`: load (% of rated current) with the minimum-load line.

**Tables** (`results/tables/`): `scenario_comparison.csv`, `hourly_*.csv` (every hour: power split, current, stack voltage, load, H₂, tariff, status, constraint check), `validation.csv`, and `pem_performance_curve.csv` (V, P, H₂, SEC and efficiency from 5 % to 100 % load).

## 23. Data sources and references

Full details, URLs and parameter-by-parameter traceability: **[DATA_GUIDE.md](DATA_GUIDE.md)**.

1. Cummins Inc. / Hydrogenics, *HyLYZER-200/250 specification sheet*, Bulletin 5676516 (2021). https://www.cummins.com/sites/default/files/2021-08/cummins-hylyzer-250-specsheet.pdf
2. Kopp M., Stiller C., Scheffer K., Aichinger J., Scheppat B., *Energiepark Mainz: operational and economical analysis…*, presentation, Garching, 1 March 2016. https://iea.blob.core.windows.net/assets/imports/events/140/EnergygieparkMainzoperationalandeconomicalanalysisoftheworldwidelargestpowertogasplantwithPEMelectrolysis.pdf
3. Kopp M. et al. (2017), *Energiepark Mainz: Technical and economic analysis of the worldwide largest Power-to-Gas plant with PEM electrolysis*, Int. J. Hydrogen Energy 42(19), 13311–13320. https://doi.org/10.1016/j.ijhydene.2016.12.145 (background only)
4. NASA POWER Project, hourly API, `ALLSKY_SFC_SW_DWN`, Islamabad 2024, retrieved 23-12-2026. https://power.larc.nasa.gov/
5. IESCO, *Tariff Guide*, S.R.O. 279(I)/2026. https://iesco.com.pk/index.php/tariff-guide
6. NEPRA decision TCD-01 (PESCO, 05-03-2025), seasonal peak hours. https://nepra.org.pk/consumer%20affairs/cad/Authority%20Decisions/PESCO/2025/04%20Apr/TCD-01%20PESCO%20&%20KHALID%20AYUB%2005-03-2025%20973.pdf
7. Geo News, Islamabad water charges (proxy water price). https://www.geo.tv/latest/534736-water-charges-increased-massively-for-islamabad-residents
8. NIST Chemistry WebBook, Water (enthalpies of formation). https://webbook.nist.gov/cgi/cbook.cgi?ID=C7732185
9. NIST CODATA constants. https://physics.nist.gov/cuu/Constants/

## 24. Engineering assumptions and limitations

**Assumptions** (all listed in DATA_GUIDE.md with their reasons)
* Cell count 300, current density 2.0 A/cm², Faraday efficiency 0.99, stack temperature 60 °C (limits 40–80 °C), O₂ side at 1 bar, α = 0.5.
* Datasheet DC consumption: 40 kWh/kg is taken to apply at minimum load and 48 kWh/kg at rated load.
* Constant auxiliary power (124 kW) whenever running. This is conservative at low load.
* Water price: Islamabad domestic metered rate used as a proxy; mid-point potable intake 1.35 L/Nm³.
* Solar marginal cost 0 PKR/kWh; O&M excluded; no PV export or net metering; excess solar is curtailed.
* PV: GHI on a horizontal plane with constant η and PR (no tilt, no temperature model).
* Sanctioned load = rated system power; tariff excludes taxes and surcharges; 30-day billing month.

**Limitations**
* Hourly quasi-steady-state model: start-up time, ramp rates, standby losses and thermal dynamics are not modelled.
* Beginning-of-life performance; stack degradation (~1 %/yr per datasheet) is ignored.
* The voltage/current split depends on the assumed cell count. Power, H₂ output and SEC do not, because they are fixed by the datasheet calibration.
* Polarization parameters are fitted to two datasheet points, not to a measured polarization curve.
* Operating-cost basis only: no CAPEX, so this is not a levelized cost of hydrogen (LCOH).
* The benchmark plant uses a different electrolyzer and includes downstream equipment.

## 25. Future improvements

* Add CAPEX and an annualized levelized cost of hydrogen (LCOH) with PV and electrolyzer sizing optimization.
* Model hydrogen storage and a time-varying demand profile.
* Tilted-plane PV model with cell-temperature correction using NASA T2M data.
* Load-dependent Faraday efficiency (gas crossover), degradation, and start-up/standby energy.
* Calibrate against a measured polarization curve if a manufacturer provides one.

## 26. Quick start summary

```powershell
pip install numpy pandas matplotlib scipy
```
```powershell
python main.py
```
Then choose **2** (accept defaults), **6** (compare), **7** (optimize), **10** (graphs) and **11** (export).
