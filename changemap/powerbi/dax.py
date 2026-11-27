from dataclasses import dataclass
from textwrap import dedent

from ..config import ACCENT, DIVERGING, QUIET

SIGNED = "+0.0;-0.0;0.0"
SIGNED_WHOLE = "+0;-0;0"
PERCENT = '0"%"'
SHARE = "0%"
WHOLE = "#,0"
ONE_DECIMAL = "#,0.0"
MEASURE_TABLE = "_Measures"
LOW = DIVERGING[0][1]


@dataclass(frozen=True)
class Measure:
    folder: str
    name: str
    dax: str
    description: str
    format: str | None = None


def dax(text: str) -> str:
    return dedent(text).strip("\n")


def metric(name: str) -> str:
    return f"CALCULATE ( MAX ( 'Metric'[Value] ), 'Metric'[Metric] = \"{name}\" )"


def trend(organization: str, year: int, column: str = "Change managed well") -> str:
    return (f"CALCULATE ( AVERAGE ( 'Trend'[{column}] ), 'Trend'[Organization] = \"{organization}\", "
            f"'Trend'[Year] = {year} )")


def versus(difference: str, other: str) -> str:
    return dax(f"""
        VAR Difference = ROUND ( {difference}, 0 )
        VAR Size = ABS ( Difference )
        RETURN
            IF (
                Size = 0,
                "Same as {other}",
                Size & IF ( Size = 1, " point ", " points " ) & IF ( Difference > 0, "above ", "below " ) & "{other}"
            )""")


def toned(condition: str, good: str, other: str) -> str:
    return dax(f"""
        IF (
            {condition},
            "{good}",
            "{other}"
        )""")


def highlight(condition: str, color: str = ACCENT) -> str:
    return toned(condition, color, QUIET)


def single_selection(expression: str) -> str:
    return dax(f"""
        IF (
            HASONEVALUE ( 'Team'[Team] )
                && HASONEVALUE ( 'What If'[Theme] )
                && HASONEVALUE ( 'What If'[How far] ),
            {expression}
        )""")


def gap_color() -> str:
    steps = "\n".join(f'        Gap <= {limit}, "{color}",' for limit, color in DIVERGING if limit is not None)
    return (f"VAR Gap = ROUND ( [Gap vs Public Service], 0 )\nRETURN\n    SWITCH (\n        TRUE (),\n"
            f"        ISBLANK ( Gap ), BLANK (),\n{steps}\n        \"{DIVERGING[-1][1]}\"\n    )")
