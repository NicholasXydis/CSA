import inspect
import json
import re
import shutil

import polars as pl
import pytest

from changemap import data, tables
from changemap.pipeline import build
from changemap.powerbi import findings, report_pages, write_project
from changemap.powerbi import pages as layout
from changemap.powerbi.icons import resources
from changemap.powerbi.measures import MEASURES
from changemap.powerbi.pbir import referenced_fields
from changemap.powerbi.semantic import COLUMNS, DAX_COLUMN, MEASURE_TABLE, model_columns
from changemap.powerbi.tokens import HEIGHT, WIDTH

FORBIDDEN = re.compile(r"[—–;:]| - ")


@pytest.fixture(scope="session")
def result():
    return build()


@pytest.fixture(scope="session")
def pages(result):
    return report_pages(result["tables"])


@pytest.fixture(scope="session")
def project(result, tmp_path_factory):
    return write_project(result["tables"], out=tmp_path_factory.mktemp("pbip")).parent


def visible_text(visual: dict) -> list[str]:
    text = json.dumps(visual, ensure_ascii=False)
    literals = re.findall(r"'([^']*)'", " ".join(re.findall(r'"Value": "([^"]*)"', text)))
    runs = re.findall(r'"value": "([^"]*)"', text)
    names = re.findall(r'"displayName": "([^"]*)"', text)
    return [t for t in literals + runs + names if t and not t.startswith("#")]


def test_known_survey_values(result):
    change = {(r["Organization"], r["Year"]): r["Change managed well"] for r in result["tables"]["Trend"].iter_rows(named=True)}
    assert (change["CSA", 2024], change["Public service", 2024], change["CSA", 2022]) == (43, 42, 60)
    assert result["survey"]["teams"].filter(pl.col("l1") == "33").height == 20


def test_team_table_is_complete(result):
    team = result["tables"]["Team"]
    assert team.height == 20 and team["Team"].n_unique() == 20
    assert team["Status"].is_in(["Above expected", "As expected", "Below expected"]).all()
    assert team.select(["Engagement", "Expected", "Range low", "Range high"]).null_count().sum_horizontal()[0] == 0


def test_model_accuracy(result):
    radar, compass = result["radar"], result["compass"]
    assert radar["r2"] >= 0.80 and radar["r2_n50"] >= 0.85 and radar["auc_bottom_quarter"] >= 0.93
    assert 0.87 <= radar["coverage"] <= 0.93
    assert compass["ebm"]["r2"] >= 0.70 and compass["ridge"]["r2"] >= 0.70


def test_what_if_never_lowers_engagement(result):
    now = result["tables"]["Team"].select("Team key", pl.col("Engagement").alias("Now"))
    steps = result["tables"]["What If"].join(now, on="Team key").filter(pl.col("How far order") > 0).sort("How far order")
    falls = steps.group_by("Team key", "Theme").agg((pl.col("Engagement after").diff() < 0).any().alias("falls"))
    assert (steps["Engagement after"] >= steps["Now"]).all() and not falls["falls"].any()


def test_report_text_follows_house_rules(pages):
    bad = [t for page in pages for visual in page.visuals for t in visible_text(visual) if FORBIDDEN.search(t)]
    assert not bad, bad


def test_measure_text_follows_house_rules():
    phrases = [(m.name, text) for m in MEASURES for text in re.findall(r'"([^"]*)"', m.dax)
               if re.search(r"[A-Za-z]{2}", text) and not text.startswith("#")]
    bad = [(name, text) for name, text in phrases if FORBIDDEN.search(text)]
    assert phrases and not bad, bad


def test_measure_variables_do_not_shadow_tables(result):
    tables = {name.lower() for name in result["tables"]}
    clashes = [(m.name, var) for m in MEASURES for var in re.findall(r"\bVAR\s+(\w+)", m.dax) if var.lower() in tables]
    assert not clashes, clashes


