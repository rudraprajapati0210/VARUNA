"""Immutable daily paired inputs, fixed public NOAA hosts."""

import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

root = Path(os.getenv("WEATHER_DATA_DIR", "datasets"))
root.mkdir(exist_ok=True)
sat = "https://noaa-cdr-precip-persiann-pds.s3.amazonaws.com/"


def download(day):
    if not re.fullmatch(r"[0-9]{8}", day):
        raise ValueError("Expected YYYYMMDD")
    base = f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{day}/00/atmos/gfs.t00z.pgrb2.0p25.f024"
    with httpx.Client(timeout=40) as c:
        for i in range(3):
            try:
                out = root / (day + ".grib")
                if not out.exists():
                    idx = c.get(base + ".idx").raise_for_status().text
                    start, stop = map(
                        int,
                        re.search(
                            r"\d+:(\d+):d="
                            + day
                            + r"00:APCP:surface:0-1 day acc fcst:.*\n\d+:(\d+):",
                            idx,
                        ).groups(),
                    )
                    r = c.get(
                        base, headers={"Range": f"bytes={start}-{stop - 1}"}
                    ).raise_for_status()
                    if not (
                        r.status_code == 206
                        and len(r.content) == stop - start
                        and r.content.endswith(b"7777")
                    ):
                        raise ValueError("invalid GRIB range")
                    out.write_bytes(r.content)
                if not list(root.glob("*_" + day + "_*.nc")):
                    prefix = f"data/{day[:4]}/PERSIANN-CDR_v01r01_{day}"
                    keys = re.findall(
                        r"<Key>(" + prefix + r"_c\d+.nc)</Key>",
                        c.get(sat, params={"prefix": prefix}).raise_for_status().text,
                    )
                    key = max(keys)
                    data = c.get(sat + key).raise_for_status().content
                    if not data.startswith((b"CDF", b"\x89HDF")):
                        raise ValueError("invalid NetCDF")
                    (root / Path(key).name).write_bytes(data)
                print(day, flush=True)
                return
            except (httpx.HTTPError, ValueError, AttributeError) as e:
                print(day, e, flush=True)
                time.sleep(2**i)
    raise RuntimeError(day)


days = [f"{y}08{d:02}" for y in range(2021, 2025) for d in range(15, 32)]
if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(download, sys.argv[1:] or days))
