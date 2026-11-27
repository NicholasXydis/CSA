from datetime import date

from ..config import DRIVERS, PREVIOUS_YEAR, YEAR
from ..tables import BEST_LEVER, SUB_UNIT, TO_MEDIAN
from .dax import LOW
from .page import Page, grid
from .pbir import Dynamic, col, msr, page_link
from .styles import run, surface
from .tokens import (
    CHART_TOP,
    COLORS,
    CONTENT_BOTTOM,
    CONTENT_TOP,
    CONTENT_WIDTH,
    GUTTER,
    MARGIN,
    PAD,
    SCALE,
    SUBTITLE_TOP,
    TILE_HEIGHT,
    TITLE_TOP,
    TYPE,
    WIDTH,
)

PURPOSE = "Where change is hardest at CSA, and what would help"
FOOTER = (f"Data from the {YEAR} Public Service Employee Survey (Treasury Board of Canada Secretariat), "
          "Open Government Licence (Canada). Independent student project, not affiliated with or endorsed by the "
          "Canadian Space Agency. Survey data downloaded {day}.")
ACCENT, QUIET, MUTED, INK = COLORS["accent"], COLORS["quiet"], COLORS["muted"], COLORS["ink"]
CHART_HEIGHT = CONTENT_BOTTOM - CHART_TOP
FULL_HEIGHT = CONTENT_BOTTOM - CONTENT_TOP
WIDE = 744
TEAM_DEFAULT = "Sun-Earth System Sciences"
PICKER_TOP = TITLE_TOP + 4
VERDICTS = {"Above prediction": ACCENT, "As predicted": QUIET, "Below prediction": LOW}
STEPS = [("step_survey.svg", "Survey", f"{YEAR} results for 20 CSA teams. No personal information."),
         ("step_target.svg", "Radar", "Predicts each team's engagement from its other answers."),
         ("step_compass.svg", "Compass", "Finds what would help each team most. Links, not causes."),
         ("step_list.svg", "Action", "Start with the team's best lever. Ask the team what is behind the gap.")]
SWATCHES = ["15 or more worse", "6 to 14 worse", "Within 5", "6 to 14 better", "15 or more better"]


def split(top: int, height: int, first: int) -> tuple[tuple, tuple]:
    return ((MARGIN, top, first, height), (MARGIN + first + GUTTER, top, CONTENT_WIDTH - first - GUTTER, height))


def start(name: str, display: str) -> Page:
    page = Page(name, display)
    page.nav(PURPOSE)
    return page


def team_picker(page: Page, width: int = 300) -> str:
    return page.slicer((WIDTH - MARGIN - width, PICKER_TOP, width, 34), "Team", "Team", "Team", default=TEAM_DEFAULT,
                       label_width=44)


def branch_picker(page: Page, right: int, width: int = 320) -> str:
    return page.slicer((right - width, PICKER_TOP, width, 34), "Team", "Branch", "Branch", single=False, label_width=56,
                       only=("Level", SUB_UNIT))


def terms(metric: dict) -> list[tuple[str, str]]:
    return [("Engagement", "Share answering positively on 7 job and department questions"),
            ("Gap", "Points above or below the median team in the public service"),
            ("Median team", f"The middle of {metric['Median teams']:,.0f} teams across the public service"),
            ("Whole branch", "All of a branch's teams counted together"),
            ("Normal range", "How far a team can sit from its prediction by chance"),
            ("Bright spot", "A team that beats its prediction by more than chance")]


