# Data provenance

gujarat.json is a 99-point subset of Agent 3's [replay](../../agent-3-weather/fixtures/replay.json) for the 2024-08-26 00 UTC GFS cycle, valid through the following 00 UTC. It preserves raw model precipitation, the experimental regional forest, satellite verification estimates and diagnostic features. The source is [NOAA GFS](https://registry.opendata.aws/noaa-gfs-bdp-pds/) and [NOAA PERSIANN-CDR](https://www.ncei.noaa.gov/products/climate-data-records/precipitation-persiann). The forest [missed all heavy test events](../../agent-3-weather/MODEL_CARD.md). The sample cannot diagnose a national monsoon regime.

Gujarat uses a representative point at 22.75 N, 71.5 E. It is not a state average. The 0.25° source grid is sampled every 0.5°. The mock returns only the nearest sample within a quarter degree on each axis.

assets.json is entirely fictional. Scenario rain multiplies the raw 24-hour forecast by one plus the requested percentage divided by 100. Exposed value sums the fictional INR amounts at sites meeting 64.5 mm per day. This is a threshold screen. It does not estimate flood depth, probability, loss or financial advice. A route samples only the specified vertices.

