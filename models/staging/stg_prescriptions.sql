select
    drug_exposure_id::bigint as prescription_id,
    person_id::bigint as patient_id,
    drug_source_value as drug_code,
    drug_exposure_start_date::date as fill_date,
    try_cast(quantity as double) as quantity,
    try_cast(days_supply as integer) as days_supply
from {{ source('lake', 'drug_exposure') }}
-- The source gives every row the same drug type, including drugs administered at a
-- visit (e.g. HCPCS J-codes). Only pharmacy fills carry a days_supply value.
where days_supply is not null
