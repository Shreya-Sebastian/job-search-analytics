-- The event log for process mining. One row per activity, keyed by case
-- (the job / application). Merge and dedup notes are dropped as noise, and
-- exact-duplicate events (same case, activity, time and detail) are collapsed.
--
-- `in_application_journey` marks cases that reached at least one application
-- status, so the mining step can focus on the real application process rather
-- than the thousands of listings that were only ever found and closed.

with events as (
    select *
    from {{ ref('stg_events') }}
    where kind <> 'note'
),

deduped as (
    select *
    from events
    qualify row_number() over (
        partition by job_id, activity, event_at, coalesce(detail, '')
        order by event_id
    ) = 1
),

journeys as (
    select distinct job_id
    from {{ ref('stg_events') }}
    where kind = 'status'
),

labelled as (
    select
        e.job_id                                   as case_id,
        j.company,
        a.outcome,
        a.channel,
        a.field,
        e.activity,
        e.kind,
        e.source                                   as resource,
        e.event_at                                 as event_at,
        e.time_basis,
        e.detail,
        e.job_id in (select job_id from journeys)  as in_application_journey
    from deduped e
    left join {{ ref('stg_jobs') }} j on j.job_id = e.job_id
    left join {{ ref('stg_applications') }} a
        on a.job_id = e.job_id and a.found_by = 'jobagent'
)

select * from labelled
