# Healthcare Claims Analytics Platform

A local, zero-cost analytics pipeline over 100,000 synthetic Medicare patients: public S3 data → Parquet → DuckDB → a tested dbt star schema, focused on hospital use and 30-day readmissions.

**Status:** Stage 1 (pipeline and star schema) is complete. Automation, dashboard, ML and the AI assistant are planned, not built.

**Built by** Anuj Upadhyay, with the help of Claude, an AI coding assistant.

## Architecture

```mermaid
flowchart LR
    A[Public S3 bucket<br/>CSV] -->|Python| B[Parquet files]
    B --> C[dbt staging<br/>types and names]
    C --> D[dbt intermediate<br/>hospital episodes]
    C --> E[dbt marts<br/>star schema]
    D --> E
```

## Data

CMS 2008-2010 DE-SynPUF in OMOP format, from the [AWS Open Data registry](https://registry.opendata.aws/cmsdesynpuf-omop/). It contains no real patients.

| Table | One row per | Rows |
|---|---|---:|
| `dim_patient` | patient | 100,000 |
| `dim_provider` | provider | 905,492 |
| `dim_diagnosis` | ICD-9 code | 10,217 |
| `dim_date` | day | 1,461 |
| `fct_visits` | visit claim | 4,785,453 |
| `fct_diagnoses` | diagnosis on a claim | 12,695,221 |
| `fct_prescriptions` | pharmacy fill | 4,767,031 |
| `fct_admissions` | hospital episode | 55,178 |

## Data quality

`dbt build` runs 33 data tests and 2 unit tests covering keys, relationships, allowed values, claim reconciliation and readmission rules.

- **Overlapping stays:** 56,990 inpatient claims are merged into 55,178 episodes, so transfers are not counted as readmissions.
- **Mislabelled drugs:** about 656,000 records with no supply data share the pharmacy-fill label. They are excluded from `fct_prescriptions`.

## Limitations

- **Synthetic data:** results demonstrate a method and are not medical findings.
- **Falling activity:** the 30-day readmission rate drops from 14.6% (2008) to 4.3% (2010) as claim volume thins out. This is most likely a data artefact, so years should not be compared as a real trend.
- **No payment amounts:** this extract has no cost fields, so the project measures hospital use, not spending.
- **All-cause readmissions:** planned readmissions and deaths are not excluded, unlike official CMS measures.
- **Diagnosis groups:** chronic condition groups are simplified, not clinically validated.

## Run it

Needs Python 3.13 and about 2 GB of free disk space.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python ingestion/download.py     # about 535 MB
.venv/bin/python ingestion/to_parquet.py
DBT_PROFILES_DIR=. .venv/bin/dbt build
```
