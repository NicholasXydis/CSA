import warnings

import numpy as np
import polars as pl
import statsmodels.formula.api as smf
from interpret.glassbox import ExplainableBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import CSA, DRIVERS, LEVER_MIN, NO_LEVER, THEMES
from .data import KEYS, is_problem_item

warnings.filterwarnings("ignore")
FOLDS = GroupKFold(n_splits=5)
WHATIF_STEPS = [0, 5, 10, 15, 20]
THEME_INDEX = {name: [DRIVERS.index(q) for q in questions] for name, questions in THEMES}


def make_ridge():
    return make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20)))


class MonotoneEBM(ExplainableBoostingRegressor):
    def fit(self, X, y, **kwargs):
        super().fit(X, y, **kwargs)
        for index, question in enumerate(DRIVERS):
            self.monotonize(index, increasing=not is_problem_item(question))
        return self


def make_ebm():
    return MonotoneEBM(interactions=0, random_state=0)


def training_set(teams: pl.DataFrame, columns: list[str]):
    train = teams.filter(pl.col("l1") != CSA).drop_nulls(columns)
    return (train.select(columns).to_numpy().astype(float), train["engagement"].to_numpy(),
            train["l1"].to_numpy(), train["n"].to_numpy().astype(float))


def csa_matrix(teams: pl.DataFrame, columns: list[str], fallback: np.ndarray):
    csa = teams.filter(pl.col("l1") == CSA)
    X = csa.select(columns).to_numpy().astype(float)
    return csa, np.where(np.isnan(X), fallback, X)


def r_squared(y, p) -> float:
    return float(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum())


def metrics(y, p, n) -> dict:
    bottom_quarter = y <= np.quantile(y, 0.25)
    return {
        "r2": r_squared(y, p),
        "r2_n50": r_squared(y[n >= 50], p[n >= 50]),
        "mae": float(np.abs(y - p).mean()),
        "within5": float((np.abs(y - p) <= 5).mean()),
        "auc_bottom_quarter": float(roc_auc_score(bottom_quarter, -p)),
    }


def out_of_fold(make, X, y, groups):
    predictions, fold = np.zeros_like(y), np.zeros(len(y), int)
    for k, (train, test) in enumerate(FOLDS.split(X, y, groups)):
        predictions[test] = make().fit(X[train], y[train]).predict(X[test])
        fold[test] = k
    return predictions, fold


def covered(y, p, n, fold) -> np.ndarray:
    score = np.abs(y - p) * np.sqrt(n)
    inside = np.zeros(len(y), bool)
    for k in range(FOLDS.n_splits):
        test = fold == k
        inside[test] = np.abs(y[test] - p[test]) <= np.quantile(score[~test], 0.9) / np.sqrt(n[test])
    return inside


def conformal(y, p, n, fold) -> dict:
    inside = covered(y, p, n, fold)
    return {"coverage": float(np.mean([inside[fold == k].mean() for k in range(FOLDS.n_splits)])),
            "q90": float(np.quantile(np.abs(y - p) * np.sqrt(n), 0.9))}


def radar(teams: pl.DataFrame, questions: list[str]):
    X, y, groups, n = training_set(teams, questions)
    p, fold = out_of_fold(make_ridge, X, y, groups)
    info = {**metrics(y, p, n), **conformal(y, p, n, fold), "teams": len(y), "departments": len(set(groups)),
            "questions": len(questions)}
    model = make_ridge().fit(X, y)
    csa, Xc = csa_matrix(teams, questions, np.median(X, axis=0))
    expected = model.predict(Xc)
    half = info["q90"] / np.sqrt(csa["n"].to_numpy())
    actual = csa["engagement"].to_numpy()
    status = np.select([actual > expected + half, actual < expected - half], ["Above expected", "Below expected"],
                       "As expected")
    return csa.select(KEYS).with_columns(expected=pl.Series(expected), range_low=pl.Series(expected - half),
                                         range_high=pl.Series(expected + half), status=pl.Series(status)), info


def _oriented(values, question):
    return 100 - values if is_problem_item(question) else values


def theme_score(row: np.ndarray, theme: str) -> float:
    return float(np.mean([_oriented(row[j], DRIVERS[j]) for j in THEME_INDEX[theme]]))


def _toward(row: np.ndarray, theme: str, target: np.ndarray) -> np.ndarray:
    moved = row.copy()
    for j in THEME_INDEX[theme]:
        moved[j] = min(moved[j], target[j]) if is_problem_item(DRIVERS[j]) else max(moved[j], target[j])
    return moved