def test_every_field_exists_in_the_model(result, pages):
    measures = {m.name for m in MEASURES}
    columns = {(table, column) for table, df in result["tables"].items() for column in df.columns}
    for page in pages:
        for visual in page.visuals:
            for kind, table, name in referenced_fields(visual):
                if kind == "Measure":
                    assert table == MEASURE_TABLE and name in measures, (page.name, name)
                else:
                    assert (table, name) in columns, (page.name, table, name)


def test_model_shows_only_described_fields(result, pages):
    used = {(table, name) for page in pages for visual in page.visuals
            for kind, table, name in referenced_fields(visual) if kind == "Column"}
    columns = {(table, column) for table, df in result["tables"].items() for column in df.columns}
    referenced = {pair for measure in MEASURES for pair in DAX_COLUMN.findall(measure.dax)}
    assert used <= set(COLUMNS) <= columns
    assert referenced <= columns, referenced - columns


def test_layout_fits_the_canvas_without_overlaps(pages):
    for page in pages:
        for b in (v["position"] for v in page.visuals):
            assert 0 <= b["x"] and b["x"] + b["width"] <= WIDTH and 0 <= b["y"] and b["y"] + b["height"] <= HEIGHT
        boxes = [v["position"] for v in page.visuals if v["name"] not in page.overlays]
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                overlap = (a["x"] < b["x"] + b["width"] and b["x"] < a["x"] + a["width"]
                           and a["y"] < b["y"] + b["height"] and b["y"] < a["y"] + a["height"])
                assert not overlap, (page.name, a, b)


def test_charts_have_titles_and_alt_text(pages):
    untitled = {"cardVisual", "slicer", "pageNavigator", "image"}
    for page in pages:
        for visual in page.visuals:
            kind = visual["visual"]["visualType"]
            if kind == "textbox":
                continue
            container = visual["visual"]["visualContainerObjects"]
            assert "general" in container, (page.name, kind)
            if kind not in untitled and visual["name"] not in page.overlays:
                assert container["title"][0]["properties"]["show"]["expr"]["Literal"]["Value"] == "true", (page.name, kind)


def test_every_image_has_a_resource(pages):
    available = resources()
    assert all(name in available for page in pages for name in page.images)


def test_power_bi_project_files_are_valid_json(project):
    paths = list(project.rglob("*.json"))
    assert paths
    for path in paths:
        json.loads(path.read_text(encoding="utf-8"))


def test_every_measure_is_used(pages):
    used = {name for page in pages for visual in page.visuals for kind, _, name in referenced_fields(visual) if kind == "Measure"}
    referenced = {name for m in MEASURES if m.name in used for name in re.findall(r"\[([^\]]+)\]", m.dax)}
    unused = {m.name for m in MEASURES} - used - referenced
    assert not unused, unused


def test_every_table_column_is_used(result, pages):
    used = {(table, name) for page in pages for visual in page.visuals
            for kind, table, name in referenced_fields(visual) if kind == "Column"}
    model = model_columns(result["tables"], used)
    python = inspect.getsource(findings) + inspect.getsource(tables.metric_table)
    unused = [(name, column) for name, df in result["tables"].items() for column in df.columns
              if column not in model[name] and f'"{column}"' not in python]
    assert not unused, unused


def test_every_metric_is_used(result):
    text = " ".join(m.dax for m in MEASURES) + inspect.getsource(layout)
    unused = [name for name in result["tables"]["Metric"]["Metric"] if f'"{name}"' not in text and f"'{name}'" not in text]
    assert not unused, unused


def offline(*args, **kwargs):
    raise OSError


def test_failed_refresh_keeps_the_cache(monkeypatch, tmp_path):
    cache = tmp_path / "cache"
    shutil.copytree(data.CACHE, cache)
    before = {path.name: path.read_bytes() for path in cache.iterdir()}
    for name, value in {"CACHE": cache, "SOURCE": cache / "source.json", "RAW": tmp_path / "raw"}.items():
        monkeypatch.setattr(data, name, value)
    monkeypatch.setattr(data.urllib.request, "urlopen", offline)
    with pytest.raises(SystemExit):
        data.prepare(refresh=True)
    data.prepare()
    assert {path.name: path.read_bytes() for path in cache.iterdir()} == before
