-- One row per application (the hand-labelled source of truth), enriched with
-- timing drawn from the event stream where the application is linked to a
-- JobAgent listing. Timing is null for applications made off JobAgent, which
-- have no event trail.

with apps as (
    select * from {{ ref('stg_applications') }}
),

timing as (
    select
        case_id as job_id,
        min(event_at)                                                          as first_seen_at,
        min(case when activity = 'applied'  then event_at end)                 as applied_at,
        min(case when activity = 'interview' then event_at end)                as interview_at,
        min(case when activity in ('rejected', 'dismissed') then event_at end) as decided_at,
        min(case when activity in ('interview', 'rejected', 'dismissed')
                 then event_at end)                                            as responded_at,
        count(*)                                                               as n_events
    from {{ ref('event_log') }}
    where in_application_journey
    group by case_id
),

scored as (
    select job_id, score from {{ ref('stg_jobs') }}
)

select
    a.company,
    a.role,
    a.kind,
    a.field,
    a.employer,
    a.channel,
    a.outcome,
    a.replied,
    a.period,
    a.found_by,
    a.job_id,
    s.score,
    t.applied_at,
    t.interview_at,
    t.decided_at,
    t.responded_at,
    t.n_events,
    date_diff('day', t.applied_at, t.responded_at) as days_to_response,
    date_diff('day', t.applied_at, t.decided_at)   as days_to_decision
from apps a
left join timing t on t.job_id = a.job_id
left join scored s on s.job_id = a.job_id
