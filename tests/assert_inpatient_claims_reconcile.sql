-- Every inpatient claim must end up in exactly one hospital episode.
with a as (select sum(claim_count) as n from {{ ref('fct_admissions') }}),
     v as (select count(*) as n from {{ ref('fct_visits') }} where visit_type = 'Inpatient')
select a.n as in_admissions, v.n as in_visits from a, v where a.n <> v.n
