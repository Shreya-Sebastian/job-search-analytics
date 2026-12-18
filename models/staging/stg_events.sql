-- The raw event stream, cleaned into one activity per row with the best
-- timestamp available.
--
-- Timestamp caveat: JobAgent read a large batch of Gmail messages in one
-- backfill, so `at` for a gmail-sourced event is when it was ingested, not
-- when the email arrived. The email's own date sits inside the detail text as
-- "... of YYYY-MM-DD". We parse that and prefer it for gmail events, and flag
-- the basis of every timestamp so downstream timing analysis can trust it.
--
-- SQLite stores every column untyped, so DuckDB reads them all as BLOB; we
-- cast each to its real type here, once, so the rest of the project is clean.

with raw as (
    select
        try_cast(cast(id as varchar) as bigint)         as event_id,
        try_cast(cast(job_id as varchar) as bigint)     as job_id,
        cast(kind as varchar)                           as kind,
        cast(source as varchar)                         as source,
        cast(old_status as varchar)                     as old_status,
        cast(new_status as varchar)                     as new_status,
        cast(detail as varchar)                         as detail,
        try_cast(cast("at" as varchar) as timestamp)    as processed_at
    from {{ source('jobagent', 'events') }}
),

parsed as (
    select
        *,
        try_cast(regexp_extract(detail, 'of (\d{4}-\d{2}-\d{2})', 1) as date) as detail_date
    from raw
)

select
    event_id,
    job_id,
    kind,
    source,
    old_status,
    new_status,
    detail,
    processed_at,
    detail_date,
    case
        when source = 'gmail' and detail_date is not null then detail_date::timestamp
        else processed_at
    end as event_at,
    case
        when source = 'gmail' and detail_date is not null then 'email_date'
        when source = 'gmail'                             then 'ingested'
        else 'system'
    end as time_basis,
    case kind
        when 'status'   then new_status
        when 'email'    then 'email'
        when 'document' then 'document'
        when 'closed'   then 'listing closed'
        when 'note'     then 'note'
        else kind
    end as activity
from parsed
