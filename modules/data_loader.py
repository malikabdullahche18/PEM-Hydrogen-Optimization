"""Shared CSV loading with basic validation."""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PARAMETER_COLUMNS = ["parameter", "value", "unit", "data_type", "source"]


class DataFileError(Exception):
    """Raised when a data file is missing or malformed."""


def read_csv_checked(filename, required_columns):
    path = DATA_DIR / filename
    if not path.exists():
        raise DataFileError(f"Data file not found: {path}")
    try:
        df = pd.read_csv(path)
    except Exception as exc:
        raise DataFileError(f"Could not read {path.name}: {exc}") from exc
    missing = [c for c in required_columns if c not in df.columns]
    if missing:
        raise DataFileError(f"{path.name} is missing columns: {missing}")
    if df.empty:
        raise DataFileError(f"{path.name} contains no rows")
    return df


def load_parameter_table(filename):
    """Return the full parameter table (for display) as a DataFrame."""
    return read_csv_checked(filename, PARAMETER_COLUMNS)


def load_parameters(filename, required=()):
    """Return {parameter: value}; numeric values are converted to float."""
    table = load_parameter_table(filename)
    params = {}
    for name, value in zip(table["parameter"], table["value"]):
        number = pd.to_numeric(value, errors="coerce")
        params[name] = value if pd.isna(number) else float(number)
    missing = [p for p in required if p not in params]
    if missing:
        raise DataFileError(f"{filename} is missing parameters: {missing}")
    bad = [p for p in required if not isinstance(params[p], float)]
    if bad:
        raise DataFileError(f"{filename} has non-numeric values for: {bad}")
    return params
