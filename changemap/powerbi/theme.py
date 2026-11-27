from .tokens import COLORS, FONT, FONT_SEMIBOLD, PALETTE, RADIUS, SCALE, TYPE


def _solid(color: str) -> dict:
    return {"solid": {"color": color}}


def report_theme() -> dict:
    ink, muted = COLORS["ink"], COLORS["muted"]
    return {
        "name": "Change Map Sea Glass",
        "dataColors": PALETTE,
        "background": COLORS["surface"],
        "foreground": ink,
        "tableAccent": COLORS["accent"],
        "good": COLORS["good"],
        "neutral": COLORS["quiet"],
        "bad": COLORS["bad"],
        "maximum": SCALE[-1],
        "center": SCALE[2],
        "minimum": SCALE[0],
        "textClasses": {
            "callout": {"fontSize": TYPE["value"], "fontFace": FONT_SEMIBOLD, "color": ink},
            "title": {"fontSize": TYPE["card_title"], "fontFace": FONT_SEMIBOLD, "color": ink},
            "header": {"fontSize": TYPE["card_title"], "fontFace": FONT_SEMIBOLD, "color": ink},
            "label": {"fontSize": TYPE["label"], "fontFace": FONT, "color": muted},
        },
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": True, "color": _solid(COLORS["surface"]), "transparency": 0}],
                "border": [{"show": True, "color": _solid(COLORS["surface"]), "radius": RADIUS}],
                "title": [{"show": True, "fontSize": TYPE["card_title"], "fontFamily": FONT_SEMIBOLD, "fontColor": _solid(ink)}],
                "subTitle": [{"fontSize": TYPE["label"], "fontFamily": FONT, "fontColor": _solid(muted)}],
                "categoryAxis": [{"showAxisTitle": False, "gridlineShow": False, "labelColor": _solid(ink),
                                  "fontSize": TYPE["label"], "fontFamily": FONT}],
                "valueAxis": [{"showAxisTitle": False, "gridlineShow": False, "labelColor": _solid(muted),
                               "fontSize": TYPE["meta"], "fontFamily": FONT}],
                "labels": [{"color": _solid(ink), "fontSize": TYPE["label"], "fontFamily": FONT}],
                "legend": [{"show": False}],
            }},
            "page": {"*": {"background": [{"color": _solid(COLORS["canvas"]), "transparency": 0}],
                           "outspace": [{"color": _solid(COLORS["canvas"])}]}},
            "textbox": {"*": {"background": [{"show": False}], "border": [{"show": False}]}},
            "image": {"*": {"background": [{"show": False}], "border": [{"show": False}]}},
            "slicer": {"*": {"background": [{"show": True, "color": _solid(COLORS["surface"])}]}},
        },
    }
