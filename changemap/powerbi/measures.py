from ..config import ACCENT, LEVER_MIN, PREVIOUS_YEAR, QUIET, YEAR
from .dax import (
                  LOW,
                  ONE_DECIMAL,
                  PERCENT,
                  SHARE,
                  SIGNED,
                  SIGNED_WHOLE,
                  WHOLE,
                  Measure,
                  dax,
                  gap_color,
                  highlight,
                  metric,
                  single_selection,
                  toned,
                  trend,
                  versus,
)
from .titles import TITLES
from .tokens import COLORS

REPORT_MODELS = ("Radar + cross-check", "Compass")
CHANGE_GAP = f"[Change Managed Well] - {trend('CSA', YEAR)}"
AGREES = "SELECTEDVALUE ( 'Team'[Cross-check lever] ) = SELECTEDVALUE ( 'Team'[Top lever] )"


TEAM = [
    Measure("Team", "Engagement", "AVERAGE ( 'Team'[Engagement] )",
            "Average % positive on the seven official engagement questions.", ONE_DECIMAL),
    Measure("Team", "Expected Engagement", "AVERAGE ( 'Team'[Expected] )",
            "Engagement the Radar model expects from the team's other survey answers.", ONE_DECIMAL),
    Measure("Team", "Gap vs Expected", "[Engagement] - [Expected Engagement]",
            "Actual minus expected engagement, in points.", SIGNED),
    Measure("Team", "CSA Overall Text", '"CSA overall " & FORMAT ( [CSA Engagement], "0.0" )',
            "Badge text comparing the team with CSA overall."),
    Measure("Team", "Normal Range", dax("""
        IF (
            HASONEVALUE ( 'Team'[Team] ),
            FORMAT ( MIN ( 'Team'[Range low] ), "0" ) & " to "
                & FORMAT ( MAX ( 'Team'[Range high] ), "0" )
        )"""), "Range that holds the team's engagement 90% of the time, given its answers and size."),
    Measure("Team", "Verdict", "SELECTEDVALUE ( 'Team'[Status label] )",
            "Above prediction, as predicted or below prediction."),
    Measure("Team", "Prediction Note", '[Verdict] & ", normal range " & [Normal Range]',
            "Badge text with the verdict and the normal range."),
    Measure("Colors", "Status Color", dax(f"""
        SWITCH (
            SELECTEDVALUE ( 'Team'[Status] ),
            "Above expected", "{ACCENT}",
            "Below expected", "{LOW}",
            "{QUIET}"
        )"""), "Bar colour for the verdict."),
    Measure("Team", "Teams", "COUNTROWS ( 'Team' )", "Number of teams in the current selection.", WHOLE),
    Measure("Team", "People", "SUM ( 'Team'[Respondents] )", "People in the team who answered the survey.", WHOLE),
    Measure("Team", "Standout Actual", 'IF ( SELECTEDVALUE ( \'Team\'[Status] ) = "Above expected", [Engagement] )',
            "Actual engagement, shown only for teams clearly above expected.", ONE_DECIMAL),
    Measure("Team", "Standout Expected",
            'IF ( SELECTEDVALUE ( \'Team\'[Status] ) = "Above expected", [Expected Engagement] )',
            "Expected engagement, shown only for teams clearly above expected.", ONE_DECIMAL),
    Measure("Team", "Change Managed Well", "AVERAGE ( 'Team'[Change managed well %] )",
            "% of the team who agree change is managed well (Q39).", PERCENT),
    Measure("Team", "Change vs CSA", versus(CHANGE_GAP, "CSA"),
            "How far the team sits from CSA overall on change being managed well."),
    Measure("Colors", "Change vs CSA Color", toned(f"ROUND ( {CHANGE_GAP}, 0 ) >= 0", COLORS["good"], COLORS["bad"]),
            "Badge text colour for the change comparison."),
    Measure("Team", "Top Lever", "SELECTEDVALUE ( 'Team'[Top lever] )", "Theme that would lift engagement most."),
    Measure("Team", "Lever Agreement", toned(AGREES, "Both models agree", "Models differ"),
            "Whether the ridge cross-check picks the same top lever."),
    Measure("Colors", "Lever Agreement Color", toned(AGREES, COLORS["good"], COLORS["muted"]),
            "Badge text colour for model agreement."),
]

