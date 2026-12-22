select
    d.year_month,
    v.visit_type,
    count(*) as visits,
    count(distinct v.patient_id) as patients
from {{ ref('fct_visits') }} v
join {{ ref('dim_date') }} d on v.start_date = d.date_day
group by all
