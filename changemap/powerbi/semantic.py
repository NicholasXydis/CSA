import json
import re
import uuid
from pathlib import Path

import polars as pl

from ..tables import excel_name
from .dax import MEASURE_TABLE, ONE_DECIMAL, WHOLE, Measure
from .measures import MEASURES

RELATIONSHIPS = [("Theme Score", "Team key", "Team", "Team key"),
                 ("Theme Score", "Theme key", "Theme", "Theme key"),
                 ("What If", "Team key", "Team", "Team key")]
KEYS = {("Team", "Team key"), ("Theme", "Theme key")}
SORT_BY = {("Team", "Team"): "Team key", ("Theme", "Theme"): "Theme key", ("Employee Group", "Group"): "Sort",
           ("Team", "Status label"): "Status order", ("What If", "How far"): "How far order", ("Compare", "Item"): "Order"}
DECIMAL_FORMATS = {"Model Comparison": "0.00"}
TABLES = {
    MEASURE_TABLE: "All report measures, grouped in folders by page.",
    "Team": "One row per CSA team with engagement, expected engagement, verdict and best lever.",
    "Theme": "The 10 workplace themes and how much each one matters to engagement.",
    "Theme Score": "Each team's score on each theme against the public-service median.",
    "What If": "Expected engagement if a team improved one theme.",
    "Compare": "The three bars of the what-if comparison.",
    "Trend": "CSA and public-service results by survey year.",
    "Employee Group": "Change ratings by role, years at CSA and work location.",
    "Metric": "Model accuracy and summary numbers.",
    "Model Comparison": "Accuracy of every model tested on departments it never saw.",
}
COLUMNS = {
    ("Team", "Team"): "Team or branch name.",
    ("Team", "Branch"): "Branch the team belongs to.",
    ("Team", "Level"): "Whether the row is a whole branch or a team inside one.",
    ("Team", "Status label"): "Whether engagement is clearly above, within chance or clearly below expected.",
    ("Theme", "Theme"): "Workplace theme.",
    ("Trend", "Year"): "Survey year.",
    ("Employee Group", "Group"): "Role, years at CSA or work location.",
    ("Compare", "Item"): "Now, with the change, or CSA overall.",
    ("What If", "Theme"): "Theme to improve, or the team's best lever.",
    ("What If", "How far"): "How far the theme improves.",
    ("Model Comparison", "Short name"): "Model name.",
}
IGNORE = "BestPracticeAnalyzer_IgnoreRules"
DAX_COLUMN = re.compile(r"'([^']+)'\[([^\]]+)\]")


def guid(*parts: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "csa-change-map/" + "/".join(parts)))


def quote(name: str) -> str:
    return "'" + name.replace("'", "''") + "'"


def _types(dtype) -> tuple[str, str, str | None]:
    if dtype.is_integer():
        return "int64", "Int64.Type", "0"
    if dtype.is_float():
        return "decimal", "Currency.Type", ONE_DECIMAL
    return "string", "type text", None


def _indent(text: str, tabs: int) -> list[str]:
    return ["\t" * tabs + line for line in text.splitlines()]


def _ignore(rules: list[str], tabs: int) -> list[str]:
    if not rules:
        return []
    return ["\t" * tabs + f"annotation {IGNORE} = " + json.dumps({"RuleIDs": rules}, separators=(",", ":"))]


def _measure_rules(measure: Measure) -> list[str]:
    if measure.format is None:
        return ["INTEGER_FORMATTING", "PROVIDE_FORMAT_STRING_FOR_MEASURES"]
    if "%" in measure.format:
        return ["PERCENTAGE_FORMATTING"]
    return [] if measure.format in (WHOLE, ONE_DECIMAL) else ["INTEGER_FORMATTING"]


def model_columns(tables: dict, used: set[tuple[str, str]]) -> dict[str, list[str]]:
    referenced = {column for measure in MEASURES for column in DAX_COLUMN.findall(measure.dax)}
    related = {pair for a, b, c, d in RELATIONSHIPS for pair in ((a, b), (c, d))}
    wanted = set(COLUMNS) | used | referenced | related
    wanted |= {(table, SORT_BY[(table, column)]) for table, column in wanted if (table, column) in SORT_BY}
    return {name: [column for column in df.columns if (name, column) in wanted] for name, df in tables.items()}


def _measure_lines(measure: Measure) -> list[str]:
    lines = [f"\t/// {measure.description}"]
    if "\n" in measure.dax:
        lines += [f"\tmeasure {quote(measure.name)} =", *_indent(measure.dax, 3)]
    else:
        lines.append(f"\tmeasure {quote(measure.name)} = {measure.dax}")
    if measure.format:
        lines.append(f"\t\tformatString: {measure.format}")
    lines += [f"\t\tdisplayFolder: {measure.folder}", f"\t\tlineageTag: {guid('measure', measure.name)}"]
    return lines + _ignore(_measure_rules(measure), 2) + [""]


