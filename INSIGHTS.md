# Insights and recommendations

The charts in this project show *what* happened in my job search. This is the
other half: *why* it happened, *what I would change*, and *what the change is
worth*. The evidence behind every number is in `scripts/insights.py`, run on
the same marts the charts use.

A word on scale: this is one person's search, so the samples are small. I treat
these as directions backed by evidence, not laws. Where a result is only
suggestive I say so, and where it is unlikely to be chance I show the test.

---

## 1. The roles I fit best replied the least

**Finding.** Splitting my scored applications by JobAgent's fit score, the top-fit
roles (75+) replied 48% of the time and led to a conversation 20% of the time.
The more attainable ones (under 75) replied 91% and converted 45%. The no-reply
group scored *higher* than the replied group (median 86 against 76), and the gap
is unlikely to be chance (Mann-Whitney U test, p = 0.02). See
`figures/reply-by-score.png`.

**Why.** The fit score rewards a close match to my own profile. That skews it
toward competitive, selective, slower employers. Fit to me is not the same as fit
to them: a role I score as a top match is often one that many strong candidates
also chase, so the reply rate falls.

**What I would change.** Stop letting the fit score alone set which roles I chase
first. Add a response-likelihood signal (employer size, an explicit graduate
programme, how recently the role was posted) and keep the pipeline balanced
toward attainable roles, not only aspirational ones.

**What it is worth.** The reply rate roughly doubles in the attainable band
(48% to 91%). Across the 36 scored applications that is the difference between
about 17 replies and about 33. Even allowing for the small sample, shifting the
mix is the highest-leverage change I can make.

---

## 2. Most "strong" matches never become an application

**Finding.** Of every listing the agent crawled, 6,341 were found, 121 scored as
strong, 22 of those became an application, and 5 became a first conversation. So
I apply to only 18% of what the agent calls a strong match.

**Why.** "Strong" is defined by the fit score alone, and insight 1 shows that
score over-identifies roles worth chasing. On a closer read many strong alerts
are too senior, based abroad, or a poor practical fit, so I set them aside.

**What I would change.** Recalibrate the strong threshold, or fold the
response-likelihood signal into it, so a strong alert means "worth applying to"
rather than "scores high".

**What it is worth.** 99 of 121 strong alerts never led to an application. At a
couple of minutes of triage each that is time I can reclaim, and a sharper
definition makes the alert itself worth trusting.

---

## 3. A reply, when it comes, comes fast

**Finding.** Among the applications whose dates are reliable, every reply worth
having arrived within 9 days of applying (median 1 day). JobAgent only treats a
silent application as dead after 30 days.

**Why.** Employers that act, act quickly. A long silence is a quiet no, not a
slow yes. The 30-day rule is the agent's caution rather than the market's rhythm.

**What I would change.** Treat about 10 to 14 days of silence as a no. Send one
follow-up at that point, then move the effort elsewhere.

**What it is worth.** Roughly a fortnight of false hope removed per dead
application, with attention moved sooner to the live ones. This one rests on a
small reliable-date subset, so I would re-check it as the data grows.

---

## 4. My own picks reply better than the agent's

**Finding.** Applications I found myself replied 64% of the time, against 50% for
the ones the agent found (n = 22 for the agent). On channel, Indeed led to a
conversation 25% of the time against 13% for company sites, on small numbers.

**Why.** This follows from insight 1: the agent surfaces more high-score
aspirational roles, which reply less, while my own shortlist skews attainable.

**What I would change.** Keep the agent for coverage, since it finds roles I
would miss. Weight my own shortlisting, and the channels that reply, when I spend
the effort.

**What it is worth.** Directional only at this sample. It is worth watching
rather than acting on hard, and it is a reason to keep labelling outcomes by hand.

---

## How I would know it worked

Each recommendation has a number I can track as more applications land: the
reply rate in each score band, the share of strong matches I actually apply to,
the days from applying to a first answer, and the reply rate by channel. The
pipeline rebuilds those on every refresh, so the next snapshot tests whether a
change moved them.