def overview(titles: dict, metric: dict) -> Page:
    page = start("overview", "Overview")
    page.header(titles["overview"], f"How is CSA doing on change? {metric['CSA respondents']:.0f} CSA staff, {YEAR} survey.",
                subtitle_width=420)
    chips = zip(titles["chips"], ["teammap", "expectations", "teamcard"])
    right = WIDTH - MARGIN
    for text, target in reversed(list(chips)):
        width = round(len(text) * 6.2) + 48
        right -= width
        page.button((right, SUBTITLE_TOP - 2, width, 28), f"{text}  →", page_link(target), f"Go to {text}")
        right -= 8
    tones = titles["tones"]
    tiles = [("CSA Engagement", "Engagement, out of 100", "Engagement vs Public Service", tones["engagement"], "heart"),
             ("CSA Change Managed Well", "Say change is managed well", f"Change Since {PREVIOUS_YEAR}", tones["change"], "change"),
             ("Mission Cushion", "Above what conditions predict", "Cushion Rank", tones["cushion"], "trend"),
             ("CSA Approval Stages", "Say too many approval stages", "Approval vs Public Service",
              tones["approvals"], "steps")]
    for box, (measure, label, badge, tone, icon) in zip(grid(4, CONTENT_TOP, TILE_HEIGHT), tiles):
        page.tile(box, measure, label, badge, tone, f"chip_{icon}.svg", label)
    trend_box, groups_box = split(CHART_TOP, CHART_HEIGHT, WIDE)
    page.trend(trend_box, col("Trend", "Year"), msr("CSA Trend", "CSA"), msr("Public Service Trend", "Public service"),
               "Trend in change management ratings for CSA and the public service", titles["trend"],
               "% who say change is managed well", (0.0, 80.0),
               help="Survey question 39, my department does a good job of managing change. Share who agree, CSA "
                    "against the whole public service.")
    page.legend(trend_box, [("CSA", ACCENT), ("Public service", QUIET)], beside_title=True)
    page.bars(groups_box, col("Employee Group", "Group"), msr("Group Change Managed Well", "Change managed well"),
              "Group Color", "Change management ratings by role, years at CSA and work location", titles["groups"],
              "% who say change is managed well, by role, years at CSA and work location",
              sort=(msr("Group Change Managed Well"), "Ascending"), axis_range=(0.0, 75.0),
              help="The same question, split by role, years at CSA and work location. The survey hides groups under 10 "
                   "people.")
    page.legend(groups_box, [("Lowest", LOW), ("Other groups", QUIET)])
    return page


def team_map(metric: dict) -> Page:
    page = start("teammap", "Team map")
    page.header(Dynamic("Team Map Headline"), "Which teams are struggling most? Bars show each team's average gap with "
                "the median public-service team. Click a team to see why.", width=900)
    branch_picker(page, WIDTH - MARGIN)
    left, right = split(CONTENT_TOP, FULL_HEIGHT, 600)
    teams = page.bars(left, col("Team", "Team"), msr("Gap vs Public Service", "Average gap"), "Gap Color",
                      "Average gap with the public-service median for every team", Dynamic("Teams Below Title"),
                      "Average gap in points across 10 workplace themes",
                      sort=(msr("Gap vs Public Service"), "Ascending"), padding=30, label_share=48,
                      tooltips=[msr("Engagement", "Engagement"), msr("Top Lever", "What would help most"),
                                msr("People", "People")],
                      help=f"The median is the middle result among {metric['Median teams']:,.0f} public-service teams. "
                           "A gap of 6 points or more is a real difference.")
    page.scale(left, SCALE, "←  Worse than the median", "Better  →")
    themes = page.bars(right, col("Theme", "Theme"), msr("Gap vs Public Service", "Gap"), "Gap Color",
                       "Gap with the public-service median on each theme for the selected team",
                       Dynamic("Team Themes Title"),
                       "Points better or worse than the median on each theme. Click a team to see its own.",
                       sort=(msr("Gap vs Public Service"), "Ascending"), padding=60,
                       help="Each theme groups one to three survey questions. Positive gaps are better than the median.")
    page.scale(right, SCALE, "←  Worse than the median", "Better  →")
    page.interact(teams, themes, "DataFilter")
    page.interact(themes, teams)
    return page


def expectations(metric: dict) -> Page:
    page = start("expectations", "Bright spots")
    page.header(Dynamic("Expectations Headline"), "Which teams do better than their working conditions predict? They "
                "are worth learning from.", width=1000)
    left, right = split(CONTENT_TOP, FULL_HEIGHT, 680)
    teams = page.bars(left, col("Team", "Team"), msr("Gap vs Expected", "Actual minus predicted"), "Status Color",
                      "Actual minus predicted engagement for each team", Dynamic("Above Prediction Title"),
                      "Only teal bars clear their normal range. Small teams need a bigger gap.",
                      sort=(msr("Gap vs Expected"), "Descending"), padding=30,
                      tooltips=[msr("Engagement", "Actual"), msr("Expected Engagement", "Predicted"),
                                msr("Normal Range", "Normal range"), msr("Verdict", "Verdict"), msr("People", "People")],
                      help=f"The Radar model predicts each team's engagement from its other answers. It learned from "
                           f"{metric['Training departments']:.0f} other departments, never CSA, and explains "
                           f"{metric['Radar R2']:.0%} of the differences between teams.")
    page.legend(left, list(VERDICTS.items()))
    spots = page.columns(right, col("Team", "Team"), [msr("Standout Actual", "Actual"), msr("Standout Expected", "Predicted")],
                         [ACCENT, QUIET], "Actual against predicted engagement for the bright spots",
                         Dynamic("Standouts Title"), Dynamic("Standouts Subtitle"),
                         help="Bright spots clear their normal range. Something beyond their working conditions is "
                              "helping, so ask them what they do differently.")
    page.legend(right, [("Actual", ACCENT), ("Predicted", QUIET)])
    page.interact(teams, spots)
    return page


