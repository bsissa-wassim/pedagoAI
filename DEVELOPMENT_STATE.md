# PedagoAI Development State

Updated 2026-12-27. No AGENTS.md or Git repository was found in this workspace.

## Current MVP
- HTML/CSS/vanilla JavaScript dashboard, Starlette HTTP/SSE adapter and existing typed LangGraph workflow are connected.
- Knowledge Agent uses actual local E5/Chroma/BM25 retrieval, metadata/provenance filters and bounded SQLite graph retrieval. It makes no LLM calls. Pedagogical example chunks are excluded from generation retrieval; source files are preserved.
- Pedagogy, Content, Visual planning and Assessment use actual Ollama generation with dedicated prompts and validated structured outputs. Validation is deterministic. No template lesson or successful mock-response fallback remains.
- Local GPU runtime: installed `qwen-security:latest`, WSL `Ubuntu-24.04`, Ollama bridge. Per-agent model tags and GPU/context/time limits are environment-configured. No model weights or Python application dependencies were installed during cleanup.
- OpenRouter client, environment settings and stored key were removed at the user's explicit request. No cloud generation backend remains.
- Mermaid MCP uses the installed `@lioneltay/mermaid-mcp` stdio server through `integrations/mermaid/launch.cjs`, tool `render`. PNG assets contain actual renderer provenance and hashes. Missing or invalid rendering fails explicitly; no image placeholder is substituted.
- Conditional revision, bounded retries, parallel visual/assessment branches, error reducers, teacher review and local result snapshots are retained. Snapshots are not production-grade graph checkpoints.

## Cleanup
- Removed unused root agent wrappers, MCP server stubs, duplicate output schemas, template generators, old CLI entry points, unused image/CLIP/upload features and obsolete generated experiments.
- Preserved working agents, local tools, source corpus, indexes, models and installed Mermaid integration.
- Simplified configuration registries; updated requirements.txt to the installed direct dependencies, .env.example and README installation/execution instructions. Secrets remain excluded from source control.

## Real verification
- Executed one new HTTP/SSE lesson run on 2026-12-26: `web_6acd2e0ba9c04afe84d8b1612b318b52`, Arabic Grade 1 mathematics, addition without carrying, 35 minutes, required Mermaid visual.
- All six agents Completed on first attempt; validation `ready_for_review`, no reported validation issues; teacher approval pending.
- Wall time 209.75 s. Four real Ollama calls: 8,266 input + 5,775 output tokens; each reported 5,484,597,739 GPU-resident bytes. Local API charge zero; hardware/energy costs unmeasured.
- Four knowledge tool calls plus one visual tool call; one observed MCP render completed in 6.312 s. Downloaded PNG signature and SHA-256 matched actual asset metadata.
- Evidence: `report/experiment/request.json`, `events.jsonl`, `result.json`, `summary.json` and downloaded PNG. Reproduction: `.venv/Scripts/python.exe -m tools.verify_mvp` while the actual services run; this performs fresh generation.
- Latest essential tests: 7 passed in 9.295 s on 2026-12-27, including real supported/unsupported topic retrieval checks.
- Browser/native automation hosts were unavailable. Actual HTTP, SSE and PNG delivery were verified; visual dashboard verification remains manual.

## Report and limits
- `report/pedagoai_report.tex` and `report/results.tex` were rewritten in French with a technical focus: NLP, semantic chunking, E5 embeddings, BM25/RRF hybrid RAG, bounded SQLite GraphRAG, six agent contracts, local Ollama, typed state, the complete LangGraph workflow and actual MCP rendering. Architecture and compiled-workflow figures were rendered through real Mermaid MCP. Measured single-case results remain unchanged.
- The revised report explicitly distinguishes the graph's human-review/export nodes from the current dashboard, which exposes draft consultation and targeted retry but no complete HTTP approval/resume flow. No fresh LLM calls were needed to revise the report.
- PDF compiled successfully with portable Tectonic under ignored `tmp/tectonic/`; this is report tooling, not an application dependency. Final PDF: `report/pedagoai_report.pdf`.
- No classroom study, teacher rating, retrieval relevance benchmark, baseline comparison or timing distribution has been performed. Schema validity and GPU residency do not establish educational quality. Teacher review remains required.
- Exact next step: manually review the saved lesson in the dashboard, including Arabic content and diagram, then collect documented teacher feedback. An authenticated multi-user deployment and durable production persistence are future work.
