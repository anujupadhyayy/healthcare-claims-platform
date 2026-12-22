"""Convert the raw CSVs to compressed Parquet, checking that no rows are lost."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW, LAKE = ROOT / "data" / "raw", ROOT / "data" / "lake"

if __name__ == "__main__":
    LAKE.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("set memory_limit = '3GB'")
    con.execute("set preserve_insertion_order = false")
    con.execute(f"set temp_directory = '{ROOT / 'data' / 'tmp'}'")
    for source in sorted(RAW.glob("*.csv.gz")):
        table = source.name.removesuffix(".csv.gz")
        target = LAKE / f"{table}.parquet"
        # Everything stays text here; types are applied (and tested) in dbt staging.
        written = con.execute(
            f"copy (select * from read_csv('{source}', all_varchar = true, header = true)) "
            f"to '{target}' (format parquet, compression zstd)"
        ).fetchone()[0]
        stored = con.execute(f"select count(*) from '{target}'").fetchone()[0]
        if written != stored or stored == 0:
            raise ValueError(f"{table}: wrote {written} rows but found {stored}")
        print(f"{table:<22}{stored:>12,} rows  {target.stat().st_size / 1e6:>7.1f} MB", flush=True)
