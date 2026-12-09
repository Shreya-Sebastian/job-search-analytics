"""Generate a synthetic demo dataset, so the whole pipeline runs without my real data.

Run: uv run python scripts/make_demo_data.py

Writes data/raw/jobagent-history.sqlite plus data/labels/applications.csv, then
`dbt build --profiles-dir .` and every script work on a fresh clone. It refuses
to touch existing files, so real data is never overwritten. The data is random
but seeded, with fake companies, and it reproduces the real log's quirks on
purpose: a Gmail backfill that stamps events with ingest time (the email's own
date sits in the detail text), a repeated auto-rejection, and one case a later
email re-opens. A `demo` flag goes into the settings table; checks that compare
prose against the real numbers skip themselves when they see it.
"""
import csv
import random
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "jobagent-history.sqlite"
LABELS = ROOT / "data" / "labels" / "applications.csv"

rng = random.Random(42)

COMPANIES = ["Blue Tulip Data", "Canal Analytics", "Polder Insights", "Windmill Labs", "Delta Works AI",
             "Stroopwafel Systems", "Northsea Digital", "Tulipware", "Brightdike", "Lowland Logic",
             "Harbor Metrics", "Gable & Gracht", "Vondel Ventures", "Duneside Tech", "Orange Orbit",
             "Clay & Cloud", "Dike Dynamics", "Mill & Meadow", "Riverstone BI", "Beacon Birch",
             "Fenwood Data", "Zuiderzee Soft", "Kettle Creek", "Aster & Ash"]
TITLES = {"ai": ["AI Engineer", "Junior AI Consultant", "Machine Learning Engineer"],
          "ds": ["Data Scientist", "Junior Data Scientist", "Data Analyst"],
          "swe": ["Software Engineer", "Graduate Software Engineer"],
          "de": ["Junior Data Engineer"],
          "other": ["Business Analyst", "Analytics Translator", "BI Consultant"]}
HARD_RULES = ["agency spam", "not in English or Dutch", "senior role: 5+ years", "outside the Netherlands"]
START = datetime(2026, 4, 1, 8, 0, 0)
BACKFILL_AT = datetime(2026, 9, 25, 10, 0, 0)  # the one moment the mailbox was read in bulk


