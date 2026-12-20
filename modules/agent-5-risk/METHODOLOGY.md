# Methodology

All formulas are deliberately simple and inspectable. None is a validated catastrophe, hydrological or credit model.

## Forecast input
Gridded 24 h accumulation periods (0-24, 24-48, 48-72 h) with mean and standard deviation (mm) for `raw` and
`corrected` modes. The bundled mock is **synthetic**: a moving Gaussian rain blob; `raw` is biased low and displaced.
It stands in for Agent 3 output and must never be presented as a real forecast.

## Spatial interpolation
Bilinear interpolation of mean and sd from the four surrounding grid nodes to each asset/route point. Mean and sd are
interpolated, then probability is computed (probability is non-linear, so it is not interpolated directly). Outside the
grid -> no value; the asset is flagged `no_forecast_coverage` and never counted as exposed.
Limitation: grid spacing is ~0.25 deg (~28 km); sub-grid convective cells, terrain effects and drainage are not resolved.

## Exceedance probability
P(rain >= T) = 0.5 * erfc((T - mean) / (sd * sqrt 2)), a normal approximation. Rainfall is skewed, so tail probabilities
are approximate. Prefer model-native probabilities when a provider supplies them. Default T = 64.5 mm/24 h (IMD "heavy rain"
lower bound; verify against current IMD definitions).

## Exposure
An asset is **exposed** if it has coverage and max over periods of P >= `prob_cutoff` (default 0.5).
Exposed asset value = sum of values of exposed assets (converted with user-supplied `fx_rates`; mixed currencies without
rates are rejected). `probability_weighted_exposed_value` = sum(value x max P) over exposed assets is an exposure weighting,
not expected loss. District = nearest of 16 district reference points (<=120 km), an approximation; replace with official polygons.

## Prioritisation
Score = 100 x sum(w_k x f_k), weights normalised to 1, over exposed assets only:
probability (max P), value (value / portfolio max), vulnerability (low .25, medium .5, high .75, very_high 1),
urgency (1 - lead_hours / forecast horizon, lead = start of first period meeting the cutoff), importance (1-5 / 5).
Defaults .35/.20/.20/.10/.15 are **editable assumptions**, not calibrated. Ranks are among exposed assets; the top `crews`
are "act_first", the rest "monitor". Each row carries factors, point contributions, weights and a plain-language explanation.
Raw-vs-corrected comparison reports rank change and whether the act-first set differs.

## Scenarios (hypothetical)
Rainfall change p% multiplies every grid mean **and** sd by (1 + p/100). Other levers: threshold, vulnerability overrides
(asset id or `type:<asset_type>`), additional assets, crews, forecast mode. Outputs baseline, scenario and differences
(counts, value, district/category, newly exposed, rank changes). No flood depth is computed.

## Parametric insurance sandbox
Trigger = window rainfall >= `trigger_mm` over a 24/48/72 h window, region by districts, bbox or polygon.
Forecast probability: window sums with sd combined under an assumed inter-period correlation (default 0.5, adjustable);
reported as mean/min/max over region sample points (not a joint probability). Observed status comes only from supplied
station observations (aggregation mean/max, minimum stations). Payout is step or linear, capped at `max_payout`, and is
`null` when nothing was observed. A forecast never produces a payout. No pricing, premium or basis-risk modelling.

## Stress testing
Exposure under rainfall scalings (default 0/10/20/30%) x thresholds x raw/corrected, with district and sector shares,
HHI and top-1/top-3 concentration of exposed value, sensitivity and raw/corrected deltas. No PD/LGD, capital or regulatory logic.

## Route exposure
Geodesic densification (default 2 km); each sample takes the forecast period matching its linear travel-time position
(departure + duration x fraction). Consecutive samples with P >= cutoff merge into segments. Departure options compare flagged
km. "Lowest flagged km" is not "safe". Time beyond the 72 h horizon is reported as uncovered.

## Not implemented
Terrain/DEM inputs, hydrological models, official admin boundaries, real observations feed, FX feed, authentication.
