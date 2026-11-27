from dataclasses import dataclass

from .dax import MEASURE_TABLE

SCHEMA_ROOT = "https://developer.microsoft.com/json-schemas/fabric"
VERSIONS = {"visual": "2.13.0", "page": "2.1.0", "report": "3.3.0"}
ALL_DATA = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
EACH_VALUE = {"data": [{"dataViewWildcard": {"matchingOption": 0}}]}
DEFAULT = {"id": "default"}


@dataclass(frozen=True)
class Dynamic:
    measure: str


def literal(value) -> dict:
    if isinstance(value, bool):
        text = "true" if value else "false"
    elif isinstance(value, int):
        text = f"{value}L"
    elif isinstance(value, float):
        text = f"{value}D"
    else:
        text = "'" + str(value).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": text}}}


def entry(selector: dict | None = None, **values) -> dict:
    item = {"properties": {key: value if isinstance(value, dict) else literal(value) for key, value in values.items()}}
    if selector:
        item["selector"] = selector
    return item


def props(**values) -> list[dict]:
    return [entry(**values)]


def column_field(table: str, column: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}}


def measure_field(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": MEASURE_TABLE}}, "Property": name}}


def text_of(value: str | Dynamic) -> dict:
    return {"expr": measure_field(value.measure)} if isinstance(value, Dynamic) else literal(value)


def col(table: str, column: str, label: str | None = None) -> dict:
    return _projection(column_field(table, column), f"{table}.{column}", column, label)


def msr(name: str, label: str | None = None) -> dict:
    return _projection(measure_field(name), f"{MEASURE_TABLE}.{name}", name, label)


def _projection(field: dict, ref: str, native: str, label: str | None) -> dict:
    projection = {"field": field, "queryRef": ref, "nativeQueryRef": label or native}
    if label:
        projection["displayName"] = label
    return projection


def paint(value: str) -> dict:
    color = literal(value) if value.startswith("#") else {"expr": measure_field(value)}
    return {"solid": {"color": color}}


def resource(name: str) -> dict:
    return {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": name}}}


def equals_filter(table: str, column: str, value) -> dict:
    return {"Version": 2, "From": [{"Name": "f", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": column}}],
                "Values": [[literal(value)["expr"]]]}}}]}


def visual_filter(name: str, table: str, column: str, value) -> dict:
    return {"name": name, "field": column_field(table, column), "type": "Categorical",
            "filter": equals_filter(table, column, value), "howCreated": "User"}


def referenced_fields(node) -> set[tuple[str, str, str]]:
    found = set()
    if isinstance(node, dict):
        for kind in ("Column", "Measure"):
            ref = node.get(kind)
            if isinstance(ref, dict) and "Entity" in ref.get("Expression", {}).get("SourceRef", {}):
                found.add((kind, ref["Expression"]["SourceRef"]["Entity"], ref["Property"]))
        for value in node.values():
            found |= referenced_fields(value)
    elif isinstance(node, list):
        for value in node:
            found |= referenced_fields(value)
    return found


def page_link(page: str) -> dict:
    return {"type": "PageNavigation", "navigationSection": page}
