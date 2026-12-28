# PedagoAI

For step-by-step startup, tests, verification and report-build commands, see [RUN_COMMANDS.md](RUN_COMMANDS.md).

A local Grade 1 lesson-generation dashboard for Tunisian mathematics, science and Arabic. The frontend uses HTML, CSS and vanilla JavaScript. Knowledge retrieval and validation are deterministic; four generative stages call an actual Ollama model. Diagrams require the actual Mermaid MCP renderer. There are no template lessons, cloud-provider SDKs or silent generation fallbacks.

## Run

Start Ollama with the configured model available, then start the application from the repository root:

```powershell
.venv\Scripts\python.exe -m frontend.server
```

Open http://127.0.0.1:8000. The application serves both the dashboard and API; no frontend build is needed.

Mermaid uses `node integrations/mermaid/launch.cjs`, tool `render`. The launcher reuses the installed CLI and browser and never invokes a runtime package download. On this Windows machine it uses Edge over a pipe with GPU disabled. Its browser sandbox is disabled for the local diagram-rendering process; do not expose the service to untrusted remote users.

## What the MVP does

The graph runs knowledge retrieval, pedagogical planning, course content, independent visual/assessment branches, deterministic validation and teacher review. Typed state and Pydantic/JSON Schema contracts connect the stages. Actual callbacks drive SSE status/timing; model usage and MCP calls are recorded. An explicit error is shown when a model, corpus/index or required diagram fails. A retry preserves valid outputs and regenerates the affected branch.

The form supports Grade 1, the three registered subjects, Arabic/French output, duration, class profile, resources and preferences. Requested learning objectives are teacher preferences passed in `instructions`, not newly invented official curriculum. The downloaded lesson is a draft requiring teacher approval.

Source corpus: `knowledge_base/`; source registry: `agents.toon`; runtime defaults: `config/mvp.toon`; retrieval configuration: `config/knowledge_agent.toon` and `config/vector_index.toon`. Existing source documents and local indexes are preserved. Illustrative example chunks are excluded from the generation retrieval context. To synchronize a changed corpus, inspect the ingestion CLI help before running:

```powershell
.venv\Scripts\python.exe -m backend.rag.ingestion --help
```

## Verify and inspect

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -q
# Requires the real server, model and renderer; this performs actual generation:
.venv\Scripts\python.exe -m tools.verify_mvp --output output/verification/local
```

The original experiment's request, observed SSE transitions, final output, metrics and downloaded PNG are preserved in `report/experiment/` and included with the academic report. Write new verification runs to an ignored directory to preserve that evidence:

```powershell
.venv\Scripts\python.exe -m tools.verify_mvp --output output/verification/local
```

Backend audit records in `output/execution.jsonl`, snapshots in `output/web-runs/`, new verification runs, `.env` and model/index caches are ignored by Git.

The report source and compiled PDF are `report/pedagoai_report.tex` and `report/pedagoai_report.pdf`. Report compilation needs a separate TeX installation; the local portable compiler under ignored `tmp/` is not shipped. See [report/README.md](report/README.md) for build options.

## Limits

This is a local testing MVP: no authentication, production-grade durable checkpoints, classroom evaluation or automatic approval. Source provenance is checked locally, not independently audited. Conservative topic matching can reject paraphrases. Schema validity does not establish pedagogical correctness. Teacher review is required. Measured integration results are reported separately from unperformed educational or retrieval-quality evaluations.

## License

A software license has not been selected. Publication on GitHub does not grant a general license to reuse or redistribute this project. Third-party curriculum documents, dependencies and model weights retain their respective licenses and terms.

## Upload to GitHub

Create an empty GitHub repository, then run the following from the project root, replacing the example URL with your repository URL:

```powershell
git add .
git diff --cached --stat
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/PedagoAI.git
git push -u origin main
```

Review the staged files before committing. Git may request your author name/email if they have not been configured. Choose the repository visibility and review redistribution terms for the included source documents before publishing publicly.