THEME = [
    Measure("Theme", "Lever Gain", dax("""
        VAR Gain = SUM ( 'Theme Score'[Lever gain] )
        RETURN
            IF ( AVERAGE ( 'Theme Score'[Gap] ) < 0 && Gain >= 0.05, Gain )"""),
            "Expected engagement gain if a theme the team is below on reached the public-service median.", SIGNED),
    Measure("Colors", "Lever Color", highlight(f"MIN ( 'Theme Score'[Lever rank] ) = 1 && [Lever Gain] >= {LEVER_MIN}"),
            "Highlights the top lever and keeps the other themes quiet."),
    Measure("Theme", "Gap vs Public Service", "ROUND ( AVERAGE ( 'Theme Score'[Gap] ), 0 )",
            "Theme score minus the public-service median, in points.", SIGNED_WHOLE),
    Measure("Colors", "Gap Color", gap_color(), "Diverging colour for the gap to the public-service median."),
    Measure("Theme", "Theme Importance", "SUM ( 'Theme'[Importance] )",
            "Accuracy lost, in points of R squared, when the theme is scrambled on unseen departments.", ONE_DECIMAL),
    Measure("Colors", "Importance Color", highlight("MIN ( 'Theme'[Importance rank] ) <= 2"),
            "Highlights the two most important themes."),
]

WHAT_IF = [
    Measure("What if", "What-if Engagement", single_selection("AVERAGE ( 'What If'[Engagement after] )"),
            "Engagement after the selected improvement, starting from the team's actual engagement.", ONE_DECIMAL),
    Measure("What if", "Compare Value", dax("""
        SWITCH (
            SELECTEDVALUE ( 'Compare'[Item] ),
            "Now", [Engagement],
            "After", [What-if Engagement],
            "CSA overall", [CSA Engagement]
        )"""), "Engagement now, after the what-if, and for CSA overall.", ONE_DECIMAL),
    Measure("Colors", "Compare Color", dax(f"""
        SWITCH (
            SELECTEDVALUE ( 'Compare'[Item] ),
            "After", "{ACCENT}",
            "CSA overall", "{COLORS['muted']}",
            "{QUIET}"
        )"""), "Bar colour for the what-if comparison."),
]

