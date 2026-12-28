"""Matplotlib engineering graphs saved to results/graphs."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

GRAPH_DIR = Path(__file__).resolve().parent.parent / "results" / "graphs"
COLORS = {"Solar-only": "#E69F00", "Grid-only": "#0072B2", "Hybrid": "#009E73", "Optimized": "#CC79A7"}
STYLES = {"Solar-only": "-", "Grid-only": "--", "Hybrid": "-", "Optimized": "-."}


def _save(fig, name):
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)
    path = GRAPH_DIR / name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _time_axis(ax, hourly):
    ax.set_xlabel("Time (local solar time)")
    ax.grid(True, alpha=0.3)
    if len(hourly) <= 48:
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%H:%M"))
    ax.figure.autofmt_xdate()


def plot_solar_power(profile, model):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(profile["time"], profile["solar_kw"], color=COLORS["Solar-only"], marker="o", ms=3,
            label="Available solar power")
    ax.axhline(model.p_max_kw, color="k", ls="--", lw=1, label=f"Rated electrolyzer power ({model.p_max_kw:.0f} kW)")
    ax.axhline(model.p_min_kw, color="r", ls=":", lw=1, label=f"Minimum load ({model.p_min_kw:.0f} kW)")
    ax.set_ylabel("Power (kW)")
    ax.set_title("Available Solar Power vs Time")
    ax.legend()
    _time_axis(ax, profile)
    return _save(fig, "1_solar_power_vs_time.png")


def plot_hydrogen_production(hourly_by_name):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for name, df in hourly_by_name.items():
        ax.step(df["time"], df["h2_kg"], where="post", color=COLORS.get(name), ls=STYLES.get(name, "-"),
                lw=2 if name == "Grid-only" else 1.5, label=name)
    ax.set_ylabel("Hydrogen production (kg/h)")
    ax.set_title("Hydrogen Production vs Time")
    ax.legend()
    _time_axis(ax, next(iter(hourly_by_name.values())))
    return _save(fig, "2_hydrogen_production_vs_time.png")


def plot_power_contributions(hourly, title_suffix="Hybrid"):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    width = 1 / 24 * 0.9
    ax.bar(hourly["time"], hourly["solar_used_kw"], width=width, align="edge", color=COLORS["Solar-only"],
           label="Solar used")
    ax.bar(hourly["time"], hourly["grid_kw"], width=width, align="edge", bottom=hourly["solar_used_kw"],
           color=COLORS["Grid-only"], label="Grid")
    ax.step(hourly["time"], hourly["solar_available_kw"], where="post", color="k", lw=1, ls="--",
            label="Solar available")
    ax.set_ylabel("Power (kW)")
    ax.set_title(f"Solar and Grid Electricity Contributions ({title_suffix})")
    ax.legend()
    _time_axis(ax, hourly)
    return _save(fig, "3_solar_grid_contributions.png")


def plot_cost_comparison(summary):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    names = list(summary.index)
    values = summary["h2_cost_pkr_per_kg"].fillna(0).values
    bars = ax.bar(names, values, color=[COLORS.get(n, "grey") for n in names])
    for bar, v, name in zip(bars, values, names):
        label = f"{v:,.0f}" if summary.loc[name, "h2_produced_kg"] > 0 else "no H2"
        ax.annotate(label, (bar.get_x() + bar.get_width() / 2, v), ha="center", va="bottom")
    ax.set_ylabel("Hydrogen production cost (PKR/kg H2)")
    ax.set_title("Hydrogen Production Operating Cost Comparison\n"
                 "(solar at marginal cost; PV and electrolyzer capital costs excluded)", fontsize=10)
    ax.grid(True, axis="y", alpha=0.3)
    return _save(fig, "4_hydrogen_cost_comparison.png")


def plot_electricity_comparison(summary):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    names = list(summary.index)
    ax.bar(names, summary["solar_electricity_kwh"], color=COLORS["Solar-only"], label="Solar")
    ax.bar(names, summary["grid_electricity_kwh"], bottom=summary["solar_electricity_kwh"],
           color=COLORS["Grid-only"], label="Grid")
    ax.set_ylabel("Electricity consumed (kWh)")
    ax.set_title("Electricity Consumption by Source")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)
    return _save(fig, "5_electricity_consumption_comparison.png")


def plot_operating_load(hourly_by_name, model):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for name, df in hourly_by_name.items():
        ax.step(df["time"], df["load_percent"], where="post", color=COLORS.get(name), ls=STYLES.get(name, "-"),
                lw=2 if name == "Grid-only" else 1.5, label=name)
    ax.axhline(model.params["min_load_fraction"] * 100, color="r", ls=":", lw=1, label="Minimum load")
    ax.set_ylabel("Operating load (% of rated current)")
    ax.set_ylim(0, 105)
    ax.set_title("Electrolyzer Operating Load vs Time")
    ax.legend()
    _time_axis(ax, next(iter(hourly_by_name.values())))
    return _save(fig, "6_operating_load_vs_time.png")


def generate_all(profile, model, hourly_by_name, summary):
    """hourly_by_name: {'Solar-only': df, 'Grid-only': df, 'Hybrid': df, optional 'Optimized': df}."""
    contributions = hourly_by_name.get("Optimized", hourly_by_name["Hybrid"])
    return [
        plot_solar_power(profile, model),
        plot_hydrogen_production(hourly_by_name),
        plot_power_contributions(contributions, "Optimized" if "Optimized" in hourly_by_name else "Hybrid"),
        plot_cost_comparison(summary),
        plot_electricity_comparison(summary),
        plot_operating_load(hourly_by_name, model),
    ]
