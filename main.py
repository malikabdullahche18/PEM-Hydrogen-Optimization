"""Hybrid Solar-Grid PEM Hydrogen Production - terminal application."""
from pathlib import Path

import pandas as pd

from modules.data_loader import DataFileError, load_parameter_table
from modules.economic_model import load_economic_assumptions
from modules.grid_model import GridTariff
from modules.material_balance import material_balance
from modules.operating_limits import check_static_conditions, limits_table
from modules.optimization import MAX_HOURS, max_achievable_h2, optimize_dispatch
from modules.pem_model import PEMElectrolyzer
from modules.scenario_comparison import SCENARIOS, compare_scenarios, simulate_scenario, summarize
from modules.solar_model import profile_from_direct_input, profile_from_irradiance
from modules.validation import validation_table
from visualization.graphs import generate_all

TABLE_DIR = Path(__file__).resolve().parent / "results" / "tables"
DEFAULT_DATE, DEFAULT_DAYS = "2024-05-28", 1
pd.options.display.float_format = "{:,.2f}".format
pd.options.display.width = 200
pd.options.display.max_columns = 30

HOURLY_COLUMNS = {"time": "Time", "solar_available_kw": "Solar avail (kW)", "electrolyzer_kw": "Electrolyzer (kW)",
                  "solar_used_kw": "Solar used (kW)", "grid_kw": "Grid (kW)", "excess_solar_kw": "Excess solar (kW)",
                  "load_percent": "Load (%)", "h2_kg": "H2 (kg/h)", "price_pkr_kwh": "Tariff (PKR/kWh)",
                  "status": "Status", "constraint_check": "Constraints"}
SUMMARY_LABELS = {
    "operating_hours_h": "Operating hours (h)", "total_electricity_kwh": "Total electricity (kWh)",
    "solar_electricity_kwh": "Solar electricity used (kWh)", "grid_electricity_kwh": "Grid electricity (kWh)",
    "excess_solar_kwh": "Excess (unused) solar (kWh)", "h2_produced_kg": "Hydrogen produced (kg)",
    "water_reacted_kg": "Water reacted, stoichiometric (kg)", "potable_water_intake_kg": "Potable water intake (kg)",
    "o2_produced_kg": "Oxygen produced (kg)", "sec_kwh_per_kg": "Specific energy consumption (kWh/kg)",
    "efficiency_hhv_percent": "Energy efficiency, HHV (%)", "efficiency_lhv_percent": "Energy efficiency, LHV (%)",
    "solar_electricity_cost_pkr": "Solar electricity cost (PKR)", "grid_energy_cost_pkr": "Grid energy cost (PKR)",
    "grid_fixed_charge_pkr": "Grid fixed charge, pro-rated (PKR)", "water_cost_pkr": "Water cost (PKR)",
    "om_cost_pkr": "O&M cost (PKR)", "total_operating_cost_pkr": "Total operating cost (PKR)",
    "h2_cost_pkr_per_kg": "Hydrogen production cost (PKR/kg)", "constraint_violations": "Constraint violations (h)"}


def heading(text):
    print("\n" + "=" * 78 + f"\n  {text}\n" + "=" * 78)


def ask_float(prompt, default=None, low=None, high=None):
    while True:
        raw = input(f"{prompt}" + (f" [{default}]" if default is not None else "") + ": ").strip()
        if raw == "" and default is not None:
            return float(default)
        try:
            value = float(raw)
        except ValueError:
            print("  Please enter a number.")
            continue
        if (low is not None and value < low) or (high is not None and value > high):
            print(f"  Value must be between {low:g} and {high:,.2f}.")
            continue
        return value


def ask_choice(prompt, options, default):
    while True:
        raw = input(f"{prompt} [{default}]: ").strip().lower() or default
        if raw in options:
            return raw
        print(f"  Choose one of: {', '.join(options)}")


def ask_date(prompt, default):
    while True:
        raw = input(f"{prompt} [{default}]: ").strip() or default
        try:
            return pd.Timestamp(raw).strftime("%Y-%m-%d")
        except ValueError:
            print("  Use the format YYYY-MM-DD.")


def print_hourly(hourly):
    table = hourly[list(HOURLY_COLUMNS)].rename(columns=HOURLY_COLUMNS)
    table["Time"] = pd.to_datetime(table["Time"]).dt.strftime("%m-%d %H:%M")
    if len(table) > 48:
        print(f"  (showing first 48 of {len(table)} hours - use option 11 to export all)")
        table = table.head(48)
    print(table.to_string(index=False))


