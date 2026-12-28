# PedagoAI

PedagoAI is a local lesson-generation MVP for Tunisian Grade 1 mathematics, science and Arabic. Teachers describe a lesson, the application retrieves curriculum and pedagogical references, and a six-agent workflow produces a structured draft with activities, assessment and optional diagrams. Output is available in Arabic or French and requires teacher review.

[RUN_COMMANDS.md](RUN_COMMANDS.md) is the command reference for startup, tests, verification and index rebuilding. Run application commands from the repository root.

## Features

- Teacher form for subject, grade, topic, duration, language, class profile, available resources, instructions and visual preferences.
- Curriculum retrieval with source provenance and checks for supported topics and grade scope.
- Structured pedagogical planning, lesson content, assessment and visual planning through a locally installed Ollama model.
- Real Mermaid diagrams rendered through MCP, with asset provenance and hashes.
- Live agent status, timing, model usage and tool-call information through server-sent events (SSE).
- Deterministic validation, bounded revisions and targeted retries that preserve usable outputs.
- Downloadable lesson drafts and locally saved run snapshots.

Only Grade 1 and the three registered subjects are supported. Teacher-provided learning objectives are preferences passed through `instructions`; they do not become official curriculum objectives.

## Architecture and workflow

The frontend uses HTML, CSS and vanilla JavaScript. A Starlette server serves the dashboard, HTTP API and SSE updates. LangGraph coordinates the agents through typed state, with Pydantic models and JSON Schema contracts at the generation boundaries.

```text
Teacher request
  -> Request validation
  -> Knowledge retrieval
  -> Pedagogical planning
  -> Lesson content
  -> Visual planning/rendering + Assessment
  -> Deterministic validation
  -> Bounded revision when needed
  -> Draft prepared for teacher review
```

| Agent | Responsibility | Execution |
| --- | --- | --- |
| Knowledge | Retrieve curriculum objectives and applicable pedagogical references | Local retrieval and provenance checks |
| Pedagogy | Build the structured teaching plan | Ollama generation |
| Content | Produce lesson explanations and activities | Ollama generation |
| Visual | Plan diagrams and request their rendering | Ollama and Mermaid MCP |
| Assessment | Produce assessment tasks and answers | Ollama generation |
| Validation | Check contracts, consistency and source traceability | Deterministic checks |

Visual and assessment branches are independent in the graph. Their model calls share a GPU lock to avoid competing model allocations. Missing models, unavailable indexes, invalid outputs and required diagram failures produce explicit errors. There are no template lessons or silent generation fallbacks.

The graph includes teacher-decision and export nodes. The dashboard currently supports draft consultation and targeted retry; it does not provide a complete HTTP approval/resume flow. A downloaded draft is not an approved classroom lesson.

## Knowledge retrieval

The source corpus is under `knowledge_base/`:

- `tunisia/primary/grade_1/`: structured Arabic, mathematics and science curriculum files in JSON and TOON.
- `tunisia/primary/official_programs/`: source curriculum PDFs.
- `pedagogy/`: Bloom taxonomy, competency-based teaching, active learning, differentiation and formative assessment references.

The ingestion pipeline prepares semantic chunks and enriches their metadata. Local `intfloat/multilingual-e5-small` embeddings use a pinned revision, 384 dimensions, normalized pooling and bounded token windows. Chroma stores curriculum and pedagogy collections. Retrieval combines semantic candidates with BM25 through reciprocal rank fusion, then applies scope, applicability and provenance checks. A bounded SQLite knowledge graph supplies related context.

Illustrative pedagogical example chunks are excluded from the generation context. Conservative topic matching can reject paraphrases. A schema-valid result does not establish curriculum or pedagogical correctness.

Model weights and generated Chroma/SQLite indexes are local artifacts excluded from Git. Rebuild indexes after corpus changes using the commands in [RUN_COMMANDS.md](RUN_COMMANDS.md).

## Runtime and configuration

The tested environment uses Python 3.10, Node.js 20+, Ollama and an installed Chromium-based browser. Python dependencies are pinned in `requirements.txt`; Mermaid dependencies are locked under `integrations/mermaid/`. The frontend needs no separate build.

The original development setup runs Ollama through WSL Ubuntu-24.04. Native Ollama is supported through loopback HTTP. A model matching the configured tag must already be installed; the application never pulls an Ollama model automatically. GPU residency is required by default and can be disabled explicitly for a CPU deployment.