def _shift(row: np.ndarray, theme: str, step: float) -> np.ndarray:
    moved = row.copy()
    for j in THEME_INDEX[theme]:
        moved[j] = max(0.0, moved[j] - step) if is_problem_item(DRIVERS[j]) else min(100.0, moved[j] + step)
    return moved


def _grouped_importance(make, X, y, groups, rng):
    p, drops = np.zeros_like(y), {theme: [] for theme in THEME_INDEX}
    for train, test in FOLDS.split(X, y, groups):
        model = make().fit(X[train], y[train])
        base = model.predict(X[test])
        p[test] = base
        sst = ((y[test] - y[test].mean()) ** 2).sum()
        for theme, columns in THEME_INDEX.items():
            shuffled = X[test].copy()
            shuffled[:, columns] = shuffled[rng.permutation(len(test))][:, columns]
            drops[theme].append((((y[test] - model.predict(shuffled)) ** 2).sum() - ((y[test] - base) ** 2).sum()) / sst)
    return p, {theme: float(np.mean(values)) for theme, values in drops.items()}


def compass(teams: pl.DataFrame):
    X, y, groups, n = training_set(teams, DRIVERS)
    rng = np.random.default_rng(0)
    p, importance = _grouped_importance(make_ebm, X, y, groups, rng)
    info = {"teams": len(y), "departments": len(set(groups)), "ebm": metrics(y, p, n),
            "ridge": metrics(y, out_of_fold(make_ridge, X, y, groups)[0], n)}
    ebm, ridge = make_ebm().fit(X, y), make_ridge().fit(X, y)
    median = np.median(X, axis=0)
    median_score = {theme: float(np.median([theme_score(row, theme) for row in X])) for theme in THEME_INDEX}
    csa, Xc = csa_matrix(teams, DRIVERS, median)
    levers, scores, whatif = [], [], []
    for row_keys, x in zip(csa.select(KEYS).iter_rows(named=True), Xc):
        base_ebm, base_ridge = ebm.predict(x[None])[0], ridge.predict(x[None])[0]
        gains = []
        for theme in THEME_INDEX:
            moved = _toward(x, theme, median)[None]
            gain_ebm = max(0.0, ebm.predict(moved)[0] - base_ebm)
            gain_ridge = max(0.0, ridge.predict(moved)[0] - base_ridge)
            gains.append((gain_ebm, gain_ridge, theme))
            score = theme_score(x, theme)
            scores.append({**row_keys, "theme": theme, "gap": score - median_score[theme], "gain_ebm": gain_ebm})
            whatif += [{**row_keys, "theme": theme, "improvement": step,
                        "change": float(ebm.predict(_shift(x, theme, step)[None])[0] - base_ebm)} for step in WHATIF_STEPS]
        by_ebm, by_ridge = sorted(gains, key=lambda g: -g[0]), sorted(gains, key=lambda g: -g[1])
        rank = {theme: i + 1 for i, (_, _, theme) in enumerate(by_ebm)}
        for score in scores[-len(THEME_INDEX):]:
            score["rank"] = rank[score["theme"]]
        levers.append({**row_keys, "top_lever": by_ebm[0][2] if by_ebm[0][0] >= LEVER_MIN else NO_LEVER,
                       "top_gain": by_ebm[0][0], "ridge_lever": by_ridge[0][2]})
    importance_table = pl.DataFrame([{"theme": theme, "ebm": importance[theme]} for theme in THEME_INDEX])
    return pl.DataFrame(levers), pl.DataFrame(scores), pl.DataFrame(whatif), importance_table, info


def department_effect(teams: pl.DataFrame) -> dict:
    frame = teams.drop_nulls(DRIVERS).select(["l1", "engagement"] + DRIVERS).to_pandas()
    fit = smf.mixedlm("engagement ~ " + " + ".join(DRIVERS), frame, groups=frame["l1"]).fit(reml=True)
    effects = {dept: float(effect.iloc[0]) for dept, effect in fit.random_effects.items()}
    margin = 1.96 * float(np.sqrt(fit.random_effects_cov[CSA].values[0, 0]))
    return {"effect": effects[CSA], "low": effects[CSA] - margin, "high": effects[CSA] + margin,
            "rank": sorted(effects.values(), reverse=True).index(effects[CSA]) + 1, "departments": len(effects)}
