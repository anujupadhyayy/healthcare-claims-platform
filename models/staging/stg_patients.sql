select
    p.person_id::bigint as patient_id,
    p.year_of_birth::integer as birth_year,
    case p.gender_concept_id when '8507' then 'Male' when '8532' then 'Female' else 'Unknown' end as gender,
    case
        when p.ethnicity_concept_id = '38003563' then 'Hispanic'
        when p.race_concept_id = '8527' then 'White'
        when p.race_concept_id = '8516' then 'Black'
        else 'Other or unknown'
    end as race_ethnicity,
    l.state as state_code,
    d.death_date::date as death_date  -- month-level precision in the source
from {{ source('lake', 'person') }} p
left join {{ source('lake', 'location') }} l on p.location_id = l.location_id
left join {{ source('lake', 'death') }} d on p.person_id = d.person_id
