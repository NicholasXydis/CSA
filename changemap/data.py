import json
import re
import shutil
import urllib.request
from datetime import date
from pathlib import Path

import duckdb
import polars as pl

from .config import (
    BASE_URL,
    CACHE,
    CSA,
    DATASET_PAGE,
    DOWNLOADS,
    ENGAGEMENT,
    GROUPS,
    MAIN_CSA,
    MAIN_FULL,
    PROBLEM_PREFIXES,
    RAW,
    SUBSET_ORGS,
    SUBSET_UNITS,
    USER_AGENT,
    YEAR,
)

KEYS = ["l1", "l2", "l3", "l4", "l5"]
CACHED = ["units", "departments", "groups"]
SOURCE = CACHE / "source.json"


def is_problem_item(question: str) -> bool:
    return question.startswith(PROBLEM_PREFIXES)


def _value_sql() -> str:
    problem = " or ".join(f"QUESTION like '{p}%'" for p in PROBLEM_PREFIXES)
    raw = f"(case when {problem} then try_cast(AGREE as double) else try_cast(POSITIVE as double) end)"
    return f"case when {raw} between 0 and 100 then {raw} end"


def _keep_csa_rows(source, target) -> None:
    prefix = CSA.encode() + b","
    target.write(source.readline())
    for line in source:
        if line.startswith(prefix):
            target.write(line)


def _download(name: str) -> Path:
    request = urllib.request.Request(BASE_URL + DOWNLOADS[name], headers={"User-Agent": USER_AGENT})
    partial = RAW / f"{name}.part"
    try:
        with urllib.request.urlopen(request, timeout=300) as response, open(partial, "wb") as target:
            if name == MAIN_CSA:
                _keep_csa_rows(response, target)
            else:
                shutil.copyfileobj(response, target, 1 << 20)
    except OSError as error:
        raise SystemExit(f"Could not download {DOWNLOADS[name]} ({type(error).__name__}), so nothing was changed. "
                         f"Download {', '.join(DOWNLOADS.values())} from {DATASET_PAGE} into {RAW}, "
                         "then run uv run changemap again.") from None
    return partial


def _download_all(names) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, partial in [(name, _download(name)) for name in names]:
        partial.replace(RAW / name)


def _modified(path: Path) -> float:
    return path.stat().st_mtime if path.exists() else 0.0


def _cache_is_current() -> bool:
    cached = [CACHE / f"{name}.parquet" for name in CACHED]
    raw = [RAW / name for name in [*DOWNLOADS, MAIN_FULL]]
    return all(path.exists() for path in cached) and max(map(_modified, raw)) <= min(map(_modified, cached))


def _ensure_raw_files() -> None:
    full, csa = RAW / MAIN_FULL, RAW / MAIN_CSA
    if _modified(full) > _modified(csa):
        with open(full, "rb") as source, open(csa, "wb") as target:
            _keep_csa_rows(source, target)
    _download_all([name for name in DOWNLOADS if not (RAW / name).exists()])


def _sql_path(path: Path) -> str:
    return "'" + str(path).replace("'", "''") + "'"


def _load_cp1252(con, name: str, alias: str) -> None:
    utf8 = RAW / f"{alias}.utf8.csv"
    with open(RAW / name, encoding="cp1252", errors="replace", newline="") as source, \
         open(utf8, "w", encoding="utf-8", newline="") as target:
        while chunk := source.read(1 << 24):
            target.write(chunk)
    con.sql(f"create table {alias} as select * from read_csv({_sql_path(utf8)}, all_varchar=true)")
    utf8.unlink()


def _export(con, query: str, name: str) -> None:
    con.sql(f"copy ({query}) to {_sql_path(CACHE / f'{name}.parquet')} (format parquet)")


