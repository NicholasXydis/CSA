from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CACHE = ROOT / "data" / "cache"
OUT = ROOT / "out"
POWERBI = ROOT / "powerbi"
MODEL_COMPARISON = ROOT / "data" / "model_comparison.csv"
DATA_FILE = OUT / "change_map.xlsx"

DATASET_PAGE = "https://open.canada.ca/data/en/dataset/7f625e97-9d02-4c12-a756-1ddebb50e69f"
BASE_URL = "https://www.canada.ca/content/dam/tbs-sct/documents/datasets/ses-2025/"
SUBSET_UNITS = "subset-7-sous-ensemble-7.csv"
SUBSET_ORGS = "subset-1-sous-ensemble-1.csv"
MAIN_FULL = "main-principal.csv"
MAIN_CSA = "main-principal_CSA-only.csv"
DOWNLOADS = {SUBSET_UNITS: SUBSET_UNITS, SUBSET_ORGS: SUBSET_ORGS, MAIN_CSA: MAIN_FULL}
USER_AGENT = "csa-change-map/1.0 (independent student project)"
NO_LEVER = "No clear lever"
LEVER_MIN = 0.5

YEAR = 2024
PREVIOUS_YEAR = 2022

SOURCE_NOTE = (f"{YEAR} Public Service Employee Survey, Treasury Board of Canada Secretariat. "
               "Open Government Licence (Canada). Independent student project, not affiliated with or "
               "endorsed by the Canadian Space Agency or the Government of Canada.")

CSA = "33"
PS = "00"
ENGAGEMENT = ["Q08", "Q12", "Q13", "Q17", "Q54", "Q55", "Q56"]
PROBLEM_PREFIXES = ("Q19", "Q73")

THEMES = [
    ("Recognition", ["Q09"]),
    ("Involvement", ["Q14", "Q15"]),
    ("Leadership", ["Q34", "Q35"]),
    ("Communication", ["Q36", "Q38"]),
    ("Change handling", ["Q39"]),
    ("Stable priorities", ["Q19a"]),
    ("Manageable workload", ["Q18", "Q19c", "Q19d"]),
    ("Simple processes", ["Q19b", "Q19f"]),
    ("Staff retention", ["Q19e"]),
    ("Technology", ["Q19g"]),
]
DRIVERS = [q for _, questions in THEMES for q in questions]
TREND_MEASURES = {"Q39": "Change managed well", "Q19b": "Approval stages"}

GROUPS = [
    ("2158", "Executives"),
    ("1001", "Supervisors"),
    ("1002", "Non-supervisors"),
    ("1900", "Under 3 years"),
    ("1901", "3 to 10 years"),
    ("1902", "11 to 20 years"),
    ("1903", "Over 20 years"),
    ("1007", "On-site"),
    ("1009", "Hybrid"),
    ("1008", "Full telework"),
]

SHORT_NAMES = {
    "200-0": "Executive Offices and Audit",
    "203-0": "IM and IT",
    "204-0": "Service Management",
    "208-300": "Astronauts and Space Medicine",
    "208-301": "Exploration DG Office",
    "208-303": "Exploration Operations",
    "209-304": "Science and Technology DG Office",
    "210-308": "Utilization DG Office",
}

PALETTE = ["#00857F", "#C9D8D7", "#B9584E", "#ADD5D2", "#EDBFB6", "#566667", "#0B6B66", "#A63D32"]
GOOD, CRITICAL, NEUTRAL = "#0B6B66", "#A63D32", "#C9D8D7"
DIVERGING = [(-15, "#B9584E"), (-6, "#EDBFB6"), (5, "#C9D8D7"), (14, "#ADD5D2"), (None, "#00857F")]
INK, MUTED, RULE, CANVAS = "#1D2B2B", "#566667", "#E1ECEC", "#EAF4F4"
ACCENT, QUIET = PALETTE[0], NEUTRAL
