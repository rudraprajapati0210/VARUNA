# Data and provenance

## Pilot inputs

- [NOAA GFS archive](https://registry.opendata.aws/noaa-gfs-bdp-pds/) is open under NOAA's NODD terms. The [example index](https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20240825/00/atmos/gfs.t00z.pgrb2.0p25.f024.idx) includes overlapping accumulations. We range-read only APCP surface 0–1 day from f024 of the 00 UTC run. GRIB metadata checks enforce the cycle, 0–24 hours and kg per square metre, numerically equivalent to mm of water.

- [NOAA PERSIANN-CDR](https://www.ncei.noaa.gov/products/climate-data-records/precipitation-persiann) supplies daily 0.25° satellite estimates since 1983. The v01r01 files explicitly allow access and use without restrictions. NetCDF coverage is checked against 00:00 through 23:59 UTC. Missing cells invalidate the verification pair. The four surrounding cell centers offset by 0.125° contribute equal weights to a GFS-centered cell. These are estimates with retrieval and smoothing error, including in extremes.

- The verified joint sample covers August 15–31 in each of 2021–24, inclusive. The Gujarat footprint samples 20.25–24.25°N and 69–74°E every 0.5°, including sea and neighboring states. It is a rectangle, not a state boundary. [IMD's August 26 bulletin](https://mausam.imd.gov.in/Forecast/marquee_data/Press%20Release%2026-08-2024.pdf) gives event context. Replay timestamps identify cycle initialization and window end. Exact public release instants are unknown. Derived samples and [input hashes](fixtures/manifest.json) are included. The fetcher selects the latest matching satellite revision on an empty cache. Compare hashes before claiming an identical reproduction.

## Operational services

- OpenWeather [current](https://openweathermap.org/current), [forecast](https://openweathermap.org/api/forecast5) and [geocoding](https://openweathermap.org/api/geocoding-api) use server-side HTTPS appid. The [plan comparison](https://openweathermap.org/api/accuweather-openweather-migration) lists 60 calls/minute and 1,000,000/month for the standard free plan. Account access requires a probe. No [One Call subscription](https://openweathermap.org/api/one-call-3), paid history or [map tiles](https://openweathermap.org/api/weathermaps) are requested. Tile rights and caching permission remain unverified. Display provider attribution and confirm account redistribution rights before publishing or sharing archives.

- [Open-Meteo](https://open-meteo.com/en/docs) supplies model-based current weather and hourly forecasts. Credit Open-Meteo, link the source and identify normalization under [its terms](https://open-meteo.com/en/terms). Free hosted use is noncommercial with limits below 600/minute, 5,000/hour and 10,000/day. The client caps each provider process at 45/minute, 450/hour and 5,000/day. Counters reset on restart and do not account for other applications or weighted calls.

- [IMD API listing](https://mausam.imd.gov.in/imd_latest/contents/api.pdf) and [district RSS](https://mausam.imd.gov.in/imd_latest/contents/dist_nowcast_rss.php) supply official nowcasts only. The district JSON service required IP allowlisting. RSS severity is unknown. [IMD rainfall terminology](https://mausam.imd.gov.in/imd_latest/contents/pdf/forecasting_sop.pdf#page=110) motivates the 64.5 mm heavy-or-greater threshold over 24 hours. UTC windows here differ from local reporting windows.

## Alternatives reviewed

[Open-Meteo previous runs](https://open-meteo.com/en/docs/previous-runs-api) provides fixed lead offsets. [Historical forecasts](https://open-meteo.com/en/docs/historical-forecast-api) can stitch runs. Neither is used as an OpenWeather archive. [IMD gridded rainfall](https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html) and [NASA IMERG](https://gpm.nasa.gov/data/imerg) are candidate verification sources pending access, window and reuse review. [ERA5](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels) is reanalysis and was excluded from the predictor set.

