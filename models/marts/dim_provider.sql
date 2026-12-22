select provider_id::bigint as provider_id, npi
from {{ source('lake', 'provider') }}
