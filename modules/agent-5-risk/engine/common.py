import math
import numpy as np
import pandas as pd

SCHEMA_VERSION = "1.0"
DISCLAIMER = ("Exposed asset value is the total value of assets located where the forecast meets the "
              "selected rainfall criterion. It is NOT expected financial loss, damage, or realised loss.")
HYPOTHETICAL = "HYPOTHETICAL SCENARIO: a scalar perturbation of forecast values, not a physically simulated atmospheric event."
UNITS = {"rainfall": "mm per 24 h period", "probability": "0-1", "asset_value": "reporting currency (default INR)",
         "distance": "km", "lead_time": "hours from forecast issue"}


class RiskInputError(ValueError):
    """Raised for invalid user input (mapped to HTTP 422)."""


def clean(o):
    """Recursively convert numpy/pandas scalars to JSON-safe Python values (NaN -> None)."""
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, np.ndarray): return clean(o.tolist())
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating, float)):
        return None if (math.isnan(o) or math.isinf(o)) else float(o)
    if o is pd.NA or o is pd.NaT: return None
    return o
