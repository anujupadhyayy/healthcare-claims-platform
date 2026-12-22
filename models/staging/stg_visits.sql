select
    visit_occurrence_id::bigint as visit_id,
    person_id::bigint as patient_id,
    provider_id::bigint as provider_id,
    case visit_concept_id
        when '9201' then 'Inpatient'
        when '9202' then 'Outpatient'
        when '0' then 'Physician/other'  -- unmapped in the source; volume and pattern suggest carrier claims
    end as visit_type,
    visit_start_date::date as start_date,
    visit_end_date::date as end_date
from {{ source('lake', 'visit_occurrence') }}
