import json
import shutil
from pathlib import Path

from ..config import DATA_FILE, POWERBI
from ..data import source_date
from .findings import all_titles
from .icons import resources
from .pages import build_pages
from .pbir import SCHEMA_ROOT, VERSIONS, referenced_fields
from .semantic import write_semantic_model
from .styles import printable
from .theme import report_theme
from .tokens import HEIGHT, WIDTH

NAME = "CSA Change Map"
BASE_THEME = "CY26SU11"
BASE_THEME_FILE = Path(__file__).with_name("base_theme.json")


def _write_json(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")


def _schema(*parts: str) -> str:
    return "/".join([SCHEMA_ROOT, "item", "report", *parts, "schema.json"])


def _report_json(images: list[str], print_ready: bool) -> dict:
    themes = {"baseTheme": {"name": BASE_THEME, "reportVersionAtImport": VERSIONS, "type": "SharedResources"},
              "customTheme": {"name": "ChangeMap.json", "reportVersionAtImport": VERSIONS, "type": "RegisteredResources"}}
    items = [{"name": "ChangeMap.json", "path": "ChangeMap.json", "type": "CustomTheme"}]
    items += [{"name": name, "path": name, "type": "Image"} for name in images]
    packages = [{"name": "SharedResources", "type": "SharedResources",
                 "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
                {"name": "RegisteredResources", "type": "RegisteredResources", "items": items}]
    return {"$schema": _schema("definition", "report", VERSIONS["report"]), "themeCollection": themes,
            "objects": {"outspacePane": [{"properties": {"visible": {"expr": {"Literal": {"Value": "false"}}},
                                                         "expanded": {"expr": {"Literal": {"Value": "false"}}}}}]},
            "resourcePackages": packages,
            "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                         "hideVisualContainerHeader": print_ready, "allowInlineExploration": False,
                         "isPersistentUserStateDisabled": True}}


def _write_report(folder: Path, pages, print_ready: bool) -> None:
    definition = folder / "definition"
    _write_json(folder / "definition.pbir", {"$schema": _schema("definitionProperties", "2.0.0"), "version": "4.0",
                                             "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    _write_json(definition / "version.json", {"$schema": _schema("definition", "versionMetadata", "1.0.0"),
                                              "version": "2.0.0"})
    images = sorted(set().union(*(page.images for page in pages)))
    _write_json(definition / "report.json", _report_json(images, print_ready))
    registered = folder / "StaticResources" / "RegisteredResources"
    _write_json(registered / "ChangeMap.json", report_theme())
    icons = resources()
    for name in images:
        (registered / name).write_text(icons[name], encoding="utf-8", newline="\n")
    target = folder / "StaticResources" / "SharedResources" / "BaseThemes" / f"{BASE_THEME}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(BASE_THEME_FILE, target)
    _write_json(definition / "pages" / "pages.json", {"$schema": _schema("definition", "pagesMetadata", "1.1.0"),
                                                      "pageOrder": [p.name for p in pages],
                                                      "activePageName": pages[0].name})
    for page in pages:
        page_folder = definition / "pages" / page.name
        page_json = {"$schema": _schema("definition", "page", VERSIONS["page"]), "name": page.name,
                     "displayName": page.display, "displayOption": "FitToPage", "height": HEIGHT, "width": WIDTH}
        if page.interactions:
            page_json["visualInteractions"] = page.interactions
        _write_json(page_folder / "page.json", page_json)
        for visual in page.visuals:
            _write_json(page_folder / "visuals" / visual["name"] / "visual.json", visual)


def report_pages(tables: dict):
    metric = dict(zip(tables["Metric"]["Metric"], tables["Metric"]["Value"]))
    return build_pages(all_titles(tables), metric, source_date())


def write_project(tables: dict, out: Path = POWERBI / "pbip", print_ready: bool = False) -> Path:
    if out.exists():
        shutil.rmtree(out)
    pages = report_pages(tables)
    used = {(table, name) for page in pages for visual in page.visuals
            for kind, table, name in referenced_fields(visual) if kind == "Column"}
    write_semantic_model(tables, used, out / f"{NAME}.SemanticModel", str(DATA_FILE.resolve()), SCHEMA_ROOT)
    _write_report(out / f"{NAME}.Report", printable(pages) if print_ready else pages, print_ready)
    _write_json(out / f"{NAME}.pbip", {"$schema": f"{SCHEMA_ROOT}/pbip/pbipProperties/1.0.0/schema.json",
                                       "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
                                       "settings": {"enableAutoRecovery": True}})
    return out / f"{NAME}.pbip"
