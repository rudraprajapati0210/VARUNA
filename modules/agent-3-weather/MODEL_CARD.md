# Rainfall post-processing · rf1-16ddd2ed7d87

Research comparison for archived GFS 00 UTC +24 h cycles only. The target is a PERSIANN-CDR precipitation estimate. No live model is approved.

| Split | August 15–31 | Rows | Heavy or greater |
|---|---|---:|---:|
| Fit | 2021–22 | 3,366 | 11 |
| Validation | 2023 | 1,683 | 0 |
| Test | 2024 | 1,683 | 72 |

Whole dates stay together. The same locations recur. The 99 grid samples per day are spatially correlated and the test spans only 17 days. No independent geographic or full-season validation was performed.

| Test forecast | MAE mm | RMSE mm | Bias mm | POD | FAR | CSI |
|---|---:|---:|---:|---:|---:|---:|
| Raw | 12.902 | 31.835 | −1.159 | .361 | .662 | .211 |
| Additive mean correction | 12.927 | 31.844 | −1.382 | .347 | .671 | .203 |
| Global forest | 10.065 | 16.897 | −6.508 | 0 | undefined | 0 |
| Regional forest | 10.859 | 16.793 | −4.367 | 0 | undefined | 0 |

Validation MAE selected mean correction. It was worse than raw on test. The global model had the lowest test MAE. The regional forest had the lowest RMSE but both forests missed all 72 heavy cases and issued no heavy predictions. An undefined false alarm ratio is returned as null. Bias means prediction minus estimate. Inspect [group scores](fixtures/metrics.json) by lead, provider, latitude band, intensity and regime and the [ablation charts](evaluation/results.png).

## Method

Additive correction adds the training mean of verification minus raw, clipped at zero. Both regression forests use 80 trees, minimum leaf size 25 and seed 42. The global features are raw precipitation and coordinates. The regional variant adds the same-cycle grid mean, fraction at or above 2.5 mm and a widespread flag. Nothing observed afterward enters the predictor set. The ablation delta compares the two refitted models. Analog residuals use training rows in the same coverage and raw rainfall bin, suppressed below 25 samples. Feature importance is global impurity reduction. These associations cannot establish physical causality.

Coverage below 25% is sparse, from 25% to below 75% scattered, and from 75% widespread. A regional mean of at least 10 mm adds a wet label and a point forecast of at least 64.5 mm adds a heavy label. These pilot heuristics are unvalidated. No active/break diagnosis, depression track, climatological normal, coastal forcing or orographic attribution is inferred without broader standardized anomalies, persistence, circulation or terrain evidence.

The empirical 90th percentile of absolute validation residuals gives symmetric bounds around the regional prediction with a zero floor. They covered **33.21%** of test values. The dry validation period fails to represent the test event. Do not use the bounds for safety decisions. Fewer than 20 training examples in the minority class suppress the experimental event forest, Brier score and reliability curve. No calibrated heavy probability exists. Provider precipitation probability remains separate.

The API exposes corrected as the experimental regional candidate and selected_mm as the validation winner for replay only. Further evaluation requires additional seasons, gauge checks, extreme-sensitive objectives and independent provider and horizon validation.

