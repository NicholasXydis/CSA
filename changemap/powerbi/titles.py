from ..config import NO_LEVER
from ..tables import BEST_LEVER, TO_MEDIAN
from .dax import Measure, dax

NUMBER_WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
HEADLINE_LIMIT = 36


def word(variable: str, capital: bool = False) -> str:
    cases = ", ".join(f'{i}, "{w.capitalize() if capital else w}"' for i, w in enumerate(NUMBER_WORDS, start=1))
    return f'SWITCH ( {variable}, {cases}, FORMAT ( {variable}, "0" ) )'


def status_count(status: str) -> str:
    return f"CALCULATE ( COUNTROWS ( 'Team' ), 'Team'[Status] = \"{status}\" ) + 0"


TEAM_GAPS = ("ADDCOLUMNS ( VALUES ( 'Team'[Team] ), \"@Gap\", CALCULATE ( AVERAGE ( 'Theme Score'[Gap] ) ), "
             "\"@Branch\", CALCULATE ( SELECTEDVALUE ( 'Team'[Branch] ) ) )")

TITLES = [
    Measure("Titles", "Standouts Title", dax(f"""
        VAR Standouts = {status_count("Above expected")}
        RETURN
            SWITCH (
                TRUE (),
                Standouts = 0, "No bright spot this time",
                Standouts = 1, "This team beats its prediction by more than chance",
                "These " & {word("Standouts")} & " beat their prediction by more than chance"
            )"""), "Title for the bright spots chart."),
    Measure("Titles", "Standouts Subtitle", dax(f"""
        IF (
            {status_count("Above expected")} = 0,
            "Every team sits within its normal range",
            "Actual against predicted engagement"
        )"""), "Subtitle for the bright spots chart, explaining an empty chart."),
    Measure("Titles", "Above Prediction Title", dax("""
        VAR TeamCount = COUNTROWS ( 'Team' )
        VAR AboveZero = COUNTROWS ( FILTER ( 'Team', [Gap vs Expected] > 0 ) ) + 0
        VAR CsaNote = IF ( [Mission Cushion] > 0 && AboveZero * 2 > TeamCount, ", like CSA overall", "" )
        RETURN
            SWITCH (
                TRUE (),
                TeamCount = 1, SELECTEDVALUE ( 'Team'[Team] )
                    & IF ( AboveZero = 1, " sits above its prediction", " sits below its prediction" ),
                AboveZero = TeamCount, "All " & TeamCount & " teams sit above their prediction" & CsaNote,
                AboveZero = 0, "Every team shown sits below its prediction",
                AboveZero = 1, "1 of " & TeamCount & " teams sits above its prediction",
                AboveZero & " of " & TeamCount & " teams sit above their prediction" & CsaNote
            )"""), "Title for the actual minus predicted chart."),
    Measure("Titles", "Team Headline", dax(f"""
        VAR TeamName = SELECTEDVALUE ( 'Team'[Team] )
        VAR Lever = SELECTEDVALUE ( 'Team'[Top lever] )
        VAR Distance = ROUND ( [Engagement] - [CSA Engagement], 0 )
        VAR Unit = IF ( ABS ( Distance ) = 1, " point ", " points " )
        VAR Position =
            SWITCH (
                TRUE (),
                Distance < 0, " sits " & ABS ( Distance ) & Unit & "below CSA",
                Distance > 0, " sits " & Distance & Unit & "above CSA",
                " matches CSA"
            )
        RETURN
            SWITCH (
                TRUE (),
                ISBLANK ( TeamName ), "Pick a team to see what would help it",
                Lever = "{NO_LEVER}" || LEN ( TeamName ) + LEN ( Lever ) > {HEADLINE_LIMIT}, TeamName & Position,
                TeamName & Position & ", and " & LOWER ( Lever ) & " would help most"
            )"""), "Page heading for the selected team."),
    Measure("Titles", "Team Subtitle", dax("""
        IF (
            HASONEVALUE ( 'Team'[Team] ),
            "What would help this team most? " & SELECTEDVALUE ( 'Team'[Level] ) & ", "
                & FORMAT ( SUM ( 'Team'[Respondents] ), "0" ) & " people."
        )"""), "Question and size of the selected team."),
    Measure("Titles", "Lever Title", dax(f"""
        VAR Lever = SELECTEDVALUE ( 'Team'[Top lever] )
        VAR Bars = COUNTROWS ( FILTER ( VALUES ( 'Theme'[Theme] ), NOT ISBLANK ( [Lever Gain] ) ) ) + 0
        VAR Below =
            COUNTROWS ( FILTER ( VALUES ( 'Theme'[Theme] ), CALCULATE ( AVERAGE ( 'Theme Score'[Gap] ) ) < 0 ) ) + 0
        RETURN
            SWITCH (
                TRUE (),
                NOT HASONEVALUE ( 'Team'[Team] ), "Pick a team to see what would help it",
                Below = 0, "Already at or above the median on every theme",
                Bars = 0 || Lever = "{NO_LEVER}", "No single theme stands out",
                "Raising " & LOWER ( Lever ) & " would help most, about "
                    & FORMAT ( SELECTEDVALUE ( 'Team'[Top lever gain] ), "0.0" ) & " points"
            )"""), "Title for the lever chart."),
    Measure("Titles", "Team Themes Title", dax("""
        VAR TeamName = SELECTEDVALUE ( 'Team'[Team] )
        VAR Below =
            COUNTROWS ( FILTER ( VALUES ( 'Theme'[Theme] ), ROUND ( [Gap vs Public Service], 0 ) <= -6 ) ) + 0
        VAR ThemeGaps = ADDCOLUMNS ( VALUES ( 'Theme'[Theme] ), "@Gap", CALCULATE ( AVERAGE ( 'Theme Score'[Gap] ) ) )
        VAR Weakest = MAXX ( TOPN ( 1, ThemeGaps, [@Gap], ASC ), 'Theme'[Theme] )
        VAR Audience =
            SWITCH (
                TRUE (),
                ISFILTERED ( 'Team'[Team] ), "The teams shown",
                NOT ISFILTERED ( 'Team'[Branch] ), "CSA teams",
                HASONEVALUE ( 'Team'[Branch] ), SELECTEDVALUE ( 'Team'[Branch] ) & " teams",
                "The teams shown"
            )
        RETURN
            SWITCH (
                TRUE (),
                ISBLANK ( TeamName ), Audience & " are weakest on " & LOWER ( Weakest ),
                Below = 10, TeamName & " is clearly below on all 10 themes",
                Below = 0, TeamName & " is not clearly below on any theme",
                TeamName & " is clearly below on " & Below & " of 10 themes"
            )"""), "Title for the selected team's themes."),
    Measure("Titles", "Team Map Headline", dax(f"""
        VAR Teams = {TEAM_GAPS}
        VAR LowestRow = TOPN ( 1, Teams, [@Gap], ASC )
        VAR LowestTeam = MAXX ( LowestRow, 'Team'[Team] )
        VAR LowestGap = ROUND ( MAXX ( LowestRow, [@Gap] ), 0 )
        VAR Branch = MAXX ( LowestRow, [@Branch] )
        VAR BranchCount = COUNTROWS ( DISTINCT ( SELECTCOLUMNS ( Teams, "@Name", [@Branch] ) ) )
        VAR OtherBest = MINX ( FILTER ( Teams, [@Branch] <> Branch ), [@Gap] )
        VAR RunLength = COUNTROWS ( FILTER ( Teams, [@Gap] < OtherBest ) )
        RETURN
            SWITCH (
                TRUE (),
                LowestGap >= 0 && BranchCount = 1, "Every team in " & Branch & " is at or above the median",
                LowestGap >= 0, "Every team shown is at or above the median",
                BranchCount = 1, LowestTeam & " has the lowest results in " & Branch,
                RunLength = 2, "The two lowest results both come from the " & Branch & " branch",
                RunLength > 2, "The " & {word("RunLength")} & " lowest results all come from the " & Branch & " branch",
                LowestTeam & " has the lowest results"
            )"""), "Team map heading, following the branch filter."),
    Measure("Titles", "Teams Below Title", dax("""
        VAR Teams = ADDCOLUMNS ( VALUES ( 'Team'[Team] ), "@Gap", CALCULATE ( AVERAGE ( 'Theme Score'[Gap] ) ) )
        VAR TeamCount = COUNTROWS ( Teams )
        VAR BelowCount = COUNTROWS ( FILTER ( Teams, ROUND ( [@Gap], 0 ) < 0 ) ) + 0
        RETURN
            SWITCH (
                TRUE (),
                BelowCount = 0, "No team shown sits below the median",
                BelowCount = TeamCount, "All " & TeamCount & " teams sit below the median",
                BelowCount = 1, "1 of " & TeamCount & " teams sits below the median",
                BelowCount & " of " & TeamCount & " teams sit below the median"
            )"""), "Title for the team ranking, following the branch filter."),
    Measure("Titles", "Expectations Headline", dax(f"""
        VAR AboveCount = {status_count("Above expected")}
        VAR BelowCount = {status_count("Below expected")}
        VAR Opening =
            SWITCH (
                TRUE (),
                AboveCount = 0, "No team clearly beats its prediction",
                AboveCount = 1, "One team clearly beats its prediction",
                {word("AboveCount", capital=True)} & " teams clearly beat their prediction"
            )
        VAR Closing =
            SWITCH (
                TRUE (),
                BelowCount = 0, "none clearly fall short",
                BelowCount = 1, "one clearly falls short",
                {word("BelowCount")} & " clearly fall short"
            )
        RETURN
            IF ( AboveCount + BelowCount = 0, "Every team sits within its normal range", Opening & ", " & Closing )"""), "Bright spots heading."),
    Measure("Titles", "Ahead Note", dax("""
        VAR Ahead =
            COUNTROWS ( FILTER ( VALUES ( 'Theme'[Theme] ), CALCULATE ( AVERAGE ( 'Theme Score'[Gap] ) ) >= 0 ) ) + 0
        RETURN
            IF (
                HASONEVALUE ( 'Team'[Team] ) && Ahead > 0 && Ahead < 10,
                "Already at or above the median on " & Ahead & IF ( Ahead = 1, " theme", " themes" ),
                ""
            )"""), "Count of themes the team is already at or above the median on."),
    Measure("Titles", "What-if Sentence", dax(f"""
        VAR ThemeText = LOWER ( SELECTEDVALUE ( 'What If'[Theme name] ) )
        VAR HowFar = SELECTEDVALUE ( 'What If'[How far] )
        VAR EngagementNow = ROUND ( [Engagement], 1 )
        VAR EngagementAfter = ROUND ( [What-if Engagement], 1 )
        VAR IsAhead = HowFar = "{TO_MEDIAN}" && SELECTEDVALUE ( 'What If'[Improvement] ) = 0
        VAR NoLever =
            SELECTEDVALUE ( 'What If'[Theme] ) = "{BEST_LEVER}" && SELECTEDVALUE ( 'Team'[Top lever] ) = "{NO_LEVER}"
        VAR StepText = IF ( HowFar = "{TO_MEDIAN}", " reached the median", " rose by " & HowFar )
        RETURN
            SWITCH (
                TRUE (),
                ISBLANK ( [What-if Engagement] ), "Pick a theme and how far to see the effect",
                NoLever, "No single theme stands out for this team. Pick one under Improve.",
                IsAhead, "This team is already at or above the median on " & ThemeText,
                EngagementAfter <= EngagementNow, "Raising " & ThemeText & " would barely change engagement",
                "If " & ThemeText & StepText & ", engagement would rise from " & FORMAT ( EngagementNow, "0.0" )
                    & " to " & FORMAT ( EngagementAfter, "0.0" )
            )"""), "Plain sentence describing the what-if result."),
]
