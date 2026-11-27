import polars as pl

from .config import CSA, GROUPS, NO_LEVER, PS, SHORT_NAMES, THEMES, TREND_MEASURES, YEAR
from .data import KEYS, engagement_by_org

STATUS_LABEL = {"Above expected": "Above prediction", "As expected": "As predicted", "Below expected": "Below prediction"}
STATUS_ORDER = {"Above expected": 1, "As expected": 2, "Below expected": 3}
TO_MEDIAN = "To the median"
BEST_LEVER = "Its best lever"
WHOLE_BRANCH = " (whole branch)"
SUB_UNIT = "Sub-unit"
COMPARE = ["Now", "After", "CSA overall"]
MODEL_NAMES = {"EBM": "EBM (Compass)", "Blend": "Blend of four models"}
THEME_ORDER = {name: i + 1 for i, (name, _) in enumerate(THEMES)}


def excel_name(table: str) -> str:
    return table.replace(" ", "")


def team_id() -> pl.Expr:
    return pl.concat_str([pl.col("l2"), pl.col("l3")], separator="-")


def display_name(tid: str, official: str) -> str:
    return SHORT_NAMES.get(tid, official).replace(" & ", " and ").replace("/", "-").replace(",", "")


def round_floats(df: pl.DataFrame, digits: int = 2) -> pl.DataFrame:
    return df.with_columns(pl.col(pl.Float64).round(digits))


def team_table(teams: pl.DataFrame, radar: pl.DataFrame, levers: pl.DataFrame) -> pl.DataFrame:
    csa = (teams.filter(pl.col("l1") == CSA).with_columns(tid=team_id())
                .join(radar, on=KEYS).join(levers, on=KEYS).sort(KEYS))
    branches = {r["l2"]: display_name(r["tid"], r["unit_e"]) for r in csa.filter(pl.col("l3") == "0").iter_rows(named=True)}
    parents = set(csa.filter(pl.col("l3") != "0")["l2"])
    rows = []
    for sort, r in enumerate(csa.iter_rows(named=True), start=1):
        rows.append({
            "Team ID": r["tid"],
            "Team": display_name(r["tid"], r["unit_e"]) + (WHOLE_BRANCH if r["l3"] == "0" and r["l2"] in parents else ""),
            "Branch": branches[r["l2"]], "Level": "Branch" if r["l3"] == "0" else SUB_UNIT, "Respondents": r["n"],
            "Engagement": r["engagement"], "Expected": r["expected"],
            "Range low": max(0.0, r["range_low"]), "Range high": min(100.0, r["range_high"]), "Status": r["status"],
            "Status label": STATUS_LABEL[r["status"]], "Status order": STATUS_ORDER[r["status"]],
            "Change managed well %": r["Q39"], "Top lever": r["top_lever"],
            "Top lever gain": r["top_gain"], "Cross-check lever": r["ridge_lever"], "Team key": sort,
        })
    return round_floats(pl.DataFrame(rows), 1)


def theme_table(importance: pl.DataFrame) -> pl.DataFrame:
    ranked = importance.sort("ebm", descending=True)["theme"].to_list()
    return pl.DataFrame([{"Theme": r["theme"], "Theme key": THEME_ORDER[r["theme"]],
                          "Importance": round(100 * max(r["ebm"], 0.0), 1), "Importance rank": ranked.index(r["theme"]) + 1}
                         for r in importance.iter_rows(named=True)])


def team_keys(team: pl.DataFrame) -> pl.DataFrame:
    return team.select(pl.col("Team ID").alias("tid"), "Team key")


def theme_score_table(scores: pl.DataFrame, team: pl.DataFrame) -> pl.DataFrame:
    return round_floats(scores.with_columns(tid=team_id()).join(team_keys(team), on="tid").select(
        "Team key", pl.col("theme").replace_strict(THEME_ORDER).alias("Theme key"), pl.col("gap").alias("Gap"),
        pl.col("gain_ebm").alias("Lever gain"), pl.col("rank").alias("Lever rank")))


def whatif_table(whatif: pl.DataFrame, team: pl.DataFrame, scores: pl.DataFrame) -> pl.DataFrame:
    engagement = team.select(pl.col("Team ID").alias("tid"), "Team key", pl.col("Engagement").alias("base"))
    steps = whatif.filter(pl.col("improvement") > 0).with_columns(tid=team_id()).select(
        "tid", "theme", "improvement", "change", how_far=pl.format("{} points", "improvement"))
    median = scores.with_columns(tid=team_id()).select(
        "tid", "theme", improvement=(-pl.col("gap")).clip(lower_bound=0).round(0).cast(pl.Int64),
        change=pl.col("gain_ebm"), how_far=pl.lit(TO_MEDIAN))
    rows = pl.concat([median, steps]).with_columns(lever_theme=pl.col("theme"))
    best = scores.filter(pl.col("rank") == 1).with_columns(tid=team_id()).select("tid", "theme")
    unclear = team.filter(pl.col("Top lever") == NO_LEVER)["Team ID"]
    best_rows = rows.join(best, on=["tid", "theme"]).with_columns(
        theme=pl.lit(BEST_LEVER), change=pl.when(pl.col("tid").is_in(unclear.implode())).then(0.0).otherwise("change"))
    rows = pl.concat([rows, best_rows])
    return round_floats(rows.join(engagement, on="tid").select(
        "Team key", pl.col("theme").alias("Theme"), pl.col("lever_theme").alias("Theme name"), pl.col("how_far").alias("How far"),
        pl.when(pl.col("how_far") == TO_MEDIAN).then(0).otherwise(pl.col("improvement")).alias("How far order"),
        pl.col("improvement").alias("Improvement"),
        (pl.col("base") + pl.col("change")).clip(upper_bound=100).alias("Engagement after")))


