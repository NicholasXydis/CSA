import polars as pl

from ..config import DRIVERS, PREVIOUS_YEAR, YEAR
from .titles import NUMBER_WORDS


def _value(table: pl.DataFrame, filters: dict, column: str):
    rows = table.filter(pl.all_horizontal([pl.col(k) == v for k, v in filters.items()]))
    return None if rows.is_empty() else rows[column][0]


def _trend(tables: dict, organization: str, year: int, column: str = "Change managed well"):
    return _value(tables["Trend"], {"Organization": organization, "Year": year}, column)


def _metric(tables: dict, name: str):
    return _value(tables["Metric"], {"Metric": name}, "Value")


def overview_title(tables: dict) -> str:
    now, before = _trend(tables, "CSA", YEAR), _trend(tables, "CSA", PREVIOUS_YEAR)
    lead = _trend(tables, "CSA", YEAR, "Engagement") - _trend(tables, "Public service", YEAR, "Engagement")
    if before - now >= 5 and lead >= 3:
        return f"CSA leads on engagement, but ratings of change fell {before - now:.0f} points since {PREVIOUS_YEAR}"
    if before - now >= 5:
        return f"Ratings of change at CSA fell {before - now:.0f} points since {PREVIOUS_YEAR}"
    return "How CSA teams experience change"


def trend_title(tables: dict) -> str:
    lead_before = _trend(tables, "CSA", PREVIOUS_YEAR) - _trend(tables, "Public service", PREVIOUS_YEAR)
    lead_now = _trend(tables, "CSA", YEAR) - _trend(tables, "Public service", YEAR)
    if lead_before - lead_now >= 5 and lead_now < 3:
        return "CSA's lead on change has almost gone"
    return f"{_trend(tables, 'CSA', YEAR):.0f}% now say change is managed well"


def groups_title(tables: dict) -> str:
    low = tables["Employee Group"].drop_nulls("Change managed well").sort("Change managed well").row(0, named=True)
    return f"{low['Group']} rate change lowest"


def importance_title(tables: dict) -> str:
    top = tables["Theme"].sort("Importance", descending=True)["Theme"].to_list()[:2]
    return f"{top[0]} and {top[1].lower()} matter most"


def model_title(tables: dict) -> str:
    scores = tables["Model Comparison"].drop_nulls("R2 (16 drivers)")
    best = scores["R2 (16 drivers)"].max()
    ridge = scores.filter(pl.col("Model") == "Ridge")["R2 (16 drivers)"][0]
    return "Simple models were as accurate as complex ones" if best - ridge <= 0.002 else "How accurate each model is"


def model_range_title(tables: dict) -> str:
    scores = tables["Model Comparison"]["R2 (16 drivers)"].drop_nulls()
    return f"All {scores.len()} models explained {scores.min():.0%} to {scores.max():.0%} from {len(DRIVERS)} questions"


def overview_tones(tables: dict) -> dict:
    engagement = _trend(tables, "CSA", YEAR, "Engagement") - _trend(tables, "Public service", YEAR, "Engagement")
    change = _trend(tables, "CSA", YEAR) - _trend(tables, "CSA", PREVIOUS_YEAR)
    approvals = _trend(tables, "CSA", YEAR, "Approval stages") - _trend(tables, "Public service", YEAR, "Approval stages")
    return {"engagement": "good" if engagement >= 0 else "bad", "change": "good" if change >= 0 else "bad",
            "cushion": "good" if _metric(tables, "Mission cushion") >= 0 else "bad", "approvals": "bad" if approvals > 0 else "good"}


def chips(tables: dict) -> list[str]:
    gaps = (tables["Theme Score"].group_by("Team key").agg(pl.col("Gap").mean())
            .join(tables["Team"].select("Team key", "Branch"), on="Team key").sort("Gap"))
    above = int((tables["Team"]["Status"] == "Above expected").sum())
    count = NUMBER_WORDS[above - 1].capitalize() if 0 < above <= len(NUMBER_WORDS) else str(above)
    spots = {0: "See which teams beat their prediction", 1: "One bright spot to learn from"}
    return [f"{gaps['Branch'][0]} struggles most", spots.get(above, f"{count} bright spots to learn from"),
            "See what would help each team"]


def all_titles(tables: dict) -> dict:
    return {name: build(tables) for name, build in {
        "overview": overview_title, "trend": trend_title, "groups": groups_title, "importance": importance_title,
        "model": model_title, "model_range": model_range_title, "tones": overview_tones, "chips": chips,
    }.items()}
