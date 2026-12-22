with sequenced as (
    select
        *,
        lead(admit_date) over (partition by patient_id order by admit_date) as next_admit_date
    from {{ ref('int_hospital_episodes') }}
)
select
    episode_id as admission_id,
    patient_id,
    admit_date,
    discharge_date,
    discharge_date - admit_date as length_of_stay_days,
    claim_count,
    next_admit_date - discharge_date as days_to_next_admission,
    coalesce(next_admit_date - discharge_date <= 30, false) as is_readmitted_30d,
    -- The data ends 2010-12-31, so later discharges lack a full 30-day follow-up.
    discharge_date <= date '2010-12-01' as has_full_followup
from sequenced
