<div align="center">

# CSA Change Map

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://readme-typing-svg.demolab.com?font=Fira+Code&pause=1000&color=ADD5D2&center=true&vCenter=true&width=700&lines=Where+is+change+hardest+at+CSA%3F;Power+BI+built+entirely+from+Python;Tested+on+departments+it+never+saw;One+command+on+any+computer">
  <img alt="Where is change hardest at CSA?" src="https://readme-typing-svg.demolab.com?font=Fira+Code&pause=1000&color=0B6B66&center=true&vCenter=true&width=700&lines=Where+is+change+hardest+at+CSA%3F;Power+BI+built+entirely+from+Python;Tested+on+departments+it+never+saw;One+command+on+any+computer">
</picture>

A Power BI report on the open 2024 Public Service Employee Survey that shows where change is hardest at the Canadian
Space Agency, which teams do better than expected, and what would help each team most.

<br>

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.svg" alt="Python" width="52" height="52">
  &nbsp;&nbsp;
  <img src="https://upload.wikimedia.org/wikipedia/commons/c/cf/New_Power_BI_Logo.svg" alt="Power BI" width="52" height="52">
  &nbsp;&nbsp;
  <img src="https://cdn.simpleicons.org/polars" alt="Polars" width="52" height="52">
  &nbsp;&nbsp;
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/duckdb/duckdb-original.svg" alt="DuckDB" width="52" height="52">
  &nbsp;&nbsp;
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/scikitlearn/scikitlearn-original.svg" alt="scikit-learn" width="52" height="52">
</p>

<p align="center">
  <strong>615 CSA staff</strong> &nbsp;|&nbsp;
  <strong>20 teams</strong> &nbsp;|&nbsp;
  <strong>67 departments compared</strong> &nbsp;|&nbsp;
  <strong>84% of team differences explained</strong>
</p>

<br>

<img src="powerbi/overview.png" alt="The Overview page: CSA leads on engagement, but ratings of change fell 17 points since 2022" width="100%">

**[See all 6 pages (PDF)](powerbi/CSA%20Change%20Map.pdf)** &nbsp;&nbsp;|&nbsp;&nbsp; **[See how the models were chosen (notebook)](lab/model_lab.ipynb)**

</div>

## Findings

- **Ratings of change fell 17 points since 2022.** 43% of CSA staff say change is managed well, down from 60%, and
  executives rate it lowest at 22%.
- **Approvals are a CSA problem.** 55% say there are too many approval stages, against 42% across the public service.
- **Space Utilization struggles most.** It holds CSA's four lowest results, and Sun-Earth System Sciences is below the
  public-service median on all 10 themes.
- **The mission carries CSA.** Engagement is 4.6 points higher than its working conditions predict, the highest of 67
  departments.
- **Involvement and recognition matter most.** They're linked to engagement more than any other theme, across about
  3,600 public-service teams.

## Run It

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these in the project folder. They are
the same on Mac, Linux and Windows, and the first one installs Python 3.13 and every package.

| Command | What it does |
| --- | --- |
| `uv run changemap` | Builds the data, models and Power BI project in about 5 seconds |
| `uv run changemap test` | Runs the code checks and all 17 tests |
| `uv run changemap refresh` | Downloads the survey again, then builds |
| `uv run changemap pdf` | Builds the print version, ready to export as a PDF |
| `uv run changemap lab` | Reruns the 13-model comparison notebook |

**View the report** by uploading `powerbi/CSA Change Map.pbix` at app.powerbi.com, or open the PDF beside it.

**Edit it** by running `uv run changemap` on Windows and opening `powerbi/pbip/CSA Change Map.pbip` in Power BI Desktop.

## How It Works

<div align="center">
<pre>
┌─────────────────────────────────────────────────────────┐
│           2024 Public Service Employee Survey           │
│      Open data, about 3,600 teams in 67 departments     │
└────────────────────────────┬────────────────────────────┘
                             │ uv run changemap
┌────────────────────────────▼────────────────────────────┐
│                     Python pipeline                     │
│  Polars and DuckDB clean it, the models score each team │
└────────────────────────────┬────────────────────────────┘
                             │ writes
┌────────────────────────────▼────────────────────────────┐
│                     Power BI project                    │
│  6 pages and 64 DAX measures, with self-updating titles │
└────────────────────────────┬────────────────────────────┘
                             │ upload the .pbix
┌────────────────────────────▼────────────────────────────┐
│                 Power BI in the browser                 │
│     Pick a team or a branch, and the titles update      │
└─────────────────────────────────────────────────────────┘
</pre>
</div>

| Model | What it does | Result on departments it never saw |
| --- | --- | --- |
| **Radar** | Ridge regression on 84 questions predicts each team's engagement | Explains 84% of the differences between teams |
| **Normal range** | Split-conformal intervals show how far a team can sit from its prediction by chance | Held 90% of the time overall, 74% for teams of 150 or more |
| **Compass** | An Explainable Boosting Machine on 16 questions finds the theme that would help most | Explains 74%, and agrees with ridge on 11 of 15 teams |
| **Mission cushion** | A mixed-effects model compares each department with what its conditions predict | CSA +4.6 points, first of 67 |

CSA was never used for training. 13 models and a blend were compared in [`lab/model_lab.ipynb`](lab/model_lab.ipynb),
and the simple ones tied for best.

## Architecture

```text
CSA/
├─ changemap/
│  ├─ __main__.py       The changemap command and its subcommands
│  ├─ config.py         The survey year, download links, themes and colours
│  ├─ data.py           Downloads the survey and caches the team results
│  ├─ models.py         Radar, Compass and the department model
│  ├─ tables.py         The tables the report reads
│  ├─ pipeline.py       Runs every step and writes the Excel file
│  └─ powerbi/          Pages, DAX measures, live titles and the theme
├─ tests/               17 checks on values, accuracy, wording, layout, unused fields and safe refreshes
├─ lab/                 The 13-model comparison notebook
├─ data/                The cached survey extract and the model results
├─ powerbi/             The finished report, a PDF of every page and the screenshot above
├─ pyproject.toml       The packages and the changemap command, locked in uv.lock
└─ .github/workflows/   The tests on Windows, Mac and Linux for every push
```

## Tech Stack

| Part | Built with | What it does |
| --- | --- | --- |
| **Data** | Python, Polars, DuckDB | Downloads the open survey and turns it into one row per team, about 3,600 teams |
| **Models** | scikit-learn, InterpretML, statsmodels | Predicts each team's engagement, finds what would help it most, and compares departments |
| **Report** | Power BI | 6 pages and 64 DAX measures with titles that update themselves, all generated from Python |

## Responsible Use

- **No personal information.** Team-level percentages only, equity groups are left out on purpose, and the survey hides
  groups under 10 people.
- **For starting conversations.** The links are strong but not proven causes, and the report is never for ranking
  managers or individuals.

## License

Code under the [MIT License](LICENSE). Survey data from the 2024 Public Service Employee Survey, Treasury Board of Canada
Secretariat, under the [Open Government Licence (Canada)](https://open.canada.ca/en/open-government-licence-canada).

*Independent student project, not affiliated with or endorsed by the Canadian Space Agency or the Government of Canada.*
