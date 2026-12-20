"""What-if engine. Every output is HYPOTHETICAL: parameters perturb forecast
values or inputs; nothing is atmospherically or hydrologically simulated."""
from __future__ import annotations
import copy
import pandas as pd
from engine.common import HYPOTHETICAL, RiskInputError
from engine.pipeline import AnalysisParams, analyze
from engine.portfolio import VULN_LEVELS, validate_rows
from geospatial.geo import nearest_district


def apply_asset_changes(assets: pd.DataFrame, vulnerability_overrides=None, additional_assets=None):
    df = assets.copy(); df["hypothetical_addition"] = False
    for key, level in (vulnerability_overrides or {}).items():
        level = str(level).lower()
        if level not in VULN_LEVELS: raise RiskInputError(f"unknown vulnerability level '{level}'")
        m = df.asset_type == key.split(":", 1)[1].lower() if key.startswith("type:") else df.asset_id == key
        if not m.any(): raise RiskInputError(f"vulnerability override '{key}' matches no asset")
        df.loc[m, "vulnerability"] = level
    if additional_assets:
        add, errs, _ = validate_rows(additional_assets)
        if errs: raise RiskInputError(f"additional_assets invalid: {errs[:5]}")
        clash = set(add.asset_id) & set(df.asset_id)
        if clash: raise RiskInputError(f"additional asset ids already exist: {sorted(clash)}")
        add["hypothetical_addition"] = True
        df = pd.concat([df, add], ignore_index=True)
    return df


def _delta_group(base, scen, key):
    b = {r[key]: r for r in base}; s = {r[key]: r for r in scen}; out = []
    for k in sorted(set(b) | set(s)):
        bv = b.get(k, {}).get("exposed_value", 0.0); sv = s.get(k, {}).get("exposed_value", 0.0)
        bn = b.get(k, {}).get("n_exposed", 0); sn = s.get(k, {}).get("n_exposed", 0)
        out.append({key: k, "baseline_exposed_value": bv, "scenario_exposed_value": sv, "delta_value": sv - bv,
                    "baseline_n_exposed": bn, "scenario_n_exposed": sn, "delta_n_exposed": sn - bn})
    return out


def run_scenario(assets, fc, base: AnalysisParams, *, rainfall_change_pct=0.0, threshold_mm=None,
                 vulnerability_overrides=None, additional_assets=None, crews=None, model=None,
                 weights=None, name="Custom scenario"):
    if rainfall_change_pct <= -100: raise RiskInputError("rainfall_change_pct must be > -100")
    sp = copy.deepcopy(base)
    sp.rain_scale = base.rain_scale * (1 + rainfall_change_pct / 100)
    if threshold_mm is not None: sp.threshold_mm = threshold_mm
    if crews is not None: sp.crews = crews
    if model is not None: sp.model = model
    if weights is not None: sp.weights = weights
    base_res = analyze(assets, fc, base)
    sc_assets = apply_asset_changes(assets, vulnerability_overrides, additional_assets)
    sc_res = analyze(sc_assets, fc, sp)
    bs, ss = base_res["summary"], sc_res["summary"]
    bf, sf = base_res["frame"], sc_res["frame"]
    be, se = set(bf.asset_id[bf.exposed]), set(sf.asset_id[sf.exposed])
    br = {x["asset_id"]: x for x in base_res["priority"]}; sr = {x["asset_id"]: x for x in sc_res["priority"]}
    rank_changes = [{"asset_id": a, "asset_name": x["asset_name"], "baseline_rank": br.get(a, {}).get("rank"),
                     "scenario_rank": x["rank"], "baseline_score": br.get(a, {}).get("score"),
                     "scenario_score": x["score"], "baseline_action": br.get(a, {}).get("action"),
                     "scenario_action": x["action"]} for a, x in sr.items()
                    if br.get(a, {}).get("rank") != x["rank"] or br.get(a, {}).get("action") != x["action"]]
    return {
        "hypothetical": True, "label": HYPOTHETICAL, "name": name,
        "assumptions": {"rainfall_change_pct": rainfall_change_pct, "effective_rain_scale": sp.rain_scale,
                        "threshold_mm": sp.threshold_mm, "model": sp.model, "crews": sp.crews,
                        "vulnerability_overrides": vulnerability_overrides or {},
                        "n_additional_assets": len(additional_assets or []),
                        "note": "Mean and standard deviation of every forecast grid value are multiplied by the same factor."},
        "baseline": bs, "scenario": ss,
        "differences": {
            "delta_n_exposed": ss["n_exposed"] - bs["n_exposed"],
            "delta_exposed_value": ss["exposed_value"] - bs["exposed_value"],
            "delta_total_asset_value": ss["total_asset_value"] - bs["total_asset_value"],
            "newly_exposed": sorted(se - be), "no_longer_exposed": sorted(be - se),
            "by_district": _delta_group(bs["by_district"], ss["by_district"], "district"),
            "by_category": _delta_group(bs["by_category"], ss["by_category"], "asset_type"),
            "rank_changes": rank_changes},
        "priority_baseline": base_res["priority"], "priority_scenario": sc_res["priority"],
        "_frame_scenario": sf}
