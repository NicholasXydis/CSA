import time
import warnings
from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from lightgbm import LGBMRegressor
from matplotlib.ticker import PercentFormatter
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNetCV
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from xgboost import XGBRegressor

from changemap import data
from changemap.config import ACCENT, DRIVERS, INK, MODEL_COMPARISON, MUTED, QUIET, ROOT, THEMES
from changemap.data import is_problem_item
from changemap.models import (
    FOLDS,
    compass,
    conformal,
    covered,
    make_ebm,
    make_ridge,
    metrics,
    out_of_fold,
    training_set,
)
from changemap.powerbi.dax import LOW

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": QUIET, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "text.color": INK, "axes.titlecolor": INK, "axes.titlesize": 10.5, "axes.titlelocation": "left"})

JOBS = {"84 questions": "Radar", "16 drivers": "Compass"}
CHOSEN = {"84 questions": "Ridge", "16 drivers": "EBM (Microsoft Research)"}
BLEND = ["Ridge", "Support vector (SVR)", "LightGBM (Microsoft)", "EBM (Microsoft Research)"]
BLEND_NAME = "Blend (ridge + SVR + LightGBM + EBM)"
USES = {"Ridge": "Radar (84 questions) + Compass cross-check", "EBM (Microsoft Research)": "Compass (16 drivers)"}
PRETRAINED = [
    {"Model": "Mitra (Hugging Face, pretrained)", "Family": "Pretrained transformer", "Explainable": "No",
     "R2 (16 drivers)": 0.688, "Used in report": "Comparison only (one test round; ridge 0.678 on the same round; ~637 s)"},
    {"Model": "TabPFN (Hugging Face, pretrained)", "Family": "Pretrained transformer", "Explainable": "No",
     "Used in report": "Not run (licence acceptance required)"},
]
CURVES = {"Q14": "input into decisions", "Q09": "credit for work well done", "Q38": "vision communicated",
          "Q19a": "work suffers from changing priorities"}
THEME_OF = {question: (theme, len(questions)) for theme, questions in THEMES for question in questions}
TEAM_SIZES = [10, 20, 50, 150, 300]
SIZE_BANDS = [(10, 20, "10 to 19"), (20, 50, "20 to 49"), (50, 150, "50 to 149"), (150, None, "150 or more")]
TARGET = 0.9


def scaled(model):
    return make_pipeline(StandardScaler(), model)


def gradient_boosting(**options):
    return HistGradientBoostingRegressor(max_depth=4, learning_rate=0.05, max_iter=400, l2_regularization=1.0,
                                         random_state=0, **options)


CANDIDATES = {
    "Ridge": ("Linear", "Yes", make_ridge),
    "Elastic net": ("Linear", "Yes", lambda: scaled(ElasticNetCV(l1_ratio=[0.2, 0.5, 0.8], cv=3, alphas=30))),
    "k-nearest neighbours": ("Distance", "Partly", lambda: scaled(KNeighborsRegressor(25, weights="distance"))),
    "Support vector (SVR)": ("Kernel", "No", lambda: scaled(SVR(C=10, epsilon=1.0))),
    "Neural network (MLP)": ("Neural network", "No", lambda: scaled(MLPRegressor(
        hidden_layer_sizes=(64, 32), alpha=1e-2, early_stopping=True, max_iter=800, random_state=0))),
    "Random forest": ("Tree ensemble", "Partly", lambda: RandomForestRegressor(
        500, min_samples_leaf=5, max_features=0.5, n_jobs=-1, random_state=0)),
    "Extra trees": ("Tree ensemble", "Partly", lambda: ExtraTreesRegressor(
        500, min_samples_leaf=3, max_features=0.5, n_jobs=-1, random_state=0)),
    "Gradient boosting (scikit-learn)": ("Tree ensemble", "Partly", gradient_boosting),
    "LightGBM (Microsoft)": ("Tree ensemble", "Partly", lambda: LGBMRegressor(
        n_estimators=700, learning_rate=0.03, num_leaves=15, min_child_samples=20, subsample=0.8, subsample_freq=1,
        colsample_bytree=0.8, reg_lambda=1.0, verbose=-1, random_state=0)),
    "XGBoost": ("Tree ensemble", "Partly", lambda: XGBRegressor(
        n_estimators=700, learning_rate=0.03, max_depth=4, subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0,
        random_state=0, n_jobs=-1)),
    "EBM (Microsoft Research)": ("Glass-box", "Yes", make_ebm),
}
DRIVERS_ONLY = {"Monotone boosting": ("Tree ensemble", "Partly", lambda: gradient_boosting(
    monotonic_cst=[-1 if is_problem_item(question) else 1 for question in DRIVERS]))}


@dataclass
class Run:
    teams: pl.DataFrame
    sets: dict
    results: pl.DataFrame
    predictions: dict
    folds: dict


