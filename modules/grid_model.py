"""Grid electricity tariff (NEPRA/IESCO B-3 TOU) and hybrid solar-grid power allocation."""
import numpy as np

from modules.data_loader import load_parameters

TARIFF_FILE = "electricity_tariff.csv"
SEASONS = {"dec_feb": (12, 1, 2), "mar_may": (3, 4, 5), "jun_aug": (6, 7, 8), "sep_nov": (9, 10, 11)}


class GridTariff:
    def __init__(self):
        required = ["peak_rate_pkr_kwh", "offpeak_rate_pkr_kwh", "fixed_charge_pkr_kw_month",
                    "fixed_charge_min_fraction_of_sanctioned_load", "billing_days_per_month"]
        required += [f"peak_{edge}_hour_{s}" for s in SEASONS for edge in ("start", "end")]
        self.params = load_parameters(TARIFF_FILE, required)
        p = self.params
        self.peak_rate = p["peak_rate_pkr_kwh"]
        self.offpeak_rate = p["offpeak_rate_pkr_kwh"]
        self.fixed_charge = p["fixed_charge_pkr_kw_month"]
        self.min_demand_fraction = p["fixed_charge_min_fraction_of_sanctioned_load"]
        self.billing_days = p["billing_days_per_month"]
        self.peak_windows = {m: (int(p[f"peak_start_hour_{s}"]), int(p[f"peak_end_hour_{s}"]))
                             for s, months in SEASONS.items() for m in months}

    def is_peak(self, hour, month):
        start, end = self.peak_windows[int(month)]
        return start <= int(hour) < end

    def price(self, hour, month):
        return self.peak_rate if self.is_peak(hour, month) else self.offpeak_rate

    def prices_for(self, profile):
        return np.array([self.price(h, m) for h, m in zip(profile["hour"], profile["month"])])

    def fixed_charge_cost(self, max_grid_kw, sanctioned_kw, hours):
        """Fixed (demand) charge, billed on max(MDI, 25 % of sanctioned load), pro-rated to the period."""
        if max_grid_kw <= 0:
            return 0.0
        billed_kw = max(max_grid_kw, self.min_demand_fraction * sanctioned_kw)
        return self.fixed_charge * billed_kw * (hours / 24.0) / self.billing_days


def allocate_hybrid(required_kw, solar_available_kw):
    """Solar first, grid supplies the remainder: P_grid = max(0, P_required - P_solar_used)."""
    solar_used = min(required_kw, solar_available_kw)
    grid = max(0.0, required_kw - solar_used)
    excess = solar_available_kw - solar_used
    return solar_used, grid, excess
