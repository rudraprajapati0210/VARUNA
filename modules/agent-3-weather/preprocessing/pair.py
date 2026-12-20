import hashlib
import json

import eccodes as ec
import numpy as np
import pandas as pd
import xarray as xr

from ingestion.fetch import days, root


def pair(day):
    file = root / (day + ".grib")
    (obs,) = root.glob("*_" + day + "_*.nc")
    with file.open("rb") as stream:
        g = ec.codes_grib_new_from_file(stream)
        try:
            meta = [
                ec.codes_get(g, k)
                for k in [
                    "units",
                    "dataDate",
                    "dataTime",
                    "startStep",
                    "endStep",
                    "shortName",
                    "Ni",
                    "Nj",
                    "latitudeOfFirstGridPointInDegrees",
                    "longitudeOfFirstGridPointInDegrees",
                    "jScansPositively",
                    "numberOfMissing",
                ]
            ]
            if meta != ["kg m**-2", int(day), 0, 0, 24, "tp", 1440, 721, 90, 0, 0, 0]:
                raise ValueError(meta)
            grid = ec.codes_get_values(g).reshape(721, 1440)
        finally:
            ec.codes_release(g)
    t = pd.Timestamp(day, tz="UTC")
    with xr.open_dataset(obs, mask_and_scale=False) as ds:
        iso = t.date().isoformat()
        if (
            ds.time_coverage_start != iso + "T00:00Z"
            or ds.time_coverage_end != iso + "T23:59Z"
            or ds.precipitation.units != "mm"
        ):
            raise ValueError(day)
        lat, lon = np.mgrid[20.25:24.5:0.5, 69:74.25:0.5]
        truth = np.stack(
            [
                ds.precipitation.sel(lat=lat[:, 0] + i, lon=lon[0] + j)
                .transpose("time", "lat", "lon")
                .values[0]
                for i in (-0.125, 0.125)
                for j in (-0.125, 0.125)
            ]
        )
        target = np.where(truth < 0, np.nan, truth).mean(0)
    raw = grid[((90 - lat) * 4).astype(int), (lon * 4).astype(int)]
    if not np.isfinite(raw).all() or raw.min() < 0:
        raise ValueError(day)
    # Regional features use only this cycle, including locations without verification.
    df = pd.DataFrame(
        {
            "lat": lat.flatten(),
            "lon": lon.flatten(),
            "raw": raw.flatten(),
            "observed": target.flatten(),
            "issued_at": t,
            "valid_at": t + pd.Timedelta(days=1),
            "lead_h": 24,
            "source": "GFS",
            "region_mean": raw.mean(),
            "wet_fraction": (raw >= 2.5).mean(),
        }
    )
    return df.dropna(), {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (file, obs)
    }


if __name__ == "__main__":
    frames, hashes = zip(*(pair(day) for day in days))
    data = pd.concat(frames, ignore_index=True)
    data.to_csv(root / "pairs.csv", index=False)
    data.to_parquet(root / "pairs.parquet", index=False)
    (root / "manifest.json").write_text(
        json.dumps(dict(item for h in hashes for item in h.items()), indent=2)
    )
    print(data.groupby(data.issued_at.dt.year)["observed"].describe())