def compare_table() -> pl.DataFrame:
    return pl.DataFrame({"Item": COMPARE, "Order": list(range(1, len(COMPARE) + 1))})


def trend_table(departments: pl.DataFrame) -> pl.DataFrame:
    orgs = {CSA: "CSA", PS: "Public service"}
    scoped = departments.filter(pl.col("l1").is_in(list(orgs)))
    questions = (scoped.filter(pl.col("q").is_in(list(TREND_MEASURES)))
                       .with_columns(measure=pl.col("q").replace_strict(TREND_MEASURES))
                       .pivot(on="measure", index=["l1", "survey_year"], values="v", aggregate_function="first"))
    engagement = engagement_by_org(scoped).rename({"engagement": "Engagement"})
    return round_floats(questions.join(engagement, on=["l1", "survey_year"])
                        .with_columns(Year=pl.col("survey_year").cast(pl.Int64),
                                      Organization=pl.col("l1").replace_strict(orgs))
                        .select(["Year", "Organization", *TREND_MEASURES.values(), "Engagement"])
                        .sort(["Organization", "Year"]), 1)


def employee_group_table(groups: pl.DataFrame) -> pl.DataFrame:
    scores = dict(groups.filter(pl.col("q") == "Q39").select("demcode", "v").iter_rows())
    return pl.DataFrame([{"Group": label, "Sort": sort, "Change managed well": scores.get(code)}
                         for sort, (code, label) in enumerate(GROUPS, start=1)])


def metric_table(team, trend, departments, effect, radar_info, compass_info) -> pl.DataFrame:
    latest = trend.filter(pl.col("Year") == trend["Year"].max())
    csa_respondents = departments.filter((pl.col("l1") == CSA) & (pl.col("survey_year") == str(YEAR)) & (pl.col("q") == "Q39"))
    metrics = {
        "CSA respondents": csa_respondents["n"][0],
        "Departments compared": effect["departments"],
        "Mission cushion": effect["effect"],
        "Cushion rank": effect["rank"],
        "Training teams": radar_info["teams"],
        "Median teams": compass_info["teams"],
        "Training departments": radar_info["departments"],
        "Radar R2": radar_info["r2"],
        "Radar questions": radar_info["questions"],
        "Radar AUC": radar_info["auc_bottom_quarter"],
        "Range coverage": 100 * radar_info["coverage"],
        "Teams where models agree": int((team["Top lever"] == team["Cross-check lever"]).sum()),
        "Teams with a clear lever": int((team["Top lever"] != NO_LEVER).sum()),
        "CSA engagement": latest.filter(pl.col("Organization") == "CSA")["Engagement"][0],
        "Public service engagement": latest.filter(pl.col("Organization") == "Public service")["Engagement"][0],
    }
    return pl.DataFrame({"Metric": list(metrics), "Value": [round(float(v), 3) for v in metrics.values()]})


def usage_label(text: str) -> str:
    if text.startswith("Radar"):
        return "Radar + cross-check"
    if text.startswith("Compass"):
        return "Compass"
    if text.startswith("Comparison only ("):
        return "One test round"
    if text.startswith("Not run"):
        return "Not run (licence)"
    return "Compared only"


def short_model_name(model: str) -> str:
    base = model.split(" (")[0]
    return next((name for key, name in MODEL_NAMES.items() if base.startswith(key)), base)


def model_comparison_table(comparison: pl.DataFrame) -> pl.DataFrame:
    return comparison.select("Model", pl.col("Model").map_elements(short_model_name, return_dtype=pl.String).alias("Short name"),
                             "R2 (16 drivers)",
                             pl.col("Used in report").map_elements(usage_label, return_dtype=pl.String))


def build(data: dict, radar, radar_info, levers, scores, whatif, importance, compass_info, effect: dict,
          comparison: pl.DataFrame) -> dict:
    team = team_table(data["teams"], radar, levers)
    trend = trend_table(data["departments"])
    return {
        "Team": team.drop("Team ID"),
        "Theme": theme_table(importance),
        "Theme Score": theme_score_table(scores, team),
        "What If": whatif_table(whatif, team, scores),
        "Compare": compare_table(),
        "Trend": trend,
        "Employee Group": employee_group_table(data["groups"]),
        "Metric": metric_table(team, trend, data["departments"], effect, radar_info, compass_info),
        "Model Comparison": model_comparison_table(comparison),
    }