def prepare(refresh: bool = False) -> None:
    if refresh:
        _download_all(DOWNLOADS)
    if _cache_is_current():
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    _ensure_raw_files()
    con = duckdb.connect()
    _load_cp1252(con, SUBSET_UNITS, "units")
    _load_cp1252(con, SUBSET_ORGS, "orgs")
    con.sql(f"create table main as select * from read_csv({_sql_path(RAW / MAIN_CSA)}, all_varchar=true)")
    value = _value_sql()
    codes = ", ".join(f"'{code}'" for code, _ in GROUPS)
    _export(con, f"""
        select LEVEL1ID l1, LEVEL2ID l2, LEVEL3ID l3, LEVEL4ID l4, LEVEL5ID l5,
               any_value(DESCRIP_E) unit_e, QUESTION q, max({value}) v, max(try_cast(ANSCOUNT as int)) n
        from units
        where SURVEYR = '{YEAR}' and LEVEL2ID not in ('0', '999')
        group by all""", "units")
    _export(con, f"""
        select LEVEL1ID l1, SURVEYR survey_year, QUESTION q, max({value}) v, max(try_cast(ANSCOUNT as int)) n
        from orgs
        where LEVEL2ID = '0' and coalesce(BYCOND, '') = ''
        group by all""", "departments")
    _export(con, f"""
        select DEMCODE demcode, QUESTION q, max({value}) v, max(try_cast(ANSCOUNT as int)) n
        from main
        where LEVEL1ID = '{CSA}' and LEVEL2ID = '0' and SURVEYR = '{YEAR}' and DEMCODE in ({codes})
        group by all""", "groups")
    _record_source(date.today())


def _question_number(question: str) -> int:
    match = re.match(r"Q(\d+)", question)
    return int(match.group(1)) if match else 999


def _team_table(units: pl.DataFrame) -> pl.DataFrame:
    wide = units.pivot(on="q", index=KEYS, values="v", aggregate_function="first")
    labels = units.filter(pl.col("q") == "Q54").select(KEYS + ["unit_e", "n"])
    teams = (wide.join(labels, on=KEYS)
                 .filter(pl.all_horizontal([pl.col(q).is_not_null() for q in ENGAGEMENT]) & pl.col("n").is_not_null())
                 .with_columns(engagement=pl.mean_horizontal(*ENGAGEMENT))
                 .sort(KEYS))
    return teams.select(KEYS + sorted(c for c in teams.columns if c not in KEYS))


def _radar_questions(teams: pl.DataFrame) -> list[str]:
    candidates = [c for c in teams.columns if c.startswith("Q") and c not in ENGAGEMENT
                  and (_question_number(c) <= 56 or c.startswith("Q73") or c in ("Q80", "Q81"))]
    covered = [c for c in candidates if teams[c].is_not_null().mean() >= 0.97]
    return sorted(covered, key=lambda c: (_question_number(c), c))


def _record_source(day: date) -> None:
    SOURCE.write_text(json.dumps({"downloaded": day.isoformat(), "page": DATASET_PAGE}, indent=2) + "\n", encoding="utf-8",
                      newline="\n")


def source_date() -> date:
    if not SOURCE.exists():
        _record_source(date.fromtimestamp((CACHE / "units.parquet").stat().st_mtime))
    return date.fromisoformat(json.loads(SOURCE.read_text(encoding="utf-8"))["downloaded"])


def load(refresh: bool = False) -> dict:
    prepare(refresh)
    teams = _team_table(pl.read_parquet(CACHE / "units.parquet"))
    return {
        "teams": teams,
        "radar_questions": _radar_questions(teams),
        "departments": pl.read_parquet(CACHE / "departments.parquet"),
        "groups": pl.read_parquet(CACHE / "groups.parquet"),
    }


def engagement_by_org(departments: pl.DataFrame) -> pl.DataFrame:
    return (departments.filter(pl.col("q").is_in(ENGAGEMENT))
            .group_by(["l1", "survey_year"])
            .agg(engagement=pl.col("v").mean(), items=pl.col("v").count())
            .filter(pl.col("items") == len(ENGAGEMENT))
            .drop("items"))