def what_if(page: Page, box) -> None:
    x, y, w, h = box
    page.panel(box, "What if this team improved?", [], "What-if panel")
    half = (w - 2 * PAD - GUTTER) // 2
    for i, (column, label, default) in enumerate([("Theme", "Improve", BEST_LEVER), ("How far", "How far", TO_MEDIAN)]):
        page.slicer((x + PAD + i * (half + GUTTER), y + 50, half, 56), "What If", column, label, default=default,
                    stacked=True)
    inner = (x + PAD, y + 120, w - 2 * PAD, h - 120 - 44)
    page.text(inner, [[run(" ", TYPE["label"])]], container=surface(padding=(0.0, 0.0, 0.0, 0.0), fill=COLORS["tint"],
                                                                 radius=12.0, shadow=False), overlay=True)
    ix, iy, iw, ih = inner
    page.note((ix + 14, iy + 12, iw - 28, 48), "What-if Sentence", TYPE["body"], "What-if result in words", bold=True,
              color=INK)
    page.bars((ix + 4, iy + 64, iw - 8, ih - 72), col("Compare", "Item"), msr("Compare Value", "Engagement"),
              "Compare Color", "Engagement now, after the change, and for CSA overall", axis_range=(0.0, 100.0),
              framed=False, padding=50)
    page.text((x + PAD, y + h - 34, w - 2 * PAD, 20),
              [[run("A link, not a promise. Ask the team what is behind the gap.", TYPE["meta"], color=MUTED)]],
              overlay=True)


def team_card() -> Page:
    page = start("teamcard", "Team card")
    page.header(Dynamic("Team Headline"), Dynamic("Team Subtitle"), width=900)
    team_picker(page)
    tiles = [("Engagement", "Engagement, out of 100", "CSA Overall Text", "plain", "heart"),
             ("Expected Engagement", "Predicted engagement", "Prediction Note", "plain", "range"),
             ("Change Managed Well", "Say change is managed well", "Change vs CSA", "Change vs CSA Color", "change"),
             ("Top Lever", "What would help most", "Lever Agreement", "Lever Agreement Color", "lever")]
    for box, (measure, label, badge, tone, icon) in zip(grid(4, CONTENT_TOP, TILE_HEIGHT), tiles):
        page.tile(box, measure, label, badge, tone, f"chip_{icon}.svg", f"{label} for the selected team")
    lever_box, whatif_box = split(CHART_TOP, CHART_HEIGHT, WIDE)
    levers = page.bars(lever_box, col("Theme", "Theme"), msr("Lever Gain", "Rise in engagement"), "Lever Color",
              "Expected rise in engagement for each theme the team is below the median on", Dynamic("Lever Title"),
              "Rise in engagement if each theme reached the median, for themes where the team is below it",
              sort=(msr("Lever Gain"), "Descending"), bottom=40.0,
              help="From the Compass model, checked by a second model. Some themes, like simple processes, barely move "
                   "engagement even when far below the median. They are still worth fixing for their own sake.")
    page.legend(lever_box, [("What would help most", ACCENT), ("Other themes", QUIET)])
    x, y, w, h = lever_box
    ahead = page.note((x + PAD, y + h - 36, w - 2 * PAD, 24), "Ahead Note", TYPE["label"],
                      "Themes already at or above the median")
    page.interact(levers, ahead)
    what_if(page, whatif_box)
    return page


