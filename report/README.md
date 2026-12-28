# PedagoAI academic AI engineering report

The report is in English and describes the inspected local Ollama implementation.

Build from the repository root:

```powershell
.venv/Scripts/python.exe report/build.py
```

The existing Tectonic executable and cache under `tmp/` are reused; no new application dependencies are installed. For another TeX installation, compile `pedagoai_report.tex` from this directory with XeLaTeX, BibTeX, XeLaTeX twice. TikZ, PGFPlots, fontspec and the TeX Gyre fonts are required.

- `pedagoai_report.tex`: main document.
- `style.tex`: palette, fonts, diagram styles and layout.
- `chapters/`: organized English technical content.
- `diagrams/`: editable vector figure sources; no runtime renderer needed.
- `references.bib`: scientific and official references.
- `results.tex`: table derived from preserved measurement data.
- `experiment/`: original recorded evidence, retained unchanged.
- `redesign_sources.py`: report-only source generator. Run explicitly only to reset sources to its template. Normal builds preserve manual edits.
- `verification.json`: document QA and evidence checks from the redesign.

The report does not claim a new experiment, retrieval benchmark or educational outcome. The recorded run used the mutable model tag `qwen-security:latest`; no exact model size or quantization is inferred.
