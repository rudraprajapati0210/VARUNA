import hashlib
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

from ingestion.fetch import root
from regimes.rules import classify


def split(d):
    if (
        d.duplicated(["lat", "lon", "issued_at"]).any()
        or not (
            (d.valid_at - d.issued_at == pd.Timedelta(hours=24))
            & (d.lead_h == 24)
            & (d.source == "GFS")
            & (d.issued_at.dt.hour == 0)
        ).all()
    ):
        raise ValueError("incompatible cycle")
    y = d.issued_at.dt.year
    a, b, c = d[y <= 2022], d[y == 2023], d[y == 2024]
    if (
        not a.valid_at.max() < b.issued_at.min()
        or not b.valid_at.max() < c.issued_at.min()
    ):
        raise ValueError("overlap")
    return a, b, c


def score(y, p):
    e = p - y
    a, b = y >= 64.5, p >= 64.5
    h = int((a & b).sum())
    return {
        "n": len(y),
        "mae": float(abs(e).mean()),
        "rmse": float(np.sqrt((e**2).mean())),
        "bias": float(e.mean()),
        "pod": h / int(a.sum()) if a.any() else None,
        "far": 1 - h / int(b.sum()) if b.any() else None,
        "csi": h / int((a | b).sum()) if (a | b).any() else None,
    }


def fit(d):
    d = d.copy()
    d["regime"] = [
        "|".join(classify(*v)) for v in zip(d.region_mean, d.wet_fraction, d.raw)
    ]
    d["widespread"] = (d.wet_fraction >= 0.75).astype(int)
    d["south"] = (d.lat < 22).astype(int)
    d["intensity"] = np.where(
        d.observed >= 64.5, "heavy+", np.where(d.observed >= 2.5, "wet", "light/dry")
    )
    a, _b, c = split(d)
    bias = float((a.observed - a.raw).mean())
    d["mean_bias"] = (d.raw + bias).clip(lower=0)
    base = ["raw", "lat", "lon"]
    features = base + ["region_mean", "wet_fraction", "widespread"]
    opts = {"n_estimators": 80, "min_samples_leaf": 25, "random_state": 42, "n_jobs": 1}
    models = {}
    for key, cols in [("global_ml", base), ("regime_ml", features)]:
        model = RandomForestRegressor(**opts).fit(a[cols], a.observed)
        d[key] = model.predict(d[cols]).clip(0)
        models[key] = model
    names = ["raw", "mean_bias", *models]
    _, v, test = split(d)

    def compare(frame):
        return {n: score(frame.observed, frame[n]) for n in names}

    validation = compare(v)
    selected = min(names, key=lambda n: validation[n]["mae"])
    c = test.copy()
    c["corrected"] = c.regime_ml
    c["selected_mm"] = c[selected]
    # Forecast-only strata. No replay targets enter this explanation.
    bins = [0, 2.5, 10, 30, 64.5, float("inf")]

    def strata(frame):
        return (
            frame.regime.str.split("|", regex=False).str[0]
            + "/"
            + pd.cut(frame.raw, bins, right=False).astype(str)
        )

    errors = (a.observed - a.raw).groupby(strata(a))
    c["analog_group"] = strata(c)
    c["analog_count"] = c.analog_group.map(errors.size()).fillna(0).astype(int)
    c["analog_residual_mm"] = c.analog_group.map(errors.mean()).where(
        c.analog_count >= 25
    )
    c["regime_ablation_delta_mm"] = c.corrected - c.global_ml
    q = float(np.quantile(abs(v.observed - v.regime_ml), 0.9, method="higher"))
    c["lower"] = (c.corrected - q).clip(lower=0)
    c["upper"] = c.corrected + q
    report = {
        "event_counts": {
            k: int((frame.observed >= 64.5).sum())
            for k, frame in [("train", a), ("validation", v), ("test", c)]
        },
        "train_n": len(a),
        "validation": validation,
        "test": compare(c),
        "selected": selected,
        "training_residual_mm": bias,
        "importance": dict(zip(features, models["regime_ml"].feature_importances_)),
        "coverage": float(c.observed.between(c.lower, c.upper).mean()),
        "groups": {
            k: {str(label): compare(frame) for label, frame in c.groupby(k)}
            for k in ["south", "regime", "intensity", "lead_h", "source"]
        },
    }
    labels = a.observed >= 64.5
    c["p_heavy"] = np.nan
    if min(labels.sum(), (~labels).sum()) >= 20:
        clf = RandomForestClassifier(**opts).fit(a[features], labels)
        models["event"] = clf
        c["p_heavy"] = clf.predict_proba(c[features])[:, 1]
        event = c.observed >= 64.5
        report["brier"] = float(((event.astype(float) - c.p_heavy) ** 2).mean())
        freq, prob = calibration_curve(event, c.p_heavy, n_bins=6)
        report["reliability"] = [prob.tolist(), freq.tolist()]
    return c.drop(columns=["south", "intensity", "widespread"]), report, models


def plot(c, r):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(4, 2, figsize=(12, 14), layout="constrained")
    a, b, h, e, f, g, i, j = axes.flat
    c.groupby("issued_at")[["raw", "corrected", "observed"]].mean().plot(
        ax=a, rot=20, title="Daily footprint mean (mm)"
    )
    b.scatter(c.observed, c.corrected, s=3)
    b.plot([0, c.observed.max()], [0, c.observed.max()], "k--")
    b.set(xlabel="PERSIANN (mm)", ylabel="Regime RF (mm)")
    for k in ["raw", "corrected"]:
        h.hist(c[k] - c.observed, bins=50, label=k, alpha=0.55)
    h.legend()
    h.set(xlabel="Error (mm)", ylabel="Count")
    e.scatter(c.raw, c.corrected - c.observed, s=3)
    e.axhline(0)
    e.set(xlabel="Raw (mm)", ylabel="RF residual (mm)")
    f.barh(list(r["importance"]), list(r["importance"].values()))
    f.set(title="Impurity importance")
    for ax, items in [(g, r["groups"]["regime"]), (j, {"All points": r["test"]})]:
        pd.DataFrame(
            {k: {n: m["mae"] for n, m in v.items()} for k, v in items.items()}
        ).T.plot.barh(ax=ax, xlabel="Test MAE (mm)")
    if "reliability" in r:
        i.plot(*r["reliability"], "o-")
        i.plot([0, 1], [0, 1], "--")
        i.set(xlabel="Experimental event estimate", ylabel="Observed fraction")
    else:
        i.set(title="Insufficient events for probability model")
    fig.suptitle("GFS 00 UTC +24 h  |  Gujarat footprint  |  15–31 August 2024")
    fig.savefig("evaluation/results.png")


if __name__ == "__main__":
    c, r, m = fit(pd.read_parquet(root / "pairs.parquet"))
    version = (
        "rf1-"
        + hashlib.sha256(
            (root / "manifest.json").read_bytes()
            + Path(__file__).read_bytes()
            + Path("regimes/rules.py").read_bytes()
            + Path("preprocessing/pair.py").read_bytes()
        ).hexdigest()[:12]
    )
    r["version"] = version
    target = Path(os.getenv("WEATHER_MODEL_DIR", "models"))
    target.mkdir(exist_ok=True)
    joblib.dump((r, m), target / (version + ".joblib"))
    Path("fixtures/metrics.json").write_text(json.dumps(r, indent=2, allow_nan=False))
    c.to_json(
        "fixtures/replay.json", orient="records", date_format="iso", double_precision=6
    )
    plot(c, r)
    print(r["test"], r["selected"], r.get("brier"), r["coverage"])
