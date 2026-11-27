import time

import polars as pl
import xlsxwriter

from . import data, models, tables
from .config import DATA_FILE, MODEL_COMPARISON, SOURCE_NOTE
from .powerbi import write_project


def build(refresh: bool = False) -> dict:
    survey = data.load(refresh)
    teams = survey["teams"]
    radar, radar_info = models.radar(teams, survey["radar_questions"])
    levers, scores, whatif, importance, compass_info = models.compass(teams)
    effect = models.department_effect(teams)
    output = tables.build(survey, radar, radar_info, levers, scores, whatif, importance, compass_info, effect,
                          pl.read_csv(MODEL_COMPARISON))
    return {"survey": survey, "tables": output, "radar": radar_info, "compass": compass_info, "effect": effect}


def write_excel(output: dict) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with xlsxwriter.Workbook(DATA_FILE) as workbook:
        for i, (name, df) in enumerate(output.items(), start=1):
            df.with_columns(pl.col(pl.Float64).fill_nan(None)).write_excel(
                workbook, worksheet=f"{i:02d} {name.lower()}", table_name=tables.excel_name(name),
                table_style="Table Style Light 1", autofit=True)
        workbook.add_worksheet("Source").write(0, 0, SOURCE_NOTE)


def run(refresh: bool = False, print_ready: bool = False) -> None:
    start = time.time()
    result = build(refresh)
    survey, radar, compass, effect = result["survey"], result["radar"], result["compass"], result["effect"]
    print(f"data     {survey['teams'].height:,} teams in {survey['teams']['l1'].n_unique()} departments, "
          f"{len(survey['radar_questions'])} Radar questions")
    print(f"radar    R2 {radar['r2']:.2f} (50+ people {radar['r2_n50']:.2f}), AUC {radar['auc_bottom_quarter']:.2f}, "
          f"ranges cover {radar['coverage']:.0%}")
    print(f"compass  R2 EBM {compass['ebm']['r2']:.2f}, ridge {compass['ridge']['r2']:.2f}")
    print(f"csa      department effect {effect['effect']:+.1f} ({effect['low']:+.1f} to {effect['high']:+.1f}), "
          f"rank {effect['rank']} of {effect['departments']}")
    write_excel(result["tables"])
    print(f"excel    {DATA_FILE}")
    print(f"report   {write_project(result['tables'], print_ready=print_ready)}")
    print(f"done in {time.time() - start:.0f}s")