def _column_lines(table: str, name: str, dtype) -> list[str]:
    tmdl_type, _, fmt = _types(dtype)
    if tmdl_type == "decimal":
        fmt = DECIMAL_FORMATS.get(table, fmt)
    visible = (table, name) in COLUMNS
    lines = [f"\t/// {COLUMNS[(table, name)]}"] if visible else []
    lines += [f"\tcolumn {quote(name)}", f"\t\tdataType: {tmdl_type}"]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if (table, name) in KEYS:
        lines.append("\t\tisKey")
    if not visible:
        lines.append("\t\tisHidden")
        if (table, name) not in {(t, target) for (t, _), target in SORT_BY.items()}:
            lines.append("\t\tisAvailableInMdx: false")
    lines += [f"\t\tlineageTag: {guid('column', table, name)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {name}"]
    if (table, name) in SORT_BY:
        lines.append(f"\t\tsortByColumn: {quote(SORT_BY[(table, name)])}")
    return lines + ["", "\t\tannotation SummarizationSetBy = Automatic", ""]


def _partition_lines(table: str, m: str) -> list[str]:
    return [f"\tpartition {quote(table)} = m", "\t\tmode: import", "\t\tsource =", *_indent(m, 4), ""]


def _m_text(text: str) -> str:
    return '"' + text.replace('"', '""') + '"'


def _excel_query(table: str, df: pl.DataFrame) -> str:
    names = ", ".join(_m_text(column) for column in df.columns)
    types = ", ".join("{" + _m_text(column) + ", " + _types(dtype)[1] + "}" for column, dtype in df.schema.items())
    return "\n".join([
        "let",
        "    Workbook = Excel.Workbook(File.Contents(DataFile), null, true),",
        f'    ExcelTable = Workbook{{[Item="{excel_name(table)}", Kind="Table"]}}[Data],',
        f"    Selected = Table.SelectColumns(ExcelTable, {{{names}}}),",
        f"    Typed = Table.TransformColumnTypes(Selected, {{{types}}})",
        "in",
        "    Typed",
    ])


def _unrelated(table: str) -> list[str]:
    related = {name for a, _, c, _ in RELATIONSHIPS for name in (a, c)}
    return [] if table in related else ["ENSURE_TABLES_HAVE_RELATIONSHIPS"]


def _table_file(table: str, df: pl.DataFrame) -> str:
    lines = [f"/// {TABLES[table]}", f"table {quote(table)}"]
    if not any((table, column) in COLUMNS for column in df.columns):
        lines.append("\tisHidden")
    lines += [f"\tlineageTag: {guid('table', table)}", ""]
    for column, dtype in df.schema.items():
        lines += _column_lines(table, column, dtype)
    lines += _partition_lines(table, _excel_query(table, df))
    return "\n".join(lines + ["\tannotation PBI_ResultType = Table", *_ignore(_unrelated(table), 1), ""])


def _measure_table_file() -> str:
    lines = [f"/// {TABLES[MEASURE_TABLE]}", f"table {quote(MEASURE_TABLE)}", f"\tlineageTag: {guid('table', MEASURE_TABLE)}", ""]
    for measure in MEASURES:
        lines += _measure_lines(measure)
    lines += ["\tcolumn Placeholder", "\t\tdataType: string", "\t\tisHidden", "\t\tisAvailableInMdx: false",
              f"\t\tlineageTag: {guid('column', MEASURE_TABLE, 'Placeholder')}", "\t\tsummarizeBy: none",
              "\t\tsourceColumn: Placeholder", *_ignore(["UNNECESSARY_COLUMNS"], 2), ""]
    lines += _partition_lines(MEASURE_TABLE, "let\n    Source = #table(type table [Placeholder = text], {})\nin\n    Source")
    return "\n".join(lines + ["\tannotation PBI_ResultType = Table", *_ignore(_unrelated(MEASURE_TABLE), 1), ""])


def _model_file(table_names: list[str]) -> str:
    order = json.dumps(["DataFile", MEASURE_TABLE, *table_names], separators=(",", ":"))
    return "\n".join(["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
                      "\tdiscourageImplicitMeasures", "\tsourceQueryCulture: en-US", "\tdataAccessOptions",
                      "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
                      f"annotation PBI_QueryOrder = {order}", "", "annotation __PBI_TimeIntelligenceEnabled = 0", "",
                      *_ignore(["MODEL_SHOULD_HAVE_A_DATE_TABLE"], 0), "",
                      *[f"ref table {quote(t)}" for t in [MEASURE_TABLE, *table_names]], ""])


def _relationships_file() -> str:
    lines = []
    for from_table, from_column, to_table, to_column in RELATIONSHIPS:
        lines += [f"relationship {guid('relationship', from_table, from_column, to_table)}",
                  f"\tfromColumn: {quote(from_table)}.{quote(from_column)}",
                  f"\ttoColumn: {quote(to_table)}.{quote(to_column)}", ""]
    return "\n".join(lines)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_semantic_model(tables: dict, used: set[tuple[str, str]], folder: Path, data_file: str, schema_root: str) -> None:
    columns = model_columns(tables, used)
    definition = folder / "definition"
    _write(folder / "definition.pbism", json.dumps({
        "$schema": f"{schema_root}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}}, indent=2))
    _write(definition / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    _write(definition / "model.tmdl", _model_file(list(tables)))
    _write(definition / "expressions.tmdl",
           f'expression DataFile = "{data_file}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
           f"\tlineageTag: {guid('expression', 'DataFile')}\n\n\tannotation PBI_ResultType = Text\n")
    _write(definition / "relationships.tmdl", _relationships_file())
    _write(definition / "tables" / f"{MEASURE_TABLE}.tmdl", _measure_table_file())
    for name, df in tables.items():
        _write(definition / "tables" / f"{name}.tmdl", _table_file(name, df.select(columns[name])))
