from .pbir import Dynamic, entry, paint, props, text_of
from .tokens import COLORS, FONT, FONT_SEMIBOLD, RADIUS, TYPE

INK, MUTED, SURFACE = COLORS["ink"], COLORS["muted"], COLORS["surface"]


def run(text: str, size: float, bold: bool = False, color: str = INK) -> dict:
    return {"value": text, "textStyle": {"fontSize": f"{size:g}pt", "fontWeight": "bold" if bold else "normal",
                                         "fontFamily": FONT_SEMIBOLD if bold else FONT, "color": color}}


def surface(alt: str | None = None, padding: tuple = (16.0, 12.0, 20.0, 20.0), fill: str = SURFACE,
            radius: float = float(RADIUS), shadow: bool = True) -> dict:
    top, bottom, left, right = padding
    container = {
        "background": [entry(show=True, color=paint(fill), transparency=0.0)],
        "border": [entry(show=True, color=paint(fill), radius=radius, width=1.0)],
        "dropShadow": [entry(show=True, preset="Custom", position="Outer", color=paint(COLORS["shadow"]),
                             transparency=88.0, shadowBlur=14.0, shadowDistance=3.0, shadowSpread=0.0, angle=90.0)
                       if shadow else entry(show=False)],
        "padding": [entry(top=top, bottom=bottom, left=left, right=right)],
        "visualHeader": props(show=False),
    }
    if alt:
        container["general"] = props(altText=alt)
    return container


def bare(alt: str | None = None) -> dict:
    container = {"background": props(show=False), "border": props(show=False), "dropShadow": props(show=False),
                 "padding": [entry(top=0.0, bottom=0.0, left=0.0, right=0.0)], "title": props(show=False),
                 "visualHeader": props(show=False)}
    if alt:
        container["general"] = props(altText=alt)
    return container


def titled(container: dict, title: str | Dynamic, subtitle: str | Dynamic | None = None, size: float = TYPE["card_title"],
           subtitle_size: float = TYPE["label"], below: float = 38.0, below_title: float = 2.0) -> dict:
    container["title"] = [entry(show=True, text=text_of(title), fontSize=size, fontFamily=FONT_SEMIBOLD,
                                fontColor=paint(INK), alignment="left")]
    if subtitle:
        container["subTitle"] = [entry(show=True, text=text_of(subtitle), fontSize=subtitle_size, fontFamily=FONT,
                                       fontColor=paint(MUTED), alignment="left")]
    container["spacing"] = [entry(customizeSpacing=True, spaceBelowTitle=below_title, spaceBelowSubTitle=0.0,
                                  spaceBelowTitleArea=below)]
    return container


def printable(pages: list) -> list:
    for page in pages:
        for visual in page.visuals:
            container = visual["visual"]["visualContainerObjects"]
            container["dropShadow"] = props(show=False)
            container["visualHeader"] = props(show=False)
    return pages
