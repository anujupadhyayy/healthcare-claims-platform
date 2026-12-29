# Healthcare Claims Analytics Platform

A tested data pipeline that turns 4.8 million synthetic Medicare visits into a star schema for studying hospital use and 30-day readmissions. It runs on a laptop at no cost.

**Built by** Anuj Upadhyay, with the help of Claude, an AI coding assistant.

**Status:** Stage 1 (pipeline and star schema) is complete. Stage 2 has started with a first [AI assistant](#ask-a-question-in-english); its accuracy is not measured yet. See the [roadmap](#roadmap) for what's planned.

## The problem

A patient who returns to hospital within 30 days may point to a gap in care, and each extra stay is costly. Hospitals and insurers track readmissions to find where follow-up needs to improve.

Raw claims don't answer this directly. One hospital stay can appear as several overlapping claims, so counting claims gives the wrong number. This project builds clean, tested tables that count stays correctly.

## Key results

| Measure | Result |
|---|---:|
| Admissions with a full 30-day follow-up | 54,932 |
| 30-day readmission rate | 9.8% |
| Average length of stay | 5.75 days |
| Highest rate by age band | 85+, 10.6% |
| Lowest rate by age band | 65-74, 8.6% |

**Read these with care:** the data is synthetic. The readmission rate also falls from 14.6% in 2008 to 4.3% in 2010 as claim volume thins out, which is most likely a data artefact and not a real improvement.

## Architecture

```mermaid
flowchart LR
    A[Public S3 bucket<br/>CSV] -->|Python| B[Parquet files]
    B --> C[dbt staging<br/>types and names]
    C --> D[dbt intermediate<br/>hospital episodes]
    C --> E[dbt marts<br/>star schema]
    D --> E
```

## Star schema

```mermaid
erDiagram
    dim_patient ||--o{ fct_visits : has
    dim_patient ||--o{ fct_admissions : has
    dim_patient ||--o{ fct_diagnoses : has
    dim_patient ||--o{ fct_prescriptions : has
    dim_provider |o--o{ fct_visits : provides
    dim_date ||--o{ fct_visits : dates
    dim_diagnosis ||--o{ fct_diagnoses : describes
    fct_visits ||--o{ fct_diagnoses : records
```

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

## Sample query: turning claims into hospital stays

Comparing each claim only with the one before it fails when a long stay contains a short one. This query compares each start date with the latest end date so far, then counts each new stay.

```sql
with ordered as (
    select
        *,
        max(end_date) over (
            partition by patient_id order by start_date, end_date, visit_id
            rows between unbounded preceding and 1 preceding
        ) as latest_prior_end
    from stg_visits
    where visit_type = 'Inpatient'
)
select
    *,
    sum(case when latest_prior_end is null or start_date > latest_prior_end then 1 else 0 end) over (
        partition by patient_id order by start_date, end_date, visit_id
        rows between unbounded preceding and current row
    ) as episode_number
from ordered
```

The full model is in [int_hospital_episodes.sql](models/intermediate/int_hospital_episodes.sql).

## Ask a question in English

[`ai/ask.py`](ai/ask.py) sends your question, with the table and column names, to a Gemini model. The model writes the SQL and DuckDB runs it on your machine. No rows are sent.

```bash
export GEMINI_API_KEY="your-key"   # free key from Google AI Studio
.venv/bin/python ai/ask.py "What is the 30-day readmission rate for each age band?"
```

**Guardrails:** the database is opened read-only, only a single `SELECT` runs, file and network access are switched off, and queries stop after 30 seconds. [Tests](tests_ai/test_ask.py) cover these checks.

**Accuracy:** [`ai/evaluate.py`](ai/evaluate.py) compares the model's results with checked queries for [10 questions](ai/questions.json). It has not been run against the model yet, so no score is reported. A model can write a query that runs but is wrong, so read the SQL it prints.

## Data quality

`dbt build` runs 33 data tests and 2 unit tests covering keys, relationships, allowed values, claim reconciliation and readmission rules.

- **Overlapping stays:** 56,990 inpatient claims are merged into 55,178 episodes, so transfers are not counted as readmissions.
- **Mislabelled drugs:** about 656,000 records with no supply data share the pharmacy-fill label. They are excluded from `fct_prescriptions`.

## Skills shown

- **SQL:** CTEs, window functions, gaps and islands
- **Data modelling:** star schema, facts and dimensions, table grain
- **Data engineering:** Python ingestion, Parquet, DuckDB, layered dbt models
- **Data quality:** automated data tests, unit tests, reconciliation
- **Generative AI:** text-to-SQL with guardrails and a test set

## Roadmap

These stages are planned and not built yet:

- [ ] Dashboard with key measures
- [ ] Automated tests with GitHub Actions
- [ ] Scheduled runs with Airflow
- [ ] One table rebuilt in PySpark
- [ ] Part of the pipeline on AWS (S3, Athena)
- [ ] Readmission prediction model
- [ ] Measure the AI assistant's accuracy, then improve it with a larger test set

## Data

CMS 2008-2010 DE-SynPUF in OMOP format, from the [AWS Open Data registry](https://registry.opendata.aws/cmsdesynpuf-omop/). It contains no real patients.

## Limitations

- **Synthetic data:** results demonstrate a method and are not medical findings.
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
.venv/bin/python -m unittest discover -s tests_ai   # AI assistant safety checks
```
