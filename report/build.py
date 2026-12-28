"""Compile the report with the existing Tectonic toolchain, without running PedagoAI."""
from pathlib import Path
import os
import shutil
import subprocess

root = Path(__file__).resolve().parent
workspace = root.parent
binary = workspace / "tmp/tectonic/tectonic.exe"
if not binary.is_file():
    found = shutil.which("tectonic")
    if not found:
        raise SystemExit("Tectonic is required, or build with XeLaTeX and BibTeX as documented.")
    binary = Path(found)
environment = dict(os.environ)
environment["TECTONIC_CACHE_DIR"] = str(workspace / "tmp/tectonic-cache")
raise SystemExit(subprocess.run(
    [str(binary), "--only-cached", "--keep-logs", "--keep-intermediates", "pedagoai_report.tex"],
    cwd=root, env=environment,
).returncode)
