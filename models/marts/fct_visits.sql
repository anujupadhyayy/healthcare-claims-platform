select
    visit_id, patient_id, provider_id, visit_type, start_date, end_date,
    end_date - start_date as length_days
from {{ ref('stg_visits') }}
