"""The repo's own quality gate: run after `dbt build` to catch drift and style slips.

Run: uv run python scripts/verify.py          (exit code 0 = everything holds)

Three kinds of check:

1. **Structure.** The marts exist and hold sane data (row counts, valid outcome
   labels, the event log has journeys).
2. **Style.** Every tracked Markdown file: no em or en dashes anywhere, at most
   one "and" per sentence (the same rule my other written material follows).
3. **Claims.** Every number INSIGHTS.md cites is recomputed from the marts and
   the exact phrase is asserted, so the prose can never drift from the data
   again. Skipped on the synthetic demo dataset (settings key `demo`), whose
   numbers are random; the prose describes the real search.

This is the loop: change something, `dbt build`, run this, fix what it names.
"""
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jsa import data

ROOT = data.ROOT
FAILS = []


def check(name: str, ok: bool, detail: str = ""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


# ------------------------------------------------------------------ structure

def structure():
    con = data.marts()
    counts = {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("event_log", "fct_listings", "fct_applications")}
    con.close()
    for t, n in counts.items():
        check(f"structure: {t} has rows", n > 0, str(n))
    apps = data.applications()
    check("structure: outcomes are invite/assess/no/wait",
          set(apps["outcome"]) <= {"invite", "assess", "no", "wait"}, str(set(apps["outcome"])))
    el = data.event_log()
    check("structure: the event log has application journeys", len(el) > 0, str(len(el)))


# ---------------------------------------------------------------------- style

def style():
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                             text=True, check=False).stdout.split()
    for name in tracked:
        p = ROOT / name
        if p.suffix not in {".md", ".py", ".sql", ".yml", ".tmdl", ".dax", ".toml"}:
            continue
        text = p.read_text(errors="replace")
        check(f"style: no em or en dash in {name}",
              chr(0x2014) not in text and chr(0x2013) not in text)
        if p.suffix == ".md":
            prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)       # fenced code is not prose
            prose = prose.replace("**", "").replace("`", "")         # emphasis marks hide sentence ends
            prose = re.sub(r"\n(?![-*#\d\n])", " ", prose)           # unwrap soft-wrapped lines
            bad = [s for s in re.split(r"(?<=[.!?])\s+|\n+", prose)
                   if len(re.findall(r"\band\b", s, re.IGNORECASE)) > 1]
            check(f"style: one 'and' per sentence in {name}", not bad,
                  bad[0][:90] if bad else "")


# --------------------------------------------------------------------- claims

def claims():
    from scipy.stats import mannwhitneyu

    text = flat((ROOT / "INSIGHTS.md").read_text())
    df = data.table("fct_applications")
    scored = df[df["score"].notna()]
    top, att = scored[scored["score"] >= 75], scored[scored["score"] < 75]
    pct = lambda x: round(100 * x)

    rep = scored.loc[scored["replied"], "score"]
    nor = scored.loc[~scored["replied"], "score"]
    _, p = mannwhitneyu(rep, nor, alternative="two-sided")

    con = data.marts()
    found, strong, s_app, s_conv = con.execute(
        "SELECT count(*), sum(strong::int), sum((strong and applied)::int), "
        "sum((strong and conversation)::int) FROM fct_listings").fetchone()
    con.close()

    timed = df[df["days_to_response"].notna() & (df["days_to_response"] >= 0)]
    pos = timed.loc[timed["outcome"].isin(["invite", "assess"]), "days_to_response"]

    inv = df.assign(i=(df["outcome"] == "invite").astype(int))
    grp = lambda col, val: inv[inv[col] == val]["i"].agg(["sum", "count"])
    prog, jun = grp("kind", "prog"), grp("kind", "junior")
    con_e, sca, cor = grp("employer", "consult"), grp("employer", "scale"), grp("employer", "corp")
    overall = pct(inv["i"].mean())

    expected = [
        # insight 1
        f"replied {pct(top['replied'].mean())}% of the time",
        f"a conversation {pct((top['outcome'] == 'invite').mean())}% of the time",
        f"replied {pct(att['replied'].mean())}% and converted {pct((att['outcome'] == 'invite').mean())}%",
        f"(median {nor.median():.0f} against {rep.median():.0f}",
        f"Mann-Whitney U test, p = {p:.2f})",
        f"the {len(scored)} scored applications",
        (f"about {round(len(scored) * top['replied'].mean())} replies and "
         f"about {round(len(scored) * att['replied'].mean())}"),
        f"({pct(top['replied'].mean())}% to {pct(att['replied'].mean())}%)",
        # insight 2
        (f"{found:,} were found, {strong} scored as strong, {s_app} of those became an application, "
         f"and {s_conv} became a first conversation"),
        f"only {pct(s_app / strong)}% of what the agent calls a strong match",
        f"{strong - s_app} of {strong} strong alerts never led to an application",
        # insight 3
        f"within {pos.max():.0f} days of applying (n = {len(pos)}, median {pos.median():.0f} day",
        # insight 4
        (f"replied {pct(df[df['found_by'] == 'self']['replied'].mean())}% of the time, "
         f"against {pct(df[df['found_by'] == 'jobagent']['replied'].mean())}%"),
        f"(n = {int((df['found_by'] == 'jobagent').sum())} for the agent)",
        (f"Indeed led to a conversation {pct(inv[inv['channel'] == 'indeed']['i'].mean())}% of the time "
         f"against {pct(inv[inv['channel'] == 'ats']['i'].mean())}% for company sites"),
        # insight 5
        f"{pct(prog['sum'] / prog['count'])}% of the time ({int(prog['sum'])} of {int(prog['count'])})",
        (f"{pct(jun['sum'] / jun['count'])}% for roles posted as a generic junior opening "
         f"({int(jun['sum'])} of {int(jun['count'])})"),
        (f"consultancies converted {pct(con_e['sum'] / con_e['count'])}% "
         f"({int(con_e['sum'])} of {int(con_e['count'])})"),
        f"scale-ups at {pct(sca['sum'] / sca['count'])}% and big corporates at {pct(cor['sum'] / cor['count'])}%",
        f"The overall rate was {overall}%",
        f"about {round(int(prog['count']) * overall / 100)} conversations; they yielded {int(prog['sum'])}",
    ]
    for phrase in expected:
        check(f"claims: INSIGHTS.md says \"{phrase[:72]}\"", flat(phrase) in text)


if __name__ == "__main__":
    structure()
    style()
    try:
        demo = data.setting("demo") == "1"
    except Exception:  # noqa: BLE001  (no demo key in a real export)
        demo = False
    if demo:
        print("note  demo dataset detected: claim checks skipped, INSIGHTS.md describes the real search")
    else:
        claims()
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else f'{len(FAILS)} CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)