def print_summary(summary_df):
    table = summary_df.T.rename(index=SUMMARY_LABELS)
    print(table.to_string())


class App:
    def __init__(self):
        self.model = PEMElectrolyzer()
        self.tariff = GridTariff()
        self.economics = load_economic_assumptions()
        self.profile = None
        self.solar_description = ""
        self.setpoint = 1.0
        self.hourly = {}
        self.summary = None
        self.optimization = None
        problems = check_static_conditions(self.model)
        if problems:
            print("WARNING - operating condition outside permitted range: " + "; ".join(problems))

    # ---------- solar input ----------
    def ensure_profile(self):
        if self.profile is None:
            e = self.economics
            print(f"  No solar input selected - using default: NASA POWER {DEFAULT_DATE}, "
                  f"{e['pv_area_m2_default']:.0f} m2, eta {e['pv_efficiency_default']}, PR {e['pv_performance_ratio_default']}")
            self.profile = profile_from_irradiance(DEFAULT_DATE, DEFAULT_DAYS, e["pv_area_m2_default"],
                                                   e["pv_efficiency_default"], e["pv_performance_ratio_default"])
            self.solar_description = f"Mode B (default), {DEFAULT_DATE}, 1 day"

    def select_solar_input(self):
        heading("SELECT SOLAR INPUT METHOD")
        print("  A - Direct solar electrical power input (kW per hour)")
        print("  B - Solar irradiance CSV (NASA POWER, Islamabad 2024) -> P_PV = G x A x eta_PV x PR")
        mode = ask_choice("Select mode (a/b)", ["a", "b"], "b")
        if mode == "a":
            date = ask_date("Date of the first hour (sets the TOU tariff season)", "2024-06-01")
            start_hour = int(ask_float("Clock hour of the first value (0-23)", 0, 0, 23))
            while True:
                raw = input("Enter solar power values in kW separated by commas (one per hour): ").strip()
                try:
                    values = [float(v) for v in raw.replace(";", ",").split(",") if v.strip()]
                    self.profile = profile_from_direct_input(values, date, start_hour)
                    break
                except ValueError as exc:
                    print(f"  Invalid input ({exc}). Example: 0,0,50,300,800,1200")
            self.solar_description = f"Mode A, {len(values)} h starting {date} {start_hour:02d}:00"
        else:
            e = self.economics
            date = ask_date("Start date (2024-01-01 to 2024-12-31)", DEFAULT_DATE)
            days = int(ask_float("Number of days (1-31)", DEFAULT_DAYS, 1, 31))
            area = ask_float("PV area (m2)", e["pv_area_m2_default"], 1, 1e7)
            eff = ask_float("PV module efficiency (0-1)", e["pv_efficiency_default"], 0.01, 1)
            pr = ask_float("Performance ratio (0-1)", e["pv_performance_ratio_default"], 0.01, 1)
            try:
                self.profile = profile_from_irradiance(date, days, area, eff, pr)
            except (DataFileError, ValueError) as exc:
                print(f"  ERROR: {exc}")
                return
            self.solar_description = f"Mode B, {date}, {days} day(s), A={area:.0f} m2, eta={eff}, PR={pr}"
        load_pct = ask_float("Grid-only / hybrid operating setpoint (% of rated load, 5-100)", 100, 5, 100)
        self.setpoint = load_pct / 100
        self.hourly, self.summary, self.optimization = {}, None, None
        print(f"\n  Solar input set: {self.solar_description}")
        print(f"  Hours: {len(self.profile)}, total solar energy available: {self.profile['solar_kw'].sum():,.1f} kWh, "
              f"peak: {self.profile['solar_kw'].max():,.1f} kW")

    # ---------- simulations ----------
    def run_single(self, key):
        self.ensure_profile()
        name = SCENARIOS[key]
        heading(f"{name.upper()} SIMULATION  ({self.solar_description})")
        hourly = simulate_scenario(key, self.profile, self.model, self.tariff, self.setpoint)
        self.hourly[name] = hourly
        print_hourly(hourly)
        print()
        print_summary(pd.DataFrame([summarize(name, hourly, self.model, self.tariff, self.economics)]).set_index("scenario"))

    def run_all(self, quiet=False):
        self.ensure_profile()
        hourly, self.summary = compare_scenarios(self.profile, self.model, self.tariff, self.economics, self.setpoint)
        self.hourly.update({SCENARIOS[k]: v for k, v in hourly.items()})
        if not quiet:
            heading(f"SCENARIO COMPARISON  ({self.solar_description}, setpoint {self.setpoint*100:.0f} %)")
            print_summary(self.summary)
            best = self.summary["h2_cost_pkr_per_kg"].idxmin()
            print(f"\n  Lowest operating cost per kg: {best}. Solar electricity is costed at its marginal cost of "
                  f"{self.economics['solar_marginal_cost_pkr_kwh']} PKR/kWh (capital cost of PV not included).")

    def run_optimization(self):
        self.ensure_profile()
        heading("ECONOMIC OPTIMIZATION (MILP, scipy.optimize.milp)")
        if len(self.profile) > MAX_HOURS:
            print(f"  Optimization is limited to {MAX_HOURS} hours; select a shorter solar period.")
            return
        allow_grid = ask_choice("Allow grid electricity? (y/n)", ["y", "n"], "y") == "y"
        limit = max_achievable_h2(self.profile, self.model, allow_grid)
        if limit <= 0:
            print("  No hydrogen can be produced with the selected supply (solar never reaches minimum load).")
            return
        default = round(min(0.5 * limit if allow_grid else 0.9 * limit, limit), 1)
        target = ask_float(f"Hydrogen production target for the period (kg, max {limit:,.1f})", default, 0.1, limit)
        try:
            self.optimization = optimize_dispatch(self.profile, self.model, self.tariff, self.economics,
                                                  target, allow_grid)
        except (ValueError, RuntimeError) as exc:
            print(f"  ERROR: {exc}")
            return
        opt = self.optimization
        self.hourly["Optimized"] = opt["hourly"]
        print_hourly(opt["hourly"])
        print()
        print_summary(pd.DataFrame([opt["summary"]]).set_index("scenario"))
        print(f"\n  Solver status: {opt['message']}")
        print(f"  Target: {target:,.2f} kg | H2 in linearized model: {opt['pwl_h2_kg']:,.2f} kg | "
              f"H2 re-evaluated with full nonlinear model: {opt['summary']['h2_produced_kg']:,.2f} kg")
        print(f"  Optimal objective value: {opt['objective_pkr']:,.0f} PKR")

    def view_material_balance(self):
        if self.summary is None:
            self.run_all(quiet=True)
        heading("HYDROGEN MATERIAL BALANCE   2 H2O -> 2 H2 + O2")
        p = self.model.params
        l_per_nm3 = 0.5 * (p["potable_water_low_l_per_nm3"] + p["potable_water_high_l_per_nm3"])
        names = list(self.summary.index) + (["Optimized"] if self.optimization else [])
        rows = {}
        for name in names:
            h2 = self.hourly[name]["h2_kg"].sum()
            rows[name] = material_balance(h2, l_per_nm3)
        table = pd.DataFrame(rows)
        table.index = ["H2 produced (kg)", "Water reacted (kg)", "O2 produced (kg)", "Total mass in (kg)",
                       "Total mass out (kg)", "Mass balance error (%)", "Potable water intake (kg)",
                       "Water-treatment reject / losses (kg)"]
        print(table.to_string(float_format=lambda v: f"{v:,.4f}" if abs(v) < 1 else f"{v:,.2f}"))
        print("\n  Stoichiometric ratios: 8.94 kg H2O and 7.94 kg O2 per kg H2 (approx. 9 and 8).")
        print(f"  Potable intake uses the datasheet range {p['potable_water_low_l_per_nm3']}-"
              f"{p['potable_water_high_l_per_nm3']} L/Nm3 (mid-point {l_per_nm3} L/Nm3) for the RO treatment plant.")

    def view_validation(self):
        heading("MODEL VALIDATION AGAINST PUBLISHED REFERENCE DATA")
        table = validation_table(self.model)
        print(table.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
        print("\n  Notes:")
        print("  * Calibration points agree by construction and are not independent evidence.")
        print("  * Mainz data are measured whole-plant values for a different electrolyzer (Siemens SILYZER 200,")
        print("    2015) and include compression to trailers, gas cleaning, standby and start-up losses.")
        print("  * The model is compared with manufacturer and published plant data; it is NOT experimentally validated.")

    def view_reference_data(self):
        heading("REFERENCE EQUIPMENT DATA  (data/pem_reference_data.csv)")
        print(load_parameter_table("pem_reference_data.csv").to_string(index=False))
        print("\n  Source codes: S1 = Cummins HyLYZER-200/250 datasheet; A = engineering assumption (see DATA_GUIDE.md)")
        heading("CALCULATED MODEL PARAMETERS")
        print(self.model.summary_table().to_string(index=False, float_format=lambda v: f"{v:,.4g}"))
        heading("OPERATING LIMITS")
        print(pd.DataFrame(limits_table(self.model), columns=["Limit", "Value", "Basis"]).to_string(index=False))
        heading("INDUSTRIAL BENCHMARK  (data/plant_reference_data.csv)")
        print(load_parameter_table("plant_reference_data.csv").to_string(index=False))
        heading("ELECTRICITY TARIFF  (data/electricity_tariff.csv)")
        print(load_parameter_table("electricity_tariff.csv").to_string(index=False))
        heading("ECONOMIC ASSUMPTIONS  (data/economic_assumptions.csv)")
        print(load_parameter_table("economic_assumptions.csv").to_string(index=False))

    def generate_graphs(self):
        self.run_all(quiet=True)
        heading("GENERATING GRAPHS")
        hourly = {name: self.hourly[name] for name in self.summary.index}
        summary = self.summary
        if self.optimization:
            hourly["Optimized"] = self.optimization["hourly"]
            summary = pd.concat([summary, pd.DataFrame([self.optimization["summary"]]).set_index("scenario")])
        for path in generate_all(self.profile, self.model, hourly, summary):
            print(f"  saved {path}")

    def export_results(self):
        self.run_all(quiet=True)
        heading("EXPORTING RESULTS")
        TABLE_DIR.mkdir(parents=True, exist_ok=True)
        files = {"scenario_comparison.csv": self.summary.T.rename(index=SUMMARY_LABELS),
                 "validation.csv": validation_table(self.model),
                 "pem_performance_curve.csv": self.model.performance_curve(20)}
        for name, df in self.hourly.items():
            if name in SCENARIOS.values() or name == "Optimized":
                files[f"hourly_{name.lower().replace('-', '_')}.csv"] = df
        for filename, df in files.items():
            df.to_csv(TABLE_DIR / filename, index=filename == "scenario_comparison.csv", float_format="%.4f")
            print(f"  saved {TABLE_DIR / filename}")


MENU = [
    ("View reference equipment data", "view_reference_data"),
    ("Select solar input method", "select_solar_input"),
    ("Run solar-only simulation", lambda app: app.run_single("solar")),
    ("Run grid-only simulation", lambda app: app.run_single("grid")),
    ("Run hybrid simulation", lambda app: app.run_single("hybrid")),
    ("Run all scenario comparisons", "run_all"),
    ("Run economic optimization", "run_optimization"),
    ("View hydrogen material balance", "view_material_balance"),
    ("View model validation", "view_validation"),
    ("Generate and save graphs", "generate_graphs"),
    ("Export results", "export_results"),
    ("Exit", None),
]


def main():
    heading("ECONOMIC OPTIMIZATION OF A HYBRID SOLAR-GRID POWERED PEM HYDROGEN PRODUCTION SYSTEM")
    try:
        app = App()
    except (DataFileError, ValueError) as exc:
        print(f"Startup failed: {exc}")
        return
    print(f"  Reference electrolyzer: {app.model.name} ({app.model.p_max_kw:,.0f} kW AC rated, "
          f"{app.model.params['rated_h2_production_nm3_h']:.0f} Nm3/h)")
    while True:
        print("\n" + "-" * 40 + "\n  MAIN MENU\n" + "-" * 40)
        for i, (label, _) in enumerate(MENU, 1):
            print(f"  {i:2d}. {label}")
        choice = input("Select an option (1-12): ").strip()
        if not choice.isdigit() or not 1 <= int(choice) <= len(MENU):
            print("  Invalid option. Enter a number from 1 to 12.")
            continue
        label, action = MENU[int(choice) - 1]
        if action is None:
            print("Goodbye.")
            break
        try:
            action(app) if callable(action) else getattr(app, action)()
        except (DataFileError, ValueError, RuntimeError) as exc:
            print(f"  ERROR: {exc}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting.")
