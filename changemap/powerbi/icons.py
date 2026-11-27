from .tokens import COLORS

GLYPHS = {
    "heart": '<path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/>',
    "change": '<path d="M4 7h10l-3-3M20 17H10l3 3"/>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "steps": '<path d="M4 20h5v-5h5v-5h5V5"/>',
    "range": '<path d="M4 12h16M7 8v8M17 8v8"/>',
    "lever": '<path d="M12 20V5M6 11l6-6 6 6"/>',
    "target": '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/>',
    "people": '<circle cx="9" cy="8" r="3"/><path d="M3 19c.8-3 3.2-5 6-5s5.2 2 6 5"/><circle cx="17" cy="9" r="2.5"/>'
              '<path d="M16 14c2.3 0 4.2 1.6 5 4"/>',
    "teams": '<rect x="3" y="4" width="7" height="7" rx="1.5"/><rect x="14" y="4" width="7" height="7" rx="1.5"/>'
             '<rect x="8.5" y="14" width="7" height="7" rx="1.5"/>',
    "data": '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "building": '<path d="M4 21V5l8-3 8 3v16M9 21v-5h6v5M8 9h.01M12 9h.01M16 9h.01M8 13h.01M12 13h.01M16 13h.01"/>',
    "survey": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h4"/>',
    "compass": '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
    "orbit": '<circle cx="12" cy="12" r="3.5"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-25 12 12)"/>',
}


def _glyph(name: str, size: float, x: float, y: float, color: str, stroke: float = 1.8) -> str:
    return (f'<g transform="translate({x:g} {y:g}) scale({size / 24:g})" fill="none" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{GLYPHS[name]}</g>')


def _svg(width: float, height: float, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" '
            f'viewBox="0 0 {width:g} {height:g}">{body}</svg>')


def chip(name: str, size: int = 30, glyph: int = 17, radius: int = 9) -> str:
    offset = (size - glyph) / 2
    return _svg(size, size, f'<rect width="{size}" height="{size}" rx="{radius}" fill="{COLORS["tint"]}"/>'
                            + _glyph(name, glyph, offset, offset, COLORS["accent"]))


def mark(name: str, size: int = 24) -> str:
    return _svg(size, size, _glyph(name, size, 0, 0, COLORS["accent"], 2.0))


def connector(width: int = 120, height: int = 24) -> str:
    mid = height / 2
    return _svg(width, height, f'<line x1="0" y1="{mid:g}" x2="{width - 4:g}" y2="{mid:g}" stroke="{COLORS["edge"]}" '
                               f'stroke-width="2"/><path d="M{width - 9:g} {mid - 6:g}l6 6-6 6" fill="none" '
                               f'stroke="{COLORS["muted"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')


def resources() -> dict[str, str]:
    files = {f"chip_{name}.svg": chip(name) for name in GLYPHS if name != "orbit"}
    files |= {f"step_{name}.svg": chip(name, 56, 26, 16) for name in ("survey", "target", "compass", "list")}
    files["mark_orbit.svg"] = mark("orbit")
    files["connector.svg"] = connector()
    return files
