select
    condition_occurrence_id::bigint as diagnosis_event_id,
    person_id::bigint as patient_id,
    visit_occurrence_id::bigint as visit_id,
    upper(trim(condition_source_value)) as icd9_code,
    condition_start_date::date as diagnosis_date
from {{ source('lake', 'condition_occurrence') }}
