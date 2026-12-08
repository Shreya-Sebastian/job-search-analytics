-- One clean row per listing JobAgent has seen, with the pipeline step it reached.
-- The step logic mirrors how JobAgent itself scores and filters a listing.
--
-- SQLite stores every column untyped, so DuckDB reads them all as BLOB; we cast
-- each to its real type here.

with raw as (
    select
        try_cast(cast(id as varchar) as bigint)         as job_id,
        cast(source as varchar)                         as source,
        cast(company as varchar)                        as company,
        cast(title as varchar)                          as title,
        cast(location as varchar)                       as location,
        cast(remote as varchar)                         as remote,
        cast(language as varchar)                       as language,
        cast(ats as varchar)                            as ats,
        try_cast(cast(score as varchar) as double)      as score,
        cast(score_detail as varchar)                   as score_detail,
        cast(status as varchar)                         as status,
        cast(excluded as varchar)                       as excluded,
        cast(closed_reason as varchar)                  as closed_reason,
        try_cast(cast(found_at as varchar) as timestamp)  as found_at,
        try_cast(cast(scored_at as varchar) as timestamp) as scored_at,
        try_cast(cast(status_at as varchar) as timestamp) as status_at,
        try_cast(cast(closed_at as varchar) as timestamp) as closed_at
    from {{ source('jobagent', 'jobs') }}
),

flagged as (
    select
        *,
        -- listings JobAgent found by crawling, as opposed to ones it learned of
        -- from the mailbox (gmail) or that were added by hand (manual)
        source not in ('gmail', 'manual') as crawled,
        -- a listing passes the rule filters if it was not excluded, or was only
        -- set aside for scoring too low (those still went through scoring)
        coalesce(excluded, '') = ''
            or excluded like 'discarded: scored%'
            or excluded like 'not a strong match%'
            or excluded like 'outside the Netherlands, scored under%' as passed_rules
    from raw
)

select
    *,
    passed_rules and score is not null                           as scored,
    passed_rules and score is not null and score >= {{ var('strong_min', 75) }} as strong
from flagged
