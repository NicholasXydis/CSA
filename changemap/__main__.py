import argparse
import subprocess
import sys

from .config import ROOT
from .pipeline import run

COMMANDS = {
    "build": "rebuild the data, models and Power BI project from the saved survey data (default)",
    "test": "run the code checks and tests",
    "refresh": "download the survey again, then build",
    "pdf": "build the print version, ready to export as PDF from Power BI Desktop",
    "lab": "rerun the model comparison notebook",
}


def _module(*args: str) -> None:
    code = subprocess.run([sys.executable, "-m", *args], cwd=ROOT, check=False).returncode
    if code:
        sys.exit(code)


def main() -> None:
    parser = argparse.ArgumentParser(prog="changemap", description="CSA Change Map",
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="commands:\n" + "\n".join(f"  {name:9s}{text}" for name, text in COMMANDS.items()))
    parser.add_argument("command", nargs="?", default="build", choices=COMMANDS, metavar="command")
    command = parser.parse_args().command
    if command == "test":
        _module("ruff", "check", ".")
        _module("pytest", "-q")
    elif command == "lab":
        _module("jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "lab/model_lab.ipynb")
    else:
        run(refresh=command == "refresh", print_ready=command == "pdf")


if __name__ == "__main__":
    main()