def run_comparison() -> Run:
    survey = data.load()
    teams = survey["teams"]
    columns = {"84 questions": survey["radar_questions"], "16 drivers": DRIVERS}
    sets = {name: training_set(teams, columns[name]) for name in JOBS}
    predictions, folds, rows = {}, {}, []
    for set_name in ["16 drivers", "84 questions"]:
        X, y, groups, n = sets[set_name]
        extra = DRIVERS_ONLY if set_name == "16 drivers" else {}
        for name, (family, explainable, make) in {**CANDIDATES, **extra}.items():
            start = time.time()
            predictions[set_name, name], folds[set_name] = out_of_fold(make, X, y, groups)
            rows.append({"set": set_name, "model": name, "family": family, "explainable": explainable,
                         **metrics(y, predictions[set_name, name], n), "seconds": time.time() - start})
        blend = np.mean([predictions[set_name, name] for name in BLEND], axis=0)
        rows.append({"set": set_name, "model": BLEND_NAME, "family": "Ensemble", "explainable": "No",
                     **metrics(y, blend, n), "seconds": float("nan")})
    return Run(teams, sets, pl.DataFrame(rows), predictions, folds)


def _table(frame: pl.DataFrame, formats: dict | None = None):
    return frame.to_pandas().style.hide(axis="index").format(formats or {}, na_rep="")


def _heading(fig, title: str, subtitle: str) -> None:
    fig.text(0.01, 0.985, title, ha="left", va="top", fontsize=12.5, color=INK, weight="bold")
    fig.text(0.01, 0.925, subtitle, ha="left", va="top", fontsize=9.5, color=MUTED)


def _finish(fig, top: float) -> None:
    fig.tight_layout(rect=(0, 0, 1, top))
    plt.show()


def _label_bars(ax, values, text) -> None:
    for row, value in enumerate(values):
        ax.text(max(value, 0) + 0.01 * ax.get_xlim()[1], row, text(value), va="center", fontsize=8, color=MUTED)


def accuracy_chart(run: Run) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.6), sharex=True)
    for ax, (set_name, job) in zip(axes, JOBS.items()):
        ranked = run.results.filter(pl.col("set") == set_name).sort("r2", maintain_order=True)
        ax.barh(ranked["model"], ranked["r2"], height=0.6,
                color=[ACCENT if model == CHOSEN[set_name] else QUIET for model in ranked["model"]])
        ax.set_xlim(0, 1)
        _label_bars(ax, ranked["r2"], lambda value: f"{value:.0%}")
        ax.set_title(f"{job}, from {set_name}")
        ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.tick_params(axis="y", labelsize=8, length=0)
    _heading(fig, "Simple models match or beat the complex ones",
             "Share of the differences between teams explained, on departments never seen. Teal is the model the "
             "report uses.")
    _finish(fig, 0.89)


def ranges_chart(run: Run) -> None:
    _, y, _, n = run.sets["84 questions"]
    prediction, fold = run.predictions["84 questions", "Ridge"], run.folds["84 questions"]
    ranges, inside = conformal(y, prediction, n, fold), covered(y, prediction, n, fold)
    bands = [(label, (n >= low) & (n < (high or np.inf))) for low, high, label in SIZE_BANDS]
    held = [inside[band].mean() for _, band in bands]
    fig, (width, rate) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.25, 1]})
    sizes = np.arange(10, 301)
    width.plot(sizes, ranges["q90"] / np.sqrt(sizes), color=ACCENT, lw=2, solid_capstyle="round")
    for size in TEAM_SIZES:
        half = ranges["q90"] / np.sqrt(size)
        width.plot(size, half, "o", color=ACCENT, ms=7, markeredgecolor="white", markeredgewidth=1.5)
        width.annotate(f"{size} people, ±{half:.1f}", (size, half), xytext=(8, 6), textcoords="offset points",
                       fontsize=8, color=MUTED)
    width.set_ylim(0, None)
    width.set_xlabel("People in the team")
    width.set_ylabel("Normal range, ± points")
    width.set_title("Small teams get wider ranges")
    rate.bar([f"{label}\n{band.sum():,} teams" for label, band in bands], held, width=0.55,
             color=[LOW if share < TARGET - 0.05 else QUIET for share in held])
    rate.axhline(TARGET, color=INK, lw=1)
    rate.text(len(bands) - 0.5, TARGET + 0.02, "90% target", ha="right", fontsize=8, color=INK)
    for column, share in enumerate(held):
        rate.text(column, share + 0.02, f"{share:.0%}", ha="center", fontsize=9, color=MUTED)
    rate.set_ylim(0, 1.08)
    rate.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    rate.set_xlabel("People in the team")
    rate.set_title("How often teams landed inside their range")
    rate.tick_params(axis="x", length=0, labelsize=8.5)
    _heading(fig, f"The ranges held {ranges['coverage']:.0%} of the time overall, but only {held[-1]:.0%} for the "
                  "largest teams", "Checked on departments never seen. Each team's range should hold 9 times out of 10.")
    _finish(fig, 0.86)


