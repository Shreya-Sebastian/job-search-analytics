-- One row per crawled listing, with the furthest step it reached in the
-- pipeline. This is the spine of the listing funnel.

with jobs as (
    select * from {{ ref('stg_jobs') }} where crawled
),

shortlisted as (
    -- a listing I marked 'interested' by hand or in the app
    select distinct job_id
    from {{ ref('stg_events') }}
    where kind = 'status' and new_status = 'interested' and source in ('manual', 'app')
),

applied as (
    select job_id, outcome
    from {{ ref('stg_applications') }}
    where found_by = 'jobagent' and job_id is not null
)

select
    j.job_id,
    j.company,
    j.title,
    j.source,
    j.score,
    j.found_at,
    j.passed_rules,
    j.scored,
    j.strong,
    s.job_id is not null                              as shortlisted,
    a.job_id is not null                              as applied,
    a.outcome = 'invite'                              as conversation
from jobs j
left join shortlisted s on s.job_id = j.job_id
left join applied a     on a.job_id = j.job_id
