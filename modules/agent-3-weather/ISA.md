## Ideal State
L3. A Gujarat forecast decision is reproducible even offline.
L2. Each team can trace weather evidence to its source.
- Live providers degrade safely.
- Forecasts retain their time windows.
- Corrections earn their use on unseen data.
- One contract serves maps, chat and assets.

L1. Implement the supplied Agent 3 acceptance criteria within this module, isolating station and synthetic data and withholding unsupported claims.
## Vision
Replay a storm with exactly the evidence available at forecast time alongside subsequent estimates.
## Test Strategy
|ID|Criterion|Assay assertion|
|---|---|---|
|W1|Provider safety and normalization|pytest -k provider|
|W2|Chronology and model compatibility|pytest -k science|
|W3|Offline contract and integration|pytest -k api|
