"""Rebuild only report sources. No application imports or runtime calls."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
for folder in ("chapters", "diagrams"):
    (ROOT / folder).mkdir(exist_ok=True)

def write(name, text):
    (ROOT / name).write_text(text.strip() + "\n", encoding="utf-8")

write("style.tex", r"""
\usepackage[margin=23mm,headheight=15pt,headsep=9mm,footskip=12mm]{geometry}
\usepackage{fontspec}
\setmainfont{texgyrepagella}[Extension=.otf,UprightFont=*-regular,BoldFont=*-bold,ItalicFont=*-italic,BoldItalicFont=*-bolditalic]
\setsansfont{texgyreheros}[Extension=.otf,UprightFont=*-regular,BoldFont=*-bold,ItalicFont=*-italic,BoldItalicFont=*-bolditalic]
\setmonofont{lmmono10-regular.otf}[Scale=.85]
\usepackage{amsmath,amssymb,graphicx,booktabs,array,tabularx,longtable}
\usepackage[table]{xcolor}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,calc,fit,backgrounds}
\usepackage{pgfplots}
\pgfplotsset{compat=1.17}
\usepackage{listings,caption,float,fancyhdr,titlesec,enumitem,microtype}
\usepackage{hyperref}
\definecolor{navy}{HTML}{17304E}
\definecolor{teal}{HTML}{087F8C}
\definecolor{ink}{HTML}{263746}
\definecolor{muted}{HTML}{526575}
\definecolor{pale}{HTML}{EDF5F6}
\definecolor{line}{HTML}{CCD9E1}
\definecolor{paper}{HTML}{F4F6F8}
\hypersetup{colorlinks=true,linkcolor=navy,citecolor=teal,urlcolor=teal,
  pdftitle={PedagoAI: AI Methods and Engineering Architecture},pdfauthor={PedagoAI Project}}
\urlstyle{same}
\color{ink}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\sffamily\small\bfseries\color{navy}PedagoAI}
\fancyhead[R]{\sffamily\footnotesize\color{muted}AI METHODS / ENGINEERING ARCHITECTURE}
\fancyfoot[L]{\sffamily\scriptsize Source-based technical report | 27 December 2026}
\fancyfoot[R]{\sffamily\small\thepage}
\renewcommand{\headrulewidth}{.4pt}
\titleformat{\section}{\sffamily\Large\bfseries\color{navy}}{\thesection}{.65em}{}
\titleformat{\subsection}{\sffamily\large\bfseries\color{teal}}{\thesubsection}{.6em}{}
\titleformat{\subsubsection}{\sffamily\normalsize\bfseries\color{navy}}{\thesubsubsection}{.6em}{}
\titlespacing*{\section}{0pt}{0pt}{12pt}
\titlespacing*{\subsection}{0pt}{12pt}{6pt}
\setlength{\parindent}{0pt}\setlength{\parskip}{6pt}
\setlength{\emergencystretch}{2em}
\setlist{nosep,leftmargin=1.4em}
\renewcommand{\arraystretch}{1.25}
\newcolumntype{Y}{>{\raggedright\arraybackslash}X}
\captionsetup{font=small,labelfont={bf,sf,color=navy},labelsep=period,skip=8pt}
\lstset{language=Python,basicstyle=\ttfamily\footnotesize,
  keywordstyle=\color{navy},stringstyle=\color{teal},
  commentstyle=\color{muted}\itshape,backgroundcolor=\color{paper},
  frame=single,rulecolor=\color{line},breaklines=true,columns=fullflexible,
  keepspaces=true,showstringspaces=false,aboveskip=8pt,belowskip=8pt}