| File | Purpose |
| --- | --- |
| `.env.example` | Safe example of runtime environment variables |
| `.env` | Local runtime configuration, excluded from Git |
| `agents.toon` | Agent registry |
| `config/mvp.toon` | Workflow defaults, storage and generation budgets |
| `config/knowledge_agent.toon` | Retrieval limits, aliases and ranking settings |
| `config/vector_index.toon` | Embedding model revision, paths and collections |
| `config/pedagogy_applicability.toon` | Pedagogical applicability rules |

Key environment variables include `LOCAL_LLM_MODEL`, per-agent model overrides, `LOCAL_LLM_TRANSPORT`, `LOCAL_LLM_WSL_DISTRO`, `LOCAL_LLM_BASE_URL`, `LOCAL_LLM_CONTEXT`, `LOCAL_LLM_REQUIRE_GPU` and `LOCAL_LLM_TIMEOUT_SECONDS`. Revision limits use `PEDAGOAI_MAX_REVISIONS`; the local server uses `PEDAGOAI_HOST` and `PEDAGOAI_PORT`.

Mermaid runs through `node integrations/mermaid/launch.cjs`, tool `render`. The launcher reuses the installed CLI and browser without runtime package downloads. It detects standard Chrome/Edge paths on Windows; a custom browser can be selected with `PUPPETEER_EXECUTABLE_PATH`. The bundled browser configuration disables the browser sandbox for the local renderer. The application is intended for trusted local use.

## Repository structure

```text
backend/                Agent implementations, generation services and RAG
config/                 Runtime, retrieval and applicability configuration
frontend/               Starlette server and browser dashboard
integrations/mermaid/   Mermaid MCP launcher and locked Node dependencies
knowledge_base/         Source curriculum and pedagogical references
mcp_clients/            MCP transport integration
orchestration/          LangGraph workflow, routing and shared nodes
schemas/                Typed state and request/output contracts
tests/                  Contract and knowledge-scope regression tests
tools/                  Knowledge/visual tools and verification utilities
```

## Dashboard and API

The dashboard is served at `http://127.0.0.1:8000` by default. The same process serves the API and static files.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/config` | Read application configuration exposed to the form |
| POST | `/api/runs` | Submit a lesson request |
| GET | `/api/runs/{run_id}` | Read run status and results |
| GET | `/api/runs/{run_id}/events` | Receive SSE status updates |
| POST | `/api/runs/{run_id}/retry` | Retry an affected workflow branch |
| GET | `/api/assets/{asset_id}` | Download a generated asset |

The canonical request fields are `subject`, `grade`, `topic`, `duration_minutes` and `language`. Optional fields are `class_profile`, `resources`, `instructions` and `visual_preferences`. `subject` accepts `mathematics`, `science` or `arabic`; `grade` must be integer `1`; `language` accepts `ar` or `fr`. Extra fields and unsupported values are rejected.

## Tests and verification

The test suite covers frontend delivery, rejected requests, output-schema constraints, missing assets and supported/unsupported curriculum topics. Full retrieval tests need the local embedding model, corpus and indexes. Actual lesson verification additionally requires the running application, Ollama and Mermaid. Execution commands are in [RUN_COMMANDS.md](RUN_COMMANDS.md).

Write verification runs under ignored `output/verification/`. Runtime audit records are stored in `output/execution.jsonl`, generated assets under `data/assets/`, and run snapshots in `output/web-runs/`.

## Local files and Git

The ignore rules exclude `.env`, credentials, virtual environments, Node dependencies, model weights, generated indexes, uploads, runtime logs, new execution traces and temporary tooling. Source curriculum documents are included deliberately. Review staged files before publishing; GitHub commands are in [RUN_COMMANDS.md](RUN_COMMANDS.md).

## Limitations

This is a local testing MVP without authentication, production-grade durable checkpoints or multi-user deployment support. In-memory graph checkpoints and saved run snapshots do not provide durable production workflow persistence. Source provenance is checked locally, not independently audited. No classroom study, teacher-rating study, baseline comparison or educational-outcome evaluation has been performed. Teacher review is required before using generated material.

## License

A software license has not been selected. Publication on GitHub does not grant a general license to reuse or redistribute the project. Third-party curriculum documents, dependencies and model weights retain their respective licenses and terms.