def model_card(titles: dict, metric: dict) -> Page:
    page = start("modelcard", "Model card")
    page.header(titles["model"], "Can we trust these numbers? Every score comes from departments the models never saw.")
    tiles = [("Radar R²", "Team differences explained", "Radar Questions", "good", "target"),
             ("Radar AUC", "Picks the weaker of two teams", "Radar Model", "plain", "check"),
             ("Range Coverage", "Normal ranges that held", "Coverage Note", "good", "range"),
             ("Models Agree", "Models agree on what would help", "Teams With a Lever", "plain", "lever")]
    for box, (measure, label, badge, tone, icon) in zip(grid(4, CONTENT_TOP, TILE_HEIGHT), tiles):
        page.tile(box, measure, label, badge, tone, f"chip_{icon}.svg", label)
    models, importance = split(CHART_TOP, CHART_HEIGHT, 608)
    page.bars(models, col("Model Comparison", "Short name", "Model"), msr("Model R²", "Team differences explained"),
              "Model Color", "Accuracy of each model tested", titles["model_range"], None,
              sort=(msr("Model R²"), "Descending"), axis_range=(0.0, 0.85), padding=30,
              help=f"Every model got the same {len(DRIVERS)} questions and was scored on departments it never saw. "
                   f"Radar uses every answer, which lifts it to {metric['Radar R2']:.0%}. Simple models matched "
                   "complex ones, so the report uses the ones anyone can explain.")
    page.legend(models, [("Used here", ACCENT), ("Compared only", QUIET)], beside_title=True)
    page.bars(importance, col("Theme", "Theme"), msr("Theme Importance", "Importance"), "Importance Color",
              "Importance of each Compass theme", titles["importance"], "Points of accuracy lost without each theme",
              sort=(msr("Theme Importance"), "Descending"),
              help="How much accuracy drops when a theme's answers are shuffled. A bigger drop means the theme matters "
                   "more to engagement.")
    page.legend(importance, [("Top two", ACCENT), ("Other themes", QUIET)])
    return page


def about_page(metric: dict) -> Page:
    page = start("about", "About")
    page.header("About this report", "How it works, what the words mean, and where the data comes from.")
    flow = (MARGIN, CONTENT_TOP, CONTENT_WIDTH, 196)
    page.panel(flow, "How the report works", [], "How the report works, from survey to action")
    step = (CONTENT_WIDTH - 2 * PAD) // len(STEPS)
    for i, (icon, name, text) in enumerate(STEPS):
        x = MARGIN + PAD + i * step
        page.image((x, CONTENT_TOP + 50, 56, 56), icon, name)
        page.text((x, CONTENT_TOP + 116, step - 40, 24), [[run(name, TYPE["card_title"], bold=True)]], overlay=True)
        page.text((x, CONTENT_TOP + 140, step - 40, 44), [[run(text, TYPE["body"], color=MUTED)]], overlay=True)
        if i < len(STEPS) - 1:
            page.image((x + 72, CONTENT_TOP + 66, step - 88, 24), "connector.svg", "Next step")
    stats_top = CONTENT_TOP + 196 + GUTTER
    stats = [("CSA Respondents", "People at CSA answered", "people"), ("Teams", "CSA teams in the report", "teams"),
             ("Training Teams", "Teams the models learned from", "data"),
             ("Departments Compared", "Departments compared", "building")]
    for box, (measure, label, icon) in zip(grid(4, stats_top, 96), stats):
        page.tile(box, measure, label, None, None, f"chip_{icon}.svg", label)
    bottom_top = stats_top + 96 + GUTTER
    colours, words = split(bottom_top, CONTENT_BOTTOM - bottom_top, 360)
    swatches = [[run("■  ", 14.0, color=color), run(name, TYPE["body"], color=INK)] for color, name in zip(SCALE, SWATCHES)]
    page.panel(colours, "Reading the colours", [[run(" ", 4.0)]] + swatches, "Colour key")
    page.panel(words, "Key words", [], "Key words used in this report")
    x, y, w, h = words
    half = (w - 2 * PAD - GUTTER) // 2
    words_list = terms(metric)
    for i in range(2):
        lines = []
        for name, text in words_list[3 * i:3 * i + 3]:
            lines += [[run(name, TYPE["body"], bold=True)], [run(text, TYPE["label"], color=MUTED)], [run(" ", 3.0)]]
        page.text((x + PAD + i * (half + GUTTER), y + 46, half, h - 50), lines, overlay=True)
    return page


def build_pages(titles: dict, metric: dict, downloaded: date) -> list[Page]:
    pages = [overview(titles, metric), team_map(metric), expectations(metric), team_card(), model_card(titles, metric),
             about_page(metric)]
    footer = FOOTER.format(day=f"{downloaded.day} {downloaded:%B %Y}")
    for page in pages:
        page.footer(footer)
    return pages
