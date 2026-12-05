# Job search analytics

Process mining on my own job search, from JobAgent's history export plus hand labels.

## Data (kept out of git)

- `data/raw/jobagent-history.sqlite`: download it from JobAgent at `/api/export/history.sqlite`.
- `data/labels/applications.csv`: every application since April 2026, labelled by hand from the board and the mailbox.
  Columns: kind, field, employer type, channel, outcome (`invite`, `assess`, `no`, `wait`), whether the employer replied,
  period, whether JobAgent found the listing, and the JobAgent job id where there is one.

## Charts

`uv run python scripts/funnels.py` writes two funnels to `figures/`:

- `funnel-listings.png`: what happened to every listing JobAgent found, from the crawl to a first conversation.
- `funnel-applications.png`: every application since April, from applying to a first conversation.
