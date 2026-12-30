"""Built-in dimensional unit registry for sot_pkg.quantities (FR-04).

Separates:
  - Gauge vs absolute pressure (barg vs bara, with 'bar g'/'bar a' aliases)
  - Electrical vs thermal power (MWe/kWe/We/GWe vs MWth/kWth/Wth/GWth, plus generic power W/kW/MW)
  - Mole fraction (mol%, mol_fraction, ppm_mol), mass fraction (wt%, mass_fraction, ppmw),
    and volume fraction (vol%, vol_fraction, ppmv), while preserving generic concentration (%, ppm, ppb, fraction)
"""

__all__ = ["_u", "_BUILTIN_LIST", "BUILTIN_UNITS"]


def _u(unit, dimension, si_unit, scale, offset=0.0, kind="linear", ref=None, aliases=()):
    return {
        "unit": unit,
        "dimension": dimension,
        "si_unit": si_unit,
        "scale": float(scale),
        "offset": float(offset),
        "kind": kind,
        "ref": ref,
        "aliases": list(aliases),
    }


_BUILTIN_LIST = [
    # Pressure (SI: Pa)
    _u("Pa", "pressure", "Pa", 1.0),
    _u("kPa", "pressure", "Pa", 1e3),
    _u("MPa", "pressure", "Pa", 1e6),
    _u("bar", "pressure", "Pa", 1e5),
    _u("psi", "pressure", "Pa", 6894.757293168),
    _u("atm", "pressure", "Pa", 101325.0),
    # Absolute pressure
    _u("Paa", "pressure", "Pa", 1.0, kind="absolute", ref="absolute"),
    _u("kPaa", "pressure", "Pa", 1e3, kind="absolute", ref="absolute"),
    _u("MPaa", "pressure", "Pa", 1e6, kind="absolute", ref="absolute"),
    _u("bara", "pressure", "Pa", 1e5, kind="absolute", ref="absolute", aliases=("bar a", "bar(a)")),
    _u("psia", "pressure", "Pa", 6894.757293168, kind="absolute", ref="absolute"),
    # Gauge pressure
    _u("Pag", "pressure", "Pa", 1.0, kind="absolute", ref="gauge"),
    _u("kPag", "pressure", "Pa", 1e3, kind="absolute", ref="gauge"),
    _u("MPag", "pressure", "Pa", 1e6, kind="absolute", ref="gauge"),
    _u("barg", "pressure", "Pa", 1e5, kind="absolute", ref="gauge", aliases=("bar g", "bar(g)")),
    _u("psig", "pressure", "Pa", 6894.757293168, kind="absolute", ref="gauge"),
    # Delta pressure (pressure drop)
    _u("dPa", "pressure", "Pa", 1.0, kind="delta", aliases=("delta_Pa",)),
    _u("dkPa", "pressure", "Pa", 1e3, kind="delta", aliases=("delta_kPa",)),
    _u("dbar", "pressure", "Pa", 1e5, kind="delta", aliases=("delta_bar",)),
    _u("dpsi", "pressure", "Pa", 6894.757293168, kind="delta", aliases=("delta_psi",)),
    # Length (SI: m)
    _u("m", "length", "m", 1.0),
    _u("mm", "length", "m", 1e-3),
    _u("um", "length", "m", 1e-6, aliases=("µm", "micron", "microns", "micrometer", "micrometers", "micrometre", "micrometres")),
    _u("cm", "length", "m", 1e-2),
    _u("km", "length", "m", 1e3),
    _u("in", "length", "m", 0.0254),
    _u("ft", "length", "m", 0.3048),
    _u("yd", "length", "m", 0.9144),
    _u("mi", "length", "m", 1609.344),
    _u("mil", "length", "m", 2.54e-5),
    # Area (SI: m2)
    _u("m2", "area", "m2", 1.0),
    _u("mm2", "area", "m2", 1e-6),
    _u("cm2", "area", "m2", 1e-4),
    _u("ft2", "area", "m2", 0.09290304),
    _u("in2", "area", "m2", 0.00064516),
    # Volume (SI: m3)
    _u("m3", "volume", "m3", 1.0),
    _u("L", "volume", "m3", 1e-3),
    _u("mL", "volume", "m3", 1e-6),
    _u("ft3", "volume", "m3", 0.028316846592),
    _u("gal", "volume", "m3", 0.003785411784),
    _u("bbl", "volume", "m3", 0.158987294928),
    # Temperature — absolute (SI: K)
    _u("K", "temperature", "K", 1.0, offset=0.0, kind="absolute"),
    _u("degC", "temperature", "K", 1.0, offset=273.15, kind="absolute", aliases=("°C", "C")),
    _u("degF", "temperature", "K", 5.0 / 9.0, offset=459.67 * 5.0 / 9.0, kind="absolute", aliases=("°F", "F")),
    _u("degR", "temperature", "K", 5.0 / 9.0, offset=0.0, kind="absolute", aliases=("°R", "R")),
    # Temperature — delta (SI: dK)
    _u("dK", "temperature", "dK", 1.0, offset=0.0, kind="delta", aliases=("delta_K", "ΔK")),
    _u("ddegC", "temperature", "dK", 1.0, offset=0.0, kind="delta", aliases=("delta_degC", "Δ°C", "dC")),
    _u("ddegF", "temperature", "dK", 5.0 / 9.0, offset=0.0, kind="delta", aliases=("delta_degF", "Δ°F", "dF")),
    # Mass (SI: kg)
    _u("kg", "mass", "kg", 1.0),
    _u("g", "mass", "kg", 1e-3),
    _u("mg", "mass", "kg", 1e-6),
    _u("t", "mass", "kg", 1e3, aliases=("tonne", "tonnes")),
    _u("Mt", "mass", "kg", 1e9, aliases=("megatonne", "megatonnes", "Mt_CO2")),
    _u("lb", "mass", "kg", 0.45359237, aliases=("lbm",)),
    # Mass flow (SI: kg/s)
    _u("kg/s", "mass_flow", "kg/s", 1.0),
    _u("kg/h", "mass_flow", "kg/s", 1.0 / 3600.0),
    _u("t/h", "mass_flow", "kg/s", 1000.0 / 3600.0),
    _u("t/d", "mass_flow", "kg/s", 1000.0 / 86400.0),
    _u("Mt/yr", "mass_flow", "kg/s", 1e9 / (365.25 * 86400.0)),
    _u("lb/h", "mass_flow", "kg/s", 0.45359237 / 3600.0),
    _u("lb/s", "mass_flow", "kg/s", 0.45359237),
    # Volumetric flow (SI: m3/s)
    _u("m3/s", "volumetric_flow", "m3/s", 1.0),
    _u("m3/h", "volumetric_flow", "m3/s", 1.0 / 3600.0),
    _u("L/s", "volumetric_flow", "m3/s", 1e-3),
    _u("L/min", "volumetric_flow", "m3/s", 1e-3 / 60.0),
    _u("gpm", "volumetric_flow", "m3/s", 0.003785411784 / 60.0),
    _u("cfm", "volumetric_flow", "m3/s", 0.028316846592 / 60.0),
    # Density (SI: kg/m3)
    _u("kg/m3", "density", "kg/m3", 1.0),
    _u("g/cm3", "density", "kg/m3", 1000.0),
    _u("lb/ft3", "density", "kg/m3", 16.01846337396),
    # Velocity (SI: m/s)
    _u("m/s", "velocity", "m/s", 1.0),
    _u("ft/s", "velocity", "m/s", 0.3048),
    _u("km/h", "velocity", "m/s", 1.0 / 3.6),
    _u("mph", "velocity", "m/s", 0.44704),
    # Energy (SI: J)
    _u("J", "energy", "J", 1.0),
    _u("kJ", "energy", "J", 1e3),
    _u("MJ", "energy", "J", 1e6),
    _u("GJ", "energy", "J", 1e9),
    _u("Wh", "energy", "J", 3600.0),
    _u("kWh", "energy", "J", 3.6e6),
    _u("BTU", "energy", "J", 1055.05585262),
    # Power — generic (SI: W)
    _u("W", "power", "W", 1.0),
    _u("kW", "power", "W", 1e3),
    _u("MW", "power", "W", 1e6),
    _u("GW", "power", "W", 1e9),
    _u("BTU/h", "power", "W", 1055.05585262 / 3600.0),
    _u("hp", "power", "W", 745.69987158227),
    # Power — electrical (SI: We, distinct from thermal_power)
    _u("We", "electrical_power", "We", 1.0),
    _u("kWe", "electrical_power", "We", 1e3),
    _u("MWe", "electrical_power", "We", 1e6, aliases=("MW(e)", "MWe_net", "MWe_gross")),
    _u("GWe", "electrical_power", "We", 1e9),
    # Power — thermal (SI: Wth, distinct from electrical_power)
    _u("Wth", "thermal_power", "Wth", 1.0),
    _u("kWth", "thermal_power", "Wth", 1e3),
    _u("MWth", "thermal_power", "Wth", 1e6, aliases=("MW(th)", "MWt")),
    _u("GWth", "thermal_power", "Wth", 1e9),
    # Apparent power (SI: VA)
    _u("VA", "apparent_power", "VA", 1.0),
    _u("kVA", "apparent_power", "VA", 1e3),
    _u("MVA", "apparent_power", "VA", 1e6),
    # Specific heat (SI: J/(kg*K))
    _u("J/(kg*K)", "specific_heat", "J/(kg*K)", 1.0),
    _u("kJ/(kg*K)", "specific_heat", "J/(kg*K)", 1e3, aliases=("kJ/(kg*dK)",)),
    _u("BTU/(lb*degF)", "specific_heat", "J/(kg*K)", 4186.8),
    # Time (SI: s)
    _u("s", "time", "s", 1.0),
    _u("min", "time", "s", 60.0),
    _u("h", "time", "s", 3600.0),
    _u("d", "time", "s", 86400.0),
    _u("yr", "time", "s", 31557600.0),
    # Force (SI: N)
    _u("N", "force", "N", 1.0),
    _u("kN", "force", "N", 1e3),
    _u("lbf", "force", "N", 4.4482216152605),
    _u("kip", "force", "N", 4448.2216152605),
    # Mole fraction (SI: mol_fraction) — distinct from mass_fraction and volume_fraction
    _u("mol_fraction", "mole_fraction", "mol_fraction", 1.0, aliases=("mol/mol",)),
    _u("mol%", "mole_fraction", "mol_fraction", 1e-2, aliases=("mole%", "mol_pct")),
    _u("ppm_mol", "mole_fraction", "mol_fraction", 1e-6, aliases=("ppmm", "mol_ppm")),
    _u("ppb_mol", "mole_fraction", "mol_fraction", 1e-9),
    # Mass fraction (SI: mass_fraction) — distinct from mole_fraction and volume_fraction
    _u("mass_fraction", "mass_fraction", "mass_fraction", 1.0, aliases=("kg/kg", "wt_fraction")),
    _u("wt%", "mass_fraction", "mass_fraction", 1e-2, aliases=("mass%", "wt_pct", "w/w%")),
    _u("ppmw", "mass_fraction", "mass_fraction", 1e-6, aliases=("ppm_wt", "ppm_mass", "mg/kg")),
    _u("ppbw", "mass_fraction", "mass_fraction", 1e-9),
    # Volume fraction (SI: vol_fraction) — distinct from mole_fraction and mass_fraction
    _u("vol_fraction", "volume_fraction", "vol_fraction", 1.0, aliases=("m3/m3",)),
    _u("vol%", "volume_fraction", "vol_fraction", 1e-2, aliases=("v/v%", "vol_pct")),
    _u("ppmv", "volume_fraction", "vol_fraction", 1e-6, aliases=("ppm_vol", "vol_ppm")),
    _u("ppbv", "volume_fraction", "vol_fraction", 1e-9),
    # Legacy unqualified concentration (SI: fraction) — kept for backward compatibility
    _u("fraction", "concentration", "fraction", 1.0),
    _u("%", "concentration", "fraction", 1e-2, aliases=("pct",)),
    _u("ppm", "concentration", "fraction", 1e-6),
    _u("ppb", "concentration", "fraction", 1e-9),
    # Electrical
    _u("V", "voltage", "V", 1.0),
    _u("mV", "voltage", "V", 1e-3),
    _u("kV", "voltage", "V", 1e3),
    _u("A", "current", "A", 1.0),
    _u("mA", "current", "A", 1e-3),
    _u("kA", "current", "A", 1e3),
    _u("Hz", "frequency", "Hz", 1.0),
    _u("kHz", "frequency", "Hz", 1e3),
    _u("MHz", "frequency", "Hz", 1e6),
    # Currency (GBP)
    _u("GBP", "currency", "GBP", 1.0, aliases=("£", "gbp")),
    _u("kGBP", "currency", "GBP", 1e3, aliases=("£k", "GBP_k")),
    _u("MGBP", "currency", "GBP", 1e6, aliases=("£M", "GBP_M")),
    # Dimensionless
    _u("1", "dimensionless", "1", 1.0, aliases=("ratio",)),
]

BUILTIN_UNITS = {entry["unit"]: entry for entry in _BUILTIN_LIST}
