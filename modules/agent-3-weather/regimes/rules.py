def classify(mean, wet, local):
    # Pilot footprint, not an all-India monsoon index
    coverage = "widespread" if wet >= 0.75 else "scattered" if wet >= 0.25 else "sparse"
    return (
        [coverage]
        + (["wet regional forecast"] if mean >= 10 else [])
        + (["heavy or above"] if local >= 64.5 else [])
    )


def explain(row):
    return {
        "labels": row["regime"].split("|"),
        "region": "Gujarat bounding grid including adjacent waters",
        "method": "GFS daily forecast footprint v1",
        "wet_fraction": row["wet_fraction"],
        "mean_mm": row["region_mean"],
        "confidence": None,
        "explanation": "Coverage counts sampled points with at least 2.5 mm in 24 hours. These labels describe forecast patterns only.",
    }