\tikzset{
  box/.style={draw=line,fill=paper,rounded corners=2pt,minimum height=11mm,
    text width=34mm,align=center,font=\sffamily\small,inner sep=5pt},
  ai/.style={box,draw=teal,fill=pale},
  dark/.style={box,draw=navy,fill=navy,text=white},
  store/.style={box,draw=teal,dashed},
  note/.style={font=\sffamily\scriptsize,text=muted,align=center},
  arr/.style={-{Latex[length=2mm]},thick,draw=navy},
  cond/.style={arr,dashed,draw=teal},
  lab/.style={font=\sffamily\scriptsize,fill=white,inner sep=2pt,align=center}
}
\newcommand{\src}[1]{\par{\scriptsize\sffamily\color{muted}Implementation: \path{#1}}\par}
\newcommand{\insight}[2]{\par\smallskip\noindent\colorbox{pale}{\parbox{\dimexpr\linewidth-16pt}{\vspace{5pt}\textsf{\textbf{#1}}\quad #2\vspace{5pt}}}\par\smallskip}
\newcommand{\fig}[4]{\begin{figure}[H]\centering\input{diagrams/#1.tex}\caption[\csname figtitle#1\endcsname]{#2}\label{#3}\end{figure}\noindent #4\par}
\newcommand{\page}{\clearpage}
\setcounter{tocdepth}{1}
\setcounter{secnumdepth}{2}
""")

short_titles = {
    "architecture": "Global system architecture",
    "workflow": "End-to-end lesson generation",
    "ingestion": "Document ingestion and index construction",
    "chunking": "Semantic chunking and parent context",
    "embedding": "Embedding and semantic retrieval pipeline",
    "retrieval": "Hybrid retrieval and evidence preparation",
    "knowledge_graph": "Knowledge graph schema and retrieval",
    "llm_sequence": "Ollama structured-output sequence",
    "prompt": "Prompt assembly and output constraints",
    "agent_knowledge": "Knowledge Agent internals",
    "agent_pedagogy": "Pedagogy Agent internals",
    "agent_content": "Content Agent internals",
    "agent_assessment": "Assessment Agent internals",
    "agent_visual": "Visual Agent internals",
    "agent_validation": "Validation Agent internals",
    "state": "Shared state and inter-agent communication",
    "langgraph": "LangGraph execution topology",
    "mcp_sequence": "Mermaid MCP communication sequence",
    "validation": "Validation, assembly and approval",
    "timing": "Measured agent elapsed durations",
}
with (ROOT / "style.tex").open("a", encoding="utf-8") as stream:
    for key, value in short_titles.items():
        stream.write(r"\expandafter\def\csname figtitle" + key + r"\endcsname{" + value + "}\n")

write("pedagoai_report.tex", r"""
\documentclass[11pt,a4paper]{article}
\input{style.tex}
\begin{document}
\hypersetup{pageanchor=false}
\begin{titlepage}
\color{navy}\sffamily
{\small ACADEMIC AI ENGINEERING PROJECT\par}
\vspace{20mm}
{\fontsize{46}{50}\selectfont\bfseries PedagoAI\par}
\vspace{7mm}
{\fontsize{25}{31}\selectfont AI Methods and\\Engineering Architecture\par}
\vspace{8mm}
{\large Evidence-grounded lesson generation\\with local language models and typed agent workflows\par}
\vspace{13mm}
\begin{figure}[H]\centering
\input{diagrams/cover.tex}
\caption[Evidence-to-draft design principle]{Evidence-to-draft design principle: retrieval, generation and review remain distinct responsibilities.}
\label{fig:cover}
\end{figure}
\par
\vfill
\begin{minipage}{.94\linewidth}
\color{ink}\rmfamily
This report reconstructs the implemented pipeline from source code and preserved execution artifacts. It studies hybrid retrieval, bounded graph enrichment, local Ollama generation, state-based orchestration and deterministic validation. The recorded experiment establishes integration for one scenario; educational effectiveness remains unevaluated.
\end{minipage}\par
\vspace{10mm}
\color{teal}\rule{\linewidth}{1pt}
\vspace{3mm}
{\small Source audit: 27 December 2026\hfill Local Ollama / Qwen}\par
\vspace{2mm}
{\small Tunisian primary education / Grade 1 / Arabic and French}
\end{titlepage}
\hypersetup{pageanchor=true}
\pagenumbering{roman}
\section*{Abstract and reading guide}
PedagoAI investigates how a local AI pipeline can turn curriculum evidence and pedagogical references into a traceable lesson draft. A deterministic Knowledge Agent combines BM25, multilingual E5 embeddings and reciprocal rank fusion, then enriches the evidence with a bounded SQLite graph neighborhood. Four specialist roles generate a plan, course material, visual specifications and assessment tasks through schema-constrained local Ollama calls. LangGraph coordinates the typed shared state, branch execution, error propagation and targeted revisions. A deterministic Validation Agent checks references, timing, arithmetic and persisted media before teacher review.

The implementation is an integration-oriented MVP. It neither trains a model nor implements a free-running ReAct loop. Its graph retrieval is a local, provenance-preserving form of graph-augmented RAG, rather than the community-summary architecture associated with some GraphRAG research. One preserved HTTP/SSE experiment completed in 209.75 seconds with four Ollama calls and one Mermaid MCP render. This observation establishes a working path through the services; it does not estimate retrieval accuracy, pedagogical quality or learning gains.

\insight{Evidence convention}{\textbf{Implemented} means present in inspected code; \textbf{observed} means supported by the preserved run; \textbf{proposed} means future work. Diagrams explain code paths and data structures unless explicitly labelled as measurements.}
\page\tableofcontents
\page
\listoffigures
\listoftables
\page
\pagenumbering{arabic}
\input{chapters/01_problem.tex}
\input{chapters/02_architecture.tex}
\input{chapters/03_knowledge.tex}
\input{chapters/04_retrieval.tex}
\input{chapters/05_graph.tex}
\input{chapters/06_generation.tex}
\input{chapters/07_agents.tex}
\input{chapters/08_orchestration.tex}
\input{chapters/09_mcp.tex}
\input{chapters/10_validation.tex}
\input{chapters/11_evaluation.tex}
\input{chapters/12_conclusion.tex}
\page
\appendix
\input{chapters/13_traceability.tex}
\page
\bibliographystyle{unsrt}
\bibliography{references}
\end{document}
""")

write("diagrams/cover.tex", r"""
\begin{tikzpicture}[node distance=9mm]
\node[box,text width=35mm] (a) {Curriculum evidence\\\footnotesize TOON + provenance};
\node[ai,right=of a,text width=35mm] (b) {Structured generation\\\footnotesize Local Ollama};
\node[dark,right=of b,text width=35mm] (c) {Reviewable lesson\\\footnotesize Deterministic checks};
\draw[arr] (a)--(b);\draw[arr] (b)--(c);
\end{tikzpicture}
""")

write("chapters/01_problem.tex", r"""
\section{Introduction, objectives and pedagogical foundations}
\subsection{Engineering problem}
Lesson preparation requires more than fluent prose: official objectives, age-appropriate activities, available materials, time allocation and assessment must agree. A language model can generate a plausible activity while misidentifying its curriculum basis. PedagoAI addresses this as an AI engineering problem: retrieve admissible evidence, constrain generation, preserve cross-stage identifiers and check the assembled artifact.

The implemented scope is Tunisian Grade 1 mathematics, science and Arabic, with Arabic or French output. The teacher supplies a topic, duration, class profile, resources, instructions and visual preferences. Teacher-entered objectives are preferences, not new official evidence. Output is a draft requiring review.

\subsection{Project objectives}
\begin{table}[H]\centering\small
\caption{Engineering objectives and their implemented mechanisms.}\label{tab:objectives}
\begin{tabularx}{\linewidth}{@{}p{35mm}YY@{}}\toprule
Objective & Mechanism & Observable boundary\\\midrule
Curriculum grounding & Scoped retrieval, source IDs, objective constraints & A source ID can be checked; factual entailment is not proved.\\
Pedagogical alignment & Plan phases, strategy selection, objective/phase links & Identifier and timing consistency are checked.\\
Traceable generation & Specialist outputs, typed state, usage logs & Local model and tool calls are recorded.\\
Controlled integration & Bounded revisions, explicit failures, asset checks & Missing evidence or required media can block completion.\\
Teacher accountability & Review interrupt and approval-gated export & Full browser approval/resume flow remains incomplete.\\\bottomrule
\end{tabularx}
\end{table}

\subsection{Pedagogical foundations in the corpus}
The corpus contains competency-based, revised Bloom taxonomy, active-learning, differentiation and formative-assessment resources. These are retrieved references for planning, not a learned student model. Bloom categories organize cognitive intentions~\cite{krathwohl}; formative assessment motivates observable checks and feedback~\cite{black}. Their presence does not establish that each generated lesson realizes these principles successfully.

The Pedagogy prompt asks for a measurable objective linked to an official chunk, one or two retrieved strategies, timed phases and differentiation. Assessment tasks reuse plan identifiers; observation-grid rows remain empty until actual teacher observations exist. The system therefore connects pedagogical intentions to explicit data contracts, while leaving qualitative judgment to the teacher.
\src{backend/services/prompts.py; schemas/request.py; backend/rag/chunking.py}
\insight{Contribution}{The project's current contribution is the integration of retrieval, structured generation, provenance and validation into an inspectable local workflow. No new learning algorithm or measured educational improvement is claimed.}
""")

write("diagrams/architecture.tex", r"""
\begin{tikzpicture}[node distance=10mm and 12mm]
\node[box] (ui) {Teacher interface\\\footnotesize Request / SSE status};
\node[dark,right=of ui] (api) {Starlette service\\\footnotesize Runs / retries / assets};
\node[ai,right=of api] (lg) {LangGraph workflow\\\footnotesize Six specialist agents};
\node[store,below=16mm of ui] (kb) {TOON corpus\\\footnotesize Sources + policy};
\node[box,below=16mm of api] (rag) {Knowledge service\\\footnotesize BM25 + E5 + RRF};
\node[ai,below=16mm of lg] (llm) {Local Ollama / Qwen\\\footnotesize JSON-schema outputs};
\node[store,below=of kb] (idx) {Chroma vectors\\\footnotesize Curriculum / pedagogy};
\node[store,below=of rag] (kg) {SQLite graph\\\footnotesize Typed edges + provenance};
\node[box,below=of llm] (mcp) {Mermaid MCP process\\\footnotesize Node + local browser};
\node[store,below=14mm of kg] (out) {Artifacts on disk\\\footnotesize Run JSON / checked media};
\draw[arr] (ui)--(api);\draw[arr] (api)--(lg);
\draw[arr] (lg.south west)--node[lab,sloped]{retrieval}(rag.north east);
\draw[arr] (lg)--node[lab]{generation}(llm);
\draw[arr] (kb)--node[lab]{offline indexing}(idx);
\draw[arr] (idx)--(rag);\draw[arr] (kg)--(rag);
\draw[arr] (kb)--(rag);\draw[arr] (lg.east)--++(.5,0)|-(mcp.east);
\draw[arr] (mcp)--(out);\draw[arr] (api.south east)--++(.2,-.3)--++(0,-5.5)-|(out.west);
\end{tikzpicture}
""")
write("diagrams/workflow.tex", r"""
\begin{tikzpicture}[node distance=10mm and 9mm]
\node[box,text width=26mm] (r) {Validate request};
\node[ai,right=of r,text width=26mm] (k) {Knowledge\\\footnotesize Evidence + graph};
\node[ai,right=of k,text width=26mm] (p) {Pedagogy\\\footnotesize Sourced plan};
\node[ai,right=of p,text width=26mm] (c) {Content\\\footnotesize Course + requests};
\node[ai,below=16mm of p,text width=26mm] (v) {Visual\\\footnotesize MCP rendering};
\node[ai,below=16mm of c,text width=26mm] (a) {Assessment\\\footnotesize Tasks + keys};
\node[box,below=16mm of k,text width=26mm] (j) {Join + validation};
\node[dark,below=16mm of r,text width=26mm] (t) {Draft for review};
\draw[arr] (r)--(k);\draw[arr] (k)--(p);\draw[arr] (p)--(c);
\draw[arr] (c)--(a);\draw[arr] (c.south)--++(0,-.6)-|(v.north);
\draw[arr] (v)--(j);\draw[arr] (a.south)--++(0,-.6)-|(j.south);\draw[arr] (j)--(t);
\draw[cond] (j.north)--node[lab]{revision}(k.south);
\end{tikzpicture}
""")
write("chapters/02_architecture.tex", r"""
\page\section{Global system architecture}
\fig{architecture}{Implemented deployment and data boundaries. Arrows indicate requests or data movement; stores are dashed.}{fig:architecture}{The AI core is independent of the browser: the HTTP layer starts and observes the workflow, while local retrieval, inference and rendering have separate responsibilities. Chroma and SQLite store different representations of the same documentary corpus.}
\subsection{Separation of responsibilities}
The frontend is an input and inspection surface. The backend validates requests, runs the synchronous workflow in a thread and emits actual status changes through server-sent events. The six agents exchange structured state rather than browser text. Run snapshots and generated assets are persisted on disk.

E5 encodes retrieval text on CPU. Qwen generates text through a local Ollama endpoint or the WSL bridge. The recorded model tag is \texttt{qwen-security:latest}; the tag alone does not establish parameter count, quantization or training provenance. No automatic download or model training is performed by the generation path.
\src{frontend/server.py; orchestration/graph.py; backend/services/local_llm.py}
\insight{Two different graphs}{The SQLite knowledge graph relates documentary entities. The LangGraph execution graph controls which computation runs next. A generated Mermaid concept diagram is a third artifact, intended for teaching rather than workflow control.}

\page\subsection{End-to-end lesson generation}
\fig{workflow}{Nominal lesson generation, showing the independent visual and assessment branches. The dashed return abstracts the bounded revision route.}{fig:workflow}{Knowledge determines whether sufficient admissible evidence exists. Pedagogy selects strategies; Content supplies teaching material. Rendering and assessment then consume the course independently. Their results are checked together before review. The complete routing conditions appear in Figure~\ref{fig:langgraph}.}
\begin{table}[H]\small\centering
\caption{Primary representations across the workflow.}\label{tab:representations}
\begin{tabularx}{\linewidth}{@{}p{34mm}YY@{}}\toprule
Boundary & Input & Output\\\midrule
Retrieval & Session request, scope, query & Documentary chunks, scores, provenance\\
Generation & Role prompt, compact evidence, schema & Typed plan/course/visual/task objects\\
Tool execution & Structured visual graph & Persisted media with digest and source data\\
Validation & All specialist outputs & Checks, issues, revision targets\\
Review & Assembled draft & Pending decision; approval-gated JSON export\\\bottomrule
\end{tabularx}
\end{table}
""")

write("diagrams/ingestion.tex", r"""
\begin{tikzpicture}[node distance=8mm and 10mm]
\node[box] (s) {Registered TOON files\\\footnotesize Curriculum / pedagogy};
\node[box,right=of s] (l) {Parse + validate\\\footnotesize Load errors isolated};
\node[ai,right=of l] (c) {Semantic chunking\\\footnotesize Structure-aware recursion};
\node[ai,below=of c] (m) {Metadata enrichment\\\footnotesize Extraction / rules / annotation};
\node[box,left=of m] (h) {Hashes + signatures\\\footnotesize Content / model / metadata};
\node[box,left=of h] (e) {E5 passage encoding\\\footnotesize Changed text only};
\node[store,below=of e] (v) {Chroma collections\\\footnotesize Verify writes + membership};
\node[store,below=of h] (g) {SQLite graph build\\\footnotesize Same prepared chunks};
\node[box,below=of m] (f) {Source snapshot\\\footnotesize Block stale retrieval};
\draw[arr] (s)--(l);\draw[arr] (l)--(c);\draw[arr] (c)--(m);\draw[arr] (m)--(h);\draw[arr] (h)--(e);\draw[arr] (e)--(v);
\draw[arr] (h)--(g);\draw[arr] (m)--(f);
\end{tikzpicture}
""")
write("diagrams/chunking.tex", r"""
\begin{tikzpicture}[node distance=10mm and 11mm]
\node[dark,text width=33mm] (d) {Document root\\\footnotesize Scope + source identity};
\node[box,below left=13mm and 6mm of d,text width=31mm] (u) {Curriculum unit};
\node[box,below right=13mm and 6mm of d,text width=31mm] (s) {Strategy / method};
\node[ai,below=of u,text width=31mm] (o) {Objective chunk\\\footnotesize Contents retained};
\node[ai,below=of s,text width=31mm] (m) {Pedagogy chunk\\\footnotesize Applicability fields};
\node[store,below right=12mm and 6mm of o,text width=33mm] (p) {Chunk envelope\\\footnotesize Data + parents + provenance};
\draw[arr] (d)--(u);\draw[arr] (d)--(s);\draw[arr] (u)--(o);\draw[arr] (s)--(m);\draw[arr] (o)--(p);\draw[arr] (m)--(p);
\end{tikzpicture}
""")
write("chapters/03_knowledge.tex", r"""
\page\section{Knowledge base construction and preprocessing}
\subsection{Corpus-to-index pipeline}
The active corpus consists of structured TOON files: official-program transcriptions and pedagogical reference material. A local Arabic curriculum PDF is a documentary source, not an online retrieval endpoint~\cite{curriculum}. The ingestion path reads TOON; no runtime OCR pipeline is implemented. The fidelity of the structured transcription still requires independent human audit.
\fig{ingestion}{Implemented preprocessing and index construction. The graph is built separately from the same prepared chunks, rather than inferred by the LLM.}{fig:ingestion}{Parsing, chunking and enrichment precede encoding. Index synchronization embeds changed content, updates metadata separately and verifies writes before deleting obsolete entries. Source snapshots and embedding signatures prevent silent use of incompatible indexes.}
\subsection{Consistency and provenance}
The ingestion writer lock blocks simultaneous synchronization. A source snapshot records paths, sizes and modification timestamps; content and metadata hashes track stored records. Retrieval also checks collection ownership, chunk identity, registered source paths, content hashes and embedding signatures. These checks establish consistency with local files; they do not certify the original curriculum's authenticity.

The graph stores its own source snapshot and returns a limitation when outdated. This explicit failure policy is preferable to inventing graph context, but graph and vector builds are separate operations and need coordinated maintenance.
\src{backend/rag/pipeline.py; backend/rag/ingestion.py; backend/rag/knowledge_graph.py}

\page\subsection{Document chunking and metadata enrichment}
\fig{chunking}{Structural chunking with preserved ancestry. This is a schema-level example of the implemented data model, not a corpus measurement.}{fig:chunking}{Recognized collections define semantic boundaries: units, objectives, concepts, strategies, methods and criteria. Objectives retain their associated contents. Child chunks carry parent context so a short objective is not encoded without its curricular surroundings.}
\textbf{Foundation and role.} Chunking defines the units retrieved and cited. Here the input is a parsed document tree; the output is deterministic \texttt{Chunk} records with typed payloads, ancestry and source references. This structure-aware choice preserves official objective boundaries and enables precise identifiers. It depends on recognized schemas and does not automatically segment arbitrary PDFs.

\textbf{Metadata enrichment.} Input chunks and the applicability policy produce fields for grades, subjects, resources, class profiles, phases, prerequisites and Bloom candidates. Each known field records its evidence and origin. Extracted values are labelled verified relative to the local source; rule-derived and annotated values are proposed. Missing information remains unknown rather than becoming a fabricated fact.

\begin{table}[H]\centering\small
\caption{Metadata semantics used during retrieval.}\label{tab:metadata}
\begin{tabularx}{\linewidth}{@{}p{28mm}YY@{}}\toprule
Origin & Meaning & Advantage / limitation\\\midrule
Extracted & Present in source or inherited scope & Traceable; correctness depends on source quality.\\
Rule-based & Derived using configured vocabulary/rules & Repeatable; policy may overgeneralize.\\
Annotated & Explicit local applicability annotation & Useful curation; remains a proposed interpretation.\\
Unknown & No supported field value & Honest uncertainty; limits automatic filtering.\\\bottomrule
\end{tabularx}
\end{table}
\src{backend/rag/chunking.py; backend/rag/metadata_enricher.py; config/pedagogy_applicability.toon}
""")

write("diagrams/embedding.tex", r"""
\begin{tikzpicture}[node distance=8mm and 10mm]
\node[box] (q) {Teacher query\\\footnotesize Prefix: query:};
\node[box,right=of q] (d) {Chunk + parent context\\\footnotesize Prefix: passage:};
\node[ai,below=of q] (qe) {Shared E5 encoder\\\footnotesize Token windows + pooling};
\node[ai,below=of d] (de) {Shared E5 encoder\\\footnotesize Token windows + pooling};
\node[box,below=of qe] (v) {Unit vector $e_q$\\\footnotesize 384 dimensions};
\node[store,below=of de] (ix) {Stored vectors $e_d$\\\footnotesize Chroma / cosine space};
\node[dark,below right=12mm and -2mm of v] (rank) {Scoped nearest passages\\\footnotesize Distance + IDs + metadata};
\draw[arr] (q)--(qe);\draw[arr] (d)--(de);\draw[arr] (qe)--(v);\draw[arr] (de)--(ix);\draw[arr] (v)--(rank);\draw[arr] (ix)--(rank);
\end{tikzpicture}
""")
write("diagrams/retrieval.tex", r"""
\begin{tikzpicture}[node distance=7mm and 10mm]
\node[dark] (q) {Query + scope};
\node[ai,below left=10mm and 10mm of q] (b) {BM25 lexical rank\\\footnotesize Scoped payload text};
\node[ai,below right=10mm and 10mm of q] (v) {E5 / Chroma rank\\\footnotesize Scoped cosine neighbors};
\node[box,below=30mm of q] (f) {Reciprocal rank fusion\\\footnotesize $k=60$};
\node[box,below left=10mm and 9mm of f] (a) {Evidence acceptance\\\footnotesize Anchor / applicability};
\node[ai,right=of a] (g) {Graph expansion\\\footnotesize Verified source seeds};
\node[store,right=of g] (c) {Budgeted context\\\footnotesize Whole evidence};
\draw[arr] (q)--(b);\draw[arr] (q)--(v);\draw[arr] (b)|-(f);\draw[arr] (v)|-(f);\draw[arr] (f)--(a);\draw[arr] (a)--(g);\draw[arr] (g)--(c);
\end{tikzpicture}
""")
write("chapters/04_retrieval.tex", r"""
\page\section{AI techniques: embeddings and hybrid RAG}
\subsection{Multilingual embedding representations}
E5 represents a text by a dense vector learned through multilingual retrieval training~\cite{e5,e5card}. PedagoAI uses the existing \texttt{intfloat/multilingual-e5-small} model on CPU with a pinned revision, 384 dimensions and explicit query/passage prefixes. The input is text plus the appropriate prefix; the output is a finite, L2-normalized vector. Chroma receives these vectors directly, with no implicit embedding function.
\fig{embedding}{Embedding and semantic retrieval paths. Passage vectors are prepared during indexing; the query vector is computed or reused at request time.}{fig:embedding}{A shared encoder places query and passage representations in compatible space. The model's role is retrieval representation, distinct from Qwen's generative role. Similarity ranks candidates but cannot establish official relevance by itself.}
For token states $h_i\in\mathbb R^{384}$ and attention mask $m_i\in\{0,1\}$, the implemented masked mean and normalization are
\begin{equation}\label{eq:embedding}
u_j=\frac{\sum_i m_i h_i}{\sum_i m_i},\qquad
v_j=\frac{u_j}{\|u_j\|_2},\qquad
e_x=\frac{\sum_j w_jv_j}{\|\sum_j w_jv_j\|_2}.
\end{equation}
Here $j$ indexes token windows, $w_j$ is the number of content tokens in window $j$, and $e_x$ is the final vector for text $x$. Windows fit the 512-token limit including prefix and special tokens, with 32 content tokens of overlap. Pooling window vectors permits longer chunks; it also compresses their internal structure and reweights overlapping content.
\begin{equation}\label{eq:cosine}
s(q,d)=\frac{e_q^\top e_d}{\|e_q\|_2\|e_d\|_2},\qquad
\delta(q,d)=1-s(q,d).
\end{equation}
$q$ denotes a query, $d$ a chunk, $s$ cosine similarity and $\delta$ the Chroma cosine distance. Unit vectors simplify the similarity to a dot product. Multilingual representations support Arabic/French matching, but task-specific retrieval quality has not been measured.
\src{backend/rag/embeddings.py; backend/rag/vector_store.py; config/vector_index.toon}

\page\subsection{RAG, lexical retrieval and rank fusion}
RAG conditions generation on retrieved external information~\cite{rag}. In PedagoAI, retrieval is deterministic and precedes generation; there is no joint retriever-generator training. Input queries and scope produce documentary records, scores and graph context; these become the LLM's supplied evidence.
\fig{retrieval}{Hybrid retrieval and evidence preparation. The acceptance stage includes different checks for official objectives and pedagogical candidates.}{fig:retrieval}{Lexical and semantic ranks are combined before evidence is selected. Official objectives require lexical support or a sufficiently close vector result, followed by a topic-anchor check. Pedagogical candidates are screened for scope and resources. Graph context supplements accepted source evidence.}
BM25 applies term rarity, saturation and length normalization~\cite{bm25}:
\begin{equation}\label{eq:bm25}
B(q,d)=\sum_{t\in T_q}\log\!\left(1+\frac{N-n_t+0.5}{n_t+0.5}\right)
\frac{f_{t,d}(k_1+1)}{f_{t,d}+k_1(1-b+b|d|/\bar\ell)}.
\end{equation}
$T_q$ is the set of normalized query terms, $N$ the scoped corpus size, $n_t$ the number of chunks containing $t$, $f_{t,d}$ its frequency, $|d|$ chunk length and $\bar\ell$ mean length. The code uses $k_1=1.2$ and $b=0.75$. Unicode normalization and configured bilingual topic aliases aid matching; they do not implement general translation or Arabic morphological analysis.
\begin{equation}\label{eq:rrf}
F(d)=\sum_{r:\,d\in r}\frac{1}{60+\operatorname{rank}_r(d)}.
\end{equation}
In reciprocal rank fusion~\cite{rrf}, $r$ is a lexical or vector ranking and ranks start at one. Fusion avoids comparing incompatible raw score scales. It is not a calibrated relevance probability. Pedagogical sorting uses $-F(d)-p(d)$ in ascending order, with $p=0.02$ for a matching class profile and another $0.01$ for a compatible suggested duration. These are hand-set preferences, not learned weights.
\src{backend/rag/lexical.py; backend/rag/retrieval.py; config/knowledge_agent.toon}
""")

write("diagrams/knowledge_graph.tex", r"""
\begin{tikzpicture}[node distance=12mm and 12mm]
\node[box,text width=28mm] (s) {Subject};
\node[box,right=of s,text width=28mm] (u) {Curriculum unit};
\node[ai,right=of u,text width=28mm] (o) {Learning objective};
\node[box,below=15mm of u,text width=28mm] (c) {Competency};
\node[box,below=15mm of o,text width=28mm] (p) {Concept / prerequisite};
\draw[arr] (s)--node[lab,above=5mm]{HAS\_UNIT}(u);
\draw[arr] (u)--node[lab,above=5mm]{HAS\_OBJECTIVE}(o);
\draw[arr] (o)--node[lab,sloped]{DEVELOPS}(c);
\draw[arr] (o)--node[lab]{REQUIRES /\\RELATES\_TO}(p);
\node[store,below=18mm of c,text width=32mm] (seed) {Retrieved chunk IDs\\\footnotesize Up to 8 verified seeds};
\node[box,right=of seed,text width=32mm] (bfs) {Source-to-node map\\\footnotesize Bounded queue traversal};
\node[note,left=9mm of seed,text width=31mm] {Every node and edge carries source provenance; declared relations may be proposed.};
\draw[arr] (seed)--(bfs);\draw[cond] (bfs.north east)--++(.5,.5)-|(o.east);
\end{tikzpicture}
""")
write("chapters/05_graph.tex", r"""
\page\section{Knowledge graphs and bounded graph-augmented RAG}
\fig{knowledge_graph}{Representative schema relations and source-seeded retrieval. Entity types and relation names come from the graph builder; this is not a sampled factual subgraph.}{fig:kg}{The graph makes source-supported prerequisites, competencies and conceptual links available alongside passages. Stored edge direction retains meaning, while neighborhood discovery follows incoming or outgoing edges. Subject and grade constraints bound admissible nodes.}
\textbf{Foundation and implementation.} A typed property graph can be written as
\begin{equation}\label{eq:graph}
G=(V,E,\tau_V,\tau_E,\pi),\qquad E\subseteq V\times\mathcal R\times V,
\end{equation}
where $V$ contains entities, $\mathcal R$ relation types, $\tau_V$ and $\tau_E$ type assignments, and $\pi$ provenance attached to nodes and edges. SQLite tables store node/edge JSON payloads and a chunk-to-node mapping. The builder reads semantic chunks rather than asking an LLM to discover relations. Unresolved declared endpoints are skipped; declared \texttt{graph\_relations} are marked proposed.

Given seed set $S$ mapped from retrieved chunks, the query uses queue-based breadth-first expansion over the undirected adjacency induced by the stored directed edges:
\begin{equation}\label{eq:traversal}
V_h\subseteq\{v:\min_{s\in S}\operatorname{dist}_{G_u}(s,v)\leq h\},\quad
|V_h|\leq20,\quad |E_h|\leq24,\quad h=1.
\end{equation}
$G_u$ is the adjacency used for discovery; $E_h$ keeps only edges whose endpoints survive selection. Scope filters and limits make the result a subset, not necessarily the complete one-hop neighborhood. Up to three provenance records per returned entity or relation are retained. This is traversal, not a learned graph embedding or a graph neural network.

\textbf{Choice, advantages and limits.} SQLite reuses local deployment and supports inspectable provenance with bounded context growth. Ordering and caps can omit useful neighbors; no learned graph ranking or measured graph benefit exists. The term GraphRAG here means graph-enriched local retrieval. Community detection, community summaries and global query summarization from Edge et al.~\cite{graphrag} are not implemented.
\src{backend/rag/knowledge_graph.py; backend/rag/retrieval.py; config/mvp.toon}
""")

write("diagrams/llm_sequence.tex", r"""
\begin{tikzpicture}[x=1cm,y=1cm]
\foreach \x/\name in {0/Agent,4/Generator,8/Ollama,12/Contracts}{
  \node[dark,text width=24mm,minimum height=9mm] at (\x,0) {\name};
  \draw[dashed,line] (\x,-.6)--(\x,-6.9);
}
\draw[arr] (0,-1)--node[lab,above]{payload + output type}(4,-1);
\node[note,text width=35mm] at (4,-1.65) {Compact context; bind source enums; role prompt};
\draw[arr] (4,-2.6)--node[lab,above]{POST /api/chat: messages + format=schema}(8,-2.6);
\draw[arr] (8,-3.1)--node[lab,above]{JSON completion + usage}(4,-3.1);
\draw[arr] (4,-3.9)--node[lab,above]{GET /api/ps}(8,-3.9);
\draw[arr] (8,-4.6)--node[lab,above]{Model residency / VRAM}(4,-4.6);
\draw[arr] (4,-5.3)--node[lab,above]{Parse + JSON Schema + Pydantic}(12,-5.3);
\draw[arr] (12,-6)--node[lab,above]{Typed output or explicit error}(4,-6);
\draw[arr] (4,-6.7)--node[lab,above]{Return validated object}(0,-6.7);
\end{tikzpicture}
""")
write("diagrams/prompt.tex", r"""
\begin{tikzpicture}[node distance=10mm and 11mm]
\node[box] (role) {Role-specific contract\\\footnotesize Task / language / constraints};
\node[box,right=of role] (ctx) {Compact reference data\\\footnotesize TOON evidence + prior outputs};
\node[box,right=of ctx] (sch) {Output schema\\\footnotesize Retrieved-ID enumerations};
\node[ai,below=15mm of ctx] (gen) {Local structured generation\\\footnotesize Ollama / temperature 0};
\node[dark,right=of gen] (out) {JSON object\\\footnotesize Validate before state update};
\draw[arr] (role)--(gen);\draw[arr] (ctx)--(gen);\draw[arr] (sch)--(gen);\draw[arr] (gen)--(out);
\end{tikzpicture}
""")
write("chapters/06_generation.tex", r"""
\page\section{Local language models and structured generation}
\subsection{Ollama as the implemented inference backend}
The generation service accepts only \texttt{ollama}. Four roles invoke \texttt{OllamaStructuredGenerator}; Knowledge and Validation do not invoke a language model. The configured model must already exist. Local HTTP is restricted to loopback; a WSL subprocess bridge is also supported. The preserved experiment used the local Qwen tag through Ollama. No OpenRouter client is shipped.
\fig{llm_sequence}{Actual LLM interaction sequence, abstracting the local HTTP/WSL transport. The GPU lock surrounds the chat and residency requests.}{fig:llmseq}{Schema constraints are supplied during generation and checked again on return. Completion status, token-budget exhaustion and optional GPU residency checks can cause explicit errors. Successful transport alone is insufficient for an accepted specialist output.}
\textbf{Foundation.} Autoregressive generation selects an output sequence $y$ conditioned on prompt $x$:
\begin{equation}\label{eq:llm}
p_\theta(y\mid x)=\prod_{t=1}^{|y|}p_\theta(y_t\mid x,y_{<t}).
\end{equation}
$\theta$ denotes the existing model parameters, $y_t$ an output token and $x$ the role instructions plus compact evidence. This expresses inference, not a training objective used by PedagoAI. The code requests temperature zero, bounded output, a configurable context length (default 8192), nonstreaming responses and \texttt{think=False}.

\textbf{Choice and limits.} Local inference avoids a cloud generation dependency and records usage locally. It requires suitable hardware, model availability and deployment configuration. Temperature zero does not prove factual accuracy or bitwise reproducibility. A mutable model tag limits replay unless its digest and runtime are separately recorded.
\src{backend/services/generation.py; backend/services/local_llm.py; tools/ollama_bridge.py}

\page\subsection{Prompt engineering and constrained outputs}
\fig{prompt}{Prompt assembly and output control. The three inputs constrain different aspects: role behavior, reference context and output shape.}{fig:prompt}{Reference documents are treated as data rather than instructions. Compact role-specific evidence reduces repeated context; retrieved identifiers restrict admissible citations. JSON Schema controls structure, while downstream code checks selected cross-field invariants.}
Ollama supports JSON Schema as an output format~\cite{ollama}. Each role has a short system contract: planning, student-facing writing, visual planning or assessment. The common prompt asks for supplied evidence only, explicit limitations and the requested language. Compact context retains up to four entries per selected evidence group; Content and Visual receive bounded concept lists, and Assessment receives a course summary.

\begin{lstlisting}[caption={Exact constraint excerpts from the generation boundary.},label={lst:schema}]
fields["official_chunk_id"]["enum"] = [
    item["chunk_id"] for item in objectives]
refs["items"] = {
    "type": "string", "enum": list(dict.fromkeys(sources))}
\end{lstlisting}
The output is parsed as JSON, checked against the constrained schema and instantiated as a Pydantic output type. Official IDs and objective descriptions may be separately enumerated. Those independent enumerations do not enforce a particular ID-to-description pairing; downstream validation checks objective membership, not complete textual entailment.

\begin{table}[H]\centering\small
\caption{Generation controls and what they establish.}\label{tab:controls}
\begin{tabularx}{\linewidth}{@{}p{34mm}YY@{}}\toprule
Control & Benefit & Remaining limitation\\\midrule
Role prompt & Specialized responsibilities and concise outputs & Instructions may be imperfectly followed.\\
Reference-ID enums & Restricts cited IDs to available evidence & A valid ID can still support an inaccurate claim.\\
Schema + Pydantic & Required fields, types and bounds & Shape validation is not pedagogical validation.\\
Context compaction & Lower duplication and bounded payload & Potential loss of useful detail.\\
Token/GPU checks & Explicit resource-related failures & Residency does not measure inference quality.\\\bottomrule
\end{tabularx}
\end{table}
\src{backend/services/prompts.py; backend/services/local_llm.py; schemas/generation.py}
""")

# Each specialist has a separate editable vector source.
agents = [
    ("knowledge", "Knowledge Agent", "Request + scope", "Local tool sequence", "Hybrid retrieval + anchor", "Graph + context budget", "KnowledgeAgent\\\\Output", False),
    ("pedagogy", "Pedagogy Agent", "Request + evidence", "Validate upstream inputs", "Ollama planning contract", "Schema + Pydantic", "PedagogyOutput", True),
    ("content", "Content Agent", "Evidence + sourced plan", "Validate plan and inputs", "Ollama course contract", "Finalize visual requests", "ContentOutput", True),
    ("assessment", "Assessment Agent", "Evidence + plan + course", "Validate upstream inputs", "Ollama assessment contract", "Compute addition keys", "AssessmentOutput", True),
    ("visual", "Visual Agent", "Course visual requests", "Ollama visual plan", "Preserve IDs + graph data", "Local dispatch to MCP", "VisualOutput + real assets", True),
    ("validation", "Validation Agent", "All specialist outputs", "Pydantic boundary checks", "Cross-output invariants", "Source / arithmetic / assets", "ValidationOutput", False),
]
for name, title, inp, first, middle, last, out, llm in agents:
    write(f"diagrams/agent_{name}.tex", r"""
\begin{tikzpicture}[node distance=7mm and 8mm]
\node[box,text width=35mm] (i) {INP};
\node[ai,right=of i,text width=35mm] (a) {FIRST};
\node[ai,right=of a,text width=35mm] (b) {MIDDLE};
\node[dark,below=of b,text width=35mm] (o) {OUT};
\node[box,left=of o,text width=35mm] (z) {LAST};
\draw[arr] (i)--(a);\draw[arr] (a)--(b);\draw[arr] (b)--(o);
\draw[arr] (b.south west)--(z.north east);\draw[arr] (z)--(o);
\end{tikzpicture}
""".replace("INP", inp).replace("FIRST", first).replace("MIDDLE", middle).replace("LAST", last).replace("OUT", out))
    # All outputs must pass through the finalization/check step.
    p = ROOT / f"diagrams/agent_{name}.tex"
    p.write_text(p.read_text(encoding="utf-8").replace(r"\draw[arr] (b)--(o);", ""), encoding="utf-8")

write("chapters/07_agents.tex", r"""
\page\section{Multi-agent architecture and specialist internals}
A multi-agent decomposition assigns distinct responsibilities, inputs and outputs to cooperating components. PedagoAI implements six classes with a common \texttt{run(state)} boundary. Four use the same generation service with different contracts; two are deterministic. Cooperation occurs through shared typed state, not autonomous conversation or negotiated planning.

\subsection{Knowledge and Pedagogy}
\fig{agent_knowledge}{Knowledge Agent internals: deterministic retrieval and evidence packaging.}{fig:knowledgeagent}{The local sequence loads the curriculum, retrieves objectives, retrieves compatible pedagogy and optionally queries the graph. Output includes documentary records, tool traces, limitations and status. It refuses to treat unrelated semantic neighbors as official evidence.}
The topic anchor intersects normalized query terms, expanded by configured aliases, with objective text. The maximum vector distance is 0.30 unless lexical support admits the candidate. Oversized documentary items are omitted intact; the total knowledge output is budgeted at 24,000 characters and individual results at 6,000. These rules improve inspectability but can reject valid paraphrases or discard useful evidence.
\src{backend/agents/knowledge_agent.py; config/knowledge_agent.toon}

\fig{agent_pedagogy}{Pedagogy Agent internals: sourced evidence becomes a structured instructional plan.}{fig:pedagogyagent}{After input checks, the local LLM proposes objectives, strategy choices and phases. The prompt requests two to four phases and exact total duration; downstream validation verifies duration and links. The choice separates retrieved official wording from a proposed operational lesson objective.}
The input comprises request, knowledge and any revision context; the output is \texttt{PedagogyOutput}. Specialization simplifies the prompt and makes strategy references inspectable. The plan can still be age-inappropriate or semantically weak despite valid structure.
\src{backend/agents/pedagogy_agent.py; backend/services/prompts.py}

\page\subsection{Content and Assessment}
\fig{agent_content}{Content Agent internals: aligned course authoring with explicit visual requests.}{fig:contentagent}{The agent consumes the plan and source evidence, then generates student-facing sections, examples, guided practice and visual requests. Finalization can reuse an existing concept-map specification and enforces the teacher's required-visual policy. It does not render media.}
Input includes request, knowledge, plan and revision context; output is \texttt{ContentOutput}. Objective and phase IDs connect course sections to the plan. Structured visual data allow a later renderer to work without interpreting unrestricted model-written code. Valid IDs do not guarantee that an explanation fits its objective.
\src{backend/agents/content_agent.py}

\fig{agent_assessment}{Assessment Agent internals: generated tasks followed by exact local answer computation.}{fig:assessmentagent}{The model supplies tasks, checks and feedback. For generated addition problems with nonnegative integer operands, finalization computes the answer keys locally and labels them computed. This removes arithmetic key generation from the model's authority for that supported case.}
Input includes request, evidence, plan and course; output is \texttt{AssessmentOutput}. Qualitative answers remain subject to teacher judgment. The arithmetic branch does not constitute a general mathematical verification engine. Empty observation rows preserve the boundary between proposed tasks and actual pupil results.
\src{backend/agents/assessment_agent.py; backend/services/prompts.py}

\page\subsection{Visual and Validation}
\fig{agent_visual}{Visual Agent internals: a bounded planner followed by deterministic tool dispatch.}{fig:visualagent}{The visual plan must preserve course visual IDs, objective IDs and required flags. Existing course graph data can be retained. Local tools render only supported diagram types; successful assets are reloaded and integrity checked before inclusion. Required failures block the visual output.}
Input is the course's visual requests, concept specification and evidence. Output is \texttt{VisualOutput} with persisted assets, tool traces or explicit errors. The planner is conditional: no visual requests means no planning call. A narrowly scoped addition visual can also be constructed from a checked worked example. The nominal visual tool budget is eight; actual calls depend on requests.
\src{backend/agents/visual_agent.py; tools/visual_tools.py}

\fig{agent_validation}{Validation Agent internals: deterministic checks over the combined package.}{fig:validationagent}{Typed parsing precedes checks on required content, references, objective/phase links, time allocation, supported arithmetic and media integrity. The result identifies blocking issues and revision targets, while always requiring teacher review. No LLM judge is invoked.}
Deterministic checks are reproducible and inexpensive. They validate specified invariants rather than the full meaning or educational effectiveness of a lesson. Figure~\ref{fig:validation} details their relationship to assembly and approval.
\src{backend/agents/validation_agent.py}
""")

write("diagrams/state.tex", r"""
\begin{tikzpicture}[node distance=9mm and 13mm]
\node[dark,text width=48mm,minimum height=60mm] (state) {WorkflowState\\[3mm]\footnotesize request\\knowledge\\pedagogical\_plan\\lesson\_content\\visual\_assets / assessment\\validation\_report\\revision\_context\\teacher\_decision / lesson\\agent\_errors};
\node[ai,left=of state,yshift=19mm,text width=30mm] (k) {Knowledge\\writes knowledge};
\node[ai,left=of state,yshift=-2mm,text width=30mm] (p) {Pedagogy / Content\\write plan / course};
\node[ai,left=of state,yshift=-23mm,text width=30mm] (va) {Visual / Assessment\\write distinct keys};
\node[box,right=of state,yshift=18mm,text width=30mm] (v) {Validation\\reads combined outputs};
\node[box,right=of state,yshift=-6mm,text width=30mm] (r) {Revision router\\nulls dependent keys};
\node[box,right=of state,yshift=-29mm,text width=30mm] (t) {Review / assembly\\draft + decision};
\draw[arr] (k)--(state);\draw[arr] (p)--(state);\draw[arr] (va)--(state);
\draw[arr] (state)--(v);\draw[arr] (r)--(state);\draw[arr] (state)--(t);
\end{tikzpicture}
""")
write("diagrams/langgraph.tex", r"""
\tikzset{box/.append style={font=\sffamily\footnotesize,minimum height=8mm,inner sep=3pt}}
\begin{tikzpicture}[node distance=4mm and 11mm]
\node[dark,text width=29mm] (s) {START};
\node[box,below=of s,text width=29mm] (i) {initialize\_request};
\node[ai,below=of i,text width=29mm] (k) {knowledge\_agent};
\node[ai,below=of k,text width=29mm] (p) {pedagogy\_agent};
\node[ai,below=of p,text width=29mm] (c) {content\_agent};
\node[ai,below left=8mm and 4mm of c,text width=29mm] (v) {visual\_agent};
\node[ai,below right=8mm and 4mm of c,text width=29mm] (a) {assessment\_agent};
\node[box,below=25mm of c,text width=29mm] (j) {join\_outputs};
\node[box,below=of j,text width=29mm] (val) {validation\_agent};
\node[box,right=24mm of val,text width=28mm] (r) {revision\_router};
\node[box,below=of val,text width=29mm] (pr) {prepare\_review};
\node[box,below=of pr,text width=29mm] (t) {teacher\_review};
\node[box,right=24mm of t,text width=28mm] (e) {assemble\_export};
\node[dark,below=of t,text width=29mm] (end) {END};
\draw[arr] (s)--(i);\draw[cond] (i)--(k);\draw[cond] (k)--(p);\draw[cond] (p)--(c);
\draw[cond] (c)-|(v);\draw[cond] (c)-|(a);\draw[arr] (v)|-(j);\draw[arr] (a)|-(j);\draw[arr] (j)--(val);
\draw[cond] (val)--node[lab]{revise}(r);
\draw[cond] (r.east)--++(.4,0)|-node[lab,pos=.72]{earliest selected target}(k.east);
\draw[cond] (r.east)--++(.4,0)|-(p.east);
\draw[cond] (r.east)--++(.4,0)|-(c.east);
\draw[cond] (r.east)--++(.4,0)|-(a.east);
\draw[cond] (r.south)|-(v.south east);
\draw[cond] (val)--node[lab]{review}(pr);\draw[arr] (pr)--(t);
\draw[cond] (t)--node[lab]{approve}(e);\draw[arr] (e)|-(end);
\draw[cond] (t)--node[lab]{cancel / pending}(end);
\draw[cond] (t.east)--++(.6,0)|-node[lab,pos=.7]{regenerate}(r.south);
\draw[cond] (i.west)--++(-3.8,0)|-node[lab,pos=.9]{invalid / unusable}(pr.west);
\draw[cond] (k.west)--++(-3.8,0);\draw[cond] (p.west)--++(-3.8,0);\draw[cond] (c.west)--++(-3.8,0);
\end{tikzpicture}
""")
write("chapters/08_orchestration.tex", r"""
\page\section{LangGraph state, orchestration and tool use}
\subsection{Inter-agent communication and state management}
LangGraph models execution as nodes updating state and edges selecting subsequent computation~\cite{langgraph}. PedagoAI's \texttt{WorkflowState} is a \texttt{TypedDict}; agent boundaries apply Pydantic contracts. A node returns its owned output key and an error update. The error channel has a reducer that merges failures and removes entries set to \texttt{None}.
\fig{state}{Shared-state communication and update ownership. Arrows summarize reads or writes; they are not direct agent-to-agent messages.}{fig:state}{Visual and Assessment write separate channels after Content. The router explicitly nulls invalidated outputs because omitting a key would preserve its old value in merged state. This prevents stale downstream results from appearing consistent after an upstream revision.}
\textbf{Failure and revision policy.} Exceptions become bounded structured errors. Knowledge, plan and content must be usable to advance normally. Validation can request an automatic revision, limited by runtime settings. Although \texttt{mvp.toon} contains two rounds, \texttt{runtime\_config()} overrides this with an environment value whose default is one. The effective deployment value must therefore be distinguished from the file's nominal value.

\textbf{Tool calling versus ReAct.} ReAct interleaves model-guided reasoning and actions~\cite{react}. The running Knowledge Agent executes a fixed Python tool sequence without an LLM. Generative planning/content/assessment prompts explicitly expose no callable tools. Visual uses model-produced structured requests, then Python dispatches a supported tool. An older Knowledge module docstring mentions ReAct, but the inspected path does not implement a model-driven ReAct loop. Bounded revisions are workflow control, not evidence of that technique.
\src{schemas/state.py; orchestration/graph.py; orchestration/routing.py; backend/services/settings.py}

\page\subsection{Execution graph and human review}
\fig{langgraph}{Code-derived LangGraph topology. Solid arrows are unconditional; dashed arrows are conditional. Early exits share a left-side route; revision returns select one target.}{fig:langgraph}{Only successful upstream stages reach the generation fork. The join checks branch availability, then validation selects revision or review. Alternative retry entry points are supported by the builder. The validation cancellation route to END is omitted here for legibility; it is present in code.}
\textbf{Concurrency.} The graph dispatches Visual and Assessment independently, but Ollama calls share a Python GPU lock. Parallel branches can overlap in non-inference work or waiting time; they do not imply simultaneous GPU inference. Per-agent elapsed times therefore cannot be added to reconstruct wall time.

\textbf{Checkpoints and approval.} The compiled graph uses \texttt{MemorySaver} and a review \texttt{interrupt}. The code accepts approve, regenerate or cancel; approved export requires both approval and a nonblocking \texttt{ready\_for\_review} report. The dashboard supports draft inspection and targeted retry, but the complete HTTP approval/resume flow is unfinished. Disk run snapshots do not turn in-memory checkpoints into restart-safe workflow persistence.
\src{orchestration/graph.py; orchestration/nodes.py; frontend/server.py}
""")

write("diagrams/mcp_sequence.tex", r"""
\begin{tikzpicture}[x=1cm,y=1cm]
\foreach \x/\name in {0/Visual,4/AssetService,8/MCP client,12/Mermaid server}{
 \node[dark,text width=26mm,minimum height=9mm] at (\x,0) {\name};
 \draw[dashed,line] (\x,-.6)--(\x,-7.6);
}
\draw[arr] (0,-1)--node[lab,above]{Structured nodes / edges}(4,-1);
\node[note,text width=32mm] at (4,-1.65) {Check IDs / bounds; escape labels; compile Mermaid};
\draw[arr] (4,-2.65)--node[lab,above]{invoke render(code)}(8,-2.65);
\draw[arr] (8,-3.1)--node[lab,above]{stdio session initialize}(12,-3.1);
\draw[arr] (8,-3.9)--node[lab,above]{tools/call: render}(12,-3.9);
\node[note,text width=29mm] at (12,-4.5) {Mermaid CLI + local browser};
\draw[arr] (12,-5.15)--node[lab,above]{PNG image content}(8,-5.15);
\draw[arr] (8,-5.9)--node[lab,above]{Decoded response}(4,-5.9);
\node[note,text width=35mm] at (4,-6.5) {Check signature; hash bytes; persist media + provenance};
\draw[arr] (4,-7.25)--node[lab,above]{Verified asset metadata}(0,-7.25);
\end{tikzpicture}
""")
write("chapters/09_mcp.tex", r"""
\page\section{External tools, MCP and visual generation}
MCP separates a host's tool integration from a server's implementation through a standard client/server interface~\cite{mcp}. PedagoAI's local knowledge functions are LangChain tool wrappers. The Mermaid renderer is a separate MCP integration; a local wrapper call and a downstream MCP call are distinct events in the metrics.
\fig{mcp_sequence}{Mermaid MCP sequence for the recorded stdio/PNG path. Tool discovery is supported separately and is not required on every render.}{fig:mcp}{The LLM proposes bounded graph data, while application code compiles the Mermaid syntax and controls asset persistence. MCP carries the rendering request and returns media. The model never chooses a trusted output path or declares successful rendering on its own.}
\textbf{Input, output and implementation.} Input is a \texttt{VisualRequest} with nodes and edges or supported labels. The service checks unique IDs, valid endpoints, and limits of 20 nodes and 24 edges, escapes labels and compiles a flowchart. \texttt{MCPToolClient} initializes a session and calls the configured \texttt{render} tool. It also supports paginated \texttt{tools/list} and an alternative streamable HTTP transport; the preserved run used stdio.

The installed \texttt{@lioneltay/mermaid-mcp} server~\cite{mermaidmcp} uses the existing Mermaid CLI and local browser through the project launcher. The observed return was PNG; the asset service also accepts SVG response forms. PNG signature and persisted-byte digest checks support integrity. These do not establish semantic correctness. The Windows launcher uses Edge without GPU and disables its browser sandbox for local compatibility, which requires reassessment before remote deployment.

\textbf{Choice and limitations.} Structured diagrams support explanatory relations without arbitrary model-authored file operations. Failures are explicit; unsupported media do not become placeholders. Current capabilities are diagram rendering, not image search, image generation or CLIP scoring. The report itself uses editable TikZ vector drawings rather than upscaling the application's PNG outputs.
\src{backend/services/assets.py; mcp_clients/transport.py; integrations/mermaid/launch.cjs}
""")

write("diagrams/validation.tex", r"""
\begin{tikzpicture}[node distance=8mm and 11mm]
\node[store] (in) {Specialist outputs};
\node[box,right=of in] (t) {Typed parsing\\\footnotesize Pydantic contracts};
\node[box,right=of t] (r) {Referential checks\\\footnotesize Sources / objectives / phases};
\node[box,below=of r] (a) {Exact local checks\\\footnotesize Duration / addition / assets};
\node[ai,left=of a] (v) {Validation report\\\footnotesize Issues + revision targets};
\node[box,left=of v] (draft) {Assemble draft\\\footnotesize Approval pending};
\node[dark,below=of draft] (review) {Teacher review};
\node[store,right=of review] (out) {Approved JSON export\\\footnotesize Approval + valid report};
\node[box,right=of out] (rev) {Targeted revision\\\footnotesize Invalidate dependents};
\draw[arr] (in)--(t);\draw[arr] (t)--(r);\draw[arr] (r)--(a);\draw[arr] (a)--(v);\draw[arr] (v)--(draft);\draw[arr] (draft)--(review);
\draw[cond] (review)--node[lab]{approve}(out);\draw[cond] (v.south east)--(rev.north west);\draw[cond] (review.south)--++(0,-.4)-|node[lab,pos=.75]{regenerate}(rev.south);
\end{tikzpicture}
""")
write("chapters/10_validation.tex", r"""
\page\section{Lesson validation and assembly}
\fig{validation}{Validation, draft assembly and approval-gated export. The approval route exists in code but was not exercised by the recorded experiment.}{fig:validation}{The report status controls revision and review, while human approval is a separate requirement. Successful deterministic checks never become automatic classroom approval. Required missing visuals can block the package; optional missing assets are recorded as warnings.}
\textbf{Foundation and role.} Validation expresses explicit invariants over structured data. Its input is the complete specialist package; its output contains checks, issues, evidence, revision targets and a teacher-review flag. It checks nonempty required sections, unique IDs, supplied source membership, matching activity keys, empty pupil-observation rows, valid objective/phase links, phase duration, supported arithmetic and asset integrity.
\begin{equation}\label{eq:validation}
\sum_{i=1}^{P}t_i=T,\qquad
\operatorname{refs}(o)\subseteq C,\qquad
a_{\mathrm{key}}=\sum_{k=1}^{K}a_k.
\end{equation}
$P$ is the number of phases, $t_i$ phase minutes and $T$ the requested duration. $\operatorname{refs}(o)$ are declared source IDs of an output $o$, and $C$ is the set of supplied evidence IDs. The last equality concerns supported addition tasks with operands $a_k$; the validator compares numeric keys with \texttt{Decimal}. These are implemented consistency rules, not evaluation metrics for overall teaching quality.

\textbf{Semantic validation: actual boundary.} Embedding similarity, topic anchors and metadata compatibility perform limited meaning-related screening. They do not verify that every generated sentence follows from its citation. No LLM-as-judge, natural-language entailment model or general pedagogical rubric scoring is implemented. Even phase/objective membership does not prove instructional alignment. Human semantic review remains necessary.

\textbf{Assembly.} \texttt{assemble\_lesson} collects all outputs, validation state and errors into a reviewable draft with approval pending. \texttt{assemble\_export} writes an approved JSON package only after a positive decision and an acceptable report. General PDF lesson export and a complete browser approval journey are outside this verified MVP.
\src{backend/agents/validation_agent.py; orchestration/nodes.py; backend/services/assets.py}
""")

# Measured tables and chart data are generated from preserved evidence, never constants.
summary = json.loads((ROOT / "experiment/summary.json").read_text(encoding="utf-8"))
events = [json.loads(line) for line in (ROOT / "experiment/events.jsonl").read_text(encoding="utf-8").splitlines()]
rows = []
prompt_total = completion_total = 0
for key, item in summary["agents"].items():
    prompt_total += item["prompt_tokens"]
    completion_total += item["completion_tokens"]
    rows.append(f"{key.replace('_agent','').title()} & {item['seconds']:.3f} & {item['prompt_tokens']:,} & {item['completion_tokens']:,} & {item['tool_calls']}\\\\")
write("results.tex", r"""
\begin{table}[H]\centering\small
\caption{Recorded agent measurements from one integration run. Elapsed durations may include waiting and overlap.}\label{tab:measurements}
\begin{tabularx}{\linewidth}{@{}Yrrrr@{}}\toprule
Agent & Seconds & Input tokens & Output tokens & Local tools\\\midrule
""" + "\n".join(rows) + r"""
\midrule
Token / tool totals & --- & INPTOTAL & OUTTOTAL & 5\\\bottomrule
\end{tabularx}
\end{table}
""".replace("INPTOTAL", f"{prompt_total:,}").replace("OUTTOTAL", f"{completion_total:,}"))

write("diagrams/timing.tex", r"""
\begin{tikzpicture}
\begin{axis}[width=.92\linewidth,height=65mm,xbar,
  xmin=0,xmax=80,bar width=8pt,
  symbolic y coords={Validation,Assessment,Visual,Content,Pedagogy,Knowledge},
  ytick=data,xlabel={Agent elapsed time (seconds)},
  axis line style={draw=line},tick label style={font=\sffamily\small},
  label style={font=\sffamily\small},xmajorgrids=true,grid style={line},
  nodes near coords,nodes near coords style={font=\sffamily\scriptsize},
  point meta=explicit symbolic]
\addplot[fill=teal,draw=none] coordinates {
""" + "\n".join(f"({v['seconds']:.6f},{k.replace('_agent','').title()}) [{v['seconds']:.3f}]" for k,v in summary["agents"].items()) + r"""
};
\end{axis}
\end{tikzpicture}
""")
write("chapters/11_evaluation.tex", r"""
\page\section{Experimental methodology and observed results}
\subsection{Preserved evidence and protocol}
The report reuses the real integration run recorded on 26 December 2026. The request asks for an Arabic Grade 1 mathematics lesson on addition without carrying, lasting 35 minutes, for beginning counters in a heterogeneous class, using a board, counters and paper, with one required Mermaid visual. The script submits the request to the running HTTP API, consumes SSE status transitions, retrieves final outputs, downloads generated media and checks PNG signature and digest.

\begin{table}[H]\centering\small
\caption{Evidence artifacts and their roles in the recorded experiment.}\label{tab:evidence}
\begin{tabularx}{\linewidth}{@{}p{43mm}Y@{}}\toprule
Artifact & Evidentiary role\\\midrule
\texttt{request.json} & Actual input and constrained lesson scope.\\
\texttt{events.jsonl} & Observed agent-status changes with client timestamps.\\
\texttt{result.json} & Returned outputs, validation state and run instrumentation.\\
\texttt{summary.json} & Durations, calls, tokens, model tag and approval state.\\
\texttt{asset\_*.png} & Downloaded media checked against returned content digest.\\\bottomrule
\end{tabularx}
\end{table}
\textbf{Methodological status.} This is one functional integration case, not a controlled benchmark. The script asserts completed agents, positive completion tokens and GPU residency for four Ollama stages, a reviewable validation status, an actual completed MCP call and retrievable media. It does not evaluate lesson quality. The redesign did not rerun inference or overwrite these historical artifacts.

\textbf{Observed outcome.} All six agents completed on their first attempt. The recorded wall time is \textbf{209.75 seconds}. Four local Ollama calls produced 8,266 input tokens and 5,775 output tokens, totaling 14,041. Knowledge and Validation reported no model tokens. Five local tool invocations and one downstream MCP \texttt{render} call were recorded; the latter lasted 6.312 seconds.

Validation returned \texttt{ready\_for\_review} with no issues in this case. Teacher approval remained pending. Each generative stage reported 5,484,597,739 bytes of model GPU residency. The API-cost field was zero, which excludes hardware and electricity and supports no cloud-cost comparison.
\src{tools/verify_mvp.py; report/experiment/summary.json; report/experiment/result.json}

\page\subsection{Measured execution profile and validity limits}
\input{results.tex}
\fig{timing}{Measured agent elapsed durations for the preserved run. These bars are not an additive latency breakdown or a cross-model benchmark.}{fig:timing}{Pedagogy, Content, Visual and Assessment dominate elapsed time. Visual and Assessment were dispatched as branches, but inference shares a GPU lock. The very short Validation duration reflects deterministic checks rather than a model call. No causal performance improvement can be inferred from this one run.}
\textbf{Metric definitions.} Agent duration is elapsed time recorded by run instrumentation. Wall time is finish minus start; token counts are Ollama's prompt/evaluation counters. The preserved SSE file samples status changes at the client, so its timestamps do not replace server timing. No precision, recall, nDCG, BLEU, pedagogical score or pupil outcome is computed by this evaluation.

\textbf{Threats to validity.} One topic, language and deployment were exercised. No repeated trials, hardware benchmark, exact model digest or ablation study is supplied. Revision branches, failure recovery and approval resume were not all exercised. Successful reference membership and arithmetic checks do not establish semantic faithfulness. The generated lesson is an output artifact, not evidence of learning effectiveness.
""")

write("chapters/12_conclusion.tex", r"""
\page\section{Limitations, proposed improvements and conclusion}
\subsection{Implemented scope and open questions}
The MVP is local and narrow in curriculum, languages and deployment. Applicability rules and bilingual aliases are hand-curated. Semantic neighbors can be irrelevant; lexical anchors can reject good paraphrases. Metadata may be incomplete, and local transcription quality has not received an independent audit. Graph bounds and compact prompts can remove useful evidence.

The generated structure provides partial protection against unsupported references, but does not verify full claim-to-source entailment, age appropriateness or classroom feasibility. Supported addition keys are computed; other subject knowledge and qualitative answers require review. Model and browser availability remain operational dependencies. The browser renderer's local sandbox setting and absence of multi-user authentication require attention for deployment beyond the current environment.
\begin{table}[H]\centering\small
\caption{Implemented baseline versus proposed research and engineering work. No future item is reported as an existing capability.}\label{tab:future}
\begin{tabularx}{\linewidth}{@{}p{29mm}YY@{}}\toprule
Area & Implemented baseline & Proposed improvement / evidence needed\\\midrule
Retrieval & BM25 + E5 + RRF; scope/anchor gates & Label a query set; compare lexical, vector and fused retrieval.\\
Graph context & One-hop provenance neighborhood & Ablate graph context; study relation quality and useful coverage.\\
Semantic checks & Similarity, anchors, IDs, exact rules & Evaluate claim-to-source support against human annotations.\\
Pedagogy & Prompted strategies and aligned identifiers & Teacher rubric with independent judgments and disagreement reporting.\\
Orchestration & Typed state, bounded retry, memory checkpoints & Durable checkpoints and tested HTTP approval/resume.\\
Reproducibility & Preserved request, outputs and usage & Record model digest, hardware/runtime and repeated trials.\\
Deployment & Local processes and filesystem stores & Harden renderer isolation and add multi-user access controls.\\\bottomrule
\end{tabularx}
\end{table}
\subsection{Conclusion}
PedagoAI is an academic AI engineering prototype built around the controlled transformation of documentary evidence into a lesson draft. Its architecture combines hybrid multilingual retrieval, source-seeded graph context, four local structured generation roles, explicit workflow state and deterministic cross-output validation. The project demonstrates an inspectable integration of AI methods with pedagogical data contracts.

The preserved run verifies one path from request to reviewable lesson and rendered media. General retrieval quality, graph utility, semantic faithfulness and educational value remain research questions. The next substantiated contribution should come from curated evidence, comparative evaluation and teacher review of actual outputs.
""")

write("chapters/13_traceability.tex", r"""
\section{Implementation traceability and reproducibility}
\begin{table}[H]\centering\scriptsize
\caption{Claim-to-source map for the report's technical account. Paths are relative to the repository root.}\label{tab:trace}
\begin{tabularx}{\linewidth}{@{}p{40mm}Y@{}}\toprule
Claim / mechanism & Primary source\\\midrule
Scope and lesson request & \path{schemas/request.py}\\
Source parsing / chunk structure & \path{backend/rag/loaders.py}; \path{backend/rag/chunking.py}\\
Metadata provenance & \path{backend/rag/metadata_enricher.py}\\
Incremental ingestion / signatures & \path{backend/rag/ingestion.py}; \path{config/vector_index.toon}\\
E5 pooling and windows & \path{backend/rag/embeddings.py}\\
BM25 and RRF equations & \path{backend/rag/lexical.py}\\
Scoped retrieval and preferences & \path{backend/rag/retrieval.py}; \path{config/knowledge_agent.toon}\\
Graph construction / traversal & \path{backend/rag/knowledge_graph.py}; \path{config/mvp.toon}\\
Six specialist implementations & \path{backend/agents/}\\
Prompts and source enums & \path{backend/services/prompts.py}\\
Local inference / GPU lock & \path{backend/services/local_llm.py}\\
Shared state / routing / review & \path{schemas/state.py}; \path{orchestration/graph.py}; \path{orchestration/routing.py}; \path{orchestration/nodes.py}\\
MCP and asset checks & \path{mcp_clients/transport.py}; \path{backend/services/assets.py}\\
Renderer dependencies / launcher & \path{integrations/mermaid/package.json}; \path{integrations/mermaid/launch.cjs}\\
Recorded evaluation & \path{tools/verify_mvp.py}; \path{report/experiment/}\\\bottomrule
\end{tabularx}
\end{table}
\textbf{Reproducing the document.} Run \texttt{python report/build.py} from the repository root. Tectonic uses the existing local TeX cache. All technical diagrams are separate TikZ/PGFPlots sources in \texttt{report/diagrams}; bibliography entries are in \texttt{references.bib}. Measurement tables and plot coordinates are regenerated from the preserved summary by \texttt{redesign\_sources.py}. Running the report builder does not invoke the application, Ollama or MCP.

\textbf{Reproducing the experiment.} Start the documented local services and use the existing verification script with a fresh output directory. Preserve the old artifacts. The current report describes the stored case; a future rerun should record exact model identity and deployment details before comparing results.

\textbf{Academic sources.} Scientific references establish methodological context; official documentation explains integration contracts. Neither replaces source inspection as evidence that a technique is implemented. The local curriculum's edition date is not established, and no date is invented.
""")

write("references.bib", r"""
@inproceedings{rag,
 author={Lewis, Patrick and Perez, Ethan and Piktus, Aleksandra and others},
 title={Retrieval-Augmented Generation for Knowledge-Intensive {NLP} Tasks},
 booktitle={Advances in Neural Information Processing Systems},volume={33},year={2020},
 pages={9459--9474},note={\url{https://arxiv.org/abs/2005.11401}}}
@misc{e5,
 author={Wang, Liang and Yang, Nan and Huang, Xiaolong and Yang, Linjun and Majumder, Rangan and Wei, Furu},
 title={Multilingual {E5} Text Embeddings: A Technical Report},year={2024},
 note={arXiv:2402.05672. \url{https://arxiv.org/abs/2402.05672}}}
@misc{e5card,author={{intfloat}},title={multilingual-e5-small: Model Card},
 note={Official model repository. Accessed 27 December 2026. \url{https://huggingface.co/intfloat/multilingual-e5-small}}}
@article{bm25,author={Robertson, Stephen and Zaragoza, Hugo},
 title={The Probabilistic Relevance Framework: {BM25} and Beyond},
 journal={Foundations and Trends in Information Retrieval},volume={3},number={4},
 pages={333--389},year={2009},doi={10.1561/1500000019},
 note={\url{https://doi.org/10.1561/1500000019}}}
@inproceedings{rrf,author={Cormack, Gordon V. and Clarke, Charles L. A. and B{"u}ttcher, Stefan},
 title={Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods},
 booktitle={Proceedings of SIGIR},year={2009},pages={758--759},
 note={\url{https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf}}}
@misc{graphrag,author={Edge, Darren and Trinh, Ha and Cheng, Newman and others},
 title={From Local to Global: A Graph {RAG} Approach to Query-Focused Summarization},
 year={2024},note={arXiv:2404.16130. \url{https://arxiv.org/abs/2404.16130}}}
@misc{react,author={Yao, Shunyu and Zhao, Jeffrey and Yu, Dian and Du, Nan and Shafran, Izhak and Narasimhan, Karthik and Cao, Yuan},
 title={{ReAct}: Synergizing Reasoning and Acting in Language Models},year={2022},
 note={arXiv:2210.03629. Cited for methodological distinction. \url{https://arxiv.org/abs/2210.03629}}}
@misc{ollama,author={{Ollama}},title={Structured Outputs},
 note={Official documentation. Accessed 27 December 2026. \url{https://docs.ollama.com/capabilities/structured-outputs}}}
@misc{langgraph,author={{LangChain}},title={{LangGraph} Overview},
 note={Official documentation. Accessed 27 December 2026. \url{https://docs.langchain.com/oss/python/langgraph/overview}}}
@misc{mcp,author={{Model Context Protocol}},title={Architecture Overview},
 note={Official documentation. Accessed 27 December 2026. \url{https://modelcontextprotocol.io/docs/learn/architecture}}}
@misc{mermaidmcp,author={{lioneltay}},title={Mermaid {MCP} Server},
 note={Source repository; installed package version 0.0.7. Accessed 27 December 2026. \url{https://github.com/lioneltay/mermaid-mcp}}}
@article{krathwohl,author={Krathwohl, David R.},title={A Revision of Bloom's Taxonomy: An Overview},
 journal={Theory Into Practice},volume={41},number={4},pages={212--218},year={2002},
 note={\url{https://doi.org/10.1207/s15430421tip4104_2}}}
@article{black,author={Black, Paul and Wiliam, Dylan},title={Assessment and Classroom Learning},
 journal={Assessment in Education: Principles, Policy \& Practice},volume={5},number={1},
 pages={7--74},year={1998},note={\url{https://doi.org/10.1080/0969595980050102}}}
@misc{curriculum,author={{Tunisian Ministry of Education}},
 title={Official Primary Education Programme, First Degree},
 note={Arabic PDF supplied locally under knowledge\_base/tunisia/primary/official\_programs/degree\_1. Edition date not established; retrieved runtime material is the structured local transcription.}}
""")

write("build.ps1", r"""
param([switch]$RegenerateSources)
$ErrorActionPreference = 'Stop'
$reportDirectory = $PSScriptRoot
$workspaceDirectory = Split-Path $reportDirectory -Parent
$tectonicBinary = Join-Path $workspaceDirectory 'tmp/tectonic/tectonic.exe'
if (-not (Test-Path -LiteralPath $tectonicBinary)) {
    $tectonicBinary = (Get-Command tectonic -ErrorAction Stop).Source
}
if ($RegenerateSources) {
    & (Join-Path $workspaceDirectory '.venv/Scripts/python.exe') (Join-Path $reportDirectory 'redesign_sources.py')
    if ($LASTEXITCODE -ne 0) { throw 'Report source generation failed.' }
}
$env:TECTONIC_CACHE_DIR = Join-Path $workspaceDirectory 'tmp/tectonic-cache'
Push-Location $reportDirectory
try {
    & $tectonicBinary --only-cached --keep-logs --keep-intermediates pedagoai_report.tex
    if ($LASTEXITCODE -ne 0) { throw 'LaTeX compilation failed.' }
} finally { Pop-Location }
""")

write("README.md", """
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
""")
print(f"Generated English report with {len(list((ROOT/'diagrams').glob('*.tex')))} editable vector diagrams.")
