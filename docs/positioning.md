# Methods and state of the art

This project uses established process-mining and analytics methods, chosen on
purpose rather than by default. This note says what I apply here, and what I
follow at the research frontier but did not need for a dataset this size. It is
also my short answer to "why these tools".

## What I apply

- **Process discovery and directly-follows graphs**, with PM4Py. I rebuild the
  application lifecycle from the timestamps, then read off the frequency and the
  median time on each step. PM4Py is the standard open-source library for this.
- **Conformance and data-quality checking.** Before mining I check two things:
  how many events carry a trustworthy timestamp, and how many cases move forward
  rather than jumping out of order. That is the reliability half of conformance
  checking.
- **A modular ELT pipeline**, dbt on DuckDB, with staging and mart layers plus
  tests. The same data also lands as a Delta Lake medallion lakehouse (bronze,
  silver, gold).
- **Grounded language generation.** The dashboard's explainer words figures the
  code has already computed. The model never sees a raw row and never writes a
  query, so it cannot invent a number.
- **Statistics for the insight track.** Where I claim an effect I test it
  (Mann-Whitney U on the score-versus-reply gap), and I state the sample size
  every time.

## What I follow

These are the frontier I track. None was the right fit for one person's search,
but each is where I would take the work with richer data.

- **Object-centric process mining and OCEL 2.0.** Classic process mining pins
  each event to one case id. Real recruiting touches several objects at once (the
  candidate, the requisition, the email thread), and object-centric mining models
  those together. OCEL 2.0 is the current exchange standard for it, from van der
  Aalst's group, and PM4Py already reads it. My log is single-case on purpose;
  OCEL is where I would go to model the objects around each application.
- **LLM-assisted process mining.** My explainer is a deliberately narrow,
  verifiable slice of this. The active research lets a model query the event log
  in natural language; I avoided that here because free-form querying can
  hallucinate a statistic, which defeats the point.
- **Commercial process mining (Celonis).** The market-leading tool for process
  mining at scale, and the context for a BI team that runs it in production.

## Why these choices

One person's search is a small, single-case log with a known data-quality quirk
(a mailbox backfill that corrupted some timestamps). So I spent the effort on a
clean pipeline, honest timestamps, a readable process map, and tested insights,
rather than on heavier machinery that needs more data to earn its place. The
frontier notes above are the honest next step, not a gap I am hiding.

## Sources

- OCEL 2.0 specification, van der Aalst et al., arXiv:2403.01975, and the
  standard hub at ocel-standard.org
- "Leveraging Large Language Models for Process Mining", Berti et al.,
  arXiv:2307.12701
- "Evaluating Large Language Models in Process Mining", benchmark,
  arXiv:2403.06749
- *Conformance Checking: Relating Processes and Models*, Carmona, van Dongen,
  Solti, Weidlich (2018)
- PM4Py, pm4py.fit.fraunhofer.de
