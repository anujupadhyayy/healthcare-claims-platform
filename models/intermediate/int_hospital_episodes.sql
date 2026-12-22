-- Merge overlapping or same-day inpatient claims into one hospital episode
-- (gaps and islands), so transfers are not miscounted as readmissions.
with ordered as (
    select
        *,
        max(end_date) over (
            partition by patient_id order by start_date, end_date, visit_id
            rows between unbounded preceding and 1 preceding
        ) as latest_prior_end
    from {{ ref('stg_visits') }}
    where visit_type = 'Inpatient'
),
numbered as (
    select
        *,
        sum(case when latest_prior_end is null or start_date > latest_prior_end then 1 else 0 end) over (
            partition by patient_id order by start_date, end_date, visit_id
            rows between unbounded preceding and current row
        ) as episode_number
    from ordered
)
select
    min(visit_id) as episode_id,
    patient_id,
    episode_number,
    min(start_date) as admit_date,
    max(end_date) as discharge_date,
    count(*) as claim_count
from numbered
group by patient_id, episode_number
