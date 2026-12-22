select
    d::date as date_day,
    year(d) as year,
    quarter(d) as quarter,
    month(d) as month,
    strftime(d, '%Y-%m') as year_month,
    dayname(d) as day_name
from generate_series(date '2007-01-01', date '2010-12-31', interval 1 day) as t(d)
