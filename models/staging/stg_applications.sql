-- The hand-labelled applications: the source of truth for what I actually
-- applied to and what came back. One row per application since April 2026.

select
    company,
    role,
    kind,
    field,
    employer,
    channel,
    outcome,                              -- invite | assess | no | wait
    cast(replied as boolean) as replied,
    period,
    found_by,                             -- jobagent | gmail | manual | ...
    try_cast(job_id as bigint) as job_id
from read_csv_auto('data/labels/applications.csv', header = true)
