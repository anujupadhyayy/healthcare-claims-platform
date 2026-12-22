-- Stays cannot be negative, and after merging the next admission must be at least a day later.
select * from {{ ref('fct_admissions') }}
where length_of_stay_days < 0 or days_to_next_admission < 1
