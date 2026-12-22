with codes as (
    select distinct icd9_code, try_cast(left(icd9_code, 3) as integer) as category
    from {{ ref('stg_diagnoses') }}
    where icd9_code is not null
)
select
    icd9_code,
    case
        when icd9_code like 'V%' then 'Health status and services'
        when icd9_code like 'E%' then 'External causes'
        when category between 1 and 139 then 'Infectious diseases'
        when category between 140 and 239 then 'Neoplasms'
        when category between 240 and 279 then 'Endocrine and metabolic'
        when category between 280 and 289 then 'Blood'
        when category between 290 and 319 then 'Mental disorders'
        when category between 320 and 389 then 'Nervous system and senses'
        when category between 390 and 459 then 'Circulatory'
        when category between 460 and 519 then 'Respiratory'
        when category between 520 and 579 then 'Digestive'
        when category between 580 and 629 then 'Genitourinary'
        when category between 630 and 679 then 'Pregnancy and childbirth'
        when category between 680 and 709 then 'Skin'
        when category between 710 and 739 then 'Musculoskeletal'
        when category between 740 and 759 then 'Congenital anomalies'
        when category between 760 and 779 then 'Perinatal'
        when category between 780 and 799 then 'Symptoms and ill-defined'
        when category between 800 and 999 then 'Injury and poisoning'
        else 'Unclassified'
    end as icd9_chapter,
    -- Simplified groups for reporting, not validated clinical definitions.
    case
        when category = 250 then 'Diabetes'
        when category = 428 then 'Heart failure'
        when category between 410 and 414 then 'Ischemic heart disease'
        when category in (490, 491, 492, 496) then 'COPD'
        when category = 585 then 'Chronic kidney disease'
    end as chronic_condition
from codes
