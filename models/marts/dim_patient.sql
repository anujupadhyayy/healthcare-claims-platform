select
    *,
    2010 - birth_year as age_in_2010,
    case
        when 2010 - birth_year < 65 then 'Under 65'
        when 2010 - birth_year < 75 then '65-74'
        when 2010 - birth_year < 85 then '75-84'
        else '85+'
    end as age_band
from {{ ref('stg_patients') }}
