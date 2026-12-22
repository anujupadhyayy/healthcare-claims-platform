"""Download the public CMS DE-SynPUF extract (OMOP format, ~100k patients) from AWS Open Data.

The bucket is public: no AWS account or credentials are needed. Files that are
already complete are skipped, so the script is safe to re-run.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

BASE_URL = "https://synpuf-omop.s3.amazonaws.com/cmsdesynpuf100k"
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
TABLES = [
    "person", "death", "location", "provider", "observation_period",
    "visit_occurrence", "condition_occurrence", "drug_exposure",
]


def download(table: str) -> str:
    target = RAW_DIR / f"{table}.csv.gz"
    partial = target.with_suffix(".part")
    with requests.get(f"{BASE_URL}/{table}.csv.gz", stream=True, timeout=60) as response:
        response.raise_for_status()
        expected = int(response.headers["Content-Length"])
        if target.exists() and target.stat().st_size == expected:
            return f"skip  {table} ({expected / 1e6:.1f} MB already present)"
        with partial.open("wb") as handle:
            for chunk in response.raw.stream(1 << 20, decode_content=False):
                handle.write(chunk)
    actual = partial.stat().st_size
    if actual != expected:
        raise IOError(f"{table}: expected {expected} bytes, received {actual}")
    partial.rename(target)  # only complete files ever get the final name
    return f"saved {table} ({actual / 1e6:.1f} MB)"


if __name__ == "__main__":
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for message in pool.map(download, TABLES):
            print(message, flush=True)