OVERVIEW = [
    Measure("Overview", "CSA Engagement", metric("CSA engagement"), f"CSA engagement index, {YEAR}.", ONE_DECIMAL),
    Measure("Overview", "Engagement vs Public Service",
            versus(f"[CSA Engagement] - {metric('Public service engagement')}", "the public service"),
            "CSA engagement compared with the public service."),
    Measure("Overview", "CSA Change Managed Well", trend("CSA", YEAR),
            f"% of CSA staff who agree change is managed well, {YEAR}.", PERCENT),
    Measure("Overview", f"Change Since {PREVIOUS_YEAR}", dax(f"""
        VAR Difference = {trend('CSA', YEAR)} - {trend('CSA', PREVIOUS_YEAR)}
        RETURN
            IF ( Difference < 0, "Down ", "Up " ) & FORMAT ( ABS ( Difference ), "0" ) & " points since {PREVIOUS_YEAR}\""""),
            f"Change in the CSA result since the {PREVIOUS_YEAR} survey."),
    Measure("Overview", "Mission Cushion", metric("Mission cushion"),
            "Engagement points above what CSA's working conditions predict (mixed-effects model).", SIGNED),
    Measure("Overview", "Cushion Rank", dax("""
        VAR CsaRank = """ + metric("Cushion rank") + """
        VAR Departments = FORMAT ( """ + metric("Departments compared") + """, "0" )
        RETURN
            IF (
                CsaRank = 1,
                "Highest of " & Departments & " departments",
                "Rank " & FORMAT ( CsaRank, "0" ) & " of " & Departments & " departments"
            )"""), "CSA's position among departments on the mission cushion."),
    Measure("Overview", "CSA Approval Stages", trend("CSA", YEAR, "Approval stages"),
            f"% of CSA staff who say there are too many approval stages, {YEAR}.", PERCENT),
    Measure("Overview", "Approval vs Public Service",
            versus(f"[CSA Approval Stages] - {trend('Public service', YEAR, 'Approval stages')}", "the public service"),
            "Approval stages at CSA compared with the public service."),
    Measure("Overview", "CSA Trend",
            "CALCULATE ( AVERAGE ( 'Trend'[Change managed well] ), 'Trend'[Organization] = \"CSA\" )",
            "% of CSA staff who agree change is managed well, by survey year.", PERCENT),
    Measure("Overview", "Public Service Trend",
            "CALCULATE ( AVERAGE ( 'Trend'[Change managed well] ), 'Trend'[Organization] = \"Public service\" )",
            "% of public servants who agree change is managed well, by survey year.", PERCENT),
    Measure("Overview", "Group Change Managed Well", "AVERAGE ( 'Employee Group'[Change managed well] )",
            "% who agree change is managed well, by employee group.", PERCENT),
    Measure("Colors", "Group Color", dax(f"""
        VAR GroupScore = [Group Change Managed Well]
        VAR Lowest = MINX ( ALL ( 'Employee Group' ), [Group Change Managed Well] )
        RETURN
            IF ( GroupScore = Lowest, "{LOW}", "{QUIET}" )"""), "Highlights the group that rates change lowest."),
]

MODEL = [
    Measure("Model", "Radar R²", metric("Radar R2"),
            "Share of the differences between teams that the Radar explains, on unseen departments.", SHARE),
    Measure("Model", "Radar Questions", f'"Radar, using all " & FORMAT ( {metric("Radar questions")}, "0" ) & " questions"',
            "Badge naming the model and how many survey questions it reads."),
    Measure("Model", "Radar AUC", metric("Radar AUC"),
            "How often the Radar ranks a struggling team below a healthy one.", SHARE),
    Measure("Model", "Radar Model", '"Radar model"', "Badge naming the model behind the score."),
    Measure("Model", "Range Coverage", metric("Range coverage"),
            "How often the 90% normal ranges held on unseen departments.", PERCENT),
    Measure("Model", "Coverage Note",
            toned(f"ABS ( {metric('Range coverage')} - 90 ) <= 2", "On the 90% target", "Target is 90%"),
            "Whether the normal ranges held as often as intended."),
    Measure("Model", "Models Agree", metric("Teams where models agree"),
            "Teams where both models pick the same top theme.", WHOLE),
    Measure("Model", "Teams With a Lever", f'"of " & FORMAT ( {metric("Teams with a clear lever")}, "0" ) & " teams with a clear answer"',
            "Badge with the number of teams that have a clear lever."),
    Measure("Model", "Model R²", "SUM ( 'Model Comparison'[R2 (16 drivers)] )",
            "Share of team differences explained on unseen departments, using the 16 drivers.", SHARE),
    Measure("Colors", "Model Color", highlight(
        "SELECTEDVALUE ( 'Model Comparison'[Used in report] ) IN { "
        + ", ".join(f'"{name}"' for name in REPORT_MODELS) + " }"),
            "Highlights the models the report uses."),
]

ABOUT = [
    Measure("About", "CSA Respondents", metric("CSA respondents"), f"People at CSA who answered the {YEAR} survey.", WHOLE),
    Measure("About", "Training Teams", metric("Training teams"), "Teams the models learned from.", WHOLE),
    Measure("About", "Departments Compared", metric("Departments compared"), "Departments in the comparison.", WHOLE),
]

MEASURES = TEAM + THEME + WHAT_IF + OVERVIEW + MODEL + ABOUT + TITLES
