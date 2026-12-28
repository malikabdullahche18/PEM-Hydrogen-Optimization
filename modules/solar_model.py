"""Solar electricity input. Both modes return the same DataFrame format:
columns: time (datetime), hour (0-23), month (1-12), solar_kw.
"""
import pandas as pd

from modules.data_loader import DataFileError, read_csv_checked

IRRADIANCE_FILE = "solar_irradiance.csv"


def pv_power_kw(irradiance_w_m2, area_m2, efficiency, performance_ratio):
    """P_PV = G * A * eta_PV * PR, converted from W to kW."""
    return irradiance_w_m2 * area_m2 * efficiency * performance_ratio / 1000.0


def _profile(times, solar_kw):
    times = pd.to_datetime(pd.Series(times)).reset_index(drop=True)
    return pd.DataFrame({"time": times, "hour": times.dt.hour, "month": times.dt.month,
                         "solar_kw": pd.Series(solar_kw, dtype=float).reset_index(drop=True)})


def profile_from_direct_input(values_kw, start_date="2024-06-01", start_hour=0):
    """Mode A: user-entered solar electrical power, one value per hour."""
    if not values_kw:
        raise ValueError("At least one solar power value is required")
    if any(v < 0 for v in values_kw):
        raise ValueError("Solar power cannot be negative")
    start = pd.Timestamp(start_date) + pd.Timedelta(hours=start_hour)
    times = pd.date_range(start, periods=len(values_kw), freq="h")
    return _profile(times, values_kw)


def load_irradiance():
    df = read_csv_checked(IRRADIANCE_FILE, ["datetime_lst", "ghi_w_m2"])
    df["time"] = pd.to_datetime(df["datetime_lst"], errors="coerce")
    df["ghi_w_m2"] = pd.to_numeric(df["ghi_w_m2"], errors="coerce")
    df.loc[df["ghi_w_m2"] < 0, "ghi_w_m2"] = float("nan")   # NASA POWER uses -999 for missing
    bad = df["time"].isna().sum()
    if bad:
        raise DataFileError(f"{IRRADIANCE_FILE}: {bad} rows have an invalid timestamp")
    return df[["time", "ghi_w_m2"]]


def profile_from_irradiance(start_date, days, area_m2, efficiency, performance_ratio):
    """Mode B: hourly irradiance (NASA POWER) converted to PV electrical power."""
    if area_m2 <= 0 or not 0 < efficiency <= 1 or not 0 < performance_ratio <= 1:
        raise ValueError("PV area must be > 0; efficiency and PR must be between 0 and 1")
    data = load_irradiance()
    start = pd.Timestamp(start_date)
    end = start + pd.Timedelta(days=days)
    sel = data[(data["time"] >= start) & (data["time"] < end)].copy()
    if len(sel) != 24 * days:
        raise DataFileError(f"Irradiance data for {start.date()} + {days} day(s) is incomplete "
                            f"({len(sel)} of {24 * days} hours found). Data covers "
                            f"{data['time'].min().date()} to {data['time'].max().date()}.")
    missing = sel["ghi_w_m2"].isna().sum()
    if missing:
        print(f"  Warning: {missing} missing irradiance values set to 0 W/m2.")
        sel["ghi_w_m2"] = sel["ghi_w_m2"].fillna(0.0)
    profile = _profile(sel["time"], pv_power_kw(sel["ghi_w_m2"].values, area_m2,
                                                efficiency, performance_ratio))
    profile["ghi_w_m2"] = sel["ghi_w_m2"].values
    return profile