def importance_chart(run: Run) -> None:
    _, _, _, importance, _ = compass(run.teams)
    importance = importance.with_columns(points=pl.col("ebm").clip(lower_bound=0) * 100)
    ranked = importance.sort("points", maintain_order=True)
    first, second = importance.sort("points", descending=True)["theme"][:2]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.barh(ranked["theme"], ranked["points"], height=0.6,
            color=[ACCENT if theme in (first, second) else QUIET for theme in ranked["theme"]])
    _label_bars(ax, ranked["points"], lambda value: f"{value:.1f}")
    ax.set_xlabel("Share explained lost, in points of R²")
    ax.tick_params(axis="y", length=0)
    _heading(fig, f"{first} and {second.lower()} matter most",
             "How much less of the differences between teams Compass explains when one theme is scrambled, on "
             "departments never seen")
    _finish(fig, 0.88)


def curves_chart(run: Run) -> None:
    X, y, _, _ = run.sets["16 drivers"]
    ebm = make_ebm().fit(X, y)
    median = np.median(X, axis=0)
    middle = ebm.predict(median[None])[0]
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.8), sharey=True)
    for ax, (question, label) in zip(axes.flat, CURVES.items()):
        column = DRIVERS.index(question)
        grid = np.linspace(*np.percentile(X[:, column], [1, 99]), 40)
        inputs = np.tile(median, (len(grid), 1))
        inputs[:, column] = grid
        ax.plot(grid, ebm.predict(inputs), color=ACCENT, lw=2, solid_capstyle="round")
        ax.plot(median[column], middle, "o", color=INK, ms=7, markeredgecolor="white", markeredgewidth=1.5)
        ax.annotate("median team", (median[column], middle), xytext=(8, -14), textcoords="offset points", fontsize=8,
                    color=MUTED)
        theme, size = THEME_OF[question]
        ax.set_title(f"{theme}, {label}" + (f" (1 of {size} questions)" if size > 1 else ""))
        if is_problem_item(question):
            ax.invert_xaxis()
            ax.set_xlabel("% whose work suffers, fewer to the right")
        else:
            ax.set_xlabel("% who agree")
    fig.supylabel("Predicted engagement", color=MUTED, fontsize=10)
    _heading(fig, "Better answers never lower predicted engagement",
             "Each curve changes one question and holds the other 15 at the median, over the range real teams cover")
    _finish(fig, 0.9)


def data_table(run: Run):
    return _table(pl.DataFrame([{"Model": JOBS[name], "Reads": name, "Teams": len(y), "Departments": len(set(groups)),
                                 "Test rounds": FOLDS.n_splits} for name, (_, y, groups, _) in run.sets.items()]),
                  {"Teams": "{:,}"})


def scores_table(run: Run):
    explainable = run.results.unique("model", keep="first", maintain_order=True).select("model", "explainable")
    radar = run.results.filter(pl.col("set") == "84 questions").select(
        "model", "r2_n50", "mae", "within5", "auc_bottom_quarter", "seconds")
    summary = (run.results.pivot(on="set", index="model", values="r2")
                          .join(explainable, on="model")
                          .join(radar, on="model", how="left")
                          .sort("84 questions", descending=True, nulls_last=True, maintain_order=True))
    return _table(summary.select(
        pl.col("model").alias("Model"), pl.col("explainable").alias("Explainable"),
        pl.col("84 questions").alias("R² 84 questions"), pl.col("16 drivers").alias("R² 16 drivers"),
        pl.col("r2_n50").alias("R² teams of 50+"), pl.col("mae").alias("Average miss"),
        pl.col("within5").alias("Within 5 points"), pl.col("auc_bottom_quarter").alias("AUC"),
        pl.col("seconds").alias("Seconds")),
        {"R² 84 questions": "{:.3f}", "R² 16 drivers": "{:.3f}", "R² teams of 50+": "{:.3f}", "Average miss": "{:.1f}",
         "Within 5 points": "{:.0%}", "AUC": "{:.3f}", "Seconds": lambda value: "<0.1" if value < 0.05 else f"{value:.1f}"})


def save_comparison(run: Run) -> None:
    radar = run.results.filter(pl.col("set") == "84 questions").select(
        "model", pl.col("r2_n50").alias("r2_50"), pl.col("auc_bottom_quarter").alias("auc"), "seconds")
    comparison = (run.results.pivot(on="set", index=["model", "family", "explainable"], values="r2")
                             .join(radar, on="model", how="left")
                             .select(pl.col("model").alias("Model"), pl.col("family").alias("Family"),
                                     pl.col("explainable").alias("Explainable"),
                                     pl.col("16 drivers").round(3).alias("R2 (16 drivers)"),
                                     pl.col("84 questions").round(3).alias("R2 (84 questions)"),
                                     pl.col("r2_50").round(3).alias("R2 50+ people (84 questions)"),
                                     pl.col("auc").round(3).alias("AUC struggling (84 questions)"),
                                     pl.col("seconds").round(1).alias("Seconds (84 questions)"),
                                     pl.col("model").replace_strict(USES, default="Comparison only").alias("Used in report"))
                             .sort("R2 (16 drivers)", descending=True, maintain_order=True))
    comparison = pl.concat([comparison, pl.DataFrame(PRETRAINED, schema=comparison.schema)])
    comparison.write_csv(MODEL_COMPARISON)
    print(f"Saved {comparison.height} rows to {MODEL_COMPARISON.relative_to(ROOT).as_posix()}, "
          "which the report's Model card reads")
