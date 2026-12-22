select diagnosis_event_id, patient_id, visit_id, icd9_code, diagnosis_date
from {{ ref('stg_diagnoses') }}