def iso(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def rand_day(a=0, b=240):
    return START + timedelta(days=rng.uniform(a, b), minutes=rng.randint(0, 600))


def main():
    for p in (RAW, LABELS):
        if p.exists():
            sys.exit(f"{p} exists; refusing to overwrite real data. Delete it first if you mean to.")
    RAW.parent.mkdir(parents=True, exist_ok=True)
    LABELS.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "marts").mkdir(parents=True, exist_ok=True)  # dbt will not create the folder itself

    con = sqlite3.connect(RAW)
    con.execute("""CREATE TABLE jobs (id INTEGER PRIMARY KEY, source TEXT, company TEXT, title TEXT,
        location TEXT, remote TEXT, language TEXT, ats TEXT, score REAL, score_detail TEXT, status TEXT,
        excluded TEXT, closed_reason TEXT, found_at TEXT, scored_at TEXT, status_at TEXT, closed_at TEXT)""")
    con.execute("""CREATE TABLE events (id INTEGER PRIMARY KEY, job_id INTEGER, at TEXT, kind TEXT,
        source TEXT, old_status TEXT, new_status TEXT, detail TEXT)""")
    con.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT)")

    jobs, events, labels = [], [], []

    def add_event(job_id, at, kind, source, old, new, detail=""):
        events.append((len(events) + 1, job_id, iso(at), kind, source, old, new, detail))

    # ------------------------------------------------- crawled listings
    for i in range(1, 1601):
        field = rng.choices(list(TITLES), weights=[30, 25, 15, 10, 20])[0]
        found = rand_day(0, 235)
        job = {"id": i, "source": rng.choices(["indeed", "glassdoor", "linkedin"], weights=[5, 3, 2])[0],
               "company": rng.choice(COMPANIES), "title": rng.choice(TITLES[field]),
               "location": rng.choice(["Eindhoven", "Amsterdam", "Utrecht", "Rotterdam", "Den Haag"]),
               "remote": "", "language": rng.choice(["en", "en", "nl"]), "ats": "", "score": None,
               "score_detail": "", "status": "new", "excluded": None, "closed_reason": None,
               "found_at": iso(found), "scored_at": None, "status_at": None, "closed_at": None}
        if rng.random() < 0.45:  # dropped by a hard rule before scoring
            job["excluded"] = rng.choice(HARD_RULES)
        else:
            score = max(20, min(96, rng.gauss(56, 14)))
            job["score"] = round(score, 1)
            job["scored_at"] = iso(found + timedelta(minutes=rng.randint(5, 180)))
            if score >= 75:
                job["excluded"] = ""
            elif score >= 60:
                job["excluded"] = "not a strong match"
            elif rng.random() < 0.05:
                job["excluded"] = f"outside the Netherlands, scored under 80 ({score:.0f})"
            else:
                job["excluded"] = f"discarded: scored {score:.0f}"
        if rng.random() < 0.08:
            closed = found + timedelta(days=rng.randint(10, 60))
            job["closed_at"] = iso(closed)
            job["closed_reason"] = "the listing page is gone (410)"
            add_event(i, closed, "closed", "refresh", None, None, "the listing page is gone (410)")
        jobs.append(job)

    # ------------------------------------------------- applications the agent found
    strongish = [j for j in jobs if j["score"] and j["score"] >= 68]
    picked = rng.sample(strongish, 20)
    outcomes = []
    for j in picked:
        found = datetime.strptime(j["found_at"], "%Y-%m-%d %H:%M:%S")
        t0 = found + timedelta(days=rng.uniform(0.2, 3))
        add_event(j["id"], t0, "status", "manual", "new", "interested", "Shortlisted from the board")
        t1 = t0 + timedelta(days=rng.uniform(0.5, 4))
        add_event(j["id"], t1, "status", "manual", "interested", "applied", "Applied on the company site")
        if rng.random() < 0.7:
            add_event(j["id"], t1 - timedelta(hours=2), "document", "manual", None, None, "Document attached")
        kind = rng.choices(["prog", "junior", "research"], weights=[4, 5, 1])[0]
        top = j["score"] >= 75
        p_reply = (0.75 if kind == "prog" else 0.45) if not top else (0.55 if kind == "prog" else 0.3)
        outcome = "wait"
        if rng.random() < p_reply:
            answer = rng.choices(["invite", "assess", "no"], weights=[5 if kind == "prog" else 2, 1, 4])[0]
            t2 = t1 + timedelta(days=rng.uniform(1, 9))
            if answer in ("invite", "assess"):
                add_event(j["id"], t2, "status", "manual", "applied", "interview", "Invited to a first conversation")
                if rng.random() < 0.35:
                    add_event(j["id"], t2 + timedelta(days=rng.uniform(3, 14)), "status", "manual",
                              "interview", "rejected", "No after the interview")
                    outcome = "no"
                else:
                    outcome = answer
            else:
                add_event(j["id"], t2, "status", "manual", "applied", "rejected", "Rejection on the portal")
                outcome = "no"
        elif rng.random() < 0.5:
            t3 = t1 + timedelta(days=30)
            add_event(j["id"], t3, "status", "auto", "applied", "rejected", "Auto-rejected: no reply in 30 days")
            if rng.random() < 0.4:  # the auto-rule fires again on a later pass: a repeat to collapse
                add_event(j["id"], t3 + timedelta(days=7), "status", "auto", "rejected", "rejected",
                          "Auto-rejected: no reply in 30 days")
            outcome = "no"
        outcomes.append(outcome)
        labels.append({"company": j["company"], "role": j["title"], "kind": kind,
                       "field": rng.choice(["ai", "ds", "other"]), "employer": rng.choice(["consult", "scale", "corp"]),
                       "channel": "ats" if j["source"] != "indeed" else "indeed",
                       "outcome": outcome, "replied": outcome != "wait" and rng.random() < 0.9,
                       "period": "since JobAgent", "found_by": "jobagent", "job_id": j["id"]})

    # listings looked at, then passed on: dismissals are the board's biggest flow
    for j in rng.sample([x for x in strongish if x not in picked], 14):
        found = datetime.strptime(j["found_at"], "%Y-%m-%d %H:%M:%S")
        t0 = found + timedelta(days=rng.uniform(0.2, 2))
        add_event(j["id"], t0, "status", "manual", "new", "interested", "Shortlisted from the board")
        add_event(j["id"], t0 + timedelta(days=rng.uniform(1, 6)), "status", "manual",
                  "interested", "dismissed", "Not a real fit on closer reading")

    # the demo should show a conversation stage, whatever the seed draws
    if not any(lb["outcome"] == "invite" for lb in labels):
        for lb in labels:
            if lb["outcome"] == "assess":
                lb["outcome"] = "invite"
                break

    # ------------------------------------------------- applications from the mailbox backfill
    next_id = 2001
    for k in range(30):
        jid = next_id + k
        field = rng.choices(list(TITLES), weights=[30, 25, 15, 10, 20])[0]
        company = rng.choice(COMPANIES)
        title = rng.choice(TITLES[field])
        applied_day = rand_day(5, 160).date()
        jobs.append({"id": jid, "source": "gmail", "company": company, "title": title, "location": "",
                     "remote": "", "language": "en", "ats": "", "score": None, "score_detail": "",
                     "status": "applied", "excluded": None, "closed_reason": None,
                     "found_at": iso(BACKFILL_AT), "scored_at": None, "status_at": None, "closed_at": None})
        bf = BACKFILL_AT + timedelta(seconds=k * 17)  # ingest time: one bulk moment, NOT the email's date
        add_event(jid, bf, "status", "gmail", "new", "applied",
                  f'Email "Thank you for your application" of {applied_day} (The company confirms receipt.)')
        kind = rng.choices(["prog", "junior", "quant", "intern"], weights=[3, 6, 1, 1])[0]
        outcome = "wait"
        r = rng.random()
        if r < 0.55:
            reply_day = applied_day + timedelta(days=rng.randint(4, 25))
            add_event(jid, bf + timedelta(seconds=5), "status", "gmail", "applied", "rejected",
                      f'Email "Update on your application" of {reply_day} (Another candidate was chosen.)')
            outcome = "no"
        elif r < 0.75:
            reply_day = applied_day + timedelta(days=rng.randint(2, 8))
            add_event(jid, bf + timedelta(seconds=5), "status", "gmail", "applied", "interview",
                      f'Email "Invitation to an online assessment" of {reply_day} (Invite to the first round.)')
            outcome = rng.choice(["invite", "assess"])
        labels.append({"company": company, "role": title, "kind": kind, "field": field,
                       "employer": rng.choice(["consult", "scale", "corp", "research"]),
                       "channel": rng.choice(["ats", "ats", "li"]), "outcome": outcome,
                       "replied": outcome != "wait", "period": "Aug-Nov", "found_by": "self", "job_id": jid})

    # one case a later email re-opens (out-of-order on purpose, like the real log)
    jid = next_id + 40
    jobs.append({"id": jid, "source": "gmail", "company": "Harbor Metrics", "title": "Junior Data Scientist",
                 "location": "", "remote": "", "language": "en", "ats": "", "score": None, "score_detail": "",
                 "status": "applied", "excluded": None, "closed_reason": None, "found_at": iso(BACKFILL_AT),
                 "scored_at": None, "status_at": None, "closed_at": None})
    add_event(jid, BACKFILL_AT + timedelta(hours=1), "status", "gmail", "new", "applied",
              'Email "Your application" of 2026-08-02 (Receipt confirmed.)')
    add_event(jid, BACKFILL_AT + timedelta(hours=1, seconds=5), "status", "gmail", "applied", "rejected",
              'Email "Your application" of 2026-09-01 (Not selected this round.)')
    add_event(jid, datetime(2026, 11, 20, 9, 30), "status", "gmail", "rejected", "applied",
              'Email "We reopened the role" of 2026-11-19 (The role is open again; still interested?)')
    labels.append({"company": "Harbor Metrics", "role": "Junior Data Scientist", "kind": "junior",
                   "field": "ds", "employer": "scale", "channel": "ats", "outcome": "wait",
                   "replied": True, "period": "Aug-Nov", "found_by": "self", "job_id": jid})

    # ------------------------------------------------- early applications with no event trail
    for _ in range(9):
        field = rng.choice(list(TITLES))
        labels.append({"company": rng.choice(COMPANIES), "role": rng.choice(TITLES[field]), "kind": "junior",
                       "field": field, "employer": rng.choice(["consult", "scale", "corp"]),
                       "channel": rng.choice(["ats", "indeed", "li"]),
                       "outcome": rng.choices(["no", "wait", "invite"], weights=[6, 2, 1])[0],
                       "replied": rng.random() < 0.5, "period": "Apr-Jul", "found_by": "self", "job_id": ""})

    con.executemany("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [tuple(j[c] for c in ("id", "source", "company", "title", "location", "remote", "language",
                                          "ats", "score", "score_detail", "status", "excluded", "closed_reason",
                                          "found_at", "scored_at", "status_at", "closed_at")) for j in jobs])
    con.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?)", events)
    con.executemany("INSERT INTO settings VALUES (?,?)",
                    [("exported_at", iso(datetime(2026, 12, 5, 11, 0))), ("demo", "1")])
    con.commit()
    con.close()

    with open(LABELS, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["company", "role", "kind", "field", "employer", "channel",
                                          "outcome", "replied", "period", "found_by", "job_id"])
        w.writeheader()
        w.writerows(labels)

    print(f"demo sqlite: {len(jobs)} jobs, {len(events)} events -> {RAW}")
    print(f"demo labels: {len(labels)} applications -> {LABELS}")
    print("Now run: uv run dbt build --profiles-dir .")


if __name__ == "__main__":
    main()
