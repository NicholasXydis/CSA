import hashlib

from .pbir import (
    ALL_DATA,
    DEFAULT,
    EACH_VALUE,
    SCHEMA_ROOT,
    VERSIONS,
    Dynamic,
    col,
    entry,
    equals_filter,
    literal,
    measure_field,
    msr,
    paint,
    props,
    resource,
    visual_filter,
)
from .styles import INK, MUTED, SURFACE, bare, run, surface, titled
from .tokens import (
    COLORS,
    FONT,
    FONT_SEMIBOLD,
    FOOTER_TOP,
    MARGIN,
    NAV,
    PAD,
    SUBTITLE_TOP,
    TITLE_TOP,
    TONES,
    TYPE,
    WIDTH,
)

LEGEND_OFFSET = 60
CHARTS = {"clusteredBarChart", "clusteredColumnChart", "lineChart"}


class Page:
    def __init__(self, name: str, display: str):
        self.name, self.display = name, display
        self.visuals, self.overlays, self.interactions, self.images = [], set(), [], set()
        self.heading = None

    def add(self, kind: str, box, roles=None, objects=None, container=None, sort=None, overlay: bool = False,
            only: tuple[str, str, str] | None = None) -> str:
        x, y, w, h = box
        visual = {"visualType": kind}
        if roles:
            visual["query"] = {"queryState": {role: {"projections": items} for role, items in roles.items()}}
            if sort:
                visual["query"]["sortDefinition"] = {"sort": [{"field": sort[0]["field"], "direction": sort[1]}],
                                                     "isDefaultSort": False}
        if objects:
            visual["objects"] = objects
        visual["visualContainerObjects"] = container or bare()
        visual["drillFilterOtherVisuals"] = True
        order = len(self.visuals) * 1000
        name = hashlib.sha1(f"{self.name}/{len(self.visuals)}".encode()).hexdigest()[:20]
        item = {"$schema": f"{SCHEMA_ROOT}/item/report/definition/visualContainer/{VERSIONS['visual']}/schema.json",
                "name": name, "position": {"x": x, "y": y, "z": order, "height": h, "width": w, "tabOrder": order},
                "visual": visual}
        if only:
            filter_name = hashlib.sha1(f"{name}/only".encode()).hexdigest()[:20]
            item["filterConfig"] = {"filters": [visual_filter(filter_name, *only)]}
        self.visuals.append(item)
        if overlay:
            self.overlays.add(name)
        if kind in CHARTS and self.heading:
            self.interact(name, self.heading)
        return name

    def interact(self, source: str, target: str, kind: str = "NoFilter") -> None:
        self.interactions.append({"source": source, "target": target, "type": kind})

    def text(self, box, paragraphs: list[list[dict]], container=None, overlay: bool = False) -> str:
        paragraphs = [{"textRuns": runs} for runs in paragraphs]
        return self.add("textbox", box, objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
                        container=container, overlay=overlay)

    def image(self, box, name: str, alt: str, overlay: bool = True) -> str:
        self.images.add(name)
        return self.add("image", box, objects={"general": [entry(imageUrl=resource(name))],
                                               "imageScaling": props(imageScalingType="Fit")},
                        container=bare(alt), overlay=overlay)

    def button(self, box, text: str, link: dict, alt: str) -> str:
        objects = {
            "text": [entry(show=True),
                     entry(DEFAULT, text=text, fontSize=TYPE["label"], bold=True,
                           fontFamily=FONT, fontColor=paint(COLORS["accent_ink"]), horizontalAlignment="center"),
                     entry({"id": "hover"}, text=text, fontColor=paint(COLORS["accent_ink"]))],
            "icon": [entry(show=False)],
            "fill": [entry(show=True),
                     entry(DEFAULT, fillColor=paint(SURFACE), transparency=0.0),
                     entry({"id": "hover"}, fillColor=paint(COLORS["good_bg"]), transparency=0.0)],
            "outline": [entry(show=True), entry(DEFAULT, lineColor=paint(COLORS["edge"]), weight=1.0)],
            "shape": [entry(DEFAULT, tileShape="pill")],
        }
        container = bare(alt)
        container["visualLink"] = [entry(show=True, **link)]
        return self.add("actionButton", box, objects=objects, container=container, overlay=True)

    def note(self, box, measure: str, size: float, alt: str, bold: bool = False, color: str = MUTED) -> str:
        container = bare(alt)
        container["title"] = [entry(show=True, text={"expr": measure_field(measure)}, fontSize=size, titleWrap=True,
                                    fontFamily=FONT_SEMIBOLD if bold else FONT, fontColor=paint(color), alignment="left")]
        return self.add("card", box, roles={"Values": [msr(measure)]},
                        objects={"labels": props(show=False), "categoryLabels": props(show=False)},
                        container=container, overlay=True)

    def nav(self, purpose: str) -> None:
        x, y, w, h = NAV
        self.text(NAV, [[run("CSA Change Map", 10.5, bold=True), run(f"   {purpose}", TYPE["body"], color=MUTED)]],
                  container=surface("Report header", padding=(14.0, 10.0, 52.0, 16.0)))
        self.image((x + 18, y + 12, 24, 24), "mark_orbit.svg", "CSA Change Map")
        navigator = {
            "shape": [entry(DEFAULT, tileShape="pill")],
            "fill": [entry(DEFAULT, show=True, fillColor=paint(SURFACE), transparency=0.0),
                     entry({"id": "hover"}, show=True, fillColor=paint(COLORS["grid"]), transparency=0.0),
                     entry({"id": "selected"}, show=True, fillColor=paint(COLORS["good_bg"]), transparency=0.0)],
            "text": [entry(DEFAULT, fontSize=TYPE["body"], fontFamily=FONT, fontColor=paint(MUTED)),
                     entry({"id": "selected"}, fontSize=TYPE["body"], bold=True, fontColor=paint(COLORS["accent_ink"]))],
            "outline": props(show=False),
            "layout": props(cellPadding=6.0),
        }
        self.add("pageNavigator", (x + w - 700, y + 7, 692, h - 14), objects=navigator, container=bare("Page tabs"),
                 overlay=True)

    def header(self, title: str | Dynamic, subtitle: str | Dynamic, width: int = 1000,
               subtitle_width: int | None = None) -> None:
        if not isinstance(title, Dynamic):
            self.text((MARGIN, TITLE_TOP, width, 32), [[run(title, TYPE["page_title"], bold=True)]])
            self.text((MARGIN, SUBTITLE_TOP, subtitle_width or width, 22), [[run(subtitle, TYPE["body"], color=MUTED)]])
            return
        container = titled(bare("Page heading"), title, subtitle, TYPE["page_title"], TYPE["body"], 0.0, 6.0)
        self.heading = self.add("card", (MARGIN, TITLE_TOP + 2, width, 58), roles={"Values": [msr(title.measure)]},
                                objects={"labels": props(show=False), "categoryLabels": props(show=False)},
                                container=container)

    def footer(self, text: str) -> None:
        self.text((MARGIN, FOOTER_TOP, WIDTH - 2 * MARGIN, 20), [[run(text, TYPE["footer"], color=MUTED)]],
                  container=bare("Source and licence"))

    def tile(self, box, measure: str, label: str, badge: str | None, tone, icon: str | None, alt: str) -> str:
        value = msr(measure, label)
        ref = value["queryRef"]
        objects = {
            "label": [entry(DEFAULT, show=True, position="aboveValue", fontSize=TYPE["label"], fontFamily=FONT,
                            fontColor=paint(MUTED), horizontalAlignment="left")],
            "value": [entry(DEFAULT, fontSize=TYPE["value"], fontFamily=FONT_SEMIBOLD, fontColor=paint(INK),
                            horizontalAlignment="left", labelDisplayUnits=1.0)],
            "layout": props(style="Cards", alignment="left"),
            "padding": [entry(DEFAULT, paddingIndividual=True, top=12, bottom=6, left=PAD, right=16)],
            "fillCustom": [entry(DEFAULT, show=True, fillColor=paint(SURFACE), transparency=0.0)],
            "outline": [entry(DEFAULT, show=False)],
            "accentBar": [entry(DEFAULT, show=False)],
            "divider": [entry(DEFAULT, show=False)],
        }
        if badge:
            fg = TONES[tone][0] if tone in TONES else tone
            scope = {"metadata": ref, "id": "field-" + hashlib.md5(f"{self.name}/{measure}/{badge}".encode()).hexdigest()}
            objects |= {
                "referenceLabel": [entry({**EACH_VALUE, **scope, "order": 0}, value={"expr": measure_field(badge)}),
                                   entry(DEFAULT, backgroundShow=False, paddingUniform=0)],
                "referenceLabelTitle": [entry(scope, show=False)],
                "referenceLabelValue": [entry(DEFAULT, show=True, valueFontSize=TYPE["meta"], valueBold=True,
                                              valueFontFamily=FONT_SEMIBOLD, valueFontColor=paint(fg))],
                "referenceLabelDetail": [entry(scope, show=False)],
                "referenceLabelLayout": [entry({"metadata": ref}, position="below", arrangement="rows",
                                               horizontalAlignment="left", valueArea=72)],
            }
        if icon:
            self.images.add(icon)
            objects["image"] = [entry({"metadata": ref}, show=True, image={"image": {
                "name": literal(icon), "url": resource(icon), "scaling": literal("Normal")}},
                position="Right", verticalAlignment="top", size=30, fixedSize=True, imageAreaSize=30, padding=0)]
        return self.add("cardVisual", box, roles={"Data": [value]}, objects=objects,
                        container=surface(alt, padding=(0.0, 0.0, 0.0, 0.0)))

    def legend(self, card_box, items: list[tuple[str, str]], beside_title: bool = False) -> str:
        x, y, w, _ = card_box
        runs = []
        for i, (name, color) in enumerate(items):
            runs += [run(("     " if i else "") + "●", TYPE["meta"], color=color), run(f" {name}", TYPE["meta"], color=MUTED)]
        if beside_title:
            box = (x + w - PAD - 240, y + 18, 240, 20)
            return self.add("textbox", box, objects={"general": [{"properties": {"paragraphs": [
                {"textRuns": runs, "horizontalTextAlignment": "right"}]}}]}, overlay=True)
        return self.text((x + PAD, y + LEGEND_OFFSET, w - 2 * PAD, 20), [runs], overlay=True)

    def scale(self, card_box, colors: list[str], worse: str = "Worse", better: str = "Better") -> str:
        x, y, w, _ = card_box
        runs = [run(f"{worse}  ", TYPE["meta"], color=MUTED)] + [run("■", TYPE["body"], color=c) for c in colors]
        runs.append(run(f"  {better}", TYPE["meta"], color=MUTED))
        return self.text((x + PAD, y + LEGEND_OFFSET - 2, w - 2 * PAD, 20), [runs], overlay=True)

    def slicer(self, box, table: str, column: str, label: str, default=None, single: bool = True,
               label_width: int = 48, stacked: bool = False, only: tuple[str, str] | None = None) -> str:
        x, y, w, h = box
        if stacked:
            self.text((x, y, w, 20), [[run(label, TYPE["label"], color=MUTED)]], overlay=True)
            slicer_box = (x, y + 22, w, h - 22)
        else:
            self.text((x, y + 8, label_width, 20), [[run(label, TYPE["label"], color=MUTED)]])
            slicer_box = (x + label_width, y, w - label_width, h)
        selection = (props(singleSelect=True, strictSingleSelect=True) if single
                     else props(singleSelect=False, selectAllCheckboxEnabled=True))
        general = {"selfFilterEnabled": True}
        if default is not None:
            general["filter"] = {"filter": equals_filter(table, column, default)}
        objects = {"data": props(mode="Dropdown"), "selection": selection, "header": props(show=False),
                   "general": props(**general), "items": props(textSize=TYPE["body"], fontFamily=FONT, fontColor=paint(INK))}
        return self.add("slicer", slicer_box, roles={"Values": [col(table, column)]}, objects=objects,
                        container=bare(f"{label} filter"), overlay=stacked, only=(table, *only) if only else None)

    def chart(self, kind: str, box, roles: dict, objects: dict, title=None, subtitle=None, sort=None, alt=None,
              framed: bool = True, help: str | None = None, bottom: float = 12.0) -> str:
        if framed:
            container = titled(surface(alt, padding=(16.0, bottom, 20.0, 20.0)), title, subtitle)
            container["visualHeader"] = props(show=True, showTooltipButton=bool(help))
            if help:
                container["visualHeaderTooltip"] = [entry(text=help, fontSize=TYPE["label"])]
        else:
            container = bare(alt)
        return self.add(kind, box, roles=roles, objects=objects, container=container, sort=sort, overlay=not framed)

    def bars(self, box, category: dict, value: dict, fill: str, alt: str, title=None, subtitle=None, sort=None,
             tooltips=None, axis_range: tuple[float, float] | None = None, padding: int = 36,
             framed: bool = True, help: str | None = None, bottom: float = 12.0, label_share: int = 40) -> str:
        roles = {"Category": [category], "Y": [value]}
        if tooltips:
            roles["Tooltips"] = tooltips
        axis = {"show": False}
        if axis_range:
            axis |= {"start": axis_range[0], "end": axis_range[1]}
        objects = {
            "categoryAxis": [entry(show=True, showAxisTitle=False, fontSize=TYPE["label"], fontFamily=FONT,
                                   labelColor=paint(INK), maxMarginFactor=label_share, innerPadding=padding)],
            "valueAxis": [entry(**axis)],
            "labels": [entry(show=True, fontSize=TYPE["label"], fontFamily=FONT, color=paint(INK),
                             labelPosition="OutsideEnd")],
            "dataPoint": [entry(ALL_DATA, fill=paint(fill))],
            "legend": props(show=False),
        }
        return self.chart("clusteredBarChart", box, roles, objects, title, subtitle, sort, alt, framed, help, bottom)

    def columns(self, box, category: dict, values: list[dict], colors: list[str], alt: str, title=None,
                subtitle=None, help: str | None = None) -> str:
        objects = {
            "categoryAxis": [entry(show=True, showAxisTitle=False, fontSize=TYPE["label"], fontFamily=FONT,
                                   labelColor=paint(INK), innerPadding=44)],
            "valueAxis": [entry(show=False, start=0.0)],
            "labels": [entry(show=True, fontSize=TYPE["label"], fontFamily=FONT, color=paint(INK))],
            "dataPoint": [entry({"metadata": v["queryRef"]}, fill=paint(c)) for v, c in zip(values, colors)],
            "legend": props(show=False),
        }
        return self.chart("clusteredColumnChart", box, {"Category": [category], "Y": values}, objects, title, subtitle,
                          alt=alt, help=help)

    def trend(self, box, axis: dict, lead: dict, back: dict, alt: str, title: str, subtitle: str,
              axis_range: tuple[float, float], help: str | None = None) -> str:
        lead_ref, back_ref = lead["queryRef"], back["queryRef"]
        objects = {
            "lineStyles": [entry(showMarker=True, markerSize=5.0, strokeWidth=2.0),
                           entry({"metadata": lead_ref}, areaShow=True, strokeWidth=3.0),
                           entry({"metadata": back_ref}, areaShow=False, showMarker=False)],
            "dataPoint": [entry({"metadata": lead_ref}, fill=paint(COLORS["accent"])),
                          entry({"metadata": back_ref}, fill=paint(COLORS["quiet"])), entry(transparency=88.0)],
            "labels": [entry(show=True, fontSize=TYPE["label"], fontFamily=FONT_SEMIBOLD, color=paint(INK)),
                       entry({"metadata": back_ref}, show=False)],
            "valueAxis": [entry(show=True, start=axis_range[0], end=axis_range[1], gridlineShow=True,
                                gridlineColor=paint(COLORS["grid"]), fontSize=TYPE["meta"], labelColor=paint(MUTED))],
            "categoryAxis": [entry(show=True, axisType="Categorical", showAxisTitle=False, fontSize=TYPE["label"],
                                   labelColor=paint(MUTED))],
            "legend": props(show=False),
        }
        return self.chart("lineChart", box, {"Category": [axis], "Y": [lead, back]}, objects, title, subtitle, alt=alt,
                          help=help)

    def panel(self, box, title: str, body: list[list[dict]], alt: str) -> str:
        return self.text(box, [[run(title, TYPE["card_title"], bold=True)], *body], container=surface(alt))


def grid(count: int, top: int, height: int, left: int = MARGIN, width: int = WIDTH - 2 * MARGIN,
         gap: int = 16) -> list[tuple]:
    cell = (width - gap * (count - 1)) / count
    return [(round(left + i * (cell + gap)), top, round(cell), height) for i in range(count)]
